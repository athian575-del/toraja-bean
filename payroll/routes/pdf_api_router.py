from core.time_helper import get_current_time_str, get_current_date_str
# [SECURITY AUDIT - DBV-75]
# Tabel header transaksi dilengkapi kolom `print_count` dan `last_printed_at`.
# Setiap endpoint pencetakan WAJIB increment (+1) pada print_count.
# Jika print_count > 1, watermark "COPY / REPRINT" disisipkan ke slip.

from fastapi import APIRouter, HTTPException, Header, Depends
from fastapi.responses import Response
from core.auth import get_current_user
from core import db
from core.pdf_generator import generate_payslip_pdf, terbilang
import payroll.services.upah_service as upah_svc
from payroll.repositories.gaji_repo import GajiRepository
from payroll.repositories.kasbon_repo import KasbonRepository
from core.audit_service import render_and_record_document

router = APIRouter(prefix="/api/payroll", tags=["payroll_print"])


# ── Shared helpers ────────────────────────────────────────────────────────────

def _increment_and_get_print_count(c, table: str, kode: str) -> int:
    """Increment print_count di tabel header dan kembalikan nilai terbaru."""
    c.execute(
        f"UPDATE {table} SET print_count = print_count + 1, last_printed_at = CURRENT_TIMESTAMP WHERE kode = ?",
        (kode,)
    )
    return c.execute(f"SELECT print_count FROM {table} WHERE kode = ?", (kode,)).scalar() or 1


def _render_payroll_pdf(slips: list, print_cnt: int, filename: str, watermark_override: str | None = None):
    """Render list slip ke PDF dan kembalikan FastAPI Response."""
    watermark = watermark_override if watermark_override is not None else ("COPY / REPRINT" if print_cnt > 1 else "")
    slip_type = slips[0].get("slip_type", "GAJI") if slips else "GAJI"
    pdf_bytes = generate_payslip_pdf({"slips": slips, "watermark": watermark, "slip_type": slip_type})
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename={filename}"}
    )



def _build_upah_slips(header):
    slips = []
    for line in header["lines"]:
        items = []
        items.append({"description": "Upah Pokok", "amount": line.get("upah_pokok", 0)})
        if line.get("lembur"): items.append({"description": "Lembur", "amount": line["lembur"]})
        if line.get("uang_makan"): items.append({"description": "Uang Makan", "amount": line["uang_makan"]})
        if line.get("uang_transport"): items.append({"description": "Uang Transport", "amount": line["uang_transport"]})
        if line.get("uang_lain"): items.append({"description": "Tunjangan Lain-lain", "amount": line["uang_lain"]})
        
        if line.get("pot_kasbon"): items.append({"description": "Potongan Kasbon", "amount": -line["pot_kasbon"]})
        if line.get("pot_lain"): items.append({"description": f"Potongan Lain: {line.get('pot_lain_ket', '')}", "amount": -line["pot_lain"]})
        if line.get("pot_bpjs_kes"): items.append({"description": "Potongan BPJS Kesehatan", "amount": -line["pot_bpjs_kes"]})
        if line.get("pot_bpjs_tk"): items.append({"description": "Potongan BPJS TK", "amount": -line["pot_bpjs_tk"]})
        if line.get("pot_pph21"): items.append({"description": "Potongan PPh 21", "amount": -line["pot_pph21"]})
        if line.get("pph21_refund_sen"): items.append({"description": "Pengembalian PPh 21", "amount": line["pph21_refund_sen"]})

        total = line.get("take_home_pay", 0)
        
        slips.append({
            "slip_type": "UPAH",
            "doc_no": header["kode"],
            "period": f"{header.get('tgl_mulai','')} s/d {header.get('tgl_akhir','')}",
            "name": line.get("member_nama") or line.get("worker_kode"),
            "nik": line.get("worker_kode"),
            "date": header["tanggal"],
            "role": "Pekerja Lapangan",
            "status": header["status"],
            "items": items,
            "total": total,
            "terbilang": terbilang(int(total))
        })
    return slips


