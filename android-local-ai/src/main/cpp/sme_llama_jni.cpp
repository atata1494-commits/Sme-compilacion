#include <jni.h>
#include <android/log.h>
#include <llama.h>
#include <mutex>
#include <string>
#include <vector>
#include <algorithm>
#include <cstring>

#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "SME-Llama", __VA_ARGS__)

static std::mutex g_mutex;
static llama_model * g_model = nullptr;
static llama_context * g_ctx = nullptr;
static const llama_vocab * g_vocab = nullptr;
static bool g_backend_ready = false;

static void release_locked() {
    if (g_ctx) { llama_free(g_ctx); g_ctx = nullptr; }
    if (g_model) { llama_model_free(g_model); g_model = nullptr; }
    g_vocab = nullptr;
}

static jboolean JNICALL nativeLoad(JNIEnv *env, jclass, jstring jpath, jint context, jint threads) {
    const char *path = env->GetStringUTFChars(jpath, nullptr);
    std::lock_guard<std::mutex> lock(g_mutex);
    release_locked();
    if (!g_backend_ready) { llama_backend_init(); g_backend_ready = true; }
    auto mp = llama_model_default_params();
    g_model = llama_model_load_from_file(path, mp);
    env->ReleaseStringUTFChars(jpath, path);
    if (!g_model) { LOGE("model load failed"); return JNI_FALSE; }
    auto cp = llama_context_default_params();
    cp.n_ctx = (uint32_t) std::max(512, std::min((int)context, 4096));
    cp.n_batch = cp.n_ctx;
    cp.n_ubatch = 256;
    cp.n_threads = std::max(2, std::min((int)threads, 4));
    cp.n_threads_batch = cp.n_threads;
    g_ctx = llama_init_from_model(g_model, cp);
    if (!g_ctx) { release_locked(); LOGE("context init failed"); return JNI_FALSE; }
    g_vocab = llama_model_get_vocab(g_model);
    return JNI_TRUE;
}

static jstring JNICALL nativeGenerate(JNIEnv *env, jclass, jstring jprompt, jint maxTokens) {
    const char *prompt = env->GetStringUTFChars(jprompt, nullptr);
    std::lock_guard<std::mutex> lock(g_mutex);
    if (!g_ctx || !g_vocab) { env->ReleaseStringUTFChars(jprompt, prompt); return env->NewStringUTF(""); }
    const int promptLen = (int)strlen(prompt);
    std::vector<llama_token> tokens(std::max(256, promptLen * 2 + 8));
    int32_t n = llama_tokenize(g_vocab, prompt, promptLen, tokens.data(), (int32_t)tokens.size(), true, true);
    if (n < 0) {
        tokens.resize((size_t)(-n));
        n = llama_tokenize(g_vocab, prompt, promptLen, tokens.data(), (int32_t)tokens.size(), true, true);
    }
    env->ReleaseStringUTFChars(jprompt, prompt);
    if (n <= 0) return env->NewStringUTF("");
    tokens.resize((size_t)n);
    const int contextLimit = (int) llama_n_ctx(g_ctx);
    const int generationLimit = std::max(1, std::min((int)maxTokens, 320));
    if (n >= contextLimit || n + generationLimit > contextLimit) {
        LOGE("prompt too large for context: prompt=%d output=%d context=%d", n, generationLimit, contextLimit);
        return env->NewStringUTF("");
    }
    llama_memory_clear(llama_get_memory(g_ctx), true);
    llama_batch batch = llama_batch_init(n, 0, 1);
    for (int i = 0; i < n; ++i) {
        batch.token[i] = tokens[(size_t)i];
        batch.pos[i] = i;
        batch.n_seq_id[i] = 1;
        batch.seq_id[i][0] = 0;
        batch.logits[i] = (i == n - 1);
    }
    batch.n_tokens = n;
    if (llama_decode(g_ctx, batch) != 0) { llama_batch_free(batch); return env->NewStringUTF(""); }
    llama_batch_free(batch);

    auto sp = llama_sampler_chain_default_params();
    llama_sampler *sampler = llama_sampler_chain_init(sp);
    if (!sampler) return env->NewStringUTF("");
    llama_sampler_chain_add(sampler, llama_sampler_init_top_k(40));
    llama_sampler_chain_add(sampler, llama_sampler_init_temp(0.7f));
    llama_sampler_chain_add(sampler, llama_sampler_init_dist(LLAMA_DEFAULT_SEED));
    std::string output;
    const int limit = generationLimit;
    int position = n;
    for (int step = 0; step < limit; ++step) {
        llama_token token = llama_sampler_sample(sampler, g_ctx, -1);
        llama_sampler_accept(sampler, token);
        if (llama_vocab_is_eog(g_vocab, token)) break;
        char piece[256];
        int count = llama_token_to_piece(g_vocab, token, piece, sizeof(piece), 0, true);
        if (count > 0) output.append(piece, (size_t)count);
        llama_batch next = llama_batch_init(1, 0, 1);
        next.token[0] = token;
        next.pos[0] = position++;
        next.n_seq_id[0] = 1;
        next.seq_id[0][0] = 0;
        next.logits[0] = true;
        next.n_tokens = 1;
        if (llama_decode(g_ctx, next) != 0) { llama_batch_free(next); break; }
        llama_batch_free(next);
    }
    llama_sampler_free(sampler);
    return env->NewStringUTF(output.c_str());
}

static void JNICALL nativeUnload(JNIEnv *, jclass) {
    std::lock_guard<std::mutex> lock(g_mutex);
    release_locked();
}

#ifndef SME_PLUGIN_CLASS
#error "SME_PLUGIN_CLASS must be set to the generated Java plugin class"
#endif

extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM *vm, void *) {
    JNIEnv *env = nullptr;
    if (vm->GetEnv(reinterpret_cast<void **>(&env), JNI_VERSION_1_6) != JNI_OK) return JNI_ERR;
    jclass plugin = env->FindClass(SME_PLUGIN_CLASS);
    if (!plugin) return JNI_ERR;
    JNINativeMethod methods[] = {
        {const_cast<char *>("nativeLoad"), const_cast<char *>("(Ljava/lang/String;II)Z"), reinterpret_cast<void *>(nativeLoad)},
        {const_cast<char *>("nativeGenerate"), const_cast<char *>("(Ljava/lang/String;I)Ljava/lang/String;"), reinterpret_cast<void *>(nativeGenerate)},
        {const_cast<char *>("nativeUnload"), const_cast<char *>("()V"), reinterpret_cast<void *>(nativeUnload)}
    };
    if (env->RegisterNatives(plugin, methods, sizeof(methods) / sizeof(methods[0])) != JNI_OK) return JNI_ERR;
    return JNI_VERSION_1_6;
}
