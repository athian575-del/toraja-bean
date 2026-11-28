import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const pagePath = path.resolve(__dirname, '../src/pages/SalesPaymentsPage.jsx');
const content = fs.readFileSync(pagePath, 'utf8');

// 1. Pastikan tidak ada lagi penggunaan `open={createOpen}` pada komponen Modal
assert.equal(
  content.includes('open={createOpen}'),
  false,
  'CRITICAL: SalesPaymentsPage.jsx masih menggunakan prop open={createOpen} yang diabaikan Modal.jsx'
);

// 2. Pastikan prop yang digunakan adalah `isOpen={createOpen}`
assert.equal(
  content.includes('isOpen={createOpen}'),
  true,
  'CRITICAL: SalesPaymentsPage.jsx harus menggunakan prop isOpen={createOpen}'
);

console.log('PASS: SalesPaymentsPage Modal isOpen prop contract verified successfully.');
