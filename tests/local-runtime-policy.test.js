import test from 'node:test';
import assert from 'node:assert/strict';
import {
  SME_LOCAL_RUNTIME_PROFILE,
  getSmeLocalRuntimeConfig,
  canLoadSmeLocalModel,
  shouldUnloadSmeLocalModel,
  isSmeLocalInferenceAllowed
} from '../src/assistant/local-runtime-policy.js';

test('S20 FE profile stays deliberately below device limits', () => {
  assert.equal(SME_LOCAL_RUNTIME_PROFILE.threads, 2);
  assert.equal(SME_LOCAL_RUNTIME_PROFILE.contextTokens, 2048);
  assert.equal(SME_LOCAL_RUNTIME_PROFILE.parallelGenerations, 1);
  assert.equal(SME_LOCAL_RUNTIME_PROFILE.gpuLayers, 0);
  assert.equal(SME_LOCAL_RUNTIME_PROFILE.lockModelInMemory, false);
  assert.ok(SME_LOCAL_RUNTIME_PROFILE.maxAdditionalMemoryBytes < 1024 ** 3);
});

test('runtime config is a fresh object and keeps conservative defaults', () => {
  const first = getSmeLocalRuntimeConfig();
  const second = getSmeLocalRuntimeConfig({ maxOutputTokens: 96 });
  assert.notEqual(first, second);
  assert.equal(first.threads, 2);
  assert.equal(first.contextTokens, 2048);
  assert.equal(first.parallelGenerations, 1);
  assert.equal(second.maxOutputTokens, 96);
  assert.equal(first.maxOutputTokens, 192);
});

test('model loading requires a known memory reading and a safe reserve', () => {
  const reserve = SME_LOCAL_RUNTIME_PROFILE.minimumAvailableMemoryBytes;
  assert.equal(canLoadSmeLocalModel({ availableMemoryBytes: reserve }), true);
  assert.equal(canLoadSmeLocalModel({ availableMemoryBytes: reserve - 1 }), false);
  assert.equal(canLoadSmeLocalModel({ availableMemoryBytes: null }), false);
  assert.equal(canLoadSmeLocalModel({ availableMemoryBytes: reserve, modelFileBytes: 0 }), false);
  assert.equal(canLoadSmeLocalModel({
    availableMemoryBytes: reserve,
    modelFileBytes: SME_LOCAL_RUNTIME_PROFILE.maxModelFileBytes + 1
  }), false);
});

test('model unloads on background, prolonged idle, low memory or severe heat', () => {
  assert.equal(shouldUnloadSmeLocalModel({ appBackgrounded: true }), true);
  assert.equal(shouldUnloadSmeLocalModel({
    idleMs: SME_LOCAL_RUNTIME_PROFILE.unloadAfterIdleMs
  }), true);
  assert.equal(shouldUnloadSmeLocalModel({
    availableMemoryBytes: SME_LOCAL_RUNTIME_PROFILE.emergencyAvailableMemoryBytes - 1
  }), true);
  assert.equal(shouldUnloadSmeLocalModel({ thermalStatus: 'severe' }), true);
  assert.equal(shouldUnloadSmeLocalModel({ thermalStatus: 'moderate' }), false);
});

test('inference pauses when app is backgrounded or device reaches severe thermal state', () => {
  assert.equal(isSmeLocalInferenceAllowed(), true);
  assert.equal(isSmeLocalInferenceAllowed({ appForegrounded: false }), false);
  assert.equal(isSmeLocalInferenceAllowed({ thermalStatus: 'moderate' }), true);
  assert.equal(isSmeLocalInferenceAllowed({ thermalStatus: 'severe' }), false);
  assert.equal(isSmeLocalInferenceAllowed({ thermalStatus: 'unknown' }), false);
});
