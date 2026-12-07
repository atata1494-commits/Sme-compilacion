#!/usr/bin/env bash
set -euo pipefail

: "${ANDROID_NDK:?ANDROID_NDK must point to the installed Android NDK}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$ROOT/build/local-ai-android"
LLAMA_SRC="$WORK/llama.cpp"
LLAMA_BUILD="$WORK/llama-build"
LLAMA_INSTALL="$WORK/llama-install"
JNI_BUILD="$WORK/jni-build"
JNI_OUT="$WORK/jni-libs"
JNI_LIBS="$ROOT/android/app/src/main/jniLibs/arm64-v8a"

rm -rf "$WORK"
mkdir -p "$WORK"
git clone --depth 1 --branch v1.1.1 https://github.com/ggml-org/llama.cpp.git "$LLAMA_SRC"

cmake -S "$LLAMA_SRC" -B "$LLAMA_BUILD" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 \
  -DCMAKE_ANDROID_NDK="$ANDROID_NDK" \
  -DCMAKE_INSTALL_PREFIX="$LLAMA_INSTALL" \
  -DBUILD_SHARED_LIBS=ON -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF \
  -DGGML_LLAMAFILE=OFF -DGGML_CPU_KLEIDIAI=ON \
  -DLLAMA_OPENSSL=OFF -DLLAMA_BUILD_COMMON=OFF \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_TOOLS=OFF \
  -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=OFF -DLLAMA_BUILD_APP=OFF
cmake --build "$LLAMA_BUILD" --config Release --parallel 2
cmake --install "$LLAMA_BUILD" --config Release

MAIN_ACTIVITY="$(find "$ROOT/android/app/src/main/java" -name MainActivity.java -print -quit)"
test -n "$MAIN_ACTIVITY"
PACKAGE="$(sed -n 's/^package[[:space:]]\+\([A-Za-z0-9_.]*\);/\1/p' "$MAIN_ACTIVITY" | head -n1)"
test -n "$PACKAGE"
JNI_PLUGIN_CLASS="$(echo "$PACKAGE" | tr '.' '/')/SmeLocalModelPlugin"
LLAMA_LIB_DIR="$(dirname "$(find "$LLAMA_INSTALL" -name libllama.so -print -quit)")"
test -f "$LLAMA_LIB_DIR/libllama.so"

cmake -S "$ROOT/android-local-ai/src/main/cpp" -B "$JNI_BUILD" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 \
  -DLLAMA_CPP_ROOT="$LLAMA_SRC" -DLLAMA_LIB_DIR="$LLAMA_LIB_DIR" \
  -DSME_PLUGIN_CLASS="$JNI_PLUGIN_CLASS" \
  -DCMAKE_LIBRARY_OUTPUT_DIRECTORY="$JNI_OUT"
cmake --build "$JNI_BUILD" --config Release --parallel 2

mkdir -p "$JNI_LIBS"
find "$LLAMA_INSTALL" -type f -name '*.so' -exec cp {} "$JNI_LIBS/" \;
cp "$JNI_OUT/libsme_llama_jni.so" "$JNI_LIBS/"
test -f "$JNI_LIBS/libllama.so"
test -f "$JNI_LIBS/libsme_llama_jni.so"
echo "Motor local ARM64 integrado en android/app/src/main/jniLibs/arm64-v8a para $PACKAGE (JNI $JNI_PLUGIN_CLASS)"
