from fastapi import HTTPException

def validate_nik(nik: str, label: str = "NIK"):
    s = str(nik or "").strip()
    if not s:
        return
    if len(s) != 16 or not s.isdigit():
        raise HTTPException(400, f"{label} harus 16 digit angka.")


def validate_ptkp_for_entity(c, status_ptkp: str | None) -> str | None:
    """
    Validasi status PTKP berbasis status pemotong PPh 21 entitas:
    - Pemotong (status_pemotong_pph21 == '1'): status_ptkp wajib diisi & aktif di tax_ptkp.
    - Non-Pemotong (status_pemotong_pph21 == '0'): status_ptkp boleh kosong/None; jika diisi tetap dicek ke tax_ptkp.
    """
    from core.settings import is_pph21_withholder

    clean_ptkp = (status_ptkp or "").strip() or None
    if is_pph21_withholder(c) and not clean_ptkp:
        raise HTTPException(400, "Status PTKP wajib diisi karena perusahaan berstatus Pemotong PPh 21.")
    if clean_ptkp:
        exists = c.execute(
            "SELECT 1 FROM tax_ptkp WHERE kode = :kode AND is_active = 1",
            {"kode": clean_ptkp},
        ).fetchone()
        if not exists:
            raise HTTPException(400, f"Status PTKP '{clean_ptkp}' tidak ditemukan atau tidak aktif.")
    return clean_ptkp


def parse_json_list_setting(c, key: str, label: str) -> tuple[list[str] | None, str | None]:
    """
    Parse konfigurasi list JSON dari tabel settings tanpa silent fallback.
    Mengembalikan (daftar_komponen, pesan_error).
    """
    import json
    from core.settings import get_setting

    raw = get_setting(c, key, None)
    if raw is None or not str(raw).strip():
        return None, f"Konfigurasi '{label}' ({key}) belum diisi. Lengkapi di Pengaturan → Dasar Pajak terlebih dahulu."
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return None, f"Konfigurasi '{label}' ({key}) tidak valid (bukan JSON array). Perbaiki di Pengaturan → Dasar Pajak."
    if not isinstance(parsed, list):
        return None, f"Konfigurasi '{label}' ({key}) harus berupa daftar komponen (JSON array)."
    cleaned = [str(item).strip() for item in parsed if str(item).strip()]
    if not cleaned:
        return None, f"Konfigurasi '{label}' ({key}) kosong. Pilih minimal 1 komponen di Pengaturan → Dasar Pajak."
    return cleaned, None
