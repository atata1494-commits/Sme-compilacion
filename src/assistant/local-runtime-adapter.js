export function createSmeLocalReasoningProvider({
  plugin = {},
  isNative = () => false
} = {}) {
  let status = { nativeAvailable: false, modelLoaded: false };
  let refreshPromise = null;

  return Object.freeze({
    id: 'sme-local-llama-cpp',

    isAvailable() {
      return Boolean(isNative() && status.nativeAvailable && status.modelLoaded);
    },

    getStatus() {
      return { ...status };
    },

    async refreshStatus() {
      if (!isNative()) {
        status = { nativeAvailable: false, modelLoaded: false, reason: 'not_android' };
        return { ...status };
      }
      if (refreshPromise) return refreshPromise;
      refreshPromise = (typeof plugin.ensureReady === 'function' ? plugin.ensureReady() : plugin.getStatus())
        .then(value => {
          status = {
            nativeAvailable: value?.nativeAvailable === true,
            modelLoaded: value?.modelLoaded === true,
            availableMemoryBytes: Number(value?.availableMemoryBytes) || 0,
            lowMemory: value?.lowMemory === true
          };
          return { ...status };
        })
        .catch(() => {
          status = { nativeAvailable: false, modelLoaded: false, reason: 'native_bridge_unavailable' };
          return { ...status };
        })
        .finally(() => { refreshPromise = null; });
      return refreshPromise;
    },

    async installModel() {
      if (!isNative()) throw new Error('local_ai_requires_android');
      if (typeof plugin.installModel !== 'function') throw new Error('local_model_installer_unavailable');
      const installed = await plugin.installModel();
      if (typeof installed?.path !== 'string' || !installed.path) throw new Error('local_model_install_path_missing');
      const loaded = await this.loadModel(installed.path);
      return { ...installed, loaded: loaded?.loaded === true };
    },

    async loadModel(path) {
      if (!isNative()) throw new Error('local_ai_requires_android');
      if (typeof path !== 'string' || !path.trim()) throw new Error('model_path_required');
      const result = await plugin.loadModel({ path: path.trim() });
      status = { ...status, nativeAvailable: true, modelLoaded: result?.loaded === true };
      return result;
    },

    async generate({ prompt, knowledge = [] } = {}) {
      if (!this.isAvailable()) throw new Error('local_model_not_ready');
      if (typeof prompt !== 'string' || !prompt.trim() || prompt.length > 10000) {
        throw new Error('invalid_local_prompt');
      }
      const approved = Array.isArray(knowledge)
        ? knowledge.slice(0, 3).map(item => {
            const record = item?.record || item;
            const title = String(record?.titulo || '').slice(0, 160);
            const content = String(record?.contenido || '').slice(0, 1800);
            return title && content ? title + ': ' + content : '';
          }).filter(Boolean)
        : [];
      const composed = approved.length
        ? prompt + '\n\nConocimiento operativo aprobado de SME (usalo solo si es pertinente):\n' + approved.join('\n\n')
        : prompt;
      const result = await plugin.generate({ prompt: composed, maxTokens: 192 });
      const text = String(result?.text || '').trim();
      if (!text) throw new Error('empty_local_response');
      return text;
    },

    async unload() {
      if (!isNative()) return { unloaded: true };
      const result = await plugin.unload();
      status = { ...status, modelLoaded: false };
      return result;
    }
  });
}

