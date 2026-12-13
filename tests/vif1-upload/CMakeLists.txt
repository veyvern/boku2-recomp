cmake_minimum_required(VERSION 3.21)
project(ps2recomp_vif1_upload_regression LANGUAGES CXX)

set(PS2RECOMP_SOURCE "" CACHE PATH "Source tree for the pinned PS2Recomp revision")
set(runtime "${PS2RECOMP_SOURCE}/ps2xRuntime")
if(NOT EXISTS "${runtime}/src/lib/ps2_memory.cpp")
    message(FATAL_ERROR "Pass the pinned PS2Recomp source tree as -DPS2RECOMP_SOURCE=<path>.")
endif()

add_library(vif1_test_runtime STATIC
    "${runtime}/src/lib/ps2_memory.cpp"
    "${runtime}/src/lib/ps2_vif1_interpreter.cpp"
    "${runtime}/src/lib/ps2_ipu.cpp"
    "${runtime}/src/lib/gs/ps2_gif_arbiter.cpp"
    "${runtime}/src/lib/gs/gs_frontend.cpp"
    "${runtime}/src/lib/gs/gs_cpu_backend.cpp"
    "${runtime}/src/lib/gs/ps2_gs_memory.cpp"
)
target_compile_features(vif1_test_runtime PUBLIC cxx_std_20)
target_include_directories(vif1_test_runtime PUBLIC "${runtime}/include")
if(MSVC)
    target_compile_options(vif1_test_runtime PUBLIC /utf-8)
endif()

add_executable(vif1_upload_test vif1_upload_test.cpp)
target_link_libraries(vif1_upload_test PRIVATE vif1_test_runtime)
add_executable(vif1_direct_test vif1_direct_test.cpp)
target_link_libraries(vif1_direct_test PRIVATE vif1_test_runtime)

add_executable(gif_status_test gif_status_test.cpp)
target_link_libraries(gif_status_test PRIVATE vif1_test_runtime)

enable_testing()
add_test(NAME vif1_d1_ret_tag_mpg COMMAND vif1_upload_test)
add_test(NAME vif1_d1_direct_image COMMAND vif1_direct_test)
add_test(NAME gif_status_fifo_cleanup COMMAND gif_status_test)
