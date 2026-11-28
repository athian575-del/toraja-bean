"""Persistence queries for the payroll payment lifecycle (DBV-76)."""

from payroll.utils.response_helpers import row, rows


class PayrollPaymentRepository:
    @staticmethod
    def get_source(c, kode):
        return row(c.execute("SELECT * FROM sumber_dana WHERE kode=?", (kode,)).fetchone())

    @staticmethod
    def sync_kas_source(c, kas_coa: str, head_branch_id: int, actor: str = 'system'):
        """Sinkronisasi SD-KAS agar selalu mengikuti settings.akun_kas (CASH)."""
        if not head_branch_id or int(head_branch_id) <= 0:
            return None
        kas_coa = (kas_coa or '').strip()
        existing = PayrollPaymentRepository.get_source(c, 'SD-KAS')
        if not kas_coa:
            if existing and existing['is_active']:
                c.execute(
                    "UPDATE sumber_dana SET is_active=0, updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode='SD-KAS'",
                    (actor,),
                )
            return PayrollPaymentRepository.get_source(c, 'SD-KAS')

        if not existing:
            c.execute("""
                INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
                VALUES ('SD-KAS', 'Kas Operasional', 'CASH', ?, NULL, 1, ?, ?)
            """, (kas_coa, head_branch_id, actor))
        elif (
            existing['coa_kode'] != kas_coa
            or existing['jenis'] != 'CASH'
            or existing['bank_account_kode'] is not None
            or int(existing['is_active'] or 0) != 1
            or int(existing['branch_id'] or 0) != int(head_branch_id)
        ):
            c.execute("""
                UPDATE sumber_dana
                SET jenis='CASH', coa_kode=?, bank_account_kode=NULL, is_active=1,
                    branch_id=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
                WHERE kode='SD-KAS'
            """, (kas_coa, head_branch_id, actor))
        return PayrollPaymentRepository.get_source(c, 'SD-KAS')

    @staticmethod
    def sync_bank_source(
        c,
        bank_kode: str,
        bank_nama: str,
        no_rekening: str,
        coa_kode: str,
        is_active: int,
        head_branch_id: int,
        actor: str = 'system',
    ):
        """Sinkronisasi sumber_dana SD-{bank_kode} dan status aktif dengan master bank_accounts."""
        if not head_branch_id or int(head_branch_id) <= 0:
            return None
        sd_kode = f"SD-{bank_kode}"
        sd_nama = f"{bank_nama} - {no_rekening}"
        active_flag = 1 if int(is_active or 0) == 1 else 0
        existing = PayrollPaymentRepository.get_source(c, sd_kode)
        if not existing:
            if active_flag == 1:
                c.execute("""
                    INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
                    VALUES (?, ?, 'BANK', ?, ?, 1, ?, ?)
                """, (sd_kode, sd_nama, coa_kode, bank_kode, head_branch_id, actor))
        else:
            c.execute("""
                UPDATE sumber_dana
                SET nama=?, jenis='BANK', coa_kode=?, bank_account_kode=?, is_active=?,
                    branch_id=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
                WHERE kode=?
            """, (sd_nama, coa_kode, bank_kode, active_flag, head_branch_id, actor, sd_kode))

        # Pastikan sumber dana lain yang terikat ke bank ini tidak tetap aktif saat bank dinonaktifkan
        # atau menyimpan coa_kode yang usang setelah update master rekening bank.
        if active_flag == 0:
            c.execute("""
                UPDATE sumber_dana
                SET is_active=0, updated_at=CURRENT_TIMESTAMP, updated_by=?
                WHERE bank_account_kode=? AND is_active=1
            """, (actor, bank_kode))
        else:
            c.execute("""
                UPDATE sumber_dana
                SET coa_kode=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
                WHERE bank_account_kode=? AND kode<>? AND coa_kode<>?
            """, (coa_kode, actor, bank_kode, sd_kode, coa_kode))
        return PayrollPaymentRepository.get_source(c, sd_kode)

    @staticmethod
    def ensure_corporate_sources(c, head_branch_id):
        """Auto-provision corporate payment sources from active settings and bank_accounts."""
        if not head_branch_id or int(head_branch_id) <= 0:
            return
        # 1. Kas Operasional (CASH) dari settings.akun_kas (kosong di Fresh DB -> tidak membuat SD-KAS)
        kas_setting = c.execute("SELECT value FROM settings WHERE key='akun_kas'").fetchone()
        kas_coa = (kas_setting['value'] if kas_setting else '').strip()
        if kas_coa:
            c.execute("""
                INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
                VALUES ('SD-KAS', 'Kas Operasional', 'CASH', ?, NULL, 1, ?, 'system')
                ON CONFLICT(kode) DO NOTHING
            """, (kas_coa, head_branch_id))

        # 2. Rekening Bank (BANK) dari master bank_accounts aktif
        banks = c.execute("SELECT kode, bank_nama, no_rekening, coa_kode FROM bank_accounts WHERE is_active=1").fetchall()
        for b in banks:
            sd_kode = f"SD-{b['kode']}"
            sd_nama = f"{b['bank_nama']} - {b['no_rekening']}"
            c.execute("""
                INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
                VALUES (?, ?, 'BANK', ?, ?, 1, ?, 'system')
                ON CONFLICT(kode) DO NOTHING
            """, (sd_kode, sd_nama, b['coa_kode'], b['kode'], head_branch_id))

    @staticmethod
    def list_sources(c, branch_id, head_branch_id, include_inactive: bool = False):
        PayrollPaymentRepository.ensure_corporate_sources(c, head_branch_id)
        active_sql = "" if include_inactive else " AND is_active=1"
        return rows(c.execute(
            f"SELECT * FROM sumber_dana WHERE branch_id IN (?,?){active_sql} ORDER BY is_active DESC, nama",
            (branch_id, head_branch_id),
        ).fetchall())

    @staticmethod
    def _penerima_expr():
        return """
            COALESCE(
                w.nama,
                e.nama,
                CASE 
                    WHEN (
                        SELECT COUNT(DISTINCT coalesce(gml.employee_kode, gl.employee_kode, ul.worker_kode))
                        FROM payroll_payment_lines l_sub
                        LEFT JOIN gaji_mingguan_lines gml ON gml.header_kode = l_sub.gaji_mingguan_header_kode AND gml.id = l_sub.line_id
                        LEFT JOIN gaji_lines gl ON gl.header_kode = l_sub.gaji_header_kode AND gl.id = l_sub.line_id
                        LEFT JOIN upah_lines ul ON ul.header_kode = l_sub.upah_header_kode AND ul.id = l_sub.line_id
                        WHERE l_sub.header_kode = p.kode
                    ) = 1 THEN (
                        SELECT coalesce(e2.nama, w2.nama)
                        FROM payroll_payment_lines l_sub2
                        LEFT JOIN gaji_mingguan_lines gml2 ON gml2.header_kode = l_sub2.gaji_mingguan_header_kode AND gml2.id = l_sub2.line_id
                        LEFT JOIN gaji_lines gl2 ON gl2.header_kode = l_sub2.gaji_header_kode AND gl2.id = l_sub2.line_id
                        LEFT JOIN upah_lines ul2 ON ul2.header_kode = l_sub2.upah_header_kode AND ul2.id = l_sub2.line_id
                        LEFT JOIN employees e2 ON e2.kode = coalesce(gml2.employee_kode, gl2.employee_kode)
                        LEFT JOIN workers w2 ON w2.kode = ul2.worker_kode
                        WHERE l_sub2.header_kode = p.kode
                        LIMIT 1
                    )
                    ELSE NULL
                END
            )
        """

    @staticmethod
    def get_payment(c, kode, branch_id):
        penerima_sql = PayrollPaymentRepository._penerima_expr()
        return row(c.execute(
            f"SELECT p.*, s.nama AS sumber_dana_nama, s.jenis AS sumber_dana_jenis, "
            f"{penerima_sql} AS penerima_transfer_nama "
            f"FROM payment_out_header p "
            f"LEFT JOIN sumber_dana s ON s.kode=p.sumber_dana_kode "
            f"LEFT JOIN workers w ON w.kode=p.worker_kode "
            f"LEFT JOIN employees e ON e.kode=p.employee_kode "
            f"WHERE p.kode=? AND p.branch_id=?", (kode, branch_id)
        ).fetchone())

    @staticmethod
    def list_payments(c, branch_id, limit: int = 500, offset: int = 0):
        penerima_sql = PayrollPaymentRepository._penerima_expr()
        return rows(c.execute(
            f"SELECT p.*, s.nama AS sumber_dana_nama, s.jenis AS sumber_dana_jenis, "
            f"{penerima_sql} AS penerima_transfer_nama FROM payment_out_header p "
            f"LEFT JOIN sumber_dana s ON s.kode=p.sumber_dana_kode "
            f"LEFT JOIN workers w ON w.kode=p.worker_kode "
            f"LEFT JOIN employees e ON e.kode=p.employee_kode "
            f"WHERE p.branch_id=? AND EXISTS (SELECT 1 FROM payroll_payment_lines l WHERE l.header_kode=p.kode) "
            f"ORDER BY p.tanggal DESC, p.created_at DESC LIMIT ? OFFSET ?", (branch_id, limit, offset)
        ).fetchall())

    @staticmethod
    def get_lines(c, header_kode):
        return rows(c.execute("SELECT * FROM payroll_payment_lines WHERE header_kode=? ORDER BY id", (header_kode,)).fetchall())

    @staticmethod
    def posted_allocation_sen(c, target_column, header_kode, line_id):
        sql = f"""
            SELECT COALESCE(SUM(l.nominal),0) AS nominal
            FROM payroll_payment_lines l
            JOIN payment_out_header h ON h.kode=l.header_kode
            WHERE l.{target_column}=? AND l.line_id=? AND h.status='POSTED'
        """
        return int(c.execute(sql, (header_kode, line_id)).fetchone()["nominal"] or 0)

    @staticmethod
    def draft_allocation_sen(c, target_column, header_kode, line_id):
        sql = f"""
            SELECT COALESCE(SUM(l.nominal),0) AS nominal
            FROM payroll_payment_lines l
            JOIN payment_out_header h ON h.kode=l.header_kode
            WHERE l.{target_column}=? AND l.line_id=? AND h.status='DRAFT'
        """
        return int(c.execute(sql, (header_kode, line_id)).fetchone()["nominal"] or 0)

    @staticmethod
    def get_active_payment_draft_kode(c, target_column, header_kode):
        """Mencari kode payment draft aktif yang mengalokasikan slip payroll ini."""
        sql = f"""
            SELECT h.kode FROM payroll_payment_lines l
            JOIN payment_out_header h ON h.kode=l.header_kode
            WHERE l.{target_column}=? AND h.status='DRAFT' LIMIT 1
        """
        row_res = c.execute(sql, (header_kode,)).fetchone()
        return row_res['kode'] if row_res else None

    @staticmethod
    def has_posted_payment(c, target_column, header_kode):
        # 1. Cek apakah ada Payment Draft aktif yang mengalokasikan slip payroll ini (Sunken Flaw F13)
        draft_kode = PayrollPaymentRepository.get_active_payment_draft_kode(c, target_column, header_kode)
        if draft_kode:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=409,
                detail=f"Dokumen payroll tidak dapat di-void karena sedang dialokasikan dalam Draf Pembayaran '{draft_kode}'. Batalkan atau sesuaikan draf pembayaran terlebih dahulu."
            )

        # 2. Cek apakah ada Payment Posted
        sql = f"""
            SELECT 1 FROM payroll_payment_lines l
            JOIN payment_out_header h ON h.kode=l.header_kode
            WHERE l.{target_column}=? AND h.status='POSTED' LIMIT 1
        """
        return c.execute(sql, (header_kode,)).fetchone() is not None

    @staticmethod
    def posted_header_allocation_sen(c, target_column, header_kode):
        """[PAY-13] Total sen yang sudah dibayar (POSTED) untuk SELURUH baris
        milik satu header payroll. Digunakan untuk kalkulasi Paid vs Partial.
        """
        sql = f"""
            SELECT COALESCE(SUM(l.nominal), 0) AS nominal
            FROM payroll_payment_lines l
            JOIN payment_out_header h ON h.kode=l.header_kode
            WHERE l.{target_column}=? AND h.status='POSTED'
        """
        return int(c.execute(sql, (header_kode,)).fetchone()["nominal"] or 0)
