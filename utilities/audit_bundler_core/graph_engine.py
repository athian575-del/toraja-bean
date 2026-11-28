"""Mesin graf skema database murni (agnostik, anti-siklus, in-degree hub & owned cascade)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Iterable

from .config import DEFAULT_HUB_IN_DEGREE_THRESHOLD, natural_sort_key
from .sql_parser import ForeignKeyRelation, TableDef


@dataclass(frozen=True)
class GraphEdge:
    """Satu sisi berarah: from_key (tabel anak/perujuk) -> to_key (tabel induk/dirujuk)."""

    edge_id: str
    from_key: str
    to_key: str
    from_cols: tuple[str, ...]
    to_cols: tuple[str, ...]
    on_delete: str
    is_composite: bool
    is_pk_identifying: bool
    is_cascade_delete: bool
    is_ownership: bool
    is_self_loop: bool
    target_exists: bool
    label: str

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.edge_id,
            "from": self.from_key,
            "to": self.to_key,
            "from_cols": list(self.from_cols),
            "to_cols": list(self.to_cols),
            "on_delete": self.on_delete,
            "is_composite": self.is_composite,
            "is_pk_identifying": self.is_pk_identifying,
            "is_cascade_delete": self.is_cascade_delete,
            "is_ownership": self.is_ownership,
            "is_self_loop": self.is_self_loop,
            "target_exists": self.target_exists,
            "label": self.label,
        }


@dataclass
class ActiveSchemaGraph:
    """Snapshot peta aktif (hanya tabel ON) beserta garis terlihat, hub, dan lajur kiri->kanan."""

    active_tables: list[TableDef] = field(default_factory=list)
    active_keys: set[str] = field(default_factory=set)
    active_edges: list[GraphEdge] = field(default_factory=list)
    visible_edges: list[GraphEdge] = field(default_factory=list)
    suppressed_hub_edges: list[GraphEdge] = field(default_factory=list)
    hub_keys: set[str] = field(default_factory=set)
    hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD
    hide_hub_edges: bool = False
    in_degree_active: dict[str, int] = field(default_factory=dict)
    out_degree_active: dict[str, int] = field(default_factory=dict)
    layers: list[list[str]] = field(default_factory=list)
    layer_index: dict[str, int] = field(default_factory=dict)


class SchemaGraphEngine:
    """Analisis graf relasi tabel SQL murni tanpa aturan khusus domain bisnis."""

    def __init__(self, tables: Iterable[TableDef] = ()) -> None:
        self.tables_by_key: dict[str, TableDef] = {}
        self.ordered_keys: list[str] = []
        self.edges: list[GraphEdge] = []

        # Peta ketetanggaan (hanya tabel yang eksis, mengecualikan self-loop)
        self.referencing_tables: dict[str, set[str]] = {}  # parent -> set(child)
        self.referenced_tables: dict[str, set[str]] = {}   # child -> set(parent)
        self.owned_children_map: dict[str, set[str]] = {}  # parent -> set(owned child)
        self.owned_parents_map: dict[str, set[str]] = {}   # child -> set(owning parent)
        self.self_loop_keys: set[str] = set()

        # Derajat graf penuh
        self.in_degree: dict[str, int] = {}
        self.out_degree: dict[str, int] = {}
        self.in_edge_count: dict[str, int] = {}

        if tables:
            self.load_tables(tables)

    def clear(self) -> None:
        """Kosongkan seluruh struktur graf di RAM."""
        self.tables_by_key.clear()
        self.ordered_keys.clear()
        self.edges.clear()
        self.referencing_tables.clear()
        self.referenced_tables.clear()
        self.owned_children_map.clear()
        self.owned_parents_map.clear()
        self.self_loop_keys.clear()
        self.in_degree.clear()
        self.out_degree.clear()
        self.in_edge_count.clear()

    def load_tables(self, tables: Iterable[TableDef]) -> None:
        self.clear()

        for tbl in tables:
            key = tbl.key
            if key not in self.tables_by_key:
                self.ordered_keys.append(key)
            self.tables_by_key[key] = tbl

        for key in self.ordered_keys:
            self.referencing_tables[key] = set()
            self.referenced_tables[key] = set()
            self.owned_children_map[key] = set()
            self.owned_parents_map[key] = set()
            self.in_edge_count[key] = 0

        edge_seq = 0
        for key in self.ordered_keys:
            tbl = self.tables_by_key[key]
            for rel in tbl.relations:
                edge_seq += 1
                to_key = rel.to_table.lower()
                is_self = to_key == key
                target_exists = to_key in self.tables_by_key

                edge = GraphEdge(
                    edge_id=f"e{edge_seq}",
                    from_key=key,
                    to_key=to_key,
                    from_cols=rel.from_cols,
                    to_cols=rel.to_cols,
                    on_delete=rel.on_delete,
                    is_composite=rel.is_composite,
                    is_pk_identifying=rel.is_pk_identifying,
                    is_cascade_delete=rel.is_cascade_delete,
                    is_ownership=rel.is_ownership_link,
                    is_self_loop=is_self,
                    target_exists=target_exists,
                    label=rel.label(),
                )
                self.edges.append(edge)

                if is_self:
                    self.self_loop_keys.add(key)
                    continue

                if target_exists:
                    self.referencing_tables[to_key].add(key)
                    self.referenced_tables[key].add(to_key)
                    self.in_edge_count[to_key] += 1
                    if rel.is_ownership_link:
                        self.owned_children_map[to_key].add(key)
                        self.owned_parents_map[key].add(to_key)

        for key in self.ordered_keys:
            self.in_degree[key] = len(self.referencing_tables[key])
            self.out_degree[key] = len(self.referenced_tables[key])

    # ------------------------------------------------------------------
    # Analisis Hub (In-Degree) & Kepemilikan (Cascade Anti-Loop)
    # ------------------------------------------------------------------

    def get_hub_tables(self, threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD) -> set[str]:
        """Kembalikan himpunan tabel yang dirujuk oleh >= threshold tabel lain."""
        if threshold <= 0:
            return set()
        return {k for k, deg in self.in_degree.items() if deg >= threshold}

    def max_in_degree(self) -> int:
        return max(self.in_degree.values(), default=0)

    def get_owned_descendants(
        self,
        root_key: str,
        allowed_keys: set[str] | None = None,
    ) -> list[str]:
        """
        Hitung seluruh turunan kepemilikan (owned children) dari root_key secara BFS anti-siklus.
        Hanya mengikuti arah parent -> owned_child (FK bagian PK anak atau ON DELETE CASCADE).
        Tabel referensi/master yang dirujuk oleh root_key tidak pernah ikut terseret.
        """
        rkey = root_key.lower()
        if rkey not in self.tables_by_key:
            return []

        visited: set[str] = {rkey}
        queue: deque[str] = deque([rkey])
        descendants: list[str] = []

        while queue:
            curr = queue.popleft()
            children = sorted(self.owned_children_map.get(curr, set()), key=natural_sort_key)
            for child in children:
                if child in visited:
                    continue
                if allowed_keys is not None and child not in allowed_keys:
                    continue
                visited.add(child)
                descendants.append(child)
                queue.append(child)

        return descendants

    def compute_cascade_disable(
        self,
        root_key: str,
        active_keys: set[str] | None = None,
    ) -> list[str]:
        """Kembalikan daftar tabel [root_key, ...owned_descendants] yang akan dimatikan bersamaan."""
        rkey = root_key.lower()
        if rkey not in self.tables_by_key:
            return []
        desc = self.get_owned_descendants(rkey, allowed_keys=active_keys)
        if active_keys is not None and rkey not in active_keys:
            return desc
        return [rkey, *desc]

    def compute_isolated_disable(self, target_key: str) -> list[str]:
        """Opsi 'Sembunyikan Tabel Ini Saja' (tanpa memutus tabel turunan)."""
        tkey = target_key.lower()
        return [tkey] if tkey in self.tables_by_key else []

    def detect_mutual_cycles(self) -> list[tuple[str, str]]:
        """Deteksi pasangan siklus 2-arah (A <-> B) secara agnostik untuk transparansi audit."""
        pairs: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()
        for a in self.ordered_keys:
            for b in self.referenced_tables.get(a, set()):
                if a in self.referenced_tables.get(b, set()):
                    pair = (a, b) if a < b else (b, a)
                    if pair not in seen:
                        seen.add(pair)
                        pairs.append(pair)
        pairs.sort(key=lambda p: (natural_sort_key(p[0]), natural_sort_key(p[1])))
        return pairs

    # ------------------------------------------------------------------
    # Subgraf Aktif, Penataan Lajur Kiri -> Kanan, & Mode Fokus 3-Kolom
    # ------------------------------------------------------------------

    def build_active_subgraph(
        self,
        active_keys: Iterable[str],
        hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD,
        hide_hub_edges: bool = False,
    ) -> ActiveSchemaGraph:
        """Bangun peta aktif (hanya tabel ON) lengkap dengan filter hub & penataan lajur."""
        active_set = {k.lower() for k in active_keys if k.lower() in self.tables_by_key}
        active_tables = [self.tables_by_key[k] for k in self.ordered_keys if k in active_set]

        active_edges: list[GraphEdge] = []
        ref_in_active: dict[str, set[str]] = {k: set() for k in active_set}
        ref_out_active: dict[str, set[str]] = {k: set() for k in active_set}

        for edge in self.edges:
            if not edge.target_exists:
                continue
            if edge.from_key in active_set and edge.to_key in active_set:
                active_edges.append(edge)
                if not edge.is_self_loop:
                    ref_in_active[edge.to_key].add(edge.from_key)
                    ref_out_active[edge.from_key].add(edge.to_key)

        in_deg_active = {k: len(v) for k, v in ref_in_active.items()}
        out_deg_active = {k: len(v) for k, v in ref_out_active.items()}

        hub_keys: set[str] = set()
        if hub_threshold > 0:
            hub_keys = {k for k, deg in in_deg_active.items() if deg >= hub_threshold}

        visible_edges: list[GraphEdge] = []
        suppressed_hub_edges: list[GraphEdge] = []

        for edge in active_edges:
            if (
                hide_hub_edges
                and not edge.is_self_loop
                and edge.to_key in hub_keys
            ):
                suppressed_hub_edges.append(edge)
            else:
                visible_edges.append(edge)

        layers, layer_index = self._compute_left_to_right_layers(
            active_tables=active_tables,
            edges_for_layout=visible_edges,
            in_deg=in_deg_active,
        )

        return ActiveSchemaGraph(
            active_tables=active_tables,
            active_keys=active_set,
            active_edges=active_edges,
            visible_edges=visible_edges,
            suppressed_hub_edges=suppressed_hub_edges,
            hub_keys=hub_keys,
            hub_threshold=hub_threshold,
            hide_hub_edges=hide_hub_edges,
            in_degree_active=in_deg_active,
            out_degree_active=out_deg_active,
            layers=layers,
            layer_index=layer_index,
        )

    def _compute_left_to_right_layers(
        self,
        active_tables: list[TableDef],
        edges_for_layout: list[GraphEdge],
        in_deg: dict[str, int],
    ) -> tuple[list[list[str]], dict[str, int]]:
        """
        Susun tabel dari kiri (Induk/dirujuk) ke kanan (Anak/perujuk) dengan Kahn's algorithm
        tahan siklus (2-arah & multi-node) tanpa infinite loop.
        """
        keys = [t.key for t in active_tables]
        if not keys:
            return [], {}

        parents_of: dict[str, set[str]] = {k: set() for k in keys}
        children_of: dict[str, set[str]] = {k: set() for k in keys}
        for edge in edges_for_layout:
            if edge.is_self_loop:
                continue
            if edge.from_key in parents_of and edge.to_key in children_of:
                # Arah alur visual: to_key (Induk) -> from_key (Anak)
                parents_of[edge.from_key].add(edge.to_key)
                children_of[edge.to_key].add(edge.from_key)

        remaining_parents: dict[str, int] = {k: len(parents_of[k]) for k in keys}
        unplaced: set[str] = set(keys)
        layer_index: dict[str, int] = {}

        def _sort_priority(node_key: str) -> tuple[int, tuple[tuple[int, int | str], ...]]:
            # Tabel yang lebih banyak dirujuk ditaruh lebih atas agar alur rapi
            return (-in_deg.get(node_key, 0), natural_sort_key(node_key))

        ready: deque[str] = deque(
            sorted((k for k in keys if remaining_parents[k] == 0), key=_sort_priority)
        )

        while unplaced:
            if not ready:
                # Pecahkan siklus secara deterministik: pilih simpul dengan sisa induk terkecil
                breaker = min(
                    unplaced,
                    key=lambda k: (remaining_parents[k], -in_deg.get(k, 0), natural_sort_key(k)),
                )
                ready.append(breaker)

            curr = ready.popleft()
            if curr not in unplaced:
                continue

            placed_parents = [p for p in parents_of[curr] if p in layer_index]
            curr_layer = (max(layer_index[p] for p in placed_parents) + 1) if placed_parents else 0
            layer_index[curr] = curr_layer
            unplaced.remove(curr)

            newly_ready: list[str] = []
            for child in children_of[curr]:
                if child not in unplaced:
                    continue
                remaining_parents[child] = max(0, remaining_parents[child] - 1)
                if remaining_parents[child] == 0:
                    newly_ready.append(child)

            for nr in sorted(newly_ready, key=_sort_priority):
                ready.append(nr)

        max_layer = max(layer_index.values(), default=0)
        layers: list[list[str]] = [[] for _ in range(max_layer + 1)]
        for k in keys:
            layers[layer_index[k]].append(k)
        for col_nodes in layers:
            col_nodes.sort(key=_sort_priority)

        return layers, layer_index

    def get_focus_neighborhood(
        self,
        focus_key: str,
        active_keys: set[str] | None = None,
    ) -> dict[str, object]:
        """Data 3-Kolom (Induk -> Fokus -> Anak) untuk satu tabel terpilih."""
        fkey = focus_key.lower()
        if fkey not in self.tables_by_key:
            return {"parents": [], "focus": [], "children": [], "self_loop": False}

        allowed = (
            {k.lower() for k in active_keys if k.lower() in self.tables_by_key}
            if active_keys is not None
            else set(self.tables_by_key.keys())
        )
        if fkey not in allowed:
            return {"parents": [], "focus": [], "children": [], "self_loop": False}

        parents = sorted(
            (p for p in self.referenced_tables.get(fkey, set()) if p in allowed),
            key=natural_sort_key,
        )
        children = sorted(
            (c for c in self.referencing_tables.get(fkey, set()) if c in allowed),
            key=natural_sort_key,
        )
        return {
            "parents": parents,
            "focus": [fkey],
            "children": children,
            "self_loop": fkey in self.self_loop_keys,
        }

    def export_visual_payload(
        self,
        active_keys: Iterable[str],
        hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD,
        hide_hub_edges: bool = True,
    ) -> dict[str, object]:
        """
        Siapkan payload JSON ringan khusus peta aktif untuk SQL_SCHEMA_VISUAL.html.
        Tabel yang dimatikan di Tab 2 tidak pernah dimasukkan ke payload ini.
        """
        sub = self.build_active_subgraph(
            active_keys=active_keys,
            hub_threshold=hub_threshold,
            hide_hub_edges=hide_hub_edges,
        )

        tables_payload: list[dict[str, object]] = []
        for tbl in sub.active_tables:
            k = tbl.key
            owned_in_active = sorted(
                (c for c in self.owned_children_map.get(k, set()) if c in sub.active_keys),
                key=natural_sort_key,
            )
            t_dict = tbl.to_dict()
            t_dict["in_degree"] = sub.in_degree_active.get(k, 0)
            t_dict["out_degree"] = sub.out_degree_active.get(k, 0)
            t_dict["layer"] = sub.layer_index.get(k, 0)
            t_dict["owned_children"] = owned_in_active
            t_dict["has_self_loop"] = k in self.self_loop_keys
            tables_payload.append(t_dict)

        return {
            "hub_threshold": hub_threshold,
            "hide_hub_edges": hide_hub_edges,
            "max_in_degree": max(sub.in_degree_active.values(), default=0),
            "tables": tables_payload,
            "edges": [e.to_dict() for e in sub.active_edges],
            "layers": sub.layers,
        }