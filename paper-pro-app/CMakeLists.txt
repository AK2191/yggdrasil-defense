cmake_minimum_required(VERSION 3.16)

project(remarkable_ai_notebook VERSION 0.1 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 REQUIRED COMPONENTS Quick)

qt_standard_project_setup(REQUIRES 6.5)

include(cmake/OfflineDemo.cmake)
qt_add_executable(remarkable_ai_notebook
    main.cpp
    src/AppController.cpp
    src/AppController.h
    src/PenCanvas.cpp
    src/PenCanvas.h
    src/PageSource.cpp
    src/PageSource.h
    "${offline_demo_header}"
)
target_include_directories(remarkable_ai_notebook PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")

qt_add_qml_module(remarkable_ai_notebook
    URI RemarkableAiNotebook
    VERSION 1.0
    QML_FILES
        qml/Main.qml
)

target_link_libraries(remarkable_ai_notebook PRIVATE Qt6::Quick)

install(TARGETS remarkable_ai_notebook
    BUNDLE DESTINATION .
    RUNTIME DESTINATION bin
)
