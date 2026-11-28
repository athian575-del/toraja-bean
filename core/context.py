import os
import time
import threading
import logging
from enum import Enum
from dataclasses import dataclass, field
from core.version import DISPLAY_VERSION, DBV, APP_NAME

class LifecycleTransitionError(Exception):
    pass

class LifecycleState(Enum):
    STARTING = "STARTING"
    CONFIG_LOADING = "CONFIG_LOADING"
    DATABASE_CONNECTING = "DATABASE_CONNECTING"
    DATABASE_READY = "DATABASE_READY"
    READY = "READY"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    
    # Specific Failure States
    CONFIG_FAILED = "CONFIG_FAILED"
    DATABASE_FAILED = "DATABASE_FAILED"
    PORT_FAILED = "PORT_FAILED"
    STARTUP_FAILED = "STARTUP_FAILED"

class LifecycleManager:
    def __init__(self):
        self._current_state = LifecycleState.STARTING
        self._lock = threading.Lock()
        self._logger = logging.getLogger("LifecycleManager")
        self._logger.info(f"Transition: -> {self._current_state.name}")
        
    @property
    def current_state(self) -> LifecycleState:
        with self._lock:
            return self._current_state
        
    def _transition(self, expected_from: list, to_state: LifecycleState):
        with self._lock:
            if self._current_state not in expected_from:
                self._logger.error(f"Illegal transition attempted: {self._current_state.name} -> {to_state.name}")
                raise LifecycleTransitionError(f"Illegal transition from {self._current_state.name} to {to_state.name}")
            self._logger.info(f"Transition: {self._current_state.name} -> {to_state.name}")
            self._current_state = to_state

    # Valid Transitions
    def set_config_loading(self):
        self._transition([LifecycleState.STARTING], LifecycleState.CONFIG_LOADING)
        
    def set_database_connecting(self):
        self._transition([LifecycleState.CONFIG_LOADING], LifecycleState.DATABASE_CONNECTING)
        
    def set_database_ready(self):
        self._transition([LifecycleState.DATABASE_CONNECTING], LifecycleState.DATABASE_READY)
        
    def set_ready(self):
        self._transition([LifecycleState.DATABASE_READY], LifecycleState.READY)
        
    def set_running(self):
        self._transition([LifecycleState.READY], LifecycleState.RUNNING)
        
    def set_stopping(self):
        self._current_state = LifecycleState.STOPPING
        
    def set_stopped(self):
        self._transition([LifecycleState.STOPPING], LifecycleState.STOPPED)

    # Failures can happen from almost anywhere
    def set_config_failed(self):
        with self._lock:
            self._logger.error(f"Failure Transition: {self._current_state.name} -> {LifecycleState.CONFIG_FAILED.name}")
            self._current_state = LifecycleState.CONFIG_FAILED
        
    def set_database_failed(self):
        with self._lock:
            self._logger.error(f"Failure Transition: {self._current_state.name} -> {LifecycleState.DATABASE_FAILED.name}")
            self._current_state = LifecycleState.DATABASE_FAILED
        
    def set_port_failed(self):
        with self._lock:
            self._logger.error(f"Failure Transition: {self._current_state.name} -> {LifecycleState.PORT_FAILED.name}")
            self._current_state = LifecycleState.PORT_FAILED
        
    def set_startup_failed(self):
        with self._lock:
            self._logger.error(f"Failure Transition: {self._current_state.name} -> {LifecycleState.STARTUP_FAILED.name}")
            self._current_state = LifecycleState.STARTUP_FAILED

@dataclass
class RuntimeInfo:
    start_time: float = field(default_factory=time.time)
    pid: int = field(default_factory=os.getpid)
    
    @property
    def uptime_seconds(self) -> int:
        return int(time.time() - self.start_time)

@dataclass
class VersionInfo:
    app_name: str = APP_NAME
    version: str = DISPLAY_VERSION
    db_version: str = DBV

class HealthService:
    def __init__(self, ctx: 'ApplicationContext'):
        self.ctx = ctx
        
    def get_live_status(self) -> dict:
        return {"status": "alive"}
        
    def get_ready_status(self) -> dict:
        state = self.ctx.lifecycle.current_state
        is_ready = state == LifecycleState.RUNNING
        return {
            "ready": is_ready,
            "state": state.name,
            "uptime_seconds": self.ctx.runtime.uptime_seconds
        }
        
    def get_version_info(self) -> dict:
        return {
            "app_name": self.ctx.version.app_name,
            "version": self.ctx.version.version,
            "db_version": self.ctx.version.db_version
        }

class ApplicationContext:
    def __init__(self):
        self.lifecycle = LifecycleManager()
        self.runtime = RuntimeInfo()
        self.version = VersionInfo()
        self.health = HealthService(self)
        
        # Extensibility placeholders
        self.config = {}
        self.services = {}
