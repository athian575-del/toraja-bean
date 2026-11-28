"""Single-source runtime port configuration loader."""

import json
import os

from core.database.app_paths import BASE_DIR, EXEC_DIR

_DEFAULT_BACKEND_HOST = "127.0.0.1"
_DEFAULT_BACKEND_PORT = 8000
_DEFAULT_FRONTEND_PORT = 5173


def _ports_config_path() -> str:
    ext_path = os.path.join(EXEC_DIR, "config", "ports.json")
    if os.path.exists(ext_path):
        return ext_path
    return os.path.join(BASE_DIR, "config", "ports.json")


def _parse_port(value: object, fallback: int) -> int:
    try:
        port = int(value)
        if 1 <= port <= 65535:
            return port
    except (TypeError, ValueError):
        pass
    return fallback


def load_ports() -> dict:
    """Load backend/frontend ports from config/ports.json with optional env overrides."""
    data = {}
    path = _ports_config_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    data = loaded
        except Exception:
            data = {}

    backend_host = str(data.get("backend_host") or _DEFAULT_BACKEND_HOST).strip() or _DEFAULT_BACKEND_HOST
    backend_port = _parse_port(data.get("backend_port"), _DEFAULT_BACKEND_PORT)
    frontend_port = _parse_port(data.get("frontend_port"), _DEFAULT_FRONTEND_PORT)

    env_backend = os.getenv("COFFEE_BACKEND_PORT") or os.getenv("APP_PORT")
    env_frontend = os.getenv("COFFEE_FRONTEND_PORT") or os.getenv("VITE_PORT")
    if env_backend:
        backend_port = _parse_port(env_backend, backend_port)
    if env_frontend:
        frontend_port = _parse_port(env_frontend, frontend_port)

    return {
        "backend_host": backend_host,
        "backend_port": backend_port,
        "frontend_port": frontend_port,
    }


_PORTS = load_ports()
BACKEND_HOST: str = _PORTS["backend_host"]
BACKEND_PORT: int = _PORTS["backend_port"]
FRONTEND_PORT: int = _PORTS["frontend_port"]
