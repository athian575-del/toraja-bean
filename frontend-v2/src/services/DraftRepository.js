import Dexie from 'dexie';

/**
 * DraftRepository.js
 * Persistent draft storage using IndexedDB (CoffeeGL_Mutation_DB) via Dexie.js.
 * Stores per-page drafts that survive reload, token expiry, and logout.
 */

class DraftDatabase extends Dexie {
  constructor() {
    super('CoffeeGL_Mutation_DB');

    // Inherit schema version 3 stores
    this.version(3).stores({
      mutations: 'mutation_id, status, [status+blocked+next_retry_at], priority, lease_expire_at, created_at, *depends_on_ids',
      archive_mutations: 'mutation_id, status, archived_at',
      audit: '++id, mutation_id, type, timestamp',
      conflicts: 'mutation_id, detected_at, resolved',
    });

    // Version 4 adds drafts store
    this.version(4).stores({
      drafts: 'key, username, page_key, updated_at',
    });
  }
}

const db = new DraftDatabase();

export const DraftRepository = {
  async runTransaction(callback) {
    return await db.transaction('rw', [db.drafts], async () => {
      return await callback(db);
    });
  },

  async getItem(key) {
    return await db.transaction('r', [db.drafts], async () => {
      return await db.drafts.get(key);
    });
  },

  async setItem(item) {
    return await db.transaction('rw', [db.drafts], async () => {
      return await db.drafts.put(item);
    });
  },

  async deleteItem(key) {
    return await db.transaction('rw', [db.drafts], async () => {
      return await db.drafts.delete(key);
    });
  },
};
