cmake_minimum_required(VERSION 3.20)
project(rsreader_ext4_bridge C)

if(NOT WIN32)
  message(FATAL_ERROR "El puente de RS Reader se compila para Windows.")
endif()

set(LIB_ONLY ON CACHE BOOL "Build lwext4 library only" FORCE)
set(LWEXT4_BUILD_TESTS OFF CACHE BOOL "Do not build upstream examples" FORCE)
set(LWEXT4_BUILD_SHARED_LIB OFF CACHE BOOL "Link lwext4 into one DLL" FORCE)
set(VERSION "1.0.0")
add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/../vendor/lwext4" "${CMAKE_CURRENT_BINARY_DIR}/lwext4")

add_library(rsreader_ext4 SHARED ext4_bridge.c)
target_include_directories(rsreader_ext4 PRIVATE
  "${CMAKE_CURRENT_SOURCE_DIR}/../vendor/lwext4/include"
  "${CMAKE_CURRENT_BINARY_DIR}/lwext4/include"
)
target_link_libraries(rsreader_ext4 PRIVATE lwext4)
target_compile_definitions(rsreader_ext4 PRIVATE WIN32_LEAN_AND_MEAN UNICODE _UNICODE)
if(MINGW)
  target_link_options(rsreader_ext4 PRIVATE -static -static-libgcc)
endif()
set_target_properties(rsreader_ext4 PROPERTIES
  OUTPUT_NAME "rsreader_ext4"
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/bin"
  LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/bin"
)
foreach(config DEBUG RELEASE RELWITHDEBINFO MINSIZEREL)
  set_target_properties(rsreader_ext4 PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY_${config} "${CMAKE_CURRENT_SOURCE_DIR}/bin"
    LIBRARY_OUTPUT_DIRECTORY_${config} "${CMAKE_CURRENT_SOURCE_DIR}/bin"
  )
endforeach()