def _build_gaji_slips(header, lines):
    from core.money import from_sen
    slips = []
    for line in lines:
        # val() uses default arg capture to bind current `line`, preventing closure-in-loop bugs
        val = lambda key, _line=line: int(from_sen(_line.get(key) or 0))

        items = []
        items.append({"description": "Gaji Pokok", "amount": val("gaji_pokok")})
        if val("tunj_jabatan"): items.append({"description": "Tunjangan Jabatan", "amount": val("tunj_jabatan")})
        if val("tunj_makan"): items.append({"description": "Tunjangan Makan", "amount": val("tunj_makan")})
        if val("tunj_transport"): items.append({"description": "Tunjangan Transport", "amount": val("tunj_transport")})
        if val("lembur"): items.append({"description": "Lembur", "amount": val("lembur")})
        if val("tunj_lain"): items.append({"description": f"Tunjangan Lain: {line.get('tunj_lain_ket', '')}", "amount": val("tunj_lain")})
        
        if val("pot_kasbon"): items.append({"description": "Potongan Kasbon", "amount": -val("pot_kasbon")})
        if val("pot_lain"): items.append({"description": f"Potongan Lain: {line.get('pot_lain_ket', '')}", "amount": -val("pot_lain")})
        if val("pot_bpjs_kes"): items.append({"description": "Potongan BPJS Kesehatan", "amount": -val("pot_bpjs_kes")})
        if val("pot_bpjs_tk"): items.append({"description": "Potongan BPJS TK", "amount": -val("pot_bpjs_tk")})
        if val("pot_pph21"): items.append({"description": "Potongan PPh 21", "amount": -val("pot_pph21")})
        if val("pph21_refund_sen"): items.append({"description": "Pengembalian PPh 21", "amount": val("pph21_refund_sen")})

        gross = val("gaji_pokok") + val("tunj_jabatan") + val("tunj_makan") + val("tunj_transport") + val("lembur") + val("tunj_lain")
        deductions = val("pot_kasbon") + val("pot_lain") + val("pot_bpjs_kes") + val("pot_bpjs_tk") + val("pot_pph21")
        total = gross - deductions + val("pph21_refund_sen")
        
        slips.append({
            "slip_type": "GAJI (KANTOR)",
            "doc_no": header["kode"],
            "period": header.get("periode", ""),
            "name": line.get("employee_nama") or line.get("employee_kode"),
            "nik": line.get("employee_kode"),
            "date": header["tanggal"],
            "role": f"{line.get('jabatan', '')} - {line.get('divisi', '')}".strip(" -"),
            "status": header["status"],
            "items": items,
            "total": total,
            "terbilang": terbilang(int(total))
        })
    return slips


