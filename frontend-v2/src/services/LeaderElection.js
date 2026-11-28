/**
 * LeaderElection.js
 * Abstraksi untuk pemilihan Leader antar-tab menggunakan Web Locks API
 * (dengan ruang untuk fallback di masa depan).
 */

class LeaderElectionService {
  constructor() {
    this.leaderId = 'tab_' + Date.now().toString(36) + Math.random().toString(36).substr(2, 5);
    this.generation = 0;
    this.isCurrentLeader = false;
    this.callbacks = {
      onLeaderAcquired: [],
      onLeaderLost: []
    };
  }

  on(event, callback) {
    if (this.callbacks[event]) {
      this.callbacks[event].push(callback);
    }
  }

  /**
   * Mulai proses kandidasi leader.
   * Ini tidak memblokir thread. Saat tab ini memenangkan pemilihan,
   * callback onLeaderAcquired akan dipanggil.
   */
  startElection() {
    if (navigator.locks && navigator.locks.request) {
      // Minta lock eksklusif. Jika tab lain sedang memegangnya, 
      // request ini akan mengantre (queued) otomatis oleh browser.
      navigator.locks.request('coffee_mutation_engine_lock', { mode: 'exclusive' }, async () => {
        // Berhasil menjadi Leader
        this.isCurrentLeader = true;
        // Generation adalah penanda waktu absolut kepemimpinan. 
        // Sangat berguna untuk Fencing Invariant.
        this.generation = Date.now();
        
        console.log(`[LeaderElection] Tab ini (${this.leaderId}) menjadi Leader (Gen: ${this.generation})`);

        for (const cb of this.callbacks.onLeaderAcquired) {
          try {
            await cb({ leaderId: this.leaderId, generation: this.generation });
          } catch (err) {
            console.error('[LeaderElection] Error in onLeaderAcquired callback', err);
          }
        }

        // Return a never-resolving promise. 
        // Ini akan menahan Lock selamanya sampai tab ini ditutup atau di-refresh.
        return new Promise((resolve) => {
          // Kita menyimpan fungsi resolve untuk melepas paksa (graceful shutdown) jika diperlukan
          this._releaseLock = () => {
            this.isCurrentLeader = false;
            resolve();
            this._notifyLost();
          };
        });
      }).catch(err => {
        console.warn('[LeaderElection] Gagal berpartisipasi dalam pemilihan', err);
      });
    } else {
      console.warn('[LeaderElection] Web Locks API tidak didukung. Mem-bypass election (bahaya multi-tab).');
      // Fallback sederhana: Langsung anggap diri sebagai leader.
      // Di sistem riil, ini harusnya BroadcastChannel heartbeat.
      this.isCurrentLeader = true;
      this.generation = Date.now();
      for (const cb of this.callbacks.onLeaderAcquired) {
         cb({ leaderId: this.leaderId, generation: this.generation });
      }
    }
  }

  release() {
    if (this._releaseLock) {
      this._releaseLock();
    }
  }

  _notifyLost() {
    for (const cb of this.callbacks.onLeaderLost) {
      cb({ leaderId: this.leaderId });
    }
  }

  isLeader() {
    return this.isCurrentLeader;
  }
}

export const LeaderElection = new LeaderElectionService();
