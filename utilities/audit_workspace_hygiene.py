#!/usr/bin/env python3
"""
Portable Workspace Hygiene & Architecture Audit Script (Read-Only)

Memeriksa kondisi folder project target terhadap standar portabilitas,
isolasi Git/DB/Port, konfigurasi Antigravity (.agents/), skrip 00_SYSTEMATRIBUT,
dan tata kelola folder tanpa mengubah file atau membuka file database (*.db).

Pemakaian:
    py audit_workspace_hygiene.py "C:\\path\\ke\\folder_project"
    py audit_workspace_hygiene.py          (mode interaktif / cek folder saat ini)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable


class AuditReport:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.sections: list[tuple[str, list[tuple[str, str, str]]]] = []
        self._current: list[tuple[str, str, str]] = []
        self.counts = {"PASS": 0, "WARN": 0, "FAIL": 0, "INFO": 0}

    def section(self, title: str) -> None:
        self._current = []
        self.sections.append((title, self._current))

    def add(self, status: str, item: str, detail: str = "") -> None:
        status = status.upper()
        if status not in self.counts:
            status = "INFO"
        self.counts[status] += 1
        self._current.append((status, item, detail))

    def render(self) -> str:
        lines: list[str] = []
        lines.append("=" * 74)
        lines.append("  LAPORAN PEMERIKSAAN KEBERSIHAN & PORTABILITAS WORKSPACE (READ-ONLY)")
        lines.append(f"  Target Folder : {self.root}")
        lines.append("=" * 74)
        for title, items in self.sections:
            lines.append("")
            lines.append(f"--- {title} ---")
            for status, item, detail in items:
                tag = f"[{status:<4}]"
                if detail:
                    lines.append(f"  {tag} {item}: {detail}")
                else:
                    lines.append(f"  {tag} {item}")
        lines.append("")
        lines.append("=" * 74)
        lines.append(
            "  RINGKASAN: "
            f"PASS={self.counts['PASS']} | "
            f"WARN={self.counts['WARN']} | "
            f"FAIL={self.counts['FAIL']} | "
            f"INFO={self.counts['INFO']}"
        )
        lines.append("=" * 74)
        return "\n".join(lines)


def read_text_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def run_git(root: Path, *args: str) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            timeout=10,
        )
        out = (proc.stdout or proc.stderr).strip()
        return proc.returncode, out
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, str(exc)


def parse_port_range(expr: str) -> tuple[int, int] | None:
    m = re.match(r"^\s*(\d+)\s*-\s*(\d+)\s*$", str(expr or ""))
    if not m:
        return None
    lo, hi = int(m.group(1)), int(m.group(2))
    return (min(lo, hi), max(lo, hi))


def check_git_and_backup(root: Path, rpt: AuditReport) -> None:
    rpt.section("1. GIT, REMOTE, IDENTITAS & BACKUP")

    if not (root / ".git").exists():
        rpt.add("FAIL", "Repository .git", "Folder .git tidak ditemukan (belum di-init)")
        return

    rc_br, branch = run_git(root, "branch", "--show-current")
    rpt.add("INFO", "Branch aktif", branch if rc_br == 0 and branch else "(detached/unknown)")

    rc_orig, origin = run_git(root, "remote", "get-url", "origin")
    if rc_orig != 0 or not origin:
        rpt.add("FAIL", "Remote origin", "Belum disetel")
    elif "coffeeco.git" in origin.lower():
        rpt.add("FAIL", "Remote origin", f"Masih mengarah ke repo lama: {origin}")
    else:
        rpt.add("PASS", "Remote origin", origin)

    _, git_name = run_git(root, "config", "--local", "user.name")
    _, git_email = run_git(root, "config", "--local", "user.email")
    if not git_name or not git_email:
        rpt.add("WARN", "Git local user.name/email", "Belum disetel di --local (cek global)")
    elif "<" in git_email or "agent@antigravity" in git_email.lower():
        rpt.add("FAIL", "Git local identity", f"Masih placeholder/agent: {git_name} <{git_email}>")
    else:
        rpt.add("PASS", "Git local identity", f"{git_name} <{git_email}>")

    pre_commit = root / ".git" / "hooks" / "pre-commit"
    if pre_commit.exists():
        txt = read_text_safe(pre_commit)
        if "code-review-graph" in txt:
            rpt.add("FAIL", ".git/hooks/pre-commit", "Hook legacy code-review-graph masih aktif")
        else:
            rpt.add("INFO", ".git/hooks/pre-commit", "Ada custom pre-commit hook")
    else:
        rpt.add("PASS", ".git/hooks/pre-commit", "Bersih dari hook code-review-graph")

    sys_attr = root / "00_SYSTEMATRIBUT"
    old_backup = sys_attr / "05_GIT_BACKUP_SAFE.bat"
    if old_backup.exists():
        rpt.add("WARN", "05_GIT_BACKUP_SAFE.bat", "Skrip backup lama masih ada; pastikan target remote-nya benar")

    backup_bats = sorted(sys_attr.glob("05_BACKUP*.bat")) if sys_attr.exists() else []
    if not backup_bats:
        rpt.add("WARN", "Skrip backup 05_BACKUP*.bat", "Tidak ditemukan di 00_SYSTEMATRIBUT/")
    else:
        for bat in backup_bats:
            txt = read_text_safe(bat)
            m = re.search(r'TARGET_REMOTE=([^\s"]+)', txt)
            bat_remote = m.group(1) if m else "(tidak terdeteksi)"
            if rc_orig == 0 and origin and bat_remote != "(tidak terdeteksi)" and bat_remote.lower() != origin.lower():
                rpt.add("FAIL", bat.name, f"TARGET_REMOTE ({bat_remote}) != origin ({origin})")
            else:
                rpt.add("PASS", bat.name, f"Target remote: {bat_remote}")


def check_antigravity_config(root: Path, rpt: AuditReport) -> None:
    rpt.section("2. KONFIGURASI ANTIGRAVITY (.agents/ PLUGINS, RULES, SKILLS)")

    agents_dir = root / ".agents"
    if not agents_dir.exists():
        rpt.add("FAIL", "Folder .agents/", "Tidak ditemukan")
        return

    # Plugin workspace
    plugins_dir = agents_dir / "plugins"
    if not plugins_dir.exists():
        rpt.add("FAIL", ".agents/plugins/", "Belum ada workspace-local MCP plugin")
    else:
        plugin_dirs = [p for p in plugins_dir.iterdir() if p.is_dir()]
        if not plugin_dirs:
            rpt.add("FAIL", ".agents/plugins/", "Kosong (tidak ada plugin lokal)")
        for pdir in sorted(plugin_dirs):
            pjson = pdir / "plugin.json"
            mjson = pdir / "mcp_config.json"
            if not pjson.exists() or not mjson.exists():
                rpt.add("FAIL", f"Plugin {pdir.name}", "plugin.json atau mcp_config.json hilang")
                continue
            mtxt = read_text_safe(mjson)
            if "${workspace.path}" in mtxt:
                rpt.add("FAIL", f"Plugin {pdir.name}", "Memakai ${workspace.path} (seharusnya ${PLUGIN_ROOT})")
            elif re.search(r"[A-Za-z]:\\\\Users\\\\|[A-Za-z]:/Users/", mtxt):
                rpt.add("FAIL", f"Plugin {pdir.name}", "Mengandung path absolut user di mcp_config.json")
            elif "${PLUGIN_ROOT}" in mtxt:
                rpt.add("PASS", f"Plugin {pdir.name}", "Memakai ${PLUGIN_ROOT} portabel")
            else:
                rpt.add("PASS", f"Plugin {pdir.name}", "Portabel (tanpa path lokal absolut)")

            if re.search(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})", mtxt):
                rpt.add("FAIL", f"Plugin {pdir.name}", "Terdeteksi token GitHub plaintext di mcp_config.json!")

            gh_guard = pdir / "rules" / "AGENTS.md"
            if "github" in pdir.name.lower():
                if gh_guard.exists():
                    gtxt = read_text_safe(gh_guard)
                    rc_orig, origin = run_git(root, "remote", "get-url", "origin")
                    if rc_orig == 0 and origin and origin.lower() not in gtxt.lower():
                        rpt.add("FAIL", f"{pdir.name}/rules/AGENTS.md", f"Guard repo belum cocok dengan origin ({origin})")
                    else:
                        rpt.add("PASS", f"{pdir.name}/rules/AGENTS.md", "Scope guard GitHub ada & selaras")
                else:
                    rpt.add("WARN", f"Plugin {pdir.name}", "Belum ada rules/AGENTS.md untuk GitHub scope guard")

    # Legacy file/folder di root & .agents
    legacy_paths = [
        ".agents/mcp_config.json",
        ".agents/.codebuddy",
        ".agents/workflows",
        ".agents/skills/ui-ux-pro-max-skill",
        ".agents/skills/code-reviewer",
        ".agents/skills/security-auditor",
        ".agents/skills/test-engineer",
        ".agents/skills/web-performance-auditor",
        ".agents/skills/debug-issue",
        ".agents/skills/explore-codebase",
        ".agents/skills/refactor-safely",
        ".agents/skills/review-changes",
        ".vscode/mcp.json",
        ".code-review-graph",
        ".claude",
        ".codex",
        ".gemini",
        ".impeccable",
        ".kiro",
        ".qoder",
        ".cursorrules",
        "CLAUDE.md",
        ".github",
    ]
    found_legacy = [rel for rel in legacy_paths if (root / rel).exists()]
    if found_legacy:
        rpt.add("FAIL", "Sisa AI/IDE config lama", ", ".join(found_legacy))
    else:
        rpt.add("PASS", "Sisa AI/IDE config lama", "Semua folder/file AI/IDE usang sudah bersih")

    # Cek file sampah dalam skill graphify
    graphify_skill_dir = agents_dir / "skills" / "graphify"
    if graphify_skill_dir.exists():
        junk = [
            p.name for p in graphify_skill_dir.iterdir()
            if p.is_file() and p.name in {"FALSESKILL.md", "huhhSKILL.MD", "SKILL - Copy.MD"}
        ]
        if junk:
            rpt.add("FAIL", "Skill graphify junk files", ", ".join(junk))
        else:
            rpt.add("PASS", "Skill graphify", "Tidak ada file skill duplikat/palsu")

    # Scan path absolut personal/drive di .agents/rules, plugins, dan custom skills
    scan_dirs = [
        agents_dir / "rules",
        agents_dir / "plugins",
        agents_dir / "skills" / "erp-auditor",
        agents_dir / "skills" / "business-document-generator",
    ]
    hardcoded_hits: list[str] = []
    abs_pat = re.compile(r"(file:///|[A-Za-z]:[/\\]{1,2})(Users|COFFEE\s*AUDIT|coffeecoGL)", re.IGNORECASE)
    for sdir in scan_dirs:
        if not sdir.exists():
            continue
        for fp in sdir.rglob("*"):
            if not fp.is_file():
                continue
            txt = read_text_safe(fp)
            if abs_pat.search(txt):
                hardcoded_hits.append(str(fp.relative_to(root)))
    if hardcoded_hits:
        rpt.add("FAIL", "Path hardcoded di .agents/", ", ".join(hardcoded_hits))
    else:
        rpt.add("PASS", "Portabilitas path .agents/", "Tidak ada path absolut personal/folder lama")

    # Cek konsistensi Rules vs Skills (Tahap 2)
    doc_skill = agents_dir / "skills" / "business-document-generator" / "SKILL.md"
    if doc_skill.exists():
        dtxt = read_text_safe(doc_skill)
        issues = []
        if "KWITANSI_TERMIN" in dtxt and "sales_invoices" in dtxt and "`kwitansi`" not in dtxt:
            issues.append("masih merujuk sales_invoices untuk KWITANSI_TERMIN (seharusnya kwitansi)")
        if "payroll_payments" in dtxt:
            issues.append("masih menyebut tabel fiktif payroll_payments")
        if issues:
            rpt.add("WARN", "business-document-generator/SKILL.md", "; ".join(issues))
        else:
            rpt.add("PASS", "business-document-generator/SKILL.md", "Selaras dengan tabel fisik kwitansi/upah/gaji")

    proto = agents_dir / "rules" / "AGENT_PROTOCOL.md"
    if proto.exists():
        ptxt = read_text_safe(proto)
        if "## 10." in ptxt:
            rpt.add("PASS", "AGENT_PROTOCOL.md", "Sudah memuat §10 Tata Kelola Folder")
        else:
            rpt.add("WARN", "AGENT_PROTOCOL.md", "Belum memuat §10 Tata Kelola Folder")
    else:
        rpt.add("FAIL", "AGENT_PROTOCOL.md", "Tidak ditemukan di .agents/rules/")

    if not (agents_dir / "rules" / "ERP_DOMAIN_CONTRACTS.md").exists():
        rpt.add("FAIL", "ERP_DOMAIN_CONTRACTS.md", "Tidak ditemukan di .agents/rules/")
    else:
        rpt.add("PASS", "ERP_DOMAIN_CONTRACTS.md", "Tersedia di .agents/rules/")


def check_system_attribut(root: Path, rpt: AuditReport) -> None:
    rpt.section("3. SKRIP PENGUNCI (00_SYSTEMATRIBUT)")
    sys_dir = root / "00_SYSTEMATRIBUT"
    if not sys_dir.exists():
        rpt.add("WARN", "Folder 00_SYSTEMATRIBUT/", "Tidak ditemukan")
        return

    bats = [
        "01_LOCK_AI.bat",
        "02_UNLOCK_GIT.bat",
        "03_GIT_PULL_SAFE.bat",
        "04_GIT_RESTORE_SAFE.bat",
        "06_UNLOCK_FOR_EDIT.bat",
    ]
    unfiltered = []
    for name in bats:
        fp = sys_dir / name
        if not fp.exists():
            continue
        txt = read_text_safe(fp)
        if "eol=#" not in txt.lower() and ":~0,1!" not in txt:
            unfiltered.append(name)
    if unfiltered:
        rpt.add("WARN", "Filter komentar # di script lock", f"Belum skip '#' di: {', '.join(unfiltered)}")
    else:
        rpt.add("PASS", "Filter komentar # di script lock", "Semua skrip lock/unlock melewati baris '#'")

    inj = sys_dir / "inject_headers.py"
    if inj.exists():
        itxt = read_text_safe(inj)
        if re.search(r'[A-Za-z]:[/\\]{1,2}COFFEE', itxt, re.IGNORECASE):
            rpt.add("FAIL", "inject_headers.py", "Masih ada path hardcoded drive/folder lama")
        else:
            rpt.add("PASS", "inject_headers.py", "Path dinamis relatif terhadap BASE_DIR")

    flist = sys_dir / "frozen_list.txt"
    if flist.exists():
        locked = unlocked = missing = 0
        for raw in read_text_safe(flist).splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            target = root / line.replace("/", os.sep).replace("\\", os.sep)
            if not target.exists():
                missing += 1
            elif not os.access(target, os.W_OK):
                locked += 1
            else:
                unlocked += 1
        status = "PASS" if unlocked == 0 and missing == 0 else "INFO"
        rpt.add(status, "Status frozen_list.txt", f"Locked={locked}, Unlocked={unlocked}, Missing={missing}")


def check_ports_and_db_isolation(root: Path, rpt: AuditReport) -> None:
    rpt.section("4. ISOLASI PORT, RUNTIME & PATH DATABASE")

    ports_json = root / "config" / "ports.json"
    core_ports = root / "core" / "ports.py"
    if not ports_json.exists() or not core_ports.exists():
        rpt.add("FAIL", "Single-Source Port Config", "config/ports.json atau core/ports.py belum ada")
    else:
        try:
            pdata = json.loads(read_text_safe(ports_json))
            bp = int(pdata.get("backend_port", 0))
            fp = int(pdata.get("frontend_port", 0))
            rng = parse_port_range(pdata.get("reserved_external_range", ""))
            collision = rng is not None and ((rng[0] <= bp <= rng[1]) or (rng[0] <= fp <= rng[1]))
            if collision:
                rpt.add("FAIL", "config/ports.json", f"Port {bp}/{fp} bentrok dengan range {rng[0]}-{rng[1]}")
            else:
                rpt.add("PASS", "config/ports.json", f"backend={bp}, frontend={fp}, reserved={pdata.get('reserved_external_range')}")
        except (ValueError, json.JSONDecodeError) as exc:
            rpt.add("FAIL", "config/ports.json", f"JSON invalid: {exc}")

    # Cek integrasi di runtime files
    for rel, needle in [
        ("main.py", "core.ports"),
        ("run_coffee.pyw", "core.ports"),
        ("frontend-v2/vite.config.js", "ports.json"),
        ("BUKA_AKSES_WIFI.bat", "ports.json"),
        ("TUTUP_AKSES_WFC.bat", "ports.json"),
    ]:
        fp = root / rel
        if not fp.exists():
            rpt.add("WARN", rel, "File tidak ditemukan")
        elif needle in read_text_safe(fp):
            rpt.add("PASS", rel, f"Sudah terhubung ke {needle}")
        else:
            rpt.add("FAIL", rel, f"Belum membaca port dari {needle}")

    bs_ps1 = root / "Build-Server.ps1"
    if bs_ps1.exists():
        btxt = read_text_safe(bs_ps1)
        if "$PSScriptRoot" in btxt:
            rpt.add("PASS", "Build-Server.ps1", "Memakai $PSScriptRoot")
        else:
            rpt.add("WARN", "Build-Server.ps1", "Belum memakai $PSScriptRoot (cek risiko $PWD)")

    data_paths = root / "core" / "database" / "data_paths.py"
    if data_paths.exists():
        dtxt = read_text_safe(data_paths)
        if "_get_documents_path" in dtxt or "coffeecoGL" in dtxt:
            rpt.add("FAIL", "core/database/data_paths.py", "Masih ada helper path eksternal Documents/coffeecoGL")
        else:
            rpt.add("PASS", "core/database/data_paths.py", "Bersih dari path eksternal Documents")

    db_cfg = root / "configdb" / "db_settings.json"
    if db_cfg.exists():
        try:
            cfg = json.loads(read_text_safe(db_cfg))
            db_folder = str(cfg.get("db_folder", "")).strip()
            db_name = str(cfg.get("db_name", "")).strip()
            if db_folder and os.path.isabs(db_folder):
                rpt.add("FAIL", "configdb/db_settings.json", f"db_folder memakai PATH ABSOLUT ({db_folder}) -> berisiko menyentuh DB folder lain!")
            else:
                rpt.add("PASS", "configdb/db_settings.json", f"Relatif aman: db_folder='{db_folder}', db_name='{db_name}'")
        except json.JSONDecodeError as exc:
            rpt.add("WARN", "configdb/db_settings.json", f"JSON tidak terbaca: {exc}")


def check_folder_governance(root: Path, rpt: AuditReport) -> None:
    rpt.section("5. TATA KELOLA FOLDER & KEBERSIHAN ROOT (§10)")

    required_dirs = [
        "tests",
        "tests/bolehhapus",
        "AUDIT",
        "docs",
        "PANDUAN",
        "utilities",
    ]
    missing_dirs = [d for d in required_dirs if not (root / d).exists()]
    if missing_dirs:
        rpt.add("FAIL", "Struktur folder wajib", f"Belum ada: {', '.join(missing_dirs)}")
    else:
        rpt.add("PASS", "Struktur folder wajib", "Seluruh 6 folder tata kelola tersedia")

    # Cek format folder AUDIT/YYMMDD-*
    audit_dir = root / "AUDIT"
    if audit_dir.exists():
        bad_audit = [
            p.name for p in audit_dir.iterdir()
            if not (p.is_dir() and re.match(r"^\d{6}-", p.name))
        ]
        if bad_audit:
            rpt.add("WARN", "Format subfolder AUDIT/", f"Belum berformat YYMMDD-: {', '.join(bad_audit)}")
        else:
            rpt.add("PASS", "Format subfolder AUDIT/", "Semua folder sesuai YYMMDD-*")

    # Cek clutter / item usang di root
    clutter_names = {
        "08_BACKUP_DATABASE_PRODUKSI.bat",
        "09_APPLY_TRIGGER_PROD.bat",
        "10_SYNC_SCHEMA_PROD.bat",
        "11_SYNC_DEPRECIATION.bat",
        "12_SYNC_DBV80.bat",
        "SAFE_BACKUP_PUSH.bat",
        "safe_backup_push.ps1",
        "seed_pilar_settings.py",
        "jalankan_seeding_coa.bat",
        "START_ZEN_SCREENSAVER.bat",
        "audit bundle studio.pyw",
        "audit bundle studio - old.pyw",
        "audit_bundler_core",
        "audit_bundler_core - Copy",
        "pack_from_anchor_full.bat",
        "pack_from_anchor_full.py",
        "ProjectCleaner.pyw",
        "MANUAL_BOOKS",
        "dokumentasi project",
        "FUNDAMENTAL dan SYSTEM",
        "ACTIVE_CODE_MAP.md",
        "CHANGELOG.md",
    }
    found_clutter: list[str] = []
    locked_tmp: list[str] = []
    for entry in root.iterdir():
        name = entry.name
        if name in clutter_names:
            found_clutter.append(name)
        elif entry.is_dir() and re.match(r"^(\.pytest-|\.pytest_tmp|scratch$|_wp\d+_logs$|audit_reports$)", name):
            locked_tmp.append(name)
        elif entry.is_file():
            if name.endswith((".sql", ".sqlite", ".sqlite3", ".db")) or name in {"build_error.log", "full_test_err.txt", "full_test_log.txt", "py", "pytest", "r"}:
                found_clutter.append(name)

    if found_clutter:
        rpt.add("FAIL", "File/folder usang atau salah tempat di root", ", ".join(sorted(found_clutter)))
    else:
        rpt.add("PASS", "Kebersihan root workspace", "Tidak ada file bundler/SQL/dokumen liar di root")

    if locked_tmp:
        rpt.add("WARN", "Folder sementara/log di root", ", ".join(sorted(locked_tmp)))
    else:
        rpt.add("PASS", "Folder sementara (.pytest-*/scratch)", "Bersih dari folder temp root")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit kebersihan & portabilitas workspace project (Read-Only).")
    parser.add_argument("target", nargs="?", help="Path ke folder project yang ingin diperiksa.")
    parser.add_argument(
        "--save-report",
        action="store_true",
        help="Simpan salinan laporan ke <target>/tests/bolehhapus/YYMMDD-workspace-hygiene-report.txt",
    )
    return parser.parse_args()


def resolve_target(arg_target: str | None) -> Path:
    if arg_target:
        return Path(arg_target).expanduser().resolve()
    default_dir = Path.cwd()
    if sys.stdin.isatty():
        print(f"Masukkan path folder project yang ingin diperiksa (Enter = {default_dir}):")
        entered = input("> ").strip().strip('"').strip("'")
        if entered:
            return Path(entered).expanduser().resolve()
    return default_dir.resolve()


def main() -> int:
    args = parse_args()
    target = resolve_target(args.target)
    if not target.exists() or not target.is_dir():
        print(f"[ERROR] Folder tidak ditemukan: {target}", file=sys.stderr)
        return 2

    rpt = AuditReport(target)
    checks: list[Callable[[Path, AuditReport], None]] = [
        check_git_and_backup,
        check_antigravity_config,
        check_system_attribut,
        check_ports_and_db_isolation,
        check_folder_governance,
    ]
    for fn in checks:
        fn(target, rpt)

    output = rpt.render()
    print(output)

    if args.save_report:
        from datetime import datetime
        stamp = datetime.now().strftime("%y%m%d")
        out_dir = target / "tests" / "bolehhapus"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / f"{stamp}-workspace-hygiene-report.txt"
        out_file.write_text(output + "\n", encoding="utf-8")
        print(f"\nLaporan disimpan di: {out_file}")

    return 1 if rpt.counts["FAIL"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
