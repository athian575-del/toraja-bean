import { QueueRepository } from './QueueRepository';
import { QueueManager, QUEUE_STATUS } from './QueueManager';
import { EventBus, EVENTS } from './EventBus';
import { CONNECTION_STATE } from './ConnectionManager';

/**
 * SyncEngine.js
 * Processes queued items when the connection is READY.
 */

const MAX_RETRIES = 5;
const BASE_BACKOFF_MS = 2000;

class SyncEngineService {
  constructor() {
    this.isSyncing = false;
    this.connectionState = CONNECTION_STATE.OFFLINE;

    // Listen to connection state changes
    EventBus.on(EVENTS.CONNECTION_READY, this.handleConnectionReady.bind(this));
    EventBus.on(EVENTS.CONNECTION_LOST, this.handleConnectionLost.bind(this));
    EventBus.on(EVENTS.QUEUE_CREATED, this.handleQueueCreated.bind(this));
  }

  start() {
    // Initial start, in case connection is already ready
    console.log('[SyncEngine] Started');
  }

  handleConnectionReady({ state }) {
    this.connectionState = state;
    if (!this.isSyncing) {
      this.processQueue();
    }
  }

  handleConnectionLost({ state }) {
    this.connectionState = state;
    // We don't forcibly kill in-flight syncs here, they will naturally fail
    // network request and get rescheduled.
  }

  handleQueueCreated() {
    if (this.connectionState === CONNECTION_STATE.READY && !this.isSyncing) {
      this.processQueue();
    }
  }

  async processQueue() {
    if (this.isSyncing) return;
    this.isSyncing = true;

    try {
      while (this.connectionState === CONNECTION_STATE.READY) {
        // Fetch pending items (QUEUED or SYNCING that got stuck/retrying)
        const queuedItems = await QueueRepository.getItemsByStatus(QUEUE_STATUS.QUEUED);
        const retryItems = await QueueRepository.getItemsByStatus(QUEUE_STATUS.SYNCING);
        
        const now = Date.now();
        const itemsToProcess = [...queuedItems, ...retryItems].filter(item => {
          return !item.next_retry_at || item.next_retry_at <= now;
        });

        // Sort by priority logic (HIGH first, then by created_at)
        itemsToProcess.sort((a, b) => {
          if (a.priority === 'HIGH' && b.priority !== 'HIGH') return -1;
          if (b.priority === 'HIGH' && a.priority !== 'HIGH') return 1;
          return a.created_at - b.created_at;
        });

        if (itemsToProcess.length === 0) {
          break; // Queue empty or nothing ready to retry
        }

        const item = itemsToProcess[0];
        await this.syncItem(item);
      }
    } finally {
      this.isSyncing = false;
    }
  }

  async syncItem(item) {
    // Mark as syncing
    await QueueManager.transitionState(item.queue_id, QUEUE_STATUS.SYNCING);

    try {
      EventBus.emit(EVENTS.QUEUE_SYNC_START, { queue_id: item.queue_id, retry_count: item.retry_count });
      
      const response = await this.performFetch(item);

      if (response.ok) {
        // SUCCESS
        await QueueManager.transitionState(item.queue_id, QUEUE_STATUS.SYNCED);
        const responseData = await this.parseResponse(response);
        EventBus.emit(EVENTS.QUEUE_SYNCED, { queue_id: item.queue_id, response_data: responseData });
      } else if (response.status === 409) {
        // CONFLICT
        await QueueManager.transitionState(item.queue_id, QUEUE_STATUS.CONFLICT);
        const responseData = await this.parseResponse(response);
        EventBus.emit(EVENTS.QUEUE_CONFLICT, { 
          queue_id: item.queue_id, 
          server_version: responseData.server_version,
          local_version: item.payload?.version
        });
      } else if (response.status >= 400 && response.status < 500) {
        // STATIC VALIDATION ERROR (e.g. 400 Bad Request, 422 Unprocessable Entity)
        const errData = await this.parseResponse(response);
        await QueueManager.transitionState(item.queue_id, QUEUE_STATUS.FAILED, { error: errData });
        EventBus.emit(EVENTS.QUEUE_FAILED, { queue_id: item.queue_id, error: errData, retryable: false });
      } else {
        // 5xx SERVER ERROR (Retryable)
        throw new Error(`Server returned ${response.status}`);
      }

    } catch (error) {
      // NETWORK ERROR OR 5xx
      item.retry_count += 1;
      
      if (item.retry_count > MAX_RETRIES) {
        // DEAD LETTER
        await QueueManager.transitionState(item.queue_id, QUEUE_STATUS.FAILED, { error: error.message, retry_exhausted: true });
        EventBus.emit(EVENTS.QUEUE_FAILED, { queue_id: item.queue_id, error: error.message, retryable: false });
      } else {
        // SCHEDULE RETRY (Exponential Backoff with Jitter)
        const jitter = Math.random() * 500;
        const delayMs = (BASE_BACKOFF_MS * Math.pow(2, item.retry_count - 1)) + jitter;
        
        item.next_retry_at = Date.now() + delayMs;
        item.status = QUEUE_STATUS.QUEUED; // Go back to QUEUED
        
        await QueueRepository.saveItem(item);
        await QueueRepository.addAuditEvent(item.queue_id, 'RETRY_SCHEDULED', { next_retry_at: item.next_retry_at, count: item.retry_count });
        EventBus.emit(EVENTS.QUEUE_FAILED, { queue_id: item.queue_id, error: error.message, retryable: true, delayMs });
      }
    }
  }

  async performFetch(item) {
    // Add Idempotency-Key
    const headers = { ...item.headers };
    if (!headers['Idempotency-Key'] && item.request_id) {
      headers['Idempotency-Key'] = item.request_id;
    }
    if (!headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }

    const opts = {
      method: item.method,
      headers,
      credentials: 'include',
    };

    if (item.payload) {
      opts.body = JSON.stringify(item.payload);
    }

    // Attempt native fetch
    return await fetch(item.url, opts);
  }
  
  async parseResponse(response) {
    try {
      const text = await response.text();
      return text ? JSON.parse(text) : {};
    } catch {
      return {};
    }
  }
}

export const SyncEngine = new SyncEngineService();
