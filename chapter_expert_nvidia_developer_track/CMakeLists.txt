cmake_minimum_required(VERSION 3.24)

project(expert_nvidia_developer_track LANGUAGES CXX CUDA)

if(NOT DEFINED CMAKE_CUDA_ARCHITECTURES OR
   "${CMAKE_CUDA_ARCHITECTURES}" STREQUAL "" OR
   "${CMAKE_CUDA_ARCHITECTURES}" MATCHES "^(native|all|all-major)$")
  message(FATAL_ERROR
    "Set an explicit CUDA architecture, for example "
    "-DCMAKE_CUDA_ARCHITECTURES=90")
endif()

foreach(cuda_architecture IN LISTS CMAKE_CUDA_ARCHITECTURES)
  if(NOT "${cuda_architecture}" MATCHES "^[0-9]+(-real|-virtual)?$")
    message(FATAL_ERROR
      "Unsupported CUDA architecture '${cuda_architecture}'; use explicit "
      "numeric architecture values such as 90 or 100-real")
  endif()
endforeach()

find_package(CUDAToolkit REQUIRED)

add_executable(profiled_gemm src/profiled_gemm.cu)
set_target_properties(profiled_gemm PROPERTIES
  CXX_STANDARD 17
  CXX_STANDARD_REQUIRED YES
  CUDA_STANDARD 17
  CUDA_STANDARD_REQUIRED YES
  CUDA_SEPARABLE_COMPILATION OFF)

target_compile_options(profiled_gemm PRIVATE
  $<$<COMPILE_LANGUAGE:CXX>:-Wall>
  $<$<COMPILE_LANGUAGE:CXX>:-Wextra>
  $<$<COMPILE_LANGUAGE:CXX>:-Wpedantic>
  $<$<COMPILE_LANGUAGE:CUDA>:-lineinfo>)
target_link_libraries(profiled_gemm PRIVATE CUDA::cudart)

if(TARGET CUDA::nvtx3)
  target_link_libraries(profiled_gemm PRIVATE CUDA::nvtx3)
  target_compile_definitions(profiled_gemm PRIVATE PROFILED_GEMM_NVTX3=1)
elseif(TARGET CUDA::nvToolsExt)
  target_link_libraries(profiled_gemm PRIVATE CUDA::nvToolsExt)
else()
  message(FATAL_ERROR "The CUDA toolkit does not provide an NVTX CMake target")
endif()
