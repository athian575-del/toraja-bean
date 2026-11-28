// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
import { MutationRepository } from './MutationRepository';
import { MutationGraph } from './MutationGraph';
import { MutationScheduler } from './MutationScheduler';
import { LeaderElection } from './LeaderElection';
import { EventBus, EVENTS } from './EventBus';
import { ConnectionManager, CONNECTION_STATE } from './ConnectionManager';
// AUTH-SYNC FIX: kredensial diambil SAAT KIRIM (bukan saat antre) dan
// silent refresh dapat dipicu oleh engine saat replay menemui 401.
import { getFreshAuthHeaders, performSilentRefresh } from '../api/client';

/**
 * MutationEngine.js
 * Orchestrator with Production-Grade Invariants.
 */

export const MUTATION_STATUS = {
  QUEUED: 'QUEUED',
  SYNCING: 'SYNCING',
  SYNCED: 'SYNCED',
  FAILED: 'FAILED',
  CONFLICT: 'CONFLICT',
  RECOVERY_REQUIRED: 'RECOVERY_REQUIRED',
  LOOKUP_PENDING: 'LOOKUP_PENDING',
  FAILED_DEPENDENCY: 'FAILED_DEPENDENCY'
};

export const MUTATION_PRIORITY = {
  HIGH: 10,
  NORMAL: 5,
  LOW: 1
};

class MutationEngineService {
  constructor() {
    this.isProcessing = false;
    this.timerId = null;
  }

  start() {
    LeaderElection.on('onLeaderAcquired', async ({ leaderId, generation }) => {
      console.log(`[MutationEngine] Leader acquired. Starting reconciliation...`);
      await this.reconcileStartupState(leaderId, generation);
      this.processGraph();
    });

    LeaderElection.on('onLeaderLost', () => {
      console.warn(`[MutationEngine] Leader lost. Suspending processing.`);
      this.isProcessing = false;
      if (this.timerId) clearTimeout(this.timerId);
    });

    EventBus.on(EVENTS.CONNECTION_READY, () => {
      if (LeaderElection.isLeader()) this.processGraph();
    });

    // Start election process
    LeaderElection.startElection();
  }

  /**
   * Reconciliation: Resolves SYNCING items that belong to dead leaders.
   */
  async reconcileStartupState(leaderId, generation) {
    const allItems = await MutationRepository.getAllItems(); // Using simple fetch for reconciliation
    const syncingItems = allItems.filter(
      i => i.status === MUTATION_STATUS.SYNCING || i.status === MUTATION_STATUS.LOOKUP_PENDING
    );

    for (const item of syncingItems) {
      if (item.lease_generation !== generation || item.lease_owner !== leaderId) {
        // Item is a zombie
        await MutationRepository.runTransaction(async (db) => {
          item.status = MUTATION_STATUS.RECOVERY_REQUIRED;
          item.lease_owner = null;
          item.lease_generation = null;
          item.lease_expire_at = null;
          await db.mutations.put(item);
          await db.audit.add({ mutation_id: item.mutation_id, type: 'ZOMBIE_RECOVERED', timestamp: Date.now() });
        });
        
        // Push to lookup pending
        this.lookupRequestStatus(item.mutation_id);
      }
    }
  }

  async _fetchRequestStatus(mutationId) {
    const url = `/api/request-status/${encodeURIComponent(mutationId)}`;
    const doFetch = () => fetch(url, {
      method: 'GET',
      headers: getFreshAuthHeaders(),
      credentials: 'include'
    });

    let response = await doFetch();
    if (response.status === 401) {
      try {
        await performSilentRefresh();
        response = await doFetch();
      } catch {
        // Biarkan pemanggil menangani status 401 awal
      }
    }
    return response;
  }

