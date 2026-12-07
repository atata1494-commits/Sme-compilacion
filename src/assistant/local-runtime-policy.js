/**
 * Conservative local-inference profile for SME Android.
 *
 * Target device: Samsung Galaxy S20 FE 5G (SM-G781), 6 GB RAM.
 * The assistant must leave resources for SME, Android and other foreground work.
 * This file is policy only; it does not load a model or call a native runtime.
 */
export const SME_LOCAL_RUNTIME_PROFILE = Object.freeze({
  id: 's20fe-6gb-conservative-v1',
  model: 'Qwen3-0.6B-Instruct-GGUF-Q4_K_M',
  maxModelFileBytes: 600 * 1024 * 1024,
  maxAdditionalMemoryBytes: 850 * 1024 * 1024,
  minimumAvailableMemoryBytes: 1536 * 1024 * 1024,
  emergencyAvailableMemoryBytes: 1024 * 1024 * 1024,
  threads: 2,
  contextTokens: 2048,
  batchTokens: 64,
  microBatchTokens: 32,
  maxOutputTokens: 192,
  parallelGenerations: 1,
  gpuLayers: 0,
  memoryMapModel: true,
  lockModelInMemory: false,
  unloadAfterIdleMs: 2 * 60 * 1000,
  unloadWhenBackgrounded: true,
  pauseAtThermalStatus: 'severe',
  resumeBelowThermalStatus: 'severe'
});

const THERMAL_RANK = Object.freeze({
  none: 0,
  light: 1,
  moderate: 2,
  severe: 3,
  critical: 4,
  emergency: 5,
  shutdown: 6
});

/**
 * Returns a fresh, native-adapter-friendly config. Keep conservative defaults:
 * no GPU offload, no memory locking, one generation and two CPU threads.
 */
export function getSmeLocalRuntimeConfig(overrides = {}) {
  const profile = SME_LOCAL_RUNTIME_PROFILE;
  return {
    profileId: profile.id,
    model: profile.model,
    maxModelFileBytes: profile.maxModelFileBytes,
    maxAdditionalMemoryBytes: profile.maxAdditionalMemoryBytes,
    minimumAvailableMemoryBytes: profile.minimumAvailableMemoryBytes,
    threads: profile.threads,
    contextTokens: profile.contextTokens,
    batchTokens: profile.batchTokens,
    microBatchTokens: profile.microBatchTokens,
    maxOutputTokens: profile.maxOutputTokens,
    parallelGenerations: profile.parallelGenerations,
    gpuLayers: profile.gpuLayers,
    memoryMapModel: profile.memoryMapModel,
    lockModelInMemory: profile.lockModelInMemory,
    unloadAfterIdleMs: profile.unloadAfterIdleMs,
    unloadWhenBackgrounded: profile.unloadWhenBackgrounded,
    ...overrides
  };
}

export function canLoadSmeLocalModel({ availableMemoryBytes, modelFileBytes } = {}) {
  if (!Number.isFinite(availableMemoryBytes) || availableMemoryBytes < 0) return false;
  if (availableMemoryBytes < SME_LOCAL_RUNTIME_PROFILE.minimumAvailableMemoryBytes) return false;
  if (modelFileBytes !== undefined &&
      (!Number.isFinite(modelFileBytes) || modelFileBytes <= 0 ||
       modelFileBytes > SME_LOCAL_RUNTIME_PROFILE.maxModelFileBytes)) return false;
  return true;
}

export function shouldUnloadSmeLocalModel({
  appBackgrounded = false,
  idleMs = 0,
  availableMemoryBytes,
  thermalStatus = 'none'
} = {}) {
  const profile = SME_LOCAL_RUNTIME_PROFILE;
  const thermal = THERMAL_RANK[String(thermalStatus).toLowerCase()];
  if (appBackgrounded && profile.unloadWhenBackgrounded) return true;
  if (Number.isFinite(idleMs) && idleMs >= profile.unloadAfterIdleMs) return true;
  if (Number.isFinite(availableMemoryBytes) &&
      availableMemoryBytes < profile.emergencyAvailableMemoryBytes) return true;
  if (thermal !== undefined && thermal >= THERMAL_RANK[profile.pauseAtThermalStatus]) return true;
  return false;
}

export function isSmeLocalInferenceAllowed({ appForegrounded = true, thermalStatus = 'none' } = {}) {
  if (!appForegrounded) return false;
  const thermal = THERMAL_RANK[String(thermalStatus).toLowerCase()];
  if (thermal === undefined) return false;
  return thermal < THERMAL_RANK[SME_LOCAL_RUNTIME_PROFILE.pauseAtThermalStatus];
}
