from fastapi import APIRouter, Request, status

router = APIRouter(prefix="/api/health", tags=["Health"])

@router.get("/live", status_code=status.HTTP_200_OK)
def get_live():
    """
    Liveness probe.
    Hanya menjawab apakah proses masih bernapas (alive).
    Tidak mengecek database atau antrean.
    """
    return {"status": "alive"}

@router.get("/ready")
def get_ready(request: Request):
    """
    Readiness probe.
    Menjawab apakah server siap menerima request bisnis.
    Mengecek lifecycle (RUNNING) melalui HealthService.
    """
    ctx = request.app.state.ctx
    ready_status = ctx.health.get_ready_status()
    
    if ready_status.get("ready"):
        return ready_status
    else:
        # Jika belum ready (misal: DATABASE_CONNECTING, atau STARTUP_FAILED), return 503
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
            detail=ready_status
        )

@router.get("/version", status_code=status.HTTP_200_OK)
def get_version(request: Request):
    """
    Mengembalikan versi metadata aplikasi (RC24-v2, dll).
    """
    ctx = request.app.state.ctx
    return ctx.health.get_version_info()
