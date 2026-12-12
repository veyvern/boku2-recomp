cmake_minimum_required(VERSION 3.21)
project(ps2recomp_vif1_upload_regression LANGUAGES CXX)

set(PS2RECOMP_SOURCE "" CACHE PATH "Unmodified source tree for the pinned PS2Recomp revision")
set(runtime "${PS2RECOMP_SOURCE}/ps2xRuntime")
if(NOT EXISTS "${runtime}/src/lib/ps2_memory.cpp")
    message(FATAL_ERROR "Pass the pinned PS2Recomp source tree as -DPS2RECOMP_SOURCE=<path>.")
endif()

add_executable(vif1_upload_test
    vif1_upload_test.cpp
    "${runtime}/src/lib/ps2_memory.cpp"
    "${runtime}/src/lib/ps2_vif1_interpreter.cpp"
    "${runtime}/src/lib/ps2_ipu.cpp"
    "${runtime}/src/lib/gs/ps2_gif_arbiter.cpp"
    "${runtime}/src/lib/gs/gs_frontend.cpp"
    "${runtime}/src/lib/gs/gs_cpu_backend.cpp"
    "${runtime}/src/lib/gs/ps2_gs_memory.cpp"
)
target_compile_features(vif1_upload_test PRIVATE cxx_std_20)
target_include_directories(vif1_upload_test PRIVATE "${runtime}/include")
if(MSVC)
    target_compile_options(vif1_upload_test PRIVATE /utf-8)
endif()

enable_testing()
add_test(NAME vif1_d1_ret_tag_mpg COMMAND vif1_upload_test)
