// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
import Dexie from 'dexie';

/**
 * MutationRepository.js
 * Abstraction layer for local IndexedDB storage using Dexie.js.
 * Handles the storage of offline mutations, providing immutability for depends_on.
 */

class OfflineDatabase extends Dexie {
  constructor() {
    super('CoffeeGL_Mutation_DB');
    
    // Schema version 3
    // 'mutation_id' is the primary key.
    this.version(3).stores({
      mutations: 'mutation_id, status, [status+blocked+next_retry_at], priority, lease_expire_at, created_at, *depends_on_ids',
      archive_mutations: 'mutation_id, status, archived_at',
      audit: '++id, mutation_id, type, timestamp',
      conflicts: 'mutation_id, detected_at, resolved'
    });

    // Version 4 includes drafts store (harmonized with DraftRepository)
    this.version(4).stores({
      drafts: 'key, username, page_key, updated_at'
    });
  }
}

const db = new OfflineDatabase();

export const MutationRepository = {
  /**
   * Execute operations within a single Dexie transaction to maintain Invariants.
   * @param {Function} callback - Async function that performs the DB operations
   */
  async runTransaction(callback) {
    // Write-Lock on all operational tables
    return await db.transaction('rw', [db.mutations, db.audit, db.archive_mutations], async () => {
      return await callback(db);
    });
  },
  /**
   * Save a new or update an existing mutation item.
   * @param {Object} item - MutationItem schema
   */
  async saveItem(item) {
    return await db.mutations.put(item);
  },

  /**
   * Get an item by ID
   */
  async getItem(mutationId) {
    return await db.mutations.get(mutationId);
  },
  
  /**
   * Get all items
   */
  async getAllItems() {
    return await db.mutations.toArray();
  },

  /**
   * Get all items matching a status, sorted by priority (desc) then created_at (asc)
   */
  async getItemsByStatus(status) {
    const items = await db.mutations
      .where('status')
      .equals(status)
      .toArray();
    
    // Sort by priority (descending, assuming higher number is higher priority) 
    // and then created_at (ascending)
    return items.sort((a, b) => {
      if (a.priority !== b.priority) {
        return b.priority - a.priority;
      }
      return a.created_at - b.created_at;
    });
  },

  /**
   * Get all active (QUEUED and not blocked) items.
   * Uses robust single-index query on 'status' and in-memory evaluation
   * to eliminate IndexedDB compound index null/boolean typing deadlock.
   */
  async getReadyItems() {
    const now = Date.now();
    const queuedItems = await db.mutations
      .where('status')
      .equals('QUEUED')
      .toArray();

    return queuedItems.filter(m => {
      const isUnblocked = !m.blocked || m.blocked === 0;
      const isRetryReady = !m.next_retry_at || m.next_retry_at <= now;
      return isUnblocked && isRetryReady;
    });
  },

  /**
   * Get children that depend on a specific parent ID
   */
  async getChildrenOf(parentId) {
    return await db.mutations.where('depends_on_ids').equals(parentId).toArray();
  },

  /**
   * Remove an item from the mutation queue permanently
   */
  async deleteItem(mutationId) {
    return await db.mutations.delete(mutationId);
  },

  /**
   * Get all active items with full details for UI Queue Inspector
   */
  async getAllActiveItems() {
    const all = await db.mutations.toArray();
    return all.sort((a, b) => (b.created_at || 0) - (a.created_at || 0));
  },

  /**
   * Clear all mutations or specific statuses (safe purge)
   */
  async purgeQueue(statusFilter = null) {
    if (!statusFilter) {
      return await db.mutations.clear();
    }
    const items = await db.mutations.where('status').anyOf(statusFilter).toArray();
    const ids = items.map(i => i.mutation_id);
    return await db.mutations.bulkDelete(ids);
  },

  /**
   * Reset retry count and backoff timer for all QUEUED items
   */
  async resetAllRetries() {
    const items = await db.mutations.where('status').equals('QUEUED').toArray();
    for (const item of items) {
      item.next_retry_at = 0;
      item.blocked = 0;
      item.retry_count = 0;
      await db.mutations.put(item);
    }
  },

  /**
   * Get the total count of items in a specific status
   */
  async countByStatus(status) {
    return await db.mutations.where('status').equals(status).count();
  },

  /**
   * Append an audit event for a mutation item
   */
  async addAuditEvent(mutationId, type, metadata = {}) {
    return await db.audit.add({
      mutation_id: mutationId,
      type,
      timestamp: Date.now(),
      metadata
    });
  },
  
  /**
   * Retrieve all audit events for a given mutation item
   */
  async getAuditTrail(mutationId) {
    return await db.audit
      .where('mutation_id')
      .equals(mutationId)
      .sortBy('timestamp');
  }
};
