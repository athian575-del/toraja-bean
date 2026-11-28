# payroll/core/payroll_engine.py
from core.money import to_sen

def calculate_payroll_internal(payload: dict, rates: dict) -> dict:
    gaji_pokok = payload.get("gaji_pokok", 0)
    tunj_lain  = payload.get("tunj_lain", 0)
    kasbon     = payload.get("pot_kasbon", 0)
    pot_lain   = payload.get("pot_lain", 0)
    pot_bpjs   = payload.get("pot_bpjs_kes", 0) + payload.get("pot_bpjs_tk", 0)
    extra_bruto = 0
    for k in ["tunj_jabatan", "tunj_makan", "tunj_transport", "lembur"]:
        extra_bruto += payload.get(k, 0)
    bruto_sen = gaji_pokok + tunj_lain + extra_bruto
    tax_sen = payload.get("pot_pph21", 0)
    total_non_kasbon = pot_lain + tax_sen + pot_bpjs
    netto_before_kasbon = bruto_sen - total_non_kasbon

    # [REFACTOR] Silent cap removed to enable Loud Failure in upstream services

    total_deductions = kasbon + pot_lain + tax_sen + pot_bpjs
    netto_raw = bruto_sen - total_deductions
    cash_out_sen = netto_raw if netto_raw > 0 else 0
    new_receivable_sen = 0

    return {
        "bruto_sen": bruto_sen,
        "tax_sen": tax_sen,
        "kasbon_sen": kasbon,
        "pot_lain_sen": pot_lain,
        "netto_raw_sen": netto_raw,
        "cash_out_sen": cash_out_sen,
        "new_receivable_sen": new_receivable_sen
    }
