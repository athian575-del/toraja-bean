"""Regression tests for Target 2: Saldo Awal 2B-2 (locked status on GET) & 2B-5 (empty/duplicate batch guards)."""

from decimal import Decimal

import pytest
from fastapi import HTTPException

import core.db_adapter as db_adapter
from core.db_adapter import db, invalidate_schema_cache
from routes import saldo_awal_api
from routes.saldo_awal_api import SaldoAwalBatchBody, SaldoAwalItem

OWNER_USER = {"id": 99, "username": "owner1", "role": "owner"}


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "target2_saldo_awal.db"
    monkeypatch.setattr(db_adapter, "_get_active_db_path", lambda: str(db_file))
    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10001, 'PST', 'Kantor Pusat', 1)"
        )
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10001')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('head_branch_id', '10001')")
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (99, 'owner1', 'Owner Satu', 'owner', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (1, 'AST', 'Aset', 'BS', 'D')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (3, 'EQT', 'Ekuitas', 'BS', 'K')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('1-1001', 'Kas Besar', 1, 1, 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('3-1001', 'Modal Disetor', 3, 1, 1, 10001)"
        )

    yield str(db_file)
    invalidate_schema_cache()


def test_2b2_get_saldo_awal_returns_locked_metadata(isolated_db):
    res_open = saldo_awal_api.get_saldo_awal(periode="2026")
    assert res_open["periode"] == "2026"
    assert res_open["locked"] is False
    assert res_open["data"] == []

    saldo_awal_api.post_saldo_awal(
        SaldoAwalBatchBody(
            periode="2026",
            items=[
                SaldoAwalItem(coa_kode="1-1001", debit=Decimal("100000"), kredit=Decimal("0")),
                SaldoAwalItem(coa_kode="3-1001", debit=Decimal("0"), kredit=Decimal("100000")),
            ],
        ),
        idempotency_key=None,
        user=OWNER_USER,
    )
    saldo_awal_api.lock_saldo_awal(periode="2026", idempotency_key=None, user=OWNER_USER)

    res_locked = saldo_awal_api.get_saldo_awal(periode="2026")
    assert res_locked["locked"] is True
    assert len(res_locked["data"]) == 2
    assert res_locked["items"] == res_locked["data"]

    # Tahun lain tetap unlocked
    res_2027 = saldo_awal_api.get_saldo_awal(periode="2027")
    assert res_2027["locked"] is False


def test_2b5_rejects_empty_items_and_duplicate_coa_kode(isolated_db):
    with pytest.raises(HTTPException) as exc_empty:
        saldo_awal_api.post_saldo_awal(
            SaldoAwalBatchBody(periode="2026", items=[]),
            idempotency_key=None,
            user=OWNER_USER,
        )
    assert exc_empty.value.status_code == 400
    assert "kosong" in str(exc_empty.value.detail).lower()

    with pytest.raises(HTTPException) as exc_dup:
        saldo_awal_api.post_saldo_awal(
            SaldoAwalBatchBody(
                periode="2026",
                items=[
                    SaldoAwalItem(coa_kode="1-1001", debit=Decimal("50000"), kredit=Decimal("0")),
                    SaldoAwalItem(coa_kode="1-1001", debit=Decimal("50000"), kredit=Decimal("0")),
                    SaldoAwalItem(coa_kode="3-1001", debit=Decimal("0"), kredit=Decimal("100000")),
                ],
            ),
            idempotency_key=None,
            user=OWNER_USER,
        )
    assert exc_dup.value.status_code == 400
    assert "duplikasi" in str(exc_dup.value.detail).lower()
