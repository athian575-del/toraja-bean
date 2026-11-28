/**
 * MutationScheduler.js
 * Stateless Topological Scheduler.
 * Evaluates active mutations, applies token bucket limits, and returns a deterministic execution plan.
 */

// Simple Token Bucket for Retry Budgeting (In-Memory per tab)
class TokenBucket {
  constructor(capacity, fillPerSecond) {
    this.capacity = capacity;
    this.tokens = capacity;
    this.fillPerSecond = fillPerSecond;
    this.lastRefill = Date.now();
  }

  consume() {
    this.refill();
    if (this.tokens >= 1) {
      this.tokens -= 1;
      return true;
    }
    return false;
  }

  refill() {
    const now = Date.now();
    const elapsedSecs = (now - this.lastRefill) / 1000;
    this.tokens = Math.min(this.capacity, this.tokens + elapsedSecs * this.fillPerSecond);
    this.lastRefill = now;
  }
}

// Global retry budget: max 50 retries burst, refills 5 per second
const globalRetryBucket = new TokenBucket(50, 5);

export const MutationScheduler = {
  /**
   * Generates a deterministic execution plan from active mutations.
   * Sorting Priority: READY > Priority > Depth > NextRetryAt > CreatedAt > MutationID
   * 
   * @param {Array<Object>} activeMutations - List of QUEUED and unblocked mutations
   * @param {number} batchSize - Max items
   * @returns {Array<Object>} executionPlan
   */
  createExecutionPlan(activeMutations, batchSize = 10) {
    const now = Date.now();

    // 1. Filter out items waiting for backoff timer, and apply Token Bucket for retries
    const eligible = activeMutations.filter(m => {
      // If it's waiting for a future retry timer, block it
      if (m.next_retry_at && m.next_retry_at > now) {
        return false;
      }
      
      // If it's a retry (retry_count > 0) and we have no budget, skip it for this tick
      if (m.retry_count > 0) {
        if (!globalRetryBucket.consume()) {
          console.warn(`[MutationScheduler] Global retry budget exhausted. Throttling mutation ${m.mutation_id}`);
          return false;
        }
      }
      return true;
    });

    // 2. Deterministic Sort
    const sorted = eligible.sort((a, b) => {
      // 1. Priority (Desc)
      if (a.priority !== b.priority) return b.priority - a.priority;
      
      // 2. Dependency Depth (Asc - shallower first, so it doesn't block deep chains if priority is same)
      const aDepth = (a.depends_on || []).length;
      const bDepth = (b.depends_on || []).length;
      if (aDepth !== bDepth) return aDepth - bDepth;

      // 3. Next Retry At (Asc - items that have been waiting longest for retry go first)
      const aRetry = a.next_retry_at || 0;
      const bRetry = b.next_retry_at || 0;
      if (aRetry !== bRetry) return aRetry - bRetry;

      // 4. Created At (Asc - older first)
      if (a.created_at !== b.created_at) return a.created_at - b.created_at;
      
      // 5. Mutation ID (Tie-breaker for absolute determinism)
      return a.mutation_id.localeCompare(b.mutation_id);
    });

    return sorted.slice(0, batchSize);
  }
};