def _build_gaji_mingguan_slips(header, lines):
    from core.money import from_sen
    slips = []
    for line in lines:
        # val() uses default arg capture to bind current `line`, preventing closure-in-loop bugs
        val = lambda key, _line=line: int(from_sen(_line.get(key) or 0))

        items = []
        if val("gaji_pokok"):
            items.append({"description": "Gaji Pokok", "amount": val("gaji_pokok")})
        if val("tunj_jabatan"):
            items.append({"description": "Tunjangan Jabatan", "amount": val("tunj_jabatan")})

        # Insentif / Upah Mingguan: prioritas total_insentif (sen), fallback insentif_harian
        tot_ins = val("total_insentif") or val("insentif_harian")
        if tot_ins:
            hk = line.get("hari_masuk") or 0
            try:
                hk_display = int(hk) if float(hk).is_integer() else f"{float(hk):g}"
            except Exception:
                hk_display = hk
            rate = int(from_sen(line.get("insentif_harian") or 0))
            desc = f"Insentif / Upah ({hk_display} Hari @ Rp {rate:,.0f})".replace(",", ".") if (hk and rate) else "Insentif / Upah Harian"
            items.append({"description": desc, "amount": tot_ins})

        if val("bbm_parkir"):
            items.append({"description": "BBM & Parkir", "amount": val("bbm_parkir")})

        # Lembur: prioritas total_lembur (sen), fallback lembur
        tot_lbr = val("total_lembur") or val("lembur")
        if tot_lbr:
            lj = line.get("lembur_jam") or 0
            try:
                lj_display = int(lj) if float(lj).is_integer() else f"{float(lj):g}"
            except Exception:
                lj_display = lj
            desc = f"Lembur ({lj_display} Jam)" if lj else "Lembur"
            items.append({"description": desc, "amount": tot_lbr})

        if val("tunj_lain"):
            items.append({"description": f"Tunjangan Lain: {line.get('tunj_lain_ket', '')}", "amount": val("tunj_lain")})
        
        if val("pot_kasbon"):
            items.append({"description": "Potongan Kasbon", "amount": -val("pot_kasbon")})
        if val("pot_lain"):
            ket = line.get('pot_lain_ket', '')
            desc = f"Potongan Lain: {ket}" if ket else "Potongan Lain"
            items.append({"description": desc, "amount": -val("pot_lain")})
        if val("pot_bpjs_kes"):
            items.append({"description": "Potongan BPJS Kesehatan", "amount": -val("pot_bpjs_kes")})
        if val("pot_bpjs_tk"):
            items.append({"description": "Potongan BPJS TK", "amount": -val("pot_bpjs_tk")})
        if val("pot_pph21"):
            items.append({"description": "Potongan PPh 21", "amount": -val("pot_pph21")})
        if val("pph21_refund_sen"):
            items.append({"description": "Pengembalian PPh 21", "amount": val("pph21_refund_sen")})

        gross = val("gaji_pokok") + val("tunj_jabatan") + tot_ins + val("bbm_parkir") + tot_lbr + val("tunj_lain")
        deductions = val("pot_kasbon") + val("pot_lain") + val("pot_bpjs_kes") + val("pot_bpjs_tk") + val("pot_pph21")
        total = gross - deductions + val("pph21_refund_sen")
        
        minggu_raw = (header.get("minggu_ke") or "").strip()
        minggu_label = minggu_raw if (not minggu_raw or minggu_raw.lower().startswith("minggu")) else f"Minggu {minggu_raw}"
        period_text = f"{minggu_label}: {header.get('tgl_mulai', '')} s/d {header.get('tgl_akhir', '')}".strip(": ")

        slips.append({
            "slip_type": "GAJI (MINGGUAN)",
            "doc_no": header["kode"],
            "period": period_text,
            "name": line.get("employee_nama") or line.get("employee_kode"),
            "nik": line.get("employee_kode"),
            "date": header["tanggal"],
            "role": f"{line.get('jabatan', '')} - {line.get('divisi', '')}".strip(" -"),
            "status": header["status"],
            "items": items,
            "total": total,
            "terbilang": terbilang(int(total))
        })
    return slips


@router.get("/upah/{kode}/print")
def print_upah_pdf(kode: str):
    with db() as c:
        try:
            detail = upah_svc.UpahService.get_upah_detail(c, kode)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(404, str(e))
        try:
            is_draft = str(detail.get("status") or "").strip().upper() == "DRAFT"
            watermark = "DRAFT — BUKAN BUKTI SAH" if is_draft else ""
            return _render_payroll_pdf(
                _build_upah_slips(detail),
                0,
                f"slip_upah_{kode}.pdf",
                watermark_override=watermark,
            )
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")


