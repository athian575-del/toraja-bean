"""Financial-statement assembly driven by external report classification."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from core.database.app_paths import BASE_DIR
from core.money import from_sen


REPORT_SECTIONS_PATH = Path(BASE_DIR) / "config" / "report_sections.json"
PROFIT_LOSS_SECTIONS = (
    "pendapatan",
    "hpp",
    "beban_operasional",
    "pendapatan_lain",
    "beban_lain",
)
BALANCE_SHEET_SECTIONS = (
    "aset_lancar",
    "aset_tetap",
    "liabilitas_jangka_pendek",
    "liabilitas_jangka_panjang",
    "ekuitas_modal",
    "ekuitas_laba_ditahan",
)
BALANCE_SHEET_LABELS = {
    "aset_lancar": "Aset Lancar",
    "aset_tetap": "Aset Tetap",
    "liabilitas_jangka_pendek": "Liabilitas Jangka Pendek",
    "liabilitas_jangka_panjang": "Liabilitas Jangka Panjang",
    "ekuitas_modal": "Modal",
    "ekuitas_laba_ditahan": "Laba Ditahan",
}
STATUTORY_CATEGORY_PL: dict[str, str] = {
    "4": "pendapatan",
    "5": "hpp",
    "6": "beban_operasional",
    "7": "pendapatan_lain",
    "8": "beban_lain",
}
STATUTORY_CATEGORY_BS: dict[str, str] = {
    "1": "aset_lancar",
    "2": "liabilitas_jangka_pendek",
    "3": "ekuitas_modal",
}


class StatementConfigError(ValueError):
    pass


def _load_report_config(section_name: str) -> dict[str, Any]:
    try:
        raw = json.loads(REPORT_SECTIONS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StatementConfigError(f"Cannot read {REPORT_SECTIONS_PATH}: {exc}") from exc
    config = raw.get(section_name)
    if not isinstance(config, dict):
        raise StatementConfigError(
            f"report_sections.json requires {section_name} object"
        )
    return config


def _validated_profit_loss_config(config: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    defaults = config.get("default_by_normal_balance")
    mappings = config.get("category_sections")
    if not isinstance(defaults, dict) or set(defaults) != {"D", "K"}:
        raise StatementConfigError("profit_loss defaults must define exactly D and K")
    if not isinstance(mappings, dict):
        raise StatementConfigError("profit_loss category_sections must be an object")
    allowed = set(PROFIT_LOSS_SECTIONS)
    invalid = sorted(
        {section for section in [*defaults.values(), *mappings.values()] if section not in allowed}
    )
    if invalid:
        raise StatementConfigError(f"Unknown profit/loss sections: {', '.join(invalid)}")
    if any(not isinstance(category, str) or not category for category in mappings):
        raise StatementConfigError("profit_loss category keys must be non-empty strings")
    return defaults, mappings


def build_profit_loss(
    trial_balance_rows: list[dict[str, Any]],
    config: dict[str, Any] | None = None,
    *,
    cumulative: bool = False,
) -> dict[str, Any]:
    defaults, mappings = _validated_profit_loss_config(
        config or _load_report_config("profit_loss")
    )
    sections = {
        section: {"lines": [], "total": from_sen(0)}
        for section in PROFIT_LOSS_SECTIONS
    }

    for row in trial_balance_rows:
        if row.get("report_type") != "PL":
            continue
        normal_balance = row.get("normal_balance")
        if normal_balance not in defaults:
            raise StatementConfigError(
                f"Missing normal-balance mapping for account {row.get('kode')}"
            )
        kat_raw = row.get("kategori_kode")
        kat_key = str(kat_raw) if kat_raw is not None else ""
        section_name = (
            mappings.get(kat_key)
            or mappings.get(kat_raw)
            or STATUTORY_CATEGORY_PL.get(kat_key)
            or defaults[normal_balance]
        )
        if cumulative:
            # Mode Kumulatif YTD (digunakan oleh Neraca):
            # Menggunakan saldo_akhir akun PL (akumulasi sejak awal tahun fiskal s.d. tanggal neraca)
            saldo = row.get("saldo_akhir", from_sen(0))
            if not isinstance(saldo, Decimal):
                raise TypeError(f"saldo_akhir for {row.get('kode')} must be Decimal")
        else:
            # Mode Periode/Bulanan (digunakan oleh /api/reports/laba-rugi):
            # Hanya pergerakan mutasi pada periode yang diminta
            mutasi_debit = row.get("mutasi_debit", from_sen(0))
            mutasi_kredit = row.get("mutasi_kredit", from_sen(0))
            if not isinstance(mutasi_debit, Decimal) or not isinstance(mutasi_kredit, Decimal):
                raise TypeError(f"mutasi_debit/kredit for {row.get('kode')} must be Decimal")
            if normal_balance == "D":
                saldo = mutasi_debit - mutasi_kredit
            else:
                saldo = mutasi_kredit - mutasi_debit
        line = {
            "coa_kode": row["kode"],
            "coa_nama": row["nama"],
            "kategori_kode": row["kategori_kode"],
            "kategori_nama": row["kategori_nama"],
            "saldo": saldo,
        }
        sections[section_name]["lines"].append(line)
        sections[section_name]["total"] += saldo

    laba_kotor = sections["pendapatan"]["total"] - sections["hpp"]["total"]
    laba_operasional = laba_kotor - sections["beban_operasional"]["total"]
    laba_bersih = (
        laba_operasional
        + sections["pendapatan_lain"]["total"]
        - sections["beban_lain"]["total"]
    )
    return {
        **sections,
        "laba_kotor": laba_kotor,
        "laba_bersih_operasional": laba_operasional,
        "laba_bersih": laba_bersih,
    }


def _validated_balance_sheet_config(
    config: dict[str, Any],
) -> tuple[dict[str, str], dict[str, str]]:
    defaults = config.get("default_by_normal_balance")
    mappings = config.get("category_sections")
    if not isinstance(defaults, dict) or set(defaults) != {"D", "K"}:
        raise StatementConfigError("balance_sheet defaults must define exactly D and K")
    if not isinstance(mappings, dict):
        raise StatementConfigError("balance_sheet category_sections must be an object")
    allowed = set(BALANCE_SHEET_SECTIONS)
    invalid = sorted(
        {section for section in [*defaults.values(), *mappings.values()] if section not in allowed}
    )
    if invalid:
        raise StatementConfigError(f"Unknown balance-sheet sections: {', '.join(invalid)}")
    if any(not isinstance(category, str) or not category for category in mappings):
        raise StatementConfigError("balance_sheet category keys must be non-empty strings")
    return defaults, mappings


def build_balance_sheet(
    trial_balance_rows: list[dict[str, Any]],
    *,
    balance_config: dict[str, Any] | None = None,
    profit_loss_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    defaults, mappings = _validated_balance_sheet_config(
        balance_config or _load_report_config("balance_sheet")
    )
    sections = {
        section: {"kode": section, "nama": BALANCE_SHEET_LABELS[section], "lines": [], "total": from_sen(0)}
        for section in BALANCE_SHEET_SECTIONS
    }

    for row in trial_balance_rows:
        if row.get("report_type") != "BS":
            continue
        normal_balance = row.get("normal_balance")
        if normal_balance not in defaults:
            raise StatementConfigError(
                f"Missing normal-balance mapping for account {row.get('kode')}"
            )
        kat_raw = row.get("kategori_kode")
        kat_key = str(kat_raw) if kat_raw is not None else ""
        section_name = (
            mappings.get(kat_key)
            or mappings.get(kat_raw)
            or STATUTORY_CATEGORY_BS.get(kat_key)
            or defaults[normal_balance]
        )
        saldo = row.get("saldo_akhir", from_sen(0))
        if not isinstance(saldo, Decimal):
            raise TypeError(f"saldo_akhir for {row.get('kode')} must be Decimal")
        line = {
            "coa_kode": row["kode"],
            "coa_nama": row["nama"],
            "kategori_kode": row["kategori_kode"],
            "kategori_nama": row["kategori_nama"],
            "saldo": saldo,
        }
        sections[section_name]["lines"].append(line)
        sections[section_name]["total"] += saldo

    profit_loss = build_profit_loss(trial_balance_rows, profit_loss_config, cumulative=True)
    current_profit = profit_loss["laba_bersih"]
    asset_categories = [sections["aset_lancar"], sections["aset_tetap"]]
    liability_categories = [
        sections["liabilitas_jangka_pendek"],
        sections["liabilitas_jangka_panjang"],
    ]
    equity_categories = [sections["ekuitas_modal"], sections["ekuitas_laba_ditahan"]]
    total_assets = sum((section["total"] for section in asset_categories), from_sen(0))
    total_liabilities = sum(
        (section["total"] for section in liability_categories), from_sen(0)
    )
    equity_before_profit = sum(
        (section["total"] for section in equity_categories), from_sen(0)
    )
    total_equity = equity_before_profit + current_profit
    total_liabilities_equity = total_liabilities + total_equity
    difference = total_assets - total_liabilities_equity

    return {
        "aset": {"kategori": asset_categories, "total_semua": total_assets},
        "liabilitas": {
            "kategori": liability_categories,
            "total_semua": total_liabilities,
        },
        "ekuitas": {
            "kategori": equity_categories,
            "total_sebelum_laba": equity_before_profit,
            "laba_rugi_berjalan": current_profit,
            "total_semua": total_equity,
        },
        "total_liabilitas_ekuitas": total_liabilities_equity,
        "selisih": difference,
        "is_balance": difference == from_sen(0),
    }
