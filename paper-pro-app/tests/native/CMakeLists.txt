cmake_minimum_required(VERSION 3.16)
project(offline_controller_test LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Core)
include(../../cmake/OfflineDemo.cmake)

enable_testing()
add_executable(offline_controller_test
    test_offline_controller.cpp
    ../../src/AppController.cpp
    ../../src/PageSource.cpp
    "${offline_demo_header}"
)
target_include_directories(offline_controller_test PRIVATE ../../src "${CMAKE_CURRENT_BINARY_DIR}")
target_link_libraries(offline_controller_test PRIVATE Qt6::Core)
add_test(NAME offline_controller_test COMMAND offline_controller_test)
