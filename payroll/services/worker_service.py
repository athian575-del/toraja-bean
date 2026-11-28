from payroll.repositories.worker_repo import WorkerRepository
from payroll.core.validation import validate_nik, validate_ptkp_for_entity
from fastapi import HTTPException

class WorkerService:
    @staticmethod
    def get_workers(c, keahlian: str = None, active_only: int = 1):
        return WorkerRepository.get_all(c, keahlian, active_only)

    @staticmethod
    def get_keahlian_list(c):
        return WorkerRepository.get_keahlian_list(c)

    @staticmethod
    def get_worker(c, kode: str):
        return WorkerRepository.get_by_kode(c, kode)

    @staticmethod
    def post_worker(c, b, actor: str = "system"):
        validate_nik(b.no_ktp, "NIK Tukang")
        b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
        return WorkerRepository.create(c, b, actor=actor)

    @staticmethod
    def put_worker(c, kode: str, b, actor: str = "system"):
        validate_nik(b.no_ktp, "NIK Tukang")
        b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
        return WorkerRepository.update(c, kode, b, actor=actor)

    @staticmethod
    def update_worker_foto(c, kode: str, foto_path: str):
        return WorkerRepository.update_foto(c, kode, foto_path)

    @staticmethod
    def deactivate_worker(c, kode: str, actor: str = "system"):
        # Ada logika bisnis pengecekan sebelum "hapus"
        worker = WorkerRepository.get_by_kode(c, kode)
        if WorkerRepository.is_active_mandor(c, worker['kode']):
            raise HTTPException(400, "Tukang masih aktif sebagai Mandor. Pindahkan mandor grup sebelum menonaktifkan.")
        return WorkerRepository.deactivate(c, kode, actor=actor)

    @staticmethod
    def reactivate_worker(c, kode: str, actor: str = "system"):
        return WorkerRepository.reactivate(c, kode, actor=actor)
