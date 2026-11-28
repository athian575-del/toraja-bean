/**
 * MutationGraph.js
 * Stateless service for DAG operations (Cycle Detection and Dependency Readiness)
 */

export const MutationGraph = {
  /**
   * Detects if adding a new node/dependencies would create a cycle.
   * @param {string} mutationId - The ID of the node to be added
   * @param {Array<Object>} dependencies - Array of parent dependency objects (depends_on)
   * @param {Array<Object>} allMutations - Current state of the graph (all mutations from DB)
   * @throws {Error} if cycle is detected
   */
  detectCycle(mutationId, dependencies, allMutations) {
    if (!dependencies || dependencies.length === 0) return false;

    // Create an adjacency map for quick lookup
    const graphMap = new Map();
    allMutations.forEach(m => {
      graphMap.set(m.mutation_id, m.depends_on || []);
    });

    // We do a DFS backwards from the parents to check if we can reach `mutationId`
    const visited = new Set();
    const stack = [...dependencies.map(d => d.id)];

    while (stack.length > 0) {
      const current = stack.pop();
      
      // If we travel backwards and hit the mutation we are trying to add, we have a cycle!
      if (current === mutationId) {
        throw new Error(`Dependency Cycle Detected: ${mutationId} depends on itself (indirectly or directly).`);
      }

      if (!visited.has(current)) {
        visited.add(current);
        const parentDeps = graphMap.get(current) || [];
        for (const dep of parentDeps) {
          stack.push(dep.id);
        }
      }
    }

    return false;
  },

  /**
   * Checks if a mutation is topologically ready to be executed.
   * @param {Object} mutation - The mutation object
   * @returns {Object} { ready: boolean, reason: string | null }
   */
  isTopologicallyReady(mutation) {
    const dependsOn = mutation.depends_on || [];
    const resolved = mutation.dependency_resolution || []; // Array of resolved IDs

    for (const dep of dependsOn) {
      if (dep.type === 'HARD') {
        if (!resolved.includes(dep.id)) {
          return { ready: false, reason: `Menunggu transaksi #${dep.id} selesai` };
        }
      }
    }
    return { ready: true, reason: null };
  }
};
