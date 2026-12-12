cmake_minimum_required(VERSION 3.16)
project(offline_controller_test LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Core Quick Test)
include(../../cmake/OfflineDemo.cmake)

enable_testing()
add_library(offline_controller STATIC
    ../../src/AppController.cpp
    ../../src/PageSource.cpp
    "${offline_demo_header}"
)
target_include_directories(offline_controller PUBLIC ../../src PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_link_libraries(offline_controller PUBLIC Qt6::Core)

add_executable(offline_controller_test test_offline_controller.cpp)
target_link_libraries(offline_controller_test PRIVATE offline_controller)
add_test(NAME offline_controller_test COMMAND offline_controller_test)

add_executable(touch_ui_test test_touch_ui.cpp ../../src/PenCanvas.cpp ../../src/PenCanvas.h)
target_compile_definitions(touch_ui_test PRIVATE NOTEBOOK_QML_PATH="${CMAKE_CURRENT_SOURCE_DIR}/../../qml/Main.qml")
target_link_libraries(touch_ui_test PRIVATE offline_controller Qt6::Quick Qt6::Test)
add_test(NAME touch_ui_test COMMAND touch_ui_test)
set_tests_properties(touch_ui_test PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_QUICK_BACKEND=software")
