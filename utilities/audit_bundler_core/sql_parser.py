"""Parser DDL SQL agnostik (AST Python + .sql) — 100% Source-Only, Stdlib."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .config import is_forbidden_db_file, is_schema_source_file

_DYNAMIC_PLACEHOLDER = "__DYNAMIC_EXPR__"

_COLUMN_CONSTRAINT_START_WORDS: frozenset[str] = frozenset(
    {
        "CONSTRAINT", "PRIMARY", "NOT", "NULL", "UNIQUE", "CHECK",
        "DEFAULT", "COLLATE", "REFERENCES", "GENERATED", "AS",
        "AUTOINCREMENT", "AUTO_INCREMENT", "ON",
    }
)

_TABLE_CONSTRAINT_START_WORDS: frozenset[str] = frozenset(
    {"CONSTRAINT", "PRIMARY", "FOREIGN", "UNIQUE", "CHECK", "INDEX", "KEY"}
)


@dataclass
class _Token:
    kind: str  # WORD, QIDENT, STRING, NUMBER, SYMBOL
    value: str
    start: int
    end: int

    @property
    def upper(self) -> str:
        return self.value.upper() if self.kind == "WORD" else ""


@dataclass
class ColumnDef:
    name: str
    data_type: str = "ANY"
    is_pk: bool = False
    is_auto: bool = False
    not_null: bool = False
    is_unique: bool = False
    default_value: str = ""
    is_fk: bool = False
    fk_targets: list[str] = field(default_factory=list)
    alter_source: str = ""

    @property
    def badges(self) -> list[str]:
        out: list[str] = []
        if self.is_pk:
            out.append("PK")
        if self.is_auto:
            out.append("AUTO")
        if self.not_null:
            out.append("NOT NULL")
        if self.is_unique:
            out.append("UNIQUE")
        if self.is_fk:
            out.append("FK")
        if self.alter_source:
            out.append("ALTER")
        return out

    @property
    def fk_target_display(self) -> str:
        return "; ".join(self.fk_targets)

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "type": self.data_type or "ANY",
            "is_pk": self.is_pk,
            "is_auto": self.is_auto,
            "not_null": self.not_null,
            "is_unique": self.is_unique,
            "is_fk": self.is_fk,
            "badges": self.badges,
            "fk_target": self.fk_target_display,
            "default": self.default_value,
            "alter_source": self.alter_source,
        }


@dataclass
class ForeignKeyRelation:
    from_cols: tuple[str, ...]
    to_table: str
    to_cols: tuple[str, ...] = ()
    on_delete: str = ""
    on_update: str = ""
    is_pk_identifying: bool = False
    constraint_name: str = ""
    source_file: str = ""
    source_line: int = 0

    @property
    def is_composite(self) -> bool:
        return len(self.from_cols) > 1

    @property
    def is_cascade_delete(self) -> bool:
        return self.on_delete.upper() == "CASCADE"

    @property
    def is_ownership_link(self) -> bool:
        """Kontrak agnostik v3.3: anak kepemilikan jika FK bagian PK anak atau ON DELETE CASCADE."""
        return self.is_pk_identifying or self.is_cascade_delete

    def label(self) -> str:
        src = ", ".join(self.from_cols)
        if self.to_cols:
            dst = f"{self.to_table}({', '.join(self.to_cols)})"
        else:
            dst = self.to_table
        suffix = f" [ON DELETE {self.on_delete}]" if self.on_delete else ""
        return f"({src}) -> {dst}{suffix}" if self.is_composite else f"{src} -> {dst}{suffix}"

    def signature(self) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
        return (
            tuple(c.lower() for c in self.from_cols),
            self.to_table.lower(),
            tuple(c.lower() for c in self.to_cols),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "from_cols": list(self.from_cols),
            "to_table": self.to_table,
            "to_cols": list(self.to_cols),
            "on_delete": self.on_delete,
            "on_update": self.on_update,
            "is_composite": self.is_composite,
            "is_pk_identifying": self.is_pk_identifying,
            "is_cascade_delete": self.is_cascade_delete,
            "is_ownership_link": self.is_ownership_link,
            "constraint_name": self.constraint_name,
            "source_file": self.source_file,
            "source_line": self.source_line,
            "label": self.label(),
        }


@dataclass
class TableDef:
    name: str
    columns: list[ColumnDef] = field(default_factory=list)
    primary_keys: list[str] = field(default_factory=list)
    relations: list[ForeignKeyRelation] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    source_file: str = ""
    source_line: int = 0
    is_alter_only: bool = False
    alter_history: list[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        return self.name.lower()

    @property
    def source_ref(self) -> str:
        return f"{self.source_file}:{self.source_line}" if self.source_line else self.source_file

    def get_column(self, col_name: str) -> ColumnDef | None:
        target = col_name.lower()
        for col in self.columns:
            if col.name.lower() == target:
                return col
        return None

    def _append_pk(self, col_name: str) -> None:
        lower_pks = {pk.lower() for pk in self.primary_keys}
        if col_name.lower() not in lower_pks:
            self.primary_keys.append(col_name)

    def add_or_merge_column(self, col: ColumnDef) -> None:
        existing = self.get_column(col.name)
        if existing is None:
            self.columns.append(col)
        else:
            if (not existing.data_type or existing.data_type == "ANY") and col.data_type:
                existing.data_type = col.data_type
            existing.is_pk = existing.is_pk or col.is_pk
            existing.is_auto = existing.is_auto or col.is_auto
            existing.not_null = existing.not_null or col.not_null
            existing.is_unique = existing.is_unique or col.is_unique
            if not existing.default_value and col.default_value:
                existing.default_value = col.default_value
            if not existing.alter_source and col.alter_source:
                existing.alter_source = col.alter_source
        if col.is_pk:
            self._append_pk(col.name)

    def set_primary_keys(self, cols: Iterable[str]) -> None:
        for col_name in cols:
            self._append_pk(col_name)

    def add_constraint_text(self, text: str) -> None:
        clean = " ".join(text.split())
        if clean and clean not in self.constraints:
            self.constraints.append(clean)

    def add_relation(self, rel: ForeignKeyRelation) -> None:
        sig = rel.signature()
        for idx, existing in enumerate(self.relations):
            if existing.signature() == sig:
                if not existing.on_delete and rel.on_delete:
                    existing.on_delete = rel.on_delete
                if not existing.on_update and rel.on_update:
                    existing.on_update = rel.on_update
                if not existing.constraint_name and rel.constraint_name:
                    existing.constraint_name = rel.constraint_name
                if not existing.to_cols and rel.to_cols:
                    self.relations[idx] = ForeignKeyRelation(
                        from_cols=existing.from_cols,
                        to_table=existing.to_table,
                        to_cols=rel.to_cols,
                        on_delete=existing.on_delete,
                        on_update=existing.on_update,
                        is_pk_identifying=existing.is_pk_identifying,
                        constraint_name=existing.constraint_name,
                        source_file=existing.source_file,
                        source_line=existing.source_line,
                    )
                return
        self.relations.append(rel)

    def recompute_flags(self) -> None:
        """Sinkronkan PK, FK, fk_targets per kolom (termasuk composite FK), dan is_pk_identifying."""
        pk_lower = {pk.lower() for pk in self.primary_keys}
        for col in self.columns:
            if col.is_pk:
                pk_lower.add(col.name.lower())

        known_pks = {pk.lower() for pk in self.primary_keys}
        for col in self.columns:
            if col.name.lower() in pk_lower:
                col.is_pk = True
                if col.name.lower() not in known_pks:
                    self.primary_keys.append(col.name)
                    known_pks.add(col.name.lower())
            col.is_fk = False
            col.fk_targets = []

        for rel in self.relations:
            rel.is_pk_identifying = bool(rel.from_cols) and all(
                fc.lower() in pk_lower for fc in rel.from_cols
            )
            for pos, fc in enumerate(rel.from_cols):
                col_obj = self.get_column(fc)
                if col_obj is None:
                    continue
                col_obj.is_fk = True
                if rel.is_composite:
                    target_str = f"-> {rel.label()}"
                else:
                    t_col = rel.to_cols[pos] if pos < len(rel.to_cols) else ""
                    dst = f"{rel.to_table}.{t_col}" if t_col else rel.to_table
                    od = f" [ON DELETE {rel.on_delete}]" if rel.on_delete else ""
                    target_str = f"-> {dst}{od}"
                if target_str not in col_obj.fk_targets:
                    col_obj.fk_targets.append(target_str)

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "key": self.key,
            "columns": [c.to_dict() for c in self.columns],
            "primary_keys": list(self.primary_keys),
            "relations": [r.to_dict() for r in self.relations],
            "constraints": list(self.constraints),
            "source_file": self.source_file,
            "source_line": self.source_line,
            "source_ref": self.source_ref,
            "is_alter_only": self.is_alter_only,
            "alter_history": list(self.alter_history),
        }


@dataclass
class ParseIssue:
    source_file: str
    source_line: int
    message: str


# ---------------------------------------------------------------------------
# Lexer & Scanner SQL Murni (Kurung Berimbang + Komentar & Literal Aman)
# ---------------------------------------------------------------------------


def _tokenize_sql(sql: str) -> list[_Token]:
    tokens: list[_Token] = []
    n = len(sql)
    i = 0

    while i < n:
        ch = sql[i]

        if ch.isspace():
            i += 1
            continue

        # Komentar baris -- ... diabaikan total (tidak membaca komentar khusus/domain)
        if ch == "-" and i + 1 < n and sql[i + 1] == "-":
            nl = sql.find("\n", i + 2)
            if nl == -1:
                break
            i = nl + 1
            continue

        # Komentar blok /* ... */
        if ch == "/" and i + 1 < n and sql[i + 1] == "*":
            end = sql.find("*/", i + 2)
            if end == -1:
                break
            i = end + 2
            continue

        # String literal '...'
        if ch == "'":
            start = i
            i += 1
            while i < n:
                if sql[i] == "'":
                    if i + 1 < n and sql[i + 1] == "'":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            tokens.append(_Token("STRING", sql[start:i], start, i))
            continue

        # Quoted identifier "..." atau `...`
        if ch in ('"', "`"):
            q = ch
            start = i
            i += 1
            while i < n:
                if sql[i] == q:
                    if i + 1 < n and sql[i + 1] == q:
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            tokens.append(_Token("QIDENT", sql[start:i], start, i))
            continue

        # Bracket identifier [...]
        if ch == "[":
            start = i
            end = sql.find("]", i + 1)
            i = n if end == -1 else end + 1
            tokens.append(_Token("QIDENT", sql[start:i], start, i))
            continue

        # Angka
        if ch.isdigit() or (ch == "." and i + 1 < n and sql[i + 1].isdigit()):
            start = i
            has_dot = ch == "."
            i += 1
            while i < n:
                if sql[i].isdigit():
                    i += 1
                elif sql[i] == "." and not has_dot:
                    has_dot = True
                    i += 1
                else:
                    break
            tokens.append(_Token("NUMBER", sql[start:i], start, i))
            continue

        # Identifier / Keyword
        if ch.isalpha() or ch == "_":
            start = i
            i += 1
            while i < n and (sql[i].isalnum() or sql[i] in ("_", "$")):
                i += 1
            tokens.append(_Token("WORD", sql[start:i], start, i))
            continue

        tokens.append(_Token("SYMBOL", ch, i, i + 1))
        i += 1

    return tokens


def _unquote_ident(tok: _Token) -> str:
    val = tok.value.strip()
    if len(val) >= 2:
        if val[0] == '"' and val[-1] == '"':
            return val[1:-1].replace('""', '"')
        if val[0] == "`" and val[-1] == "`":
            return val[1:-1].replace("``", "`")
        if val[0] == "[" and val[-1] == "]":
            return val[1:-1]
    return val


def _is_valid_ident_name(name: str) -> bool:
    if not name or _DYNAMIC_PLACEHOLDER in name:
        return False
    if "{" in name or "}" in name:
        return False
    return True


def _find_matching_paren(tokens: list[_Token], open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(tokens)):
        tok = tokens[i]
        if tok.kind == "SYMBOL":
            if tok.value == "(":
                depth += 1
            elif tok.value == ")":
                depth -= 1
                if depth == 0:
                    return i
    return -1


def _split_top_level_commas(tokens: list[_Token]) -> list[list[_Token]]:
    chunks: list[list[_Token]] = []
    current: list[_Token] = []
    depth = 0
    for tok in tokens:
        if tok.kind == "SYMBOL":
            if tok.value == "(":
                depth += 1
            elif tok.value == ")":
                depth = max(0, depth - 1)
            elif tok.value == "," and depth == 0:
                if current:
                    chunks.append(current)
                    current = []
                continue
        current.append(tok)
    if current:
        chunks.append(current)
    return chunks


def _split_sql_statements(tokens: list[_Token]) -> list[list[_Token]]:
    statements: list[list[_Token]] = []
    current: list[_Token] = []
    paren_depth = 0
    is_trigger_stmt = False
    trigger_begin_depth = 0

    for tok in tokens:
        if not current and tok.kind == "SYMBOL" and tok.value == ";":
            continue
        current.append(tok)

        if tok.kind == "SYMBOL":
            if tok.value == "(":
                paren_depth += 1
            elif tok.value == ")":
                paren_depth = max(0, paren_depth - 1)
            elif tok.value == ";" and paren_depth == 0 and trigger_begin_depth == 0:
                statements.append(current[:-1])
                current = []
                is_trigger_stmt = False
                continue

        if len(current) in (2, 3) and current[0].upper == "CREATE" and tok.upper == "TRIGGER":
            is_trigger_stmt = True

        if is_trigger_stmt and paren_depth == 0:
            if tok.upper == "BEGIN":
                trigger_begin_depth += 1
            elif tok.upper == "END" and trigger_begin_depth > 0:
                trigger_begin_depth -= 1

    if current:
        statements.append(current)
    return statements


def _read_table_name(tokens: list[_Token], idx: int) -> tuple[str, int]:
    if idx >= len(tokens) or tokens[idx].kind not in ("WORD", "QIDENT"):
        return "", idx
    first = _unquote_ident(tokens[idx])
    idx += 1
    if (
        idx + 1 < len(tokens)
        and tokens[idx].kind == "SYMBOL"
        and tokens[idx].value == "."
        and tokens[idx + 1].kind in ("WORD", "QIDENT")
    ):
        second = _unquote_ident(tokens[idx + 1])
        return second, idx + 2
    return first, idx


def _read_paren_column_list(tokens: list[_Token], open_idx: int) -> tuple[tuple[str, ...], int]:
    if open_idx >= len(tokens) or tokens[open_idx].value != "(":
        return (), open_idx
    close_idx = _find_matching_paren(tokens, open_idx)
    if close_idx == -1:
        return (), len(tokens)
    inner = tokens[open_idx + 1 : close_idx]
    cols: list[str] = []
    for part in _split_top_level_commas(inner):
        if part and part[0].kind in ("WORD", "QIDENT"):
            cname = _unquote_ident(part[0])
            if _is_valid_ident_name(cname):
                cols.append(cname)
    return tuple(cols), close_idx + 1


def _parse_referential_actions(tokens: list[_Token], idx: int) -> tuple[str, str, int]:
    on_delete = ""
    on_update = ""
    n = len(tokens)

    while idx < n:
        u = tokens[idx].upper
        if u == "ON" and idx + 2 < n and tokens[idx + 1].upper in ("DELETE", "UPDATE"):
            event = tokens[idx + 1].upper
            act1 = tokens[idx + 2].upper
            action = act1
            step = 3
            if act1 in ("SET", "NO") and idx + 3 < n:
                act2 = tokens[idx + 3].upper
                if (act1 == "SET" and act2 in ("NULL", "DEFAULT")) or (
                    act1 == "NO" and act2 == "ACTION"
                ):
                    action = f"{act1} {act2}"
                    step = 4
            if event == "DELETE":
                on_delete = action
            else:
                on_update = action
            idx += step
            continue

        if u == "MATCH" and idx + 1 < n:
            idx += 2
            continue
        if u == "NOT" and idx + 1 < n and tokens[idx + 1].upper == "DEFERRABLE":
            idx += 2
            if idx + 1 < n and tokens[idx].upper == "INITIALLY":
                idx += 2
            continue
        if u == "DEFERRABLE":
            idx += 1
            if idx + 1 < n and tokens[idx].upper == "INITIALLY":
                idx += 2
            continue
        break

    return on_delete, on_update, idx


def _parse_references_clause(
    tokens: list[_Token],
    ref_idx: int,
    from_cols: tuple[str, ...],
    constraint_name: str,
    source_file: str,
    source_line: int,
) -> tuple[ForeignKeyRelation | None, int]:
    idx = ref_idx + 1
    to_table, idx = _read_table_name(tokens, idx)
    if not _is_valid_ident_name(to_table):
        return None, idx

    to_cols: tuple[str, ...] = ()
    if idx < len(tokens) and tokens[idx].kind == "SYMBOL" and tokens[idx].value == "(":
        to_cols, idx = _read_paren_column_list(tokens, idx)

    on_delete, on_update, idx = _parse_referential_actions(tokens, idx)
    rel = ForeignKeyRelation(
        from_cols=from_cols,
        to_table=to_table.lower(),
        to_cols=to_cols,
        on_delete=on_delete,
        on_update=on_update,
        is_pk_identifying=False,
        constraint_name=constraint_name,
        source_file=source_file,
        source_line=source_line,
    )
    return rel, idx


def _parse_default_expression(tokens: list[_Token], idx: int, raw_sql: str) -> tuple[str, int]:
    """Pencocokan kurung berimbang untuk DEFAULT (datetime('now')), angka bertanda, fungsi, literal."""
    if idx >= len(tokens):
        return "", idx

    tok = tokens[idx]

    if tok.kind == "SYMBOL" and tok.value == "(":
        close_idx = _find_matching_paren(tokens, idx)
        if close_idx == -1:
            return raw_sql[tok.start :].strip(), len(tokens)
        return raw_sql[tok.start : tokens[close_idx].end].strip(), close_idx + 1

    if tok.kind == "SYMBOL" and tok.value in ("+", "-") and idx + 1 < len(tokens):
        nxt = tokens[idx + 1]
        if nxt.kind == "NUMBER":
            return raw_sql[tok.start : nxt.end].strip(), idx + 2
        if nxt.kind == "SYMBOL" and nxt.value == "(":
            close_idx = _find_matching_paren(tokens, idx + 1)
            if close_idx != -1:
                return raw_sql[tok.start : tokens[close_idx].end].strip(), close_idx + 1

    if (
        tok.kind == "WORD"
        and idx + 1 < len(tokens)
        and tokens[idx + 1].kind == "SYMBOL"
        and tokens[idx + 1].value == "("
    ):
        close_idx = _find_matching_paren(tokens, idx + 1)
        if close_idx != -1:
            return raw_sql[tok.start : tokens[close_idx].end].strip(), close_idx + 1

    return tok.value, idx + 1


def _parse_column_definition(
    tokens: list[_Token],
    raw_sql: str,
    source_file: str,
    source_line: int,
    alter_source: str = "",
) -> tuple[ColumnDef | None, list[ForeignKeyRelation]]:
    if not tokens or tokens[0].kind not in ("WORD", "QIDENT"):
        return None, []

    col_name = _unquote_ident(tokens[0])
    if not _is_valid_ident_name(col_name) or col_name.upper() in _TABLE_CONSTRAINT_START_WORDS:
        return None, []

    idx = 1
    n = len(tokens)
    type_start: int | None = None
    type_end: int | None = None

    while idx < n:
        tok = tokens[idx]
        if tok.kind == "WORD" and tok.upper in _COLUMN_CONSTRAINT_START_WORDS:
            break
        if tok.kind == "SYMBOL" and tok.value == "(":
            close_idx = _find_matching_paren(tokens, idx)
            if close_idx == -1:
                break
            if type_start is None:
                type_start = tok.start
            type_end = tokens[close_idx].end
            idx = close_idx + 1
            continue
        if type_start is None:
            type_start = tok.start
        type_end = tok.end
        idx += 1

    data_type = "ANY"
    if type_start is not None and type_end is not None:
        parsed_type = " ".join(raw_sql[type_start:type_end].split())
        if parsed_type:
            data_type = parsed_type.upper()

    col = ColumnDef(name=col_name, data_type=data_type, alter_source=alter_source)
    inline_rels: list[ForeignKeyRelation] = []
    pending_cname = ""

    while idx < n:
        u = tokens[idx].upper

        if u == "CONSTRAINT" and idx + 1 < n and tokens[idx + 1].kind in ("WORD", "QIDENT"):
            pending_cname = _unquote_ident(tokens[idx + 1])
            idx += 2
            continue

        if u == "PRIMARY" and idx + 1 < n and tokens[idx + 1].upper == "KEY":
            col.is_pk = True
            pending_cname = ""
            idx += 2
            continue

        if u in ("AUTOINCREMENT", "AUTO_INCREMENT"):
            col.is_auto = True
            idx += 1
            continue

        if u == "NOT" and idx + 1 < n and tokens[idx + 1].upper == "NULL":
            col.not_null = True
            pending_cname = ""
            idx += 2
            continue

        if u == "UNIQUE":
            col.is_unique = True
            pending_cname = ""
            idx += 1
            continue

        if u == "DEFAULT":
            default_expr, idx = _parse_default_expression(tokens, idx + 1, raw_sql)
            col.default_value = default_expr
            pending_cname = ""
            continue

        if u == "CHECK":
            pending_cname = ""
            idx += 1
            if idx < n and tokens[idx].kind == "SYMBOL" and tokens[idx].value == "(":
                close_idx = _find_matching_paren(tokens, idx)
                idx = close_idx + 1 if close_idx != -1 else n
            continue

        if u == "AS" and idx + 1 < n and tokens[idx + 1].value == "(":
            close_idx = _find_matching_paren(tokens, idx + 1)
            idx = close_idx + 1 if close_idx != -1 else n
            continue

        if u == "REFERENCES":
            rel, idx = _parse_references_clause(
                tokens=tokens,
                ref_idx=idx,
                from_cols=(col_name,),
                constraint_name=pending_cname,
                source_file=source_file,
                source_line=source_line,
            )
            pending_cname = ""
            if rel is not None:
                inline_rels.append(rel)
            continue

        if tokens[idx].kind == "SYMBOL" and tokens[idx].value == "(":
            close_idx = _find_matching_paren(tokens, idx)
            idx = close_idx + 1 if close_idx != -1 else n
            continue

        idx += 1

    return col, inline_rels


def _parse_table_constraint(
    tokens: list[_Token],
    source_file: str,
    source_line: int,
) -> tuple[str, object]:
    idx = 0
    n = len(tokens)
    constraint_name = ""

    if idx < n and tokens[idx].upper == "CONSTRAINT":
        if idx + 1 < n and tokens[idx + 1].kind in ("WORD", "QIDENT"):
            constraint_name = _unquote_ident(tokens[idx + 1])
            idx += 2
        else:
            idx += 1

    if idx >= n:
        return "NONE", None

    kw = tokens[idx].upper

    if kw == "PRIMARY" and idx + 1 < n and tokens[idx + 1].upper == "KEY":
        idx += 2
        if idx < n and tokens[idx].value == "(":
            pk_cols, _ = _read_paren_column_list(tokens, idx)
            return "PK", pk_cols
        return "NONE", None

    if kw == "FOREIGN" and idx + 1 < n and tokens[idx + 1].upper == "KEY":
        idx += 2
        if idx >= n or tokens[idx].value != "(":
            return "NONE", None
        from_cols, idx = _read_paren_column_list(tokens, idx)
        if not from_cols:
            return "NONE", None
        if idx < n and tokens[idx].upper == "REFERENCES":
            rel, _ = _parse_references_clause(
                tokens=tokens,
                ref_idx=idx,
                from_cols=from_cols,
                constraint_name=constraint_name,
                source_file=source_file,
                source_line=source_line,
            )
            if rel is not None:
                return "FK", rel
        return "NONE", None

    if kw == "UNIQUE":
        idx += 1
        if idx < n and tokens[idx].value == "(":
            uniq_cols, _ = _read_paren_column_list(tokens, idx)
            return "UNIQUE", uniq_cols
        return "NONE", None

    return "OTHER", None


# ---------------------------------------------------------------------------
# Ekstraktor String SQL dari AST Python (Kompatibel Python 3.14)
# ---------------------------------------------------------------------------


class _PythonSQLExtractor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.snippets: list[tuple[str, int]] = []
        self._scopes: list[dict[str, str]] = [{}]
        self._visited_expr_ids: set[int] = set()

    def _current_const(self, name: str) -> str | None:
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return None

    def _eval_string_expr(self, node: ast.AST) -> str | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value

        if isinstance(node, ast.Name):
            return self._current_const(node.id)

        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = self._eval_string_expr(node.left)
            right = self._eval_string_expr(node.right)
            if left is not None and right is not None:
                return left + right
            return None

        if isinstance(node, ast.JoinedStr):
            parts: list[str] = []
            for val in node.values:
                if isinstance(val, ast.Constant) and isinstance(val.value, str):
                    parts.append(val.value)
                elif isinstance(val, ast.FormattedValue):
                    resolved = self._eval_string_expr(val.value)
                    parts.append(resolved if resolved is not None else _DYNAMIC_PLACEHOLDER)
            return "".join(parts)

        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "join"
            and len(node.args) == 1
        ):
            sep = self._eval_string_expr(node.func.value)
            arg = node.args[0]
            if sep is not None and isinstance(arg, (ast.List, ast.Tuple)):
                items: list[str] = []
                for elt in arg.elts:
                    val = self._eval_string_expr(elt)
                    if val is None:
                        return None
                    items.append(val)
                return sep.join(items)
        return None

    def _mark_subtree_visited(self, node: ast.AST) -> None:
        for child in ast.walk(node):
            self._visited_expr_ids.add(id(child))

    @staticmethod
    def _looks_like_ddl(text: str) -> bool:
        upper = text.upper()
        return ("CREATE" in upper and "TABLE" in upper) or ("ALTER" in upper and "TABLE" in upper)

    def _record_if_ddl(self, node: ast.AST, text: str) -> None:
        if self._looks_like_ddl(text):
            self.snippets.append((text, int(getattr(node, "lineno", 1))))

    def _visit_body_skipping_docstring(self, body: list[ast.stmt]) -> None:
        start = 0
        if (
            body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            start = 1
        for stmt in body[start:]:
            self.visit(stmt)

    def visit_Module(self, node: ast.Module) -> None:
        self._visit_body_skipping_docstring(node.body)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._scopes.append({})
        self._visit_body_skipping_docstring(node.body)
        self._scopes.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._scopes.append({})
        self._visit_body_skipping_docstring(node.body)
        self._scopes.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._scopes.append({})
        self._visit_body_skipping_docstring(node.body)
        self._scopes.pop()

    def visit_Assign(self, node: ast.Assign) -> None:
        val = self._eval_string_expr(node.value)
        if val is not None:
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self._scopes[-1][target.id] = val
            self._record_if_ddl(node.value, val)
            self._mark_subtree_visited(node.value)
            return
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value is not None:
            val = self._eval_string_expr(node.value)
            if val is not None:
                if isinstance(node.target, ast.Name):
                    self._scopes[-1][node.target.id] = val
                self._record_if_ddl(node.value, val)
                self._mark_subtree_visited(node.value)
                return
        self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> None:
        if id(node) in self._visited_expr_ids:
            return
        val = self._eval_string_expr(node)
        if val is not None:
            self._record_if_ddl(node, val)
            self._mark_subtree_visited(node)
            return
        self.generic_visit(node)

    def visit_JoinedStr(self, node: ast.JoinedStr) -> None:
        if id(node) in self._visited_expr_ids:
            return
        val = self._eval_string_expr(node)
        if val is not None:
            self._record_if_ddl(node, val)
            self._mark_subtree_visited(node)
            return
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if id(node) in self._visited_expr_ids:
            return
        val = self._eval_string_expr(node)
        if val is not None:
            self._record_if_ddl(node, val)
            self._mark_subtree_visited(node)
            return
        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> None:
        if id(node) in self._visited_expr_ids:
            return
        if isinstance(node.value, str):
            self._record_if_ddl(node, node.value)


# ---------------------------------------------------------------------------
# Parser Utama Skema SQL Agnostik
# ---------------------------------------------------------------------------


class SQLSchemaParser:
    """Parser DDL SQL agnostik (100% Source-Only: .py, .pyw, .sql)."""

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root: Path | None = project_root.resolve() if project_root else None
        self.tables: dict[str, TableDef] = {}
        self.table_order: list[str] = []
        self.used_sources: list[str] = []
        self.issues: list[ParseIssue] = []

    def clear(self) -> None:
        self.tables.clear()
        self.table_order.clear()
        self.used_sources.clear()
        self.issues.clear()

    @classmethod
    def parse_source_files(
        cls,
        files: Iterable[Path],
        root_dir: Path,
    ) -> tuple[list[TableDef], list[str]]:
        """Antarmuka ringkas kompatibel pola v3.2: mengembalikan (ordered_tables, used_sources)."""
        parser = cls(project_root=root_dir)
        for fpath in files:
            parser.parse_file(Path(fpath))
        ordered = parser.finalize_list()
        used = list(parser.used_sources)
        parser.clear()
        return ordered, used

    def _display_source(self, file_path: Path) -> str:
        resolved = file_path.resolve()
        if self.project_root is not None:
            try:
                return resolved.relative_to(self.project_root).as_posix()
            except ValueError:
                pass
        return resolved.name

    def parse_file(self, file_path: Path) -> None:
        path = Path(file_path)
        src_label = self._display_source(path)

        if is_forbidden_db_file(path):
            self.issues.append(
                ParseIssue(src_label, 0, "Ditolak (Source-Only): file database produksi dilarang dibuka.")
            )
            return

        if not is_schema_source_file(path) or not path.is_file():
            return

        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            self.issues.append(ParseIssue(src_label, 0, f"Gagal membaca file: {exc}"))
            return

        before_ops = self._op_signature()
        if path.suffix.lower() == ".sql":
            self.parse_sql_text(content, source_file=src_label, base_line=1)
        else:
            self.parse_python_source(content, source_file=src_label)
        del content

        if self._op_signature() != before_ops and src_label not in self.used_sources:
            self.used_sources.append(src_label)

    def _op_signature(self) -> tuple[int, int, int]:
        col_cnt = sum(len(t.columns) for t in self.tables.values())
        rel_cnt = sum(len(t.relations) for t in self.tables.values())
        return (len(self.tables), col_cnt, rel_cnt)

    def parse_python_source(self, source_code: str, source_file: str = "<memory>") -> None:
        try:
            tree = ast.parse(source_code, filename=source_file)
        except SyntaxError as exc:
            self.issues.append(
                ParseIssue(source_file, int(exc.lineno or 0), f"SyntaxError Python: {exc.msg}")
            )
            return

        extractor = _PythonSQLExtractor()
        extractor.visit(tree)
        snippets = sorted(extractor.snippets, key=lambda item: item[1])
        for snippet, lineno in snippets:
            self.parse_sql_text(snippet, source_file=source_file, base_line=lineno)

    def parse_sql_text(
        self,
        sql_text: str,
        source_file: str = "<memory>",
        base_line: int = 1,
    ) -> None:
        tokens = _tokenize_sql(sql_text)
        if not tokens:
            return

        for stmt in _split_sql_statements(tokens):
            if not stmt:
                continue
            stmt_line = base_line + sql_text.count("\n", 0, stmt[0].start)
            head = stmt[0].upper
            if head == "CREATE":
                self._handle_create_statement(stmt, sql_text, source_file, stmt_line)
            elif head == "ALTER":
                self._handle_alter_statement(stmt, sql_text, source_file, stmt_line)

    def _register_table(
        self,
        table_name: str,
        source_file: str,
        source_line: int,
        is_alter_only: bool = False,
    ) -> TableDef:
        tkey = table_name.lower()
        existing = self.tables.get(tkey)
        if existing is not None:
            if not is_alter_only:
                existing.is_alter_only = False
            return existing
        tbl = TableDef(
            name=table_name,
            source_file=source_file,
            source_line=source_line,
            is_alter_only=is_alter_only,
        )
        self.tables[tkey] = tbl
        self.table_order.append(tkey)
        return tbl

    def _handle_create_statement(
        self,
        stmt: list[_Token],
        raw_sql: str,
        source_file: str,
        stmt_line: int,
    ) -> None:
        idx = 1
        n = len(stmt)
        if idx < n and stmt[idx].upper in ("TEMP", "TEMPORARY"):
            idx += 1
        if idx >= n or stmt[idx].upper != "TABLE":
            return
        idx += 1

        if (
            idx + 2 < n
            and stmt[idx].upper == "IF"
            and stmt[idx + 1].upper == "NOT"
            and stmt[idx + 2].upper == "EXISTS"
        ):
            idx += 3

        table_name, idx = _read_table_name(stmt, idx)
        if not _is_valid_ident_name(table_name):
            return

        if idx >= n or stmt[idx].kind != "SYMBOL" or stmt[idx].value != "(":
            return
        close_idx = _find_matching_paren(stmt, idx)
        if close_idx == -1:
            return

        entries = _split_top_level_commas(stmt[idx + 1 : close_idx])
        if not entries:
            return

        table = self._register_table(table_name, source_file, stmt_line, is_alter_only=False)

        for entry in entries:
            if not entry:
                continue
            first_u = entry[0].upper
            is_table_constraint = (
                first_u in ("FOREIGN", "CONSTRAINT")
                or (first_u == "PRIMARY" and len(entry) > 1 and entry[1].upper == "KEY")
                or (first_u in ("CHECK", "UNIQUE") and len(entry) > 1 and entry[1].value == "(")
                or first_u in ("INDEX", "KEY")
            )

            if is_table_constraint:
                raw_text = raw_sql[entry[0].start : entry[-1].end]
                table.add_constraint_text(raw_text)
                kind, payload = _parse_table_constraint(entry, source_file, stmt_line)
                if kind == "PK" and isinstance(payload, tuple):
                    table.set_primary_keys(payload)
                elif kind == "FK" and isinstance(payload, ForeignKeyRelation):
                    table.add_relation(payload)
                elif kind == "UNIQUE" and isinstance(payload, tuple) and len(payload) == 1:
                    col_obj = table.get_column(payload[0])
                    if col_obj is not None:
                        col_obj.is_unique = True
            else:
                col_def, inline_rels = _parse_column_definition(
                    entry, raw_sql, source_file, stmt_line
                )
                if col_def is not None:
                    table.add_or_merge_column(col_def)
                for rel in inline_rels:
                    table.add_relation(rel)

    def _handle_alter_statement(
        self,
        stmt: list[_Token],
        raw_sql: str,
        source_file: str,
        stmt_line: int,
    ) -> None:
        if len(stmt) < 4 or stmt[1].upper != "TABLE":
            return

        table_name, idx = _read_table_name(stmt, 2)
        if not _is_valid_ident_name(table_name) or idx >= len(stmt):
            return

        actions = _split_top_level_commas(stmt[idx:])
        tkey = table_name.lower()
        loc = f"{source_file}:{stmt_line}"

        for action in actions:
            if not action:
                continue
            verb = action[0].upper

            if verb == "RENAME":
                self._apply_alter_rename(tkey, action, loc)
                continue

            table = self._register_table(table_name, source_file, stmt_line, is_alter_only=True)

            if verb == "ADD":
                sub = action[1:]
                if not sub:
                    continue
                if sub[0].upper == "COLUMN":
                    sub = sub[1:]
                if (
                    len(sub) >= 3
                    and sub[0].upper == "IF"
                    and sub[1].upper == "NOT"
                    and sub[2].upper == "EXISTS"
                ):
                    sub = sub[3:]
                if not sub:
                    continue

                first_u = sub[0].upper
                if first_u in ("CONSTRAINT", "FOREIGN", "PRIMARY", "UNIQUE", "CHECK"):
                    raw_text = raw_sql[sub[0].start : sub[-1].end]
                    table.add_constraint_text(raw_text)
                    kind, payload = _parse_table_constraint(sub, source_file, stmt_line)
                    if kind == "PK" and isinstance(payload, tuple):
                        table.set_primary_keys(payload)
                    elif kind == "FK" and isinstance(payload, ForeignKeyRelation):
                        table.add_relation(payload)
                    table.alter_history.append(f"ADD CONSTRAINT ({loc})")
                else:
                    col_def, inline_rels = _parse_column_definition(
                        sub, raw_sql, source_file, stmt_line, alter_source=loc
                    )
                    if col_def is not None:
                        table.add_or_merge_column(col_def)
                        table.alter_history.append(f"ADD {col_def.name} ({loc})")
                    for rel in inline_rels:
                        table.add_relation(rel)
                continue

            if verb == "DROP":
                pos = 1
                if pos < len(action) and action[pos].upper == "COLUMN":
                    pos += 1
                if (
                    pos + 1 < len(action)
                    and action[pos].upper == "IF"
                    and action[pos + 1].upper == "EXISTS"
                ):
                    pos += 2
                if pos < len(action) and action[pos].kind in ("WORD", "QIDENT"):
                    drop_raw = _unquote_ident(action[pos])
                    drop_l = drop_raw.lower()
                    table.columns = [c for c in table.columns if c.name.lower() != drop_l]
                    table.primary_keys = [pk for pk in table.primary_keys if pk.lower() != drop_l]
                    table.relations = [
                        r for r in table.relations if all(fc.lower() != drop_l for fc in r.from_cols)
                    ]
                    table.alter_history.append(f"DROP COL {drop_raw} ({loc})")

    def _apply_alter_rename(self, tkey: str, action: list[_Token], loc: str) -> None:
        if len(action) >= 3 and action[1].upper == "TO":
            new_name, _ = _read_table_name(action, 2)
            if not _is_valid_ident_name(new_name):
                return
            tbl = self.tables.pop(tkey, None)
            if tbl is None:
                return
            new_key = new_name.lower()
            tbl.name = new_name
            tbl.alter_history.append(f"RENAME -> {new_name} ({loc})")
            self.tables[new_key] = tbl
            self.table_order = [new_key if k == tkey else k for k in self.table_order]
            for other in self.tables.values():
                for rel in other.relations:
                    if rel.to_table.lower() == tkey:
                        rel.to_table = new_key
            return

        pos = 1
        if pos < len(action) and action[pos].upper == "COLUMN":
            pos += 1
        if (
            pos + 2 < len(action)
            and action[pos].kind in ("WORD", "QIDENT")
            and action[pos + 1].upper == "TO"
            and action[pos + 2].kind in ("WORD", "QIDENT")
        ):
            tbl = self.tables.get(tkey)
            if tbl is None:
                return
            old_col = _unquote_ident(action[pos])
            new_col = _unquote_ident(action[pos + 2])
            if not _is_valid_ident_name(new_col):
                return
            old_l = old_col.lower()
            for col in tbl.columns:
                if col.name.lower() == old_l:
                    col.name = new_col
                    col.alter_source = loc
            tbl.primary_keys = [new_col if pk.lower() == old_l else pk for pk in tbl.primary_keys]
            for rel in tbl.relations:
                rel.from_cols = tuple(
                    new_col if fc.lower() == old_l else fc for fc in rel.from_cols
                )
            tbl.alter_history.append(f"RENAME COL {old_col} -> {new_col} ({loc})")

    def finalize_list(self) -> list[TableDef]:
        """Selesaikan resolusi target PK default, flag identifying, dan kembalikan urutan tabel."""
        for tbl in self.tables.values():
            tbl.recompute_flags()

        for tbl in self.tables.values():
            for rel in tbl.relations:
                if not rel.to_cols:
                    target_tbl = self.tables.get(rel.to_table.lower())
                    if target_tbl is not None and len(target_tbl.primary_keys) == len(rel.from_cols):
                        rel.to_cols = tuple(target_tbl.primary_keys)
            tbl.recompute_flags()

        return [self.tables[k] for k in self.table_order if k in self.tables]