from core.money import from_sen
from payroll.repositories.report_repo import ReportRepository

_MONEY_KEYS = {
    "upah_pokok", "lembur", "uang_makan", "uang_transport", "uang_lain",
    "total_bruto", "total_potongan", "total_refund", "pengurang_netto",
    "total_netto", "pot_kasbon", "pot_lain", "pot_bpjs_kes", "pot_bpjs_tk",
    "pot_pph21", "pph21_refund_sen", "netto", "total_upah"
}


def _convert_item(item):
    if not isinstance(item, dict):
        return item
    res = dict(item)
    for k in _MONEY_KEYS:
        if k in res and res[k] is not None:
            res[k] = from_sen(res[k])
    return res


class ReportService:
    @staticmethod
    def rep_upah_per_grup(c, from_date, to_date, cost_center=None, group_id=None):
        rows = ReportRepository.upah_per_grup(c, from_date, to_date, cost_center, group_id)
        return [_convert_item(r) for r in rows]

    @staticmethod
    def rep_upah_detail(c, from_date, to_date, cost_center=None, group_id=None):
        rows = ReportRepository.upah_detail(c, from_date, to_date, cost_center, group_id)
        return [_convert_item(r) for r in rows]

    @staticmethod
    def rep_upah_per_proyek(c, from_date, to_date, cost_center=None, group_id=None, detail=False):
        rows = ReportRepository.upah_per_proyek(c, from_date, to_date, cost_center, group_id, detail)
        return [_convert_item(r) for r in rows]

    @staticmethod
    def rep_histori(c, member_id=None, employee_kode=None, from_date=None, to_date=None):
        if member_id:
            target_id = member_id
            if isinstance(member_id, str) and not member_id.isdigit():
                mem = c.execute("SELECT id FROM labor_members WHERE worker_kode=? LIMIT 1", (member_id,)).fetchone()
                if mem:
                    target_id = mem["id"]
            rows = ReportRepository.get_histori_member(c, target_id, from_date, to_date)
            return [_convert_item(r) for r in rows]
        if employee_kode:
            rows = ReportRepository.get_histori_employee(c, employee_kode, from_date, to_date)
            return [_convert_item(r) for r in rows]
        return []

    @staticmethod
    def rep_kasbon_outstanding(c):
        rows = ReportRepository.kasbon_outstanding(c)
        results = []
        for r in rows:
            item = dict(r)
            sisa_dec = from_sen(item.get("sisa", 0))
            item["sisa"] = sisa_dec
            item["saldo_outstanding"] = sisa_dec
            results.append(item)
        return results

    @staticmethod
    def rep_biaya_tk(c, from_date, to_date):
        upah, total_gaji = ReportRepository.summary_biaya_tk(c, from_date, to_date)
        upah_converted = [_convert_item(u) for u in upah]
        return {"upah_per_proyek": upah_converted, "total_gaji_kantor": from_sen(total_gaji or 0)}

    @staticmethod
    def rep_kasbon_report(c, employee_kode=None, worker_kode=None, cost_center=None, status=None, from_date=None, to_date=None):
        return ReportRepository.get_kasbon_report(c, employee_kode, worker_kode, cost_center, status, from_date, to_date)


