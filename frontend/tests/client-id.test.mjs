import assert from 'node:assert/strict';
import { webcrypto } from 'node:crypto';
import { test } from 'node:test';
import { createClientId } from '../src/lib/client-id.ts';

function replaceCrypto(t, value) {
  const original = Object.getOwnPropertyDescriptor(globalThis, 'crypto');
  Object.defineProperty(globalThis, 'crypto', { configurable: true, value });
  t.after(() => { if (original) Object.defineProperty(globalThis, 'crypto', original); else delete globalThis.crypto; });
}

test('uses native randomUUID when available', t => {
  const expected = '12345678-1234-4234-8234-123456789abc';
  replaceCrypto(t, { randomUUID: () => expected, getRandomValues: () => { throw new Error('Fallback must not run'); } });
  assert.equal(createClientId(), expected);
});

test('creates a UUID v4 when randomUUID is unavailable on HTTP', t => {
  replaceCrypto(t, { getRandomValues: bytes => { bytes.set(Array.from({ length: 16 }, (_, index) => index)); return bytes; } });
  assert.equal(createClientId(), '00010203-0405-4607-8809-0a0b0c0d0e0f');
});

test('fallback produces distinct correctly formatted submission keys', t => {
  replaceCrypto(t, { getRandomValues: webcrypto.getRandomValues.bind(webcrypto) });
  const values = Array.from({ length: 1000 }, () => createClientId());
  assert.equal(new Set(values).size, values.length);
  for (const value of values) assert.match(value, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
});

test('does not silently use insecure randomness when Web Crypto is missing', t => {
  replaceCrypto(t, undefined);
  assert.throws(() => createClientId(), /génération sécurisée/);
});
