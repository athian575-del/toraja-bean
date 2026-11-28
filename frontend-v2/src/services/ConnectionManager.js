import { EventBus, EVENTS } from './EventBus';

/**
 * ConnectionManager.js
 * Independent Service for network and health state management.
 */

export const CONNECTION_STATE = {
  OFFLINE: 'OFFLINE',
  CONNECTING: 'CONNECTING',
  ONLINE: 'ONLINE',
  READY: 'READY',
  DEGRADED: 'DEGRADED'
};

class ConnectionManagerService {
  constructor() {
    this.state = CONNECTION_STATE.OFFLINE;
    this.intervalId = null;
    this.pollingIntervalMs = 5000;
  }

  /**
   * Start the health polling mechanism
   */
  start() {
    if (this.intervalId) return;
    this.checkHealth(); // Check immediately
    this.intervalId = setInterval(() => this.checkHealth(), this.pollingIntervalMs);
  }

  /**
   * Stop polling
   */
  stop() {
    if (this.intervalId) {
      clearInterval(this.intervalId);
      this.intervalId = null;
    }
  }

  /**
   * Poll backend health endpoints
   */
  async checkHealth() {
    if (this.state === CONNECTION_STATE.OFFLINE) {
      this._changeState(CONNECTION_STATE.CONNECTING);
    }

    try {
      // First check liveness
      const liveRes = await fetch('/api/health/live', { method: 'GET', cache: 'no-store' });
      if (!liveRes.ok) throw new Error('Live check failed');

      // Then check readiness
      const readyRes = await fetch('/api/health/ready', { method: 'GET', cache: 'no-store' });
      if (readyRes.ok) {
        this._changeState(CONNECTION_STATE.READY);
      } else {
        // Backend is up but not ready (e.g., STARTING, DATABASE_CONNECTING)
        this._changeState(CONNECTION_STATE.ONLINE);
      }
    } catch (err) {
      this._changeState(CONNECTION_STATE.OFFLINE, err.message);
    }
  }

  /**
   * Change state and emit events if changed
   */
  _changeState(newState, reason = '') {
    if (this.state === newState) return;

    this.state = newState;
    
    if (newState === CONNECTION_STATE.READY) {
      EventBus.emit(EVENTS.CONNECTION_READY, { state: newState, timestamp: Date.now() });
    } else if (newState === CONNECTION_STATE.OFFLINE) {
      EventBus.emit(EVENTS.CONNECTION_LOST, { state: newState, reason });
    }
  }
}

export const ConnectionManager = new ConnectionManagerService();
