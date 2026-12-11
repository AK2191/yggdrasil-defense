find_package(Python3 3.10 REQUIRED COMPONENTS Interpreter)

set(demo_app_dir "${CMAKE_CURRENT_LIST_DIR}/..")
set(offline_demo_header "${CMAKE_CURRENT_BINARY_DIR}/OfflineDemoData.h")
add_custom_command(
    OUTPUT "${offline_demo_header}"
    COMMAND "${Python3_EXECUTABLE}" -B "${demo_app_dir}/tools/generate_offline_demo.py" "${offline_demo_header}"
    DEPENDS
        "${demo_app_dir}/tools/generate_offline_demo.py"
        "${demo_app_dir}/tools/local_backend_chain.py"
        "${demo_app_dir}/rm_parser.py"
        "${demo_app_dir}/../backend/server.py"
        "${demo_app_dir}/tests/fixtures/public_dot.stroke.rm.b64"
        "${demo_app_dir}/tests/fixtures/public_text_multiple_lines.rm.b64"
    VERBATIM
)
