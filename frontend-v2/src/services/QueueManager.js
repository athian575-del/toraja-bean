import { QueueRepository } from './QueueRepository';
import { EventBus, EVENTS } from './EventBus';

/**
 * QueueManager.js
 * Manages the business logic and state machine of Queue Items.
 */

export const QUEUE_STATUS = {
  NEW: 'NEW',
  QUEUED: 'QUEUED',
  SYNCING: 'SYNCING',
  SYNCED: 'SYNCED',
  FAILED: 'FAILED',
  CONFLICT: 'CONFLICT',
  CANCELLED: 'CANCELLED'
};

export const QUEUE_PRIORITY = {
  HIGH: 'HIGH',
  NORMAL: 'NORMAL',
  LOW: 'LOW'
};

const generateId = () => crypto.randomUUID();

export class QueueManagerService {
  /**
   * Enqueue a new request
   */
  async enqueue({
    method,
    url,
    headers = {},
    payload = null,
    group = 'default',
    priority = QUEUE_PRIORITY.NORMAL,
    depends_on = null,
    metadata = {}
  }) {
    const queue_id = `q_${generateId()}`;
    // Use Idempotency-Key if provided in headers, else use queue_id
    const request_id = headers['Idempotency-Key'] || generateId();
    headers['Idempotency-Key'] = request_id;

    const item = {
      schema_version: 1,
      queue_id,
      request_id,
      method,
      url,
      headers,
      payload,
      status: QUEUE_STATUS.NEW,
      priority,
      group,
      depends_on,
      retry_count: 0,
      next_retry_at: null,
      created_at: Date.now(),
      updated_at: Date.now(),
      metadata
    };

    // Transition to QUEUED
    item.status = QUEUE_STATUS.QUEUED;
    await QueueRepository.saveItem(item);
    
    // Audit log
    await QueueRepository.addAuditEvent(queue_id, 'QUEUE_CREATED', { group, priority });
    
    // Emit Event
    EventBus.emit(EVENTS.QUEUE_CREATED, { queue_id, group, priority });

    return {
      status: QUEUE_STATUS.QUEUED,
      queue_id,
      message: 'Pending Sync'
    };
  }

  /**
   * Transition an item to a new state
   */
  async transitionState(queueId, newState, auditMetadata = {}) {
    const item = await QueueRepository.getItem(queueId);
    if (!item) throw new Error(`Queue ${queueId} not found`);

    const oldState = item.status;
    item.status = newState;
    item.updated_at = Date.now();

    await QueueRepository.saveItem(item);
    await QueueRepository.addAuditEvent(queueId, `TRANSITION_${newState}`, {
      from: oldState,
      to: newState,
      ...auditMetadata
    });

    return item;
  }

  /**
   * Get metrics for observability dashboard
   */
  async getMetrics() {
    const pendingCount = await QueueRepository.countByStatus(QUEUE_STATUS.QUEUED);
    const syncingCount = await QueueRepository.countByStatus(QUEUE_STATUS.SYNCING);
    const conflictCount = await QueueRepository.countByStatus(QUEUE_STATUS.CONFLICT);
    const failedCount = await QueueRepository.countByStatus(QUEUE_STATUS.FAILED);

    let oldestPendingAge = 0;
    if (pendingCount > 0) {
      const items = await QueueRepository.getItemsByStatus(QUEUE_STATUS.QUEUED);
      if (items.length > 0) {
        oldestPendingAge = Date.now() - items[0].created_at;
      }
    }

    return {
      pending: pendingCount,
      syncing: syncingCount,
      conflict: conflictCount,
      failed: failedCount,
      oldest_pending_ms: oldestPendingAge
    };
  }
}

export const QueueManager = new QueueManagerService();
