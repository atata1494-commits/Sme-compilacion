import test from 'node:test';
import assert from 'node:assert/strict';
import { createSmeLocalReasoningProvider } from '../src/assistant/local-runtime-adapter.js';

test('provider remains unavailable outside native Android', async () => {
  const provider = createSmeLocalReasoningProvider({ plugin: {}, isNative: () => false });
  assert.equal(provider.isAvailable(), false);
  assert.deepEqual(await provider.refreshStatus(), {
    nativeAvailable: false, modelLoaded: false, reason: 'not_android'
  });
});

test('provider refreshes native status and gates generation on loaded model', async () => {
  let calls = 0;
  const plugin = {
    async getStatus() { return { nativeAvailable: true, modelLoaded: true, availableMemoryBytes: 2000000000 }; },
    async generate(args) { calls++; return { text: 'Respuesta local' }; }
  };
  const provider = createSmeLocalReasoningProvider({ plugin, isNative: () => true });
  assert.equal(provider.isAvailable(), false);
  await provider.refreshStatus();
  assert.equal(provider.isAvailable(), true);
  assert.equal(await provider.generate({ prompt: 'Hola' }), 'Respuesta local');
  assert.equal(calls, 1);
});

test('provider refuses invalid prompts and never exposes native generation before model load', async () => {
  const plugin = {
    async getStatus() { return { nativeAvailable: true, modelLoaded: false }; },
    async generate() { throw new Error('must_not_be_called'); }
  };
  const provider = createSmeLocalReasoningProvider({ plugin, isNative: () => true });
  await provider.refreshStatus();
  await assert.rejects(provider.generate({ prompt: 'Hola' }), /local_model_not_ready/);
  await assert.rejects(provider.generate({ prompt: '   ' }), /local_model_not_ready/);
});

test('approved knowledge is bounded before native call', async () => {
  let received = '';
  const plugin = {
    async getStatus() { return { nativeAvailable: true, modelLoaded: true }; },
    async generate(args) { received = args.prompt; return { text: 'OK' }; }
  };
  const provider = createSmeLocalReasoningProvider({ plugin, isNative: () => true });
  await provider.refreshStatus();
  await provider.generate({
    prompt: 'Consulta',
    knowledge: Array.from({ length: 5 }, (_, i) => ({ titulo: 'Tema ' + i, contenido: 'Dato ' + i }))
  });
  assert.match(received, /Tema 0/);
  assert.match(received, /Tema 2/);
  assert.doesNotMatch(received, /Tema 3/);
});

test('installModel downloads once through the native installer and loads the verified file', async () => {
  const calls = [];
  const plugin = {
    async installModel() { calls.push('install'); return { path: '/private/sme-model.gguf', alreadyInstalled: false }; },
    async loadModel(args) { calls.push(args.path); return { loaded: true }; }
  };
  const provider = createSmeLocalReasoningProvider({ plugin, isNative: () => true });
  const result = await provider.installModel();
  assert.deepEqual(calls, ['install', '/private/sme-model.gguf']);
  assert.equal(result.loaded, true);
  assert.equal(provider.isAvailable(), true);
});

test('installModel is unavailable outside Android and does not invoke native methods', async () => {
  let called = false;
  const provider = createSmeLocalReasoningProvider({
    plugin: { async installModel() { called = true; } },
    isNative: () => false
  });
  await assert.rejects(provider.installModel(), /local_ai_requires_android/);
  assert.equal(called, false);
});