@router.post("/upah/{kode}/slip-print")
def print_upah_slip_official(
    kode: str,
    output_format: str = "PDF",
    user: dict = Depends(get_current_user),
):
    from core.pdf_generator import RenderedDocument, RENDERER_VERSION
    from core.settings import get_current_branch_id

    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            detail = upah_svc.UpahService.get_upah_detail(c, kode)
            status_norm = str(detail.get("status") or "").strip().upper()
            if status_norm == "DRAFT":
                raise HTTPException(409, "Dokumen upah masih berstatus DRAFT dan tidak dapat dicetak resmi.")
            if status_norm == "VOID":
                raise HTTPException(409, "Dokumen upah sudah berstatus VOID dan tidak dapat dicetak resmi.")

            slips = _build_upah_slips(detail)
            slip_type = slips[0].get("slip_type", "UPAH") if slips else "UPAH"

            def _render_cb(copy_no: int) -> RenderedDocument:
                watermark = "COPY / REPRINT" if copy_no > 1 else ""
                pdf_bytes = generate_payslip_pdf(
                    {"slips": slips, "watermark": watermark, "slip_type": slip_type}
                )
                return RenderedDocument(
                    content=pdf_bytes,
                    mime_type="application/pdf",
                    extension=".pdf",
                    renderer_version=RENDERER_VERSION,
                    watermark=watermark or None,
                )

            rendered, audit = render_and_record_document(
                c,
                source_table="upah_header",
                document_type="UPAH_SLIP",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=actor,
                output_format=output_format,
                metadata={"status": status_norm},
                render_callback=_render_cb,
            )
            return Response(
                content=rendered.content,
                media_type=rendered.mime_type,
                headers={
                    "Content-Disposition": f"attachment; filename=slip_upah_{kode}.pdf",
                    "X-Renderer-Version": rendered.renderer_version,
                    "X-Print-Copy-No": str(audit["copy_no"]),
                    "X-Print-Kind": audit["print_kind"],
                },
            )
        except HTTPException:
            raise
        except LookupError as e:
            raise HTTPException(404, str(e))
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")



@router.get("/gaji/{kode}/slip-preview")
def preview_gaji_pdf(kode: str, employee_kode: str = None):
    with db() as c:
        header = GajiRepository.get_header_by_kode(c, kode)
        if not header:
            raise HTTPException(404, "Data gaji tidak ditemukan")
        try:
            lines = GajiRepository.get_lines(c, kode)
            if employee_kode:
                lines = [l for l in lines if l.get("employee_kode") == employee_kode]
            return _render_payroll_pdf(_build_gaji_slips(header, lines), 0, f"slip_gaji_{kode}_PREVIEW.pdf")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")


@router.post("/gaji/{kode}/slip-print")
def print_gaji_pdf(kode: str, employee_kode: str = None):
    with db() as c:
        header = GajiRepository.get_header_by_kode(c, kode)
        if not header:
            raise HTTPException(404, "Data gaji tidak ditemukan")
        if str(header.get("status") or "").strip().upper() == "DRAFT":
            raise HTTPException(409, "Dokumen gaji masih berstatus DRAFT dan tidak dapat dicetak resmi.")
        print_cnt = _increment_and_get_print_count(c, "gaji_header", kode)
        try:
            lines = GajiRepository.get_lines(c, kode)
            if employee_kode:
                lines = [l for l in lines if l.get("employee_kode") == employee_kode]
            return _render_payroll_pdf(_build_gaji_slips(header, lines), print_cnt, f"slip_gaji_{kode}.pdf")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")


@router.get("/gaji-mingguan/{kode}/slip-preview")
def preview_gaji_mingguan_pdf(kode: str, worker_kode: str = None, employee_kode: str = None):
    from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
    with db() as c:
        header = GajiMingguanRepository.get_header_by_kode(c, kode)
        if not header:
            raise HTTPException(404, "Data gaji mingguan tidak ditemukan")
        try:
            lines = GajiMingguanRepository.get_lines(c, kode)
            target_emp = employee_kode or worker_kode
            if target_emp:
                lines = [l for l in lines if l.get("employee_kode") == target_emp or l.get("worker_kode") == target_emp]
            return _render_payroll_pdf(_build_gaji_mingguan_slips(header, lines), 0, f"slip_gaji_mingguan_{kode}_PREVIEW.pdf")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/gaji-mingguan/{kode}/slip-print")
