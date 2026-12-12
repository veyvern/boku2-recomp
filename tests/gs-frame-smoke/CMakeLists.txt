cmake_minimum_required(VERSION 3.21)
project(ps2recomp_gs_frame_smoke LANGUAGES CXX)

set(PS2RECOMP_SOURCE "" CACHE PATH "Unmodified source tree of the pinned PS2Recomp revision")
set(runtime "${PS2RECOMP_SOURCE}/ps2xRuntime")
if(NOT EXISTS "${runtime}/src/lib/gs/gs_frontend.cpp")
    message(FATAL_ERROR "Pass the pinned PS2Recomp source tree as -DPS2RECOMP_SOURCE=<path>.")
endif()

add_executable(gs_frame_smoke
    gs_frame_smoke.cpp
    "${runtime}/src/lib/gs/gs_frontend.cpp"
    "${runtime}/src/lib/gs/gs_cpu_backend.cpp"
    "${runtime}/src/lib/gs/ps2_gs_memory.cpp"
)
target_compile_features(gs_frame_smoke PRIVATE cxx_std_20)
target_include_directories(gs_frame_smoke PRIVATE "${runtime}/include")
if(MSVC)
    target_compile_options(gs_frame_smoke PRIVATE /utf-8)
endif()

if(WIN32)
    target_sources(gs_frame_smoke PRIVATE gs_frame_window.cpp)
    target_link_libraries(gs_frame_smoke PRIVATE user32 gdi32)
endif()

enable_testing()
add_test(NAME gs_synthetic_first_frame COMMAND gs_frame_smoke)
