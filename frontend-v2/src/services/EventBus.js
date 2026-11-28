/**
 * EventBus.js
 * The backbone of decoupled communication for the Offline-First Architecture.
 */

class EventBusService {
  constructor() {
    this.listeners = {};
  }

  /**
   * Subscribe to an event
   * @param {string} event - Event name
   * @param {Function} callback - Callback function
   * @returns {Function} Unsubscribe function
   */
  on(event, callback) {
    if (!this.listeners[event]) {
      this.listeners[event] = [];
    }
    this.listeners[event].push(callback);

    return () => this.off(event, callback);
  }

  /**
   * Unsubscribe from an event
   */
  off(event, callback) {
    if (!this.listeners[event]) return;
    this.listeners[event] = this.listeners[event].filter(cb => cb !== callback);
  }

  /**
   * Emit an event to all subscribers
   */
  emit(event, payload = {}) {
    if (!this.listeners[event]) return;
    this.listeners[event].forEach(cb => {
      try {
        cb(payload);
      } catch (err) {
        console.error(`Error in EventBus subscriber for event ${event}:`, err);
      }
    });
  }
}

export const EventBus = new EventBusService();

// Define strictly typed Event Constants per the Blueprint Catalog
export const EVENTS = {
  // ConnectionManager Events
  CONNECTION_READY: 'CONNECTION_READY',
  CONNECTION_LOST: 'CONNECTION_LOST',
  
  // QueueManager Events
  QUEUE_CREATED: 'QUEUE_CREATED',
  
  // SyncEngine & MutationEngine Events
  QUEUE_SYNC_START: 'QUEUE_SYNC_START',
  QUEUE_SYNCING: 'QUEUE_SYNCING',
  QUEUE_SYNCED: 'QUEUE_SYNCED',
  QUEUE_FAILED: 'QUEUE_FAILED',
  QUEUE_CONFLICT: 'QUEUE_CONFLICT',
  QUEUE_RETRY: 'QUEUE_RETRY',
  
  // App Events
  REQUIRE_LOGIN: 'REQUIRE_LOGIN'
};
