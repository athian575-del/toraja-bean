import Dexie from 'dexie';

/**
 * QueueRepository.js
 * Abstraction layer for local IndexedDB storage using Dexie.js.
 */

class OfflineDatabase extends Dexie {
  constructor() {
    super('CoffeeGL_Offline_DB');
    
    // Schema version 1
    // We index the properties we will frequently query against.
    this.version(1).stores({
      queue: 'queue_id, status, group, priority, created_at, depends_on',
      audit: '++id, queue_id, type, timestamp',
      conflicts: 'queue_id, detected_at, resolved'
    });
  }
}

const db = new OfflineDatabase();

export const QueueRepository = {
  /**
   * Save a new or update an existing queue item.
   * @param {Object} item - QueueItem schema
   */
  async saveItem(item) {
    return await db.queue.put(item);
  },

  /**
   * Get an item by ID
   */
  async getItem(queueId) {
    return await db.queue.get(queueId);
  },

  /**
   * Get all items matching a status, sorted by created_at
   */
  async getItemsByStatus(status) {
    return await db.queue
      .where('status')
      .equals(status)
      .sortBy('created_at');
  },

  /**
   * Remove an item from the queue permanently
   */
  async deleteItem(queueId) {
    return await db.queue.delete(queueId);
  },

  /**
   * Get the total count of items in a specific status
   */
  async countByStatus(status) {
    return await db.queue.where('status').equals(status).count();
  },

  /**
   * Append an audit event for a queue item
   */
  async addAuditEvent(queueId, type, metadata = {}) {
    return await db.audit.add({
      queue_id: queueId,
      type,
      timestamp: Date.now(),
      metadata
    });
  },
  
  /**
   * Retrieve all audit events for a given queue item
   */
  async getAuditTrail(queueId) {
    return await db.audit
      .where('queue_id')
      .equals(queueId)
      .sortBy('timestamp');
  }
};
