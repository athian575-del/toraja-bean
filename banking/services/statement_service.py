from core import db
from core.exceptions import OptimisticLockConflict
from banking.repositories.statement_repo import get_statement_by_id, update_statement_fields
from banking.models import StatementUpdateBody, SplitBody


# A bank statement is external evidence.  Only its controlled bank-native
# display name may be amended while it remains un-reconciled.
EDITABLE_STATEMENT_FIELDS = frozenset({'nama_pihak'})


def update_statement(stmt_index_id: str, b: StatementUpdateBody):
    with db() as c:
        statement = get_statement_by_id(c, stmt_index_id)
        if not statement:
            raise ValueError('Transaksi tidak ditemukan')
        if statement['status'] == 'POSTED':
            raise ValueError('Tidak bisa edit transaksi yang sudah ditautkan')
        if statement['version'] != b.version:
            raise OptimisticLockConflict(
                'Data telah diubah oleh pengguna lain. Silakan muat ulang halaman (Conflict).'
            )

        fields = b.model_dump(exclude_unset=True, exclude={'version'})
        forbidden = set(fields) - EDITABLE_STATEMENT_FIELDS
        if forbidden:
            raise ValueError(
                'Field bank statement tidak boleh diubah melalui endpoint review: '
                + ', '.join(sorted(forbidden))
            )
        if not fields:
            return

        updates = ['version = version + 1']
        params = []
        for key, value in fields.items():
            updates.append(f'{key}=?')
            params.append(value)

        old_data = get_statement_by_id(c, stmt_index_id)
        if not update_statement_fields(c, stmt_index_id, updates, params, b.version):
            raise OptimisticLockConflict(
                'Data telah diubah oleh pengguna lain. Silakan muat ulang halaman (Conflict).'
            )
        new_data = get_statement_by_id(c, stmt_index_id)
        from core.audit_service import write_audit
        write_audit(c, 'bank_statements', stmt_index_id, 'UPDATE', old_data, new_data)


def split_statement(stmt_index_id: str, b: SplitBody):
    raise ValueError('Split jurnal tidak diizinkan dari staging bank. Buat jurnal melalui modul Jurnal.')


def clear_split(stmt_index_id: str, expected_version: int):
    raise ValueError('Split jurnal tidak diizinkan dari staging bank. Buat jurnal melalui modul Jurnal.')
