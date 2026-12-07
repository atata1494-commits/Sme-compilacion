cmake_minimum_required(VERSION 3.22.1)
project(sme_llama_jni LANGUAGES CXX)

if(NOT SME_PLUGIN_CLASS)
  message(FATAL_ERROR "SME_PLUGIN_CLASS must identify the generated Java plugin class")
endif()

if(NOT SME_PLUGIN_CLASS MATCHES "^[A-Za-z0-9_]+(/[A-Za-z0-9_]+)+$")
  message(FATAL_ERROR "SME_PLUGIN_CLASS must use the JNI slash-form class descriptor")
endif()

if(NOT EXISTS "${LLAMA_LIB_DIR}/libllama.so")
  message(FATAL_ERROR "libllama.so not found in LLAMA_LIB_DIR=${LLAMA_LIB_DIR}")
endif()

add_library(sme_llama_jni SHARED sme_llama_jni.cpp)
target_compile_features(sme_llama_jni PRIVATE cxx_std_17)
target_compile_definitions(sme_llama_jni PRIVATE SME_PLUGIN_CLASS="${SME_PLUGIN_CLASS}")
target_include_directories(sme_llama_jni PRIVATE "${LLAMA_CPP_ROOT}/include" "${LLAMA_CPP_ROOT}/ggml/include")
find_library(log-lib log)
find_library(android-lib android)
target_link_libraries(sme_llama_jni PRIVATE "${LLAMA_LIB_DIR}/libllama.so" ${log-lib} ${android-lib})
set_target_properties(sme_llama_jni PROPERTIES CXX_VISIBILITY_PRESET hidden VISIBILITY_INLINES_HIDDEN YES)