  /**
   * Request Status API integration for zombie mutation recovery.
   */
  async lookupRequestStatus(mutationId) {
    await MutationRepository.runTransaction(async (db) => {
      const item = await db.mutations.get(mutationId);
      if (item && item.status === MUTATION_STATUS.RECOVERY_REQUIRED) {
        item.status = MUTATION_STATUS.LOOKUP_PENDING;
        await db.mutations.put(item);
      }
    });

    const transitionPending = async (nextStatus, auditType, extraFields = {}, auditMeta = undefined) => {
      let updated = false;
      await MutationRepository.runTransaction(async (db) => {
        const item = await db.mutations.get(mutationId);
        if (item && item.status === MUTATION_STATUS.LOOKUP_PENDING) {
          Object.assign(item, extraFields, { status: nextStatus });
          await db.mutations.put(item);
          await db.audit.add({
            mutation_id: mutationId,
            type: auditType,
            timestamp: Date.now(),
            ...(auditMeta ? { metadata: auditMeta } : {})
          });
          updated = true;
        }
      });
      return updated;
    };

    try {
      const response = await this._fetchRequestStatus(mutationId);

      if (response.status === 401) {
        await transitionPending(MUTATION_STATUS.QUEUED, 'AUTH_REQUIRED_LOOKUP', {
          next_retry_at: Date.now() + 10000
        });
        EventBus.emit(EVENTS.REQUIRE_LOGIN, { mutationId, reason: 'auth_expired' });
        return;
      }

      if (!response.ok) {
        throw new Error(`Request status lookup HTTP ${response.status}`);
      }

      const data = await response.json();
      if (data?.status === 'COMPLETED') {
        const marked = await transitionPending(
          MUTATION_STATUS.SYNCED,
          'LOOKUP_COMPLETED',
          { lease_owner: null, lease_generation: null, lease_expire_at: null },
          { status_code: data.status_code ?? 200 }
        );
        if (marked) {
          EventBus.emit(EVENTS.QUEUE_SYNCED, { mutationId });
          await this.evaluateTopology(mutationId);
        }
        return;
      }

      if (data?.status === 'IN_PROGRESS') {
        await transitionPending(MUTATION_STATUS.QUEUED, 'LOOKUP_IN_PROGRESS', {
          next_retry_at: Date.now() + 5000
        });
        if (LeaderElection.isLeader()) this.scheduleNextTick();
        return;
      }

      await transitionPending(MUTATION_STATUS.QUEUED, 'LOOKUP_NOT_FOUND', {
        next_retry_at: 0
      });
      if (LeaderElection.isLeader()) this.processGraph();
    } catch (err) {
      console.warn(`[MutationEngine] LOOKUP_PENDING failed for ${mutationId}, scheduling replay.`, err);
      await transitionPending(
        MUTATION_STATUS.QUEUED,
        'LOOKUP_ERROR_FALLBACK',
        { next_retry_at: Date.now() + 5000 },
        { error: err?.message || 'Lookup failed' }
      );
      if (LeaderElection.isLeader() && ConnectionManager.state !== CONNECTION_STATE.OFFLINE) {
        this.scheduleNextTick();
      }
    }
  }

