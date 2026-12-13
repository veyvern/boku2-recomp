cmake_minimum_required(VERSION 3.21)
project(ps2recomp_gs_frame_smoke LANGUAGES CXX)

set(PS2RECOMP_SOURCE "" CACHE PATH "Source tree of the pinned PS2Recomp revision")
set(runtime "${PS2RECOMP_SOURCE}/ps2xRuntime")
if(NOT EXISTS "${runtime}/src/lib/gs/gs_frontend.cpp")
    message(FATAL_ERROR "Pass the pinned PS2Recomp source tree as -DPS2RECOMP_SOURCE=<path>.")
endif()

add_library(gs_test_runtime STATIC
    "${runtime}/src/lib/gs/gs_frontend.cpp"
    "${runtime}/src/lib/gs/gs_cpu_backend.cpp"
    "${runtime}/src/lib/gs/ps2_gs_memory.cpp"
)
target_compile_features(gs_test_runtime PUBLIC cxx_std_20)
target_include_directories(gs_test_runtime PUBLIC "${runtime}/include")
if(MSVC)
    target_compile_options(gs_test_runtime PUBLIC /utf-8)
endif()

add_executable(gs_frame_smoke gs_frame_smoke.cpp)
target_link_libraries(gs_frame_smoke PRIVATE gs_test_runtime)
add_executable(gs_scanout_test gs_scanout_test.cpp)
target_link_libraries(gs_scanout_test PRIVATE gs_test_runtime)

if(WIN32)
    target_sources(gs_frame_smoke PRIVATE gs_frame_window.cpp)
    target_link_libraries(gs_frame_smoke PRIVATE user32 gdi32)
endif()

enable_testing()
add_test(NAME gs_synthetic_first_frame COMMAND gs_frame_smoke)
add_test(NAME gs_async_finish_frame COMMAND gs_frame_smoke --async-finish)
add_test(NAME gs_scanout_display_modes COMMAND gs_scanout_test)

add_executable(gs_ct32_upload gs_ct32_upload.cpp)
target_link_libraries(gs_ct32_upload PRIVATE gs_test_runtime)
add_test(NAME gs_ct32_upload COMMAND gs_ct32_upload)
