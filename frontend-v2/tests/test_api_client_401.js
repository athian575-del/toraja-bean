import assert from 'node:assert/strict';
import { createServer } from 'vite';

const values = new Map([['gl_token', 'expired-token']]);
let redirectedTo = null;
let responseBody = JSON.stringify({ detail: 'Unauthorized' });

globalThis.localStorage = {
  getItem: (key) => values.get(key) ?? null,
  removeItem: (key) => values.delete(key),
};
globalThis.window = {
  __quarantineSession: false,
  location: {
    pathname: '/dashboard',
    assign: (path) => { redirectedTo = path; },
  },
  addEventListener: () => {},
};
globalThis.fetch = async () => new Response(responseBody, { status: 401 });

const vite = await createServer({ server: { middlewareMode: true }, appType: 'custom' });
const { GET, downloadFile, uploadFile } = await vite.ssrLoadModule('/src/api/client.js');

function resetSession(body) {
  values.set('gl_token', 'expired-token');
  redirectedTo = null;
  responseBody = body;
}

async function expectUnauthorizedToSettle(operation) {
  const outcome = await Promise.race([
    operation().then(() => ({ type: 'resolved' }), (error) => ({ type: 'rejected', error })),
    new Promise((_, reject) => setTimeout(() => reject(new Error('401 request did not settle')), 250)),
  ]);
  assert.equal(outcome.type, 'rejected');
  assert.equal(outcome.error.status, 401);
  assert.equal(outcome.error.redirectedToLogin, true);
  assert.equal(redirectedTo, '/login');
  assert.equal(localStorage.getItem('gl_token'), null);
}

resetSession(JSON.stringify({ detail: 'Unauthorized' }));
await expectUnauthorizedToSettle(() => GET('/protected-json'));

resetSession('<html><body>Unauthorized</body></html>');
const originalConsoleError = console.error;
console.error = () => {};
try {
  await expectUnauthorizedToSettle(() => GET('/protected-html'));
} finally {
  console.error = originalConsoleError;
}

resetSession(JSON.stringify({ detail: 'Unauthorized' }));
await expectUnauthorizedToSettle(() => downloadFile('/protected-download'));

resetSession(JSON.stringify({ detail: 'Unauthorized' }));
await expectUnauthorizedToSettle(() => uploadFile('/protected-upload', new Blob(['test'])));

console.log('PASS: all authenticated 401 paths redirect and reject without hanging.');
await vite.close();