  async enqueue({
    method,
    url,
    headers = {},
    payload = null,
    group = 'default',
    priority = MUTATION_PRIORITY.NORMAL,
    depends_on = [], 
    metadata = {}
  }) {
    const mutationId = `m_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

    // AUTH-SYNC FIX: kredensial TIDAK disimpan beku di antrean offline.
    // Authorization & X-Device-Id diinjeksi ulang dari localStorage oleh
    // syncItem pada saat pengiriman, sehingga rotasi token (silent refresh,
    // heartbeat, ganti password) selalu terbawa oleh mutasi yang tertunda.
    const persistedHeaders = { ...headers };
    delete persistedHeaders['Authorization'];
    delete persistedHeaders['X-Device-Id'];

    if (depends_on.length > 0) {
      const allMutations = await MutationRepository.getAllItems();
      MutationGraph.detectCycle(mutationId, depends_on, allMutations);
    }

    const dummyItem = { depends_on, dependency_resolution: [] };
    const topology = MutationGraph.isTopologicallyReady(dummyItem);
    const blocked = topology.ready ? 0 : 1;
    const block_reason = topology.ready ? null : topology.reason;

    const item = {
      mutation_id: mutationId,
      status: MUTATION_STATUS.QUEUED,
      blocked,
      block_reason,
      method,
      url,
      headers: persistedHeaders,
      payload,
      group,
      priority,
      created_at: Date.now(),
      depends_on, 
      depends_on_ids: depends_on.map(d => d.id),
      dependency_resolution: [], 
      retry_count: 0,
      next_retry_at: 0,
      lease_owner: null,
      lease_generation: null,
      lease_expire_at: null,
      metadata
    };

    await MutationRepository.runTransaction(async (db) => {
      await db.mutations.put(item);
      await db.audit.add({ mutation_id: mutationId, type: 'CREATED', timestamp: Date.now(), metadata: { depends_on, blocked, block_reason } });
    });

    EventBus.emit(EVENTS.QUEUE_CREATED, { mutationId });
    if (!blocked && LeaderElection.isLeader()) this.processGraph();

    return { mutationId, status: item.status, blocked };
  }

  async processGraph() {
    if (this.isProcessing) return;
    if (ConnectionManager.state === CONNECTION_STATE.OFFLINE) return;
    if (!LeaderElection.isLeader()) return;

    this.isProcessing = true;

    try {
      const readyMutations = await MutationRepository.getReadyItems();
      // Apply Token Bucket limits here if necessary
      const executionPlan = MutationScheduler.createExecutionPlan(readyMutations, 5); 

      if (executionPlan.length === 0) {
        this.isProcessing = false;
        return;
      }

      for (const item of executionPlan) {
        if (ConnectionManager.state === CONNECTION_STATE.OFFLINE || !LeaderElection.isLeader()) break;
        await this.syncItem(item);
      }
    } catch (err) {
      console.error('[MutationEngine] Critical failure in processGraph:', err);
    } finally {
      this.isProcessing = false;
      this.scheduleNextTick();
    }
  }

  async syncItem(item) {
    const leaderId = LeaderElection.leaderId;
    const generation = LeaderElection.generation;
    
    // Acquire Lease in Transaction
    let canSync = false;
    await MutationRepository.runTransaction(async (db) => {
      const freshItem = await db.mutations.get(item.mutation_id);
      if (freshItem && freshItem.status === MUTATION_STATUS.QUEUED) {
        freshItem.status = MUTATION_STATUS.SYNCING;
        freshItem.lease_owner = leaderId;
        freshItem.lease_generation = generation;
        freshItem.lease_expire_at = Date.now() + 120000; // 2 minute lease
        await db.mutations.put(freshItem);
        await db.audit.add({ mutation_id: item.mutation_id, type: 'SYNC_STARTED', timestamp: Date.now() });
        canSync = true;
      }
    });

    if (!canSync) return;
    EventBus.emit(EVENTS.QUEUE_SYNCING, { mutationId: item.mutation_id });

    try {
      // AUTH-SYNC FIX: selalu kirim dengan kredensial TERKINI dari
      // localStorage — mengobati juga item lama yang sudah terlanjur
      // menyimpan Authorization beku dari sesi sebelum rotasi.
      const response = await fetch(item.url, {
        method: item.method,
        headers: {
          ...item.headers,
          ...getFreshAuthHeaders(),
          'Idempotency-Key': item.mutation_id,
          'Mutation-ID': item.mutation_id,
          'Engine-Version': '2.0'
        },
        body: item.payload ? JSON.stringify(item.payload) : undefined
      });

      if (!LeaderElection.isLeader() || LeaderElection.generation !== generation) {
        // Fenced out!
        return;
      }

      if (response.ok) {
        await MutationRepository.runTransaction(async (db) => {
          const m = await db.mutations.get(item.mutation_id);
          if (m && m.lease_generation === generation) {
            m.status = MUTATION_STATUS.SYNCED;
            m.lease_owner = null;
            m.lease_generation = null;
            m.lease_expire_at = null;
            await db.mutations.put(m);
            await db.audit.add({ mutation_id: item.mutation_id, type: 'SYNCED', timestamp: Date.now() });
          }
        });
        EventBus.emit(EVENTS.QUEUE_SYNCED, { mutationId: item.mutation_id });
        await this.evaluateTopology(item.mutation_id);
        return;
      }

      const status = response.status;

      // AUTH-SYNC FIX: 401 pada replay = kredensial pembawa sudah tidak
      // valid (sid lama tercabut oleh rotasi/heartbeat/ganti password).
      // Antrean TIDAK boleh gagal permanen dan TIDAK boleh retry panas
      // dengan token yang sama. Prosedur: silent refresh sekali → retry
      // sekali → jika masih 401, biarkan tetap QUEUED dengan backoff dan
      // minta pengguna login ulang (EventBus.REQUIRE_LOGIN). Setelah login
      // ulang, siklus berikut otomatis memakai token baru.
      if (status === 401) {
        let refreshed = false;
        try {
          await performSilentRefresh();
          refreshed = true;
        } catch {
          refreshed = false;
        }
        if (refreshed) {
          const retryResponse = await fetch(item.url, {
            method: item.method,
            headers: {
              ...item.headers,
              ...getFreshAuthHeaders(),
              'Idempotency-Key': item.mutation_id,
              'Mutation-ID': item.mutation_id,
              'Engine-Version': '2.0'
            },
            body: item.payload ? JSON.stringify(item.payload) : undefined
          });
          if (retryResponse.ok) {
            // Sukses setelah refresh — perlakukan sebagai SYNCED normal.
            await MutationRepository.runTransaction(async (db) => {
              const m = await db.mutations.get(item.mutation_id);
              if (m && m.lease_generation === generation) {
                m.status = MUTATION_STATUS.SYNCED;
                m.lease_owner = null;
                m.lease_generation = null;
                m.lease_expire_at = null;
                await db.mutations.put(m);
                await db.audit.add({ mutation_id: item.mutation_id, type: 'SYNCED_AFTER_REAUTH', timestamp: Date.now() });
              }
            });
            EventBus.emit(EVENTS.QUEUE_SYNCED, { mutationId: item.mutation_id });
            await this.evaluateTopology(item.mutation_id);
            return;
          }
          if (retryResponse.status !== 401) {
            // Bukan masalah auth lagi — jalurkan ke klasifikasi status di bawah.
            throw new Error(`Retryable HTTP ${retryResponse.status}`);
          }
        }
        // Masih 401 setelah refresh/retry → butuh login ulang manusia.
        await MutationRepository.runTransaction(async (db) => {
          const m = await db.mutations.get(item.mutation_id);
          if (m && m.lease_generation === generation) {
            m.status = MUTATION_STATUS.QUEUED;
            m.retry_count = (m.retry_count || 0) + 1;
            const backoffMs = Math.min(Math.pow(2, m.retry_count) * 1000, 300000);
            m.next_retry_at = Date.now() + backoffMs;
            m.lease_owner = null;
            m.lease_generation = null;
            m.lease_expire_at = null;
            await db.mutations.put(m);
            await db.audit.add({ mutation_id: item.mutation_id, type: 'AUTH_REQUIRED_QUEUED', timestamp: Date.now(), metadata: { status } });
          }
        });
        EventBus.emit(EVENTS.REQUIRE_LOGIN, { mutationId: item.mutation_id, reason: 'auth_expired' });
        return;
      }

      if (status === 409 || status === 400 || status === 422 || status === 404) {
        // Business Failure - Permanent
        await MutationRepository.runTransaction(async (db) => {
          const m = await db.mutations.get(item.mutation_id);
          if (m && m.lease_generation === generation) {
            m.status = status === 409 ? MUTATION_STATUS.CONFLICT : MUTATION_STATUS.FAILED;
            m.lease_owner = null;
            m.lease_generation = null;
            m.lease_expire_at = null;
            await db.mutations.put(m);
            await db.audit.add({ mutation_id: item.mutation_id, type: 'FAILED_BUSINESS_RULE', timestamp: Date.now(), metadata: { status } });
          }
        });
        EventBus.emit(EVENTS.QUEUE_FAILED, { mutationId: item.mutation_id });
        // Cascade Cancellation semantics
        await this.cascadeCancellation(item.mutation_id);
        return;
      }

      // Retryable errors
      throw new Error(`Retryable HTTP ${status}`);
    } catch (err) {
      if (!LeaderElection.isLeader() || LeaderElection.generation !== generation) return;

      await MutationRepository.runTransaction(async (db) => {
        const m = await db.mutations.get(item.mutation_id);
        if (m && m.lease_generation === generation) {
          const retries = (m.retry_count || 0) + 1;
          m.retry_count = retries;
          m.lease_owner = null;
          m.lease_generation = null;
          m.lease_expire_at = null;

          if (retries >= 5) {
            // Circuit Breaker: cegah retry tanpa batas
            m.status = MUTATION_STATUS.FAILED;
            m.block_reason = `Gagal setelah ${retries} kali percobaan: ${err.message || 'Network / Server Error'}`;
            await db.mutations.put(m);
            await db.audit.add({ mutation_id: item.mutation_id, type: 'MAX_RETRIES_EXCEEDED', timestamp: Date.now(), metadata: { retry_count: retries, error: err.message } });
          } else {
            m.status = MUTATION_STATUS.QUEUED;
            const backoffMs = Math.min(Math.pow(2, retries) * 1000, 300000);
            m.next_retry_at = Date.now() + backoffMs;
            await db.mutations.put(m);
            await db.audit.add({ mutation_id: item.mutation_id, type: 'RETRY_SCHEDULED', timestamp: Date.now(), metadata: { retry_count: retries, error: err.message } });
          }
        }
      });
      EventBus.emit(EVENTS.QUEUE_RETRY, { mutationId: item.mutation_id });
    }
  }

  async cascadeCancellation(failedParentId) {
    const children = await MutationRepository.getChildrenOf(failedParentId);
    for (const child of children) {
      if (child.status === MUTATION_STATUS.QUEUED && child.blocked) {
        await MutationRepository.runTransaction(async (db) => {
          const c = await db.mutations.get(child.mutation_id);
          c.status = MUTATION_STATUS.FAILED_DEPENDENCY;
          c.block_reason = `Ketergantungan pada ${failedParentId} gagal.`;
          await db.mutations.put(c);
          await db.audit.add({ mutation_id: c.mutation_id, type: 'FAILED_DEPENDENCY', timestamp: Date.now() });
        });
      }
    }
  }

  async evaluateTopology(syncedMutationId) {
    const children = await MutationRepository.getChildrenOf(syncedMutationId);
    let unblockedCount = 0;

    for (const child of children) {
      if (child.blocked) {
        await MutationRepository.runTransaction(async (db) => {
          const c = await db.mutations.get(child.mutation_id);
          if (!c.dependency_resolution.includes(syncedMutationId)) {
            c.dependency_resolution.push(syncedMutationId);
          }

          const topology = MutationGraph.isTopologicallyReady(c);
          if (topology.ready) {
            c.blocked = 0; // use integer for index compatibility
            c.block_reason = null;
            await db.mutations.put(c);
            await db.audit.add({ mutation_id: c.mutation_id, type: 'UNBLOCKED', timestamp: Date.now() });
            unblockedCount++;
          } else {
            c.block_reason = topology.reason;
            await db.mutations.put(c);
          }
        });
      }
    }

    if (unblockedCount > 0 && LeaderElection.isLeader()) {
      this.processGraph();
    }
  }

  scheduleNextTick() {
    if (this.timerId) clearTimeout(this.timerId);
    this.timerId = setTimeout(() => {
      this.processGraph();
    }, 5000);
  }

  /**
   * Kirim ulang paksa seluruh antrean aktif/gagal
   */
  async forceReplayAll() {
    await MutationRepository.resetAllRetries();
    EventBus.emit(EVENTS.QUEUE_CREATED, { force: true });
    if (LeaderElection.isLeader()) {
      this.processGraph();
    }
  }

  /**
   * Hapus / batalkan mutasi tunggal berdasarkan mutation_id
   */
  async discardMutation(mutationId) {
    await MutationRepository.deleteItem(mutationId);
    EventBus.emit(EVENTS.QUEUE_FAILED, { mutationId, discarded: true });
  }

  /**
   * Bersihkan seluruh antrean mutasi (Safe Purge)
   */
  async clearAll() {
    await MutationRepository.purgeQueue();
    EventBus.emit(EVENTS.QUEUE_SYNCED, { cleared: true });
  }

  async getTelemetry() {
    const queued = await MutationRepository.countByStatus(MUTATION_STATUS.QUEUED);
    const syncing = await MutationRepository.countByStatus(MUTATION_STATUS.SYNCING);
    const failed = await MutationRepository.countByStatus(MUTATION_STATUS.FAILED);
    const conflict = await MutationRepository.countByStatus(MUTATION_STATUS.CONFLICT);
    const recovery = await MutationRepository.countByStatus(MUTATION_STATUS.RECOVERY_REQUIRED);
    const allItems = await MutationRepository.getAllActiveItems();
    const blocked = allItems.filter(i => (i.status === MUTATION_STATUS.QUEUED) && (i.blocked === 1 || i.blocked === true)).length;

    return { 
      queue_depth: queued + syncing, 
      syncing, 
      failed, 
      conflict,
      recovery,
      blocked,
      leader_generation: LeaderElection.generation,
      is_leader: LeaderElection.isLeader(),
      items: allItems
    };
  }
}

export const MutationEngine = new MutationEngineService();
