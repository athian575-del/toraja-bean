/**
 * test_mutation_engine.js
 * Unit tests to verify the stateless logic of the Offline Mutation Engine.
 * (Run via Node/Vitest)
 */

import { MutationScheduler } from '../src/services/MutationScheduler.js';
import { MutationGraph } from '../src/services/MutationGraph.js';

function runTests() {
  console.log('--- RUNNING MUTATION ENGINE TESTS ---');

  // Test 1: Cycle Detection
  try {
    const allMutations = [
      { mutation_id: 'A', depends_on: [] },
      { mutation_id: 'B', depends_on: [{ id: 'A', type: 'HARD' }] },
      { mutation_id: 'C', depends_on: [{ id: 'B', type: 'HARD' }] },
    ];
    // Try to make A depend on C (Creates A -> B -> C -> A)
    MutationGraph.detectCycle('A', [{ id: 'C', type: 'HARD' }], allMutations);
    console.error('❌ Test 1 Failed: Cycle was not detected!');
  } catch (err) {
    if (err.message.includes('Dependency Cycle Detected')) {
      console.log('✅ Test 1 Passed: Circular dependency successfully rejected.');
    } else {
      console.error('❌ Test 1 Failed with unknown error:', err);
    }
  }

  // Test 2: Topological Readiness
  const mutation = {
    mutation_id: 'X',
    depends_on: [{ id: 'parent_1', type: 'HARD' }],
    dependency_resolution: []
  };
  let readyStatus = MutationGraph.isTopologicallyReady(mutation);
  if (!readyStatus.ready) {
    console.log('✅ Test 2a Passed: Node blocked due to unresolved HARD dependency.');
  } else {
    console.error('❌ Test 2a Failed: Node incorrectly marked as ready.');
  }

  mutation.dependency_resolution.push('parent_1');
  readyStatus = MutationGraph.isTopologicallyReady(mutation);
  if (readyStatus.ready) {
    console.log('✅ Test 2b Passed: Node unblocked after dependency resolution.');
  } else {
    console.error('❌ Test 2b Failed: Node still blocked despite resolution.');
  }

  // Test 3: Deterministic Scheduler Ordering
  const now = Date.now();
  const queue = [
    { mutation_id: 'm_3', priority: 5, depends_on: [{}, {}], next_retry_at: null, created_at: now - 1000 },
    { mutation_id: 'm_1', priority: 10, depends_on: [], next_retry_at: null, created_at: now },
    { mutation_id: 'm_2', priority: 5, depends_on: [{}], next_retry_at: null, created_at: now - 5000 }
  ];

  const plan = MutationScheduler.createExecutionPlan(queue, 10);
  
  if (plan[0].mutation_id === 'm_1' && plan[1].mutation_id === 'm_2' && plan[2].mutation_id === 'm_3') {
    console.log('✅ Test 3 Passed: Scheduler ordering is deterministic (Priority > Depth > Retry > CreatedAt).');
  } else {
    console.error('❌ Test 3 Failed: Invalid execution order.', plan.map(p => p.mutation_id));
  }

  console.log('--- ALL TESTS COMPLETED ---');
}

runTests();
