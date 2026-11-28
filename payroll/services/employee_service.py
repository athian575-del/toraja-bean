# [AI CONTEXT] ACTIVE DATABASE TABLES: employees
from payroll.repositories.employee_repo import EmployeeRepository
from payroll.core.validation import validate_nik, validate_ptkp_for_entity
from fastapi import HTTPException

class EmployeeService:
    @staticmethod
    def get_employees(c, active_only: int = 1):
        return EmployeeRepository.get_all(c, active_only)

    @staticmethod
    def post_employee(c, b, actor: str = "system"):
        validate_nik(b.no_ktp, "NIK Karyawan")
        b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
        return EmployeeRepository.create(c, b, actor=actor)

    @staticmethod
    def put_employee(c, kode: str, b, actor: str = "system"):
        validate_nik(b.no_ktp, "NIK Karyawan")
        b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
        return EmployeeRepository.update(c, kode, b, actor=actor)

    @staticmethod
    def update_employee_foto(c, kode: str, foto_path: str):
        row = c.execute("SELECT kode, is_active FROM employees WHERE kode=?", (kode,)).fetchone()
        if not row:
            raise HTTPException(404, f"Karyawan dengan kode {kode} tidak ditemukan")
        if not row['is_active']:
            raise HTTPException(400, f"Karyawan {kode} sudah dinonaktifkan")
            
        EmployeeRepository.update_foto(c, kode, foto_path)
        return {"ok": True}

    @staticmethod
    def deactivate_employee(c, kode: str, actor: str = "system"):
        return EmployeeRepository.deactivate(c, kode, actor=actor)

    @staticmethod
    def reactivate_employee(c, kode: str, actor: str = "system"):
        return EmployeeRepository.reactivate(c, kode, actor=actor)