def print_gaji_mingguan_pdf(kode: str, worker_kode: str = None, employee_kode: str = None):
    from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
    with db() as c:
        header = GajiMingguanRepository.get_header_by_kode(c, kode)
        if not header:
            raise HTTPException(404, "Data gaji mingguan tidak ditemukan")
        if str(header.get("status") or "").strip().upper() == "DRAFT":
            raise HTTPException(409, "Dokumen gaji mingguan masih berstatus DRAFT dan tidak dapat dicetak resmi.")
        print_cnt = _increment_and_get_print_count(c, "gaji_mingguan_header", kode)
        try:
            lines = GajiMingguanRepository.get_lines(c, kode)
            target_emp = employee_kode or worker_kode
            if target_emp:
                lines = [l for l in lines if l.get("employee_kode") == target_emp or l.get("worker_kode") == target_emp]
            return _render_payroll_pdf(_build_gaji_mingguan_slips(header, lines), print_cnt, f"slip_gaji_mingguan_{kode}.pdf")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

# ── KASBON VOUCHER ────────────────────────────────────────────────────────────

def _kasbon_voucher_context(kasbon_data: dict, generated_by: str = "") -> dict:
    if kasbon_data.get("worker_kode"):
        borrower_type = "Pekerja Lapangan"
        borrower_kode = kasbon_data.get("worker_kode")
        borrower_nama = kasbon_data.get("worker_nama") or kasbon_data.get("nama_penerima") or "-"
    elif kasbon_data.get("employee_kode"):
        borrower_type = "Karyawan Kantor"
        borrower_kode = kasbon_data.get("employee_kode")
        borrower_nama = kasbon_data.get("emp_nama") or kasbon_data.get("nama_penerima") or "-"
    else:
        borrower_type = "Penerima"
        borrower_kode = "-"
        borrower_nama = kasbon_data.get("nama_penerima") or "-"

    alamat_parts = [p for p in [kasbon_data.get("branch_alamat"), kasbon_data.get("branch_kota")] if p]
    contact_parts = [p for p in [kasbon_data.get("branch_telp"), kasbon_data.get("branch_hp")] if p]
    branch_dict = {
        "name": kasbon_data.get("branch_nama") or "Kantor Pusat",
    }
    if alamat_parts:
        branch_dict["address"] = ", ".join(alamat_parts)
    if contact_parts:
        branch_dict["contact"] = " / ".join(contact_parts)

    metadata = [
        {"label": "Peminjam", "value": f"{borrower_nama} ({borrower_type})"},
        {"label": "Kode Peminjam", "value": borrower_kode},
    ]
    if kasbon_data.get("jatuh_tempo"):
        metadata.append({"label": "Jatuh Tempo", "value": kasbon_data["jatuh_tempo"]})
    if kasbon_data.get("cost_center"):
        metadata.append({"label": "Cost Center", "value": kasbon_data["cost_center"]})
    if kasbon_data.get("no_ref_eksternal"):
        metadata.append({"label": "No. Referensi", "value": kasbon_data["no_ref_eksternal"]})

    return {
        "branch": branch_dict,
        "document": {
            "type": "KASBON_VOUCHER",
            "title": "Bukti Pengeluaran Kasbon",
            "number": kasbon_data["kode"],
            "date": kasbon_data["tanggal"][:10],
            "status": "POSTED" if kasbon_data.get("is_active") else "VOID",
            "metadata": metadata,
        },
        "columns": [
            {"key": "keterangan", "label": "Keterangan", "width": "auto"},
            {"key": "nominal", "label": "Jumlah Kasbon", "kind": "money", "align": "right", "width": "40mm"},
        ],
        "rows": [
            {
                "keterangan": kasbon_data.get("keterangan") or "Pinjaman Kasbon",
                "nominal": kasbon_data["nominal"]
            }
        ],
        "totals": [
            {"label": "Total Kasbon", "value": kasbon_data["nominal"], "kind": "money"},
        ],
        "total_sen": kasbon_data["nominal"],
        "notes": "Pinjaman kasbon akan dipotong secara otomatis pada pembayaran gaji berikutnya.",
        "signatures": [
            {"role": "Pemegang Kas", "name": ""},
            {"role": "Peminjam / Penerima", "name": borrower_nama if borrower_nama != "-" else ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

def _kasbon_voucher_response(rendered, audit, kode: str, disposition: str):
    import re
    safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "kasbon-voucher"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_kode}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    from fastapi.responses import Response
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

@router.get("/kasbon/{kode}/voucher-preview")
def preview_kasbon_voucher(kode: str, output_format: str = "PDF"):
    with db() as c:
        kasbon = KasbonRepository.get_voucher_data(c, kode)
        if not kasbon:
            raise HTTPException(404, "Kasbon tidak ditemukan")
        try:
            context = _kasbon_voucher_context(kasbon, generated_by="PREVIEW")
            from core.pdf_generator import render_business_document
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            return _kasbon_voucher_response(rendered, None, kode, "inline")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/kasbon/{kode}/voucher-print")
def print_kasbon_voucher(
    kode: str,
    output_format: str = "PDF",
    user: dict = Depends(get_current_user)
):
    with db() as c:
        kasbon = KasbonRepository.get_voucher_data(c, kode)
        if not kasbon:
            raise HTTPException(404, "Kasbon tidak ditemukan")
        try:
            printed_by = user.get("username", "System")
            context = _kasbon_voucher_context(kasbon, generated_by=printed_by)
            from core.pdf_generator import render_business_document
            rendered, audit = render_and_record_document(
                c,
                source_table="kasbon",
                document_type="KASBON_VOUCHER",
                document_kode=kode,
                branch_id=kasbon["branch_id"],
                printed_by=printed_by,
                output_format=output_format,
                metadata={"status": context["document"]["status"]},
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            return _kasbon_voucher_response(rendered, audit, kode, "inline")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

# ── PAYROLL DISBURSEMENT VOUCHER (BUKTI PEMBAYARAN GAJI) ──────────────────────

def _get_payroll_disbursement_lines(c, header_kode: str):
    sql = """
        SELECT l.nominal, l.keterangan, 
               l.gaji_header_kode AS target_kode, e.nama AS person_nama, e.kode AS person_kode,
               'Karyawan' AS person_role
        FROM payroll_payment_lines l
        JOIN gaji_lines gl ON gl.header_kode = l.gaji_header_kode AND gl.id = l.line_id
        JOIN employees e ON e.kode = gl.employee_kode
        WHERE l.header_kode = ? AND l.gaji_header_kode IS NOT NULL
        UNION ALL
        SELECT l.nominal, l.keterangan,
               l.upah_header_kode AS target_kode, w.nama AS person_nama, w.kode AS person_kode,
               'Tukang Lapangan' AS person_role
        FROM payroll_payment_lines l
        JOIN upah_lines ul ON ul.header_kode = l.upah_header_kode AND ul.id = l.line_id
        JOIN workers w ON w.kode = ul.worker_kode
        WHERE l.header_kode = ? AND l.upah_header_kode IS NOT NULL
        UNION ALL
        SELECT l.nominal, l.keterangan,
               l.gaji_mingguan_header_kode AS target_kode, e.nama AS person_nama, e.kode AS person_kode,
               'Karyawan Mingguan' AS person_role
        FROM payroll_payment_lines l
        JOIN gaji_mingguan_lines gml ON gml.header_kode = l.gaji_mingguan_header_kode AND gml.id = l.line_id
        JOIN employees e ON e.kode = gml.employee_kode
        WHERE l.header_kode = ? AND l.gaji_mingguan_header_kode IS NOT NULL
    """
    rows = c.execute(sql, (header_kode, header_kode, header_kode)).fetchall()
    return [dict(x) for x in rows]


def _payroll_disbursement_context(payment: dict, lines: list, generated_by: str = "") -> dict:
    from datetime import datetime, timezone
    from core.money import from_sen
    
    rows_data = []
    for line in lines:
        rows_data.append({
            "target_doc": line["target_kode"],
            "person_name": line["person_nama"] or line["person_kode"],
            "person_role": line["person_role"],
            "keterangan": line["keterangan"],
            "nominal": int(line["nominal"])
        })

    total_nominal = int(payment["nominal_total"])
    return {
        "branch": {
            "name": payment.get("branch_nama", "Kantor Pusat"),
        },
        "document": {
            "type": "PAYROLL_DISBURSEMENT_SLIP",
            "title": "Bukti Pencairan Payroll",
            "subtitle": "Payroll Disbursement Voucher",
            "number": payment["kode"],
            "date": payment["tanggal"][:10],
            "status": payment["status"],
            "metadata": [
                {"label": "Sumber Dana", "value": payment.get("sumber_dana_nama", "-")},
                {"label": "Penerima Transfer", "value": payment.get("penerima_transfer_nama") or "Kolektif / Masing-masing"},
                {"label": "Referensi / Jurnal", "value": f'{payment.get("no_ref_eksternal") or "-"} / {payment.get("journal_kode") or "-"}'},
                {"label": "Status Pencairan", "value": payment.get("status_pencairan") or "-"}
            ]
        },
        "columns": [
            {"key": "target_doc", "label": "Dokumen", "width": "35mm"},
            {"key": "person_name", "label": "Nama Personel", "width": "auto"},
            {"key": "keterangan", "label": "Keterangan", "width": "auto"},
            {"key": "nominal", "label": "Nominal", "kind": "money", "align": "right", "width": "35mm"}
        ],
        "rows": rows_data,
        "totals": [
            {"label": "Total Pencairan", "value": total_nominal, "kind": "money"}
        ],
        "total_sen": total_nominal,
        "notes": payment.get("keterangan") or "Pembayaran gaji/upah",
        "signatures": [
            {"role": "Disiapkan", "name": ""},
            {"role": "Diperiksa", "name": ""},
            {"role": "Disetujui", "name": ""},
            {"role": "Penerima", "name": payment.get("penerima_transfer_nama") or ""}
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

def _payroll_disbursement_response(rendered, audit, kode: str, disposition: str):
    import re
    safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payroll-disbursement"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_kode}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    from fastapi.responses import Response
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

@router.get("/payments/{kode}/disbursement-preview")
def preview_payroll_disbursement(kode: str, output_format: str = "PDF"):
    from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
    from core.settings import get_current_branch_id
    with db() as c:
        branch_id = get_current_branch_id(c)
        payment = PayrollPaymentRepository.get_payment(c, kode, branch_id)
        if not payment:
            raise HTTPException(404, "Dokumen pembayaran tidak ditemukan")
        try:
            lines = _get_payroll_disbursement_lines(c, kode)
            context = _payroll_disbursement_context(payment, lines, generated_by="PREVIEW")
            from core.pdf_generator import render_business_document
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            return _payroll_disbursement_response(rendered, None, kode, "inline")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/payments/{kode}/disbursement-print")
def print_payroll_disbursement(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
    from core.settings import get_current_branch_id
    with db() as c:
        branch_id = get_current_branch_id(c)
        payment = PayrollPaymentRepository.get_payment(c, kode, branch_id)
        if not payment:
            raise HTTPException(404, "Dokumen pembayaran tidak ditemukan")
        if str(payment.get("status") or "").strip().upper() == "DRAFT":
            raise HTTPException(409, "Dokumen pencairan payroll masih berstatus DRAFT dan tidak dapat dicetak resmi.")
        try:
            lines = _get_payroll_disbursement_lines(c, kode)
            printed_by = user["username"]
            context = _payroll_disbursement_context(payment, lines, generated_by=printed_by)
            from core.pdf_generator import render_business_document
            rendered, audit = render_and_record_document(
                c,
                source_table="payment_out_header",
                document_type="PAYROLL_DISBURSEMENT_SLIP",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=printed_by,
                output_format=output_format,
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            return _payroll_disbursement_response(rendered, audit, kode, "inline")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")
