#include <cuda_runtime.h>

#if defined(PROFILED_GEMM_NVTX3)
#include <nvtx3/nvToolsExt.h>
#else
#include <nvToolsExt.h>
#endif

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

constexpr int kTile = 16;
constexpr float kAbsoluteTolerance = 1.0e-3F;
constexpr float kRelativeTolerance = 1.0e-3F;

void check_cuda(cudaError_t result, const char* expression, const char* file,
                int line) {
  if (result == cudaSuccess) {
    return;
  }
  throw std::runtime_error(std::string(file) + ":" + std::to_string(line) +
                           ": " + expression + ": " +
                           cudaGetErrorString(result));
}

#define CUDA_CHECK(expression) \
  check_cuda((expression), #expression, __FILE__, __LINE__)

class NvtxRange {
 public:
  explicit NvtxRange(const char* name) { nvtxRangePushA(name); }
  ~NvtxRange() { nvtxRangePop(); }
  NvtxRange(const NvtxRange&) = delete;
  NvtxRange& operator=(const NvtxRange&) = delete;
};

struct Options {
  int m = 128;
  int n = 128;
  int k = 128;
  std::uint32_t seed = 17;
  int warmup = 2;
  int iterations = 5;
  std::string kernel = "both";
  bool correctness_only = false;
};

struct KernelResult {
  std::string name;
  float milliseconds = 0.0F;
  float max_absolute_error = 0.0F;
  float max_relative_error = 0.0F;
  bool correct = false;
  bool timing_recorded = false;
};

int parse_positive_int(const std::string& text, const char* option) {
  std::size_t consumed = 0;
  const long value = std::stol(text, &consumed, 10);
  if (consumed != text.size() || value <= 0 ||
      value > std::numeric_limits<int>::max()) {
    throw std::invalid_argument(std::string(option) +
                                " requires a positive integer");
  }
  return static_cast<int>(value);
}

int parse_nonnegative_int(const std::string& text, const char* option) {
  std::size_t consumed = 0;
  const long value = std::stol(text, &consumed, 10);
  if (consumed != text.size() || value < 0 ||
      value > std::numeric_limits<int>::max()) {
    throw std::invalid_argument(std::string(option) +
                                " requires a nonnegative integer");
  }
  return static_cast<int>(value);
}

Options parse_options(int argc, char** argv) {
  Options options;
  for (int index = 1; index < argc; ++index) {
    const std::string option = argv[index];
    if (option == "--correctness-only") {
      options.correctness_only = true;
      continue;
    }
    if (index + 1 >= argc) {
      throw std::invalid_argument("missing value for " + option);
    }
    const std::string value = argv[++index];
    if (option == "--m") {
      options.m = parse_positive_int(value, "--m");
    } else if (option == "--n") {
      options.n = parse_positive_int(value, "--n");
    } else if (option == "--k") {
      options.k = parse_positive_int(value, "--k");
    } else if (option == "--seed") {
      options.seed = static_cast<std::uint32_t>(
          parse_nonnegative_int(value, "--seed"));
    } else if (option == "--warmup") {
      options.warmup = parse_nonnegative_int(value, "--warmup");
    } else if (option == "--iterations") {
      options.iterations = parse_positive_int(value, "--iterations");
    } else if (option == "--kernel") {
      options.kernel = value;
    } else {
      throw std::invalid_argument("unknown option: " + option);
    }
  }
  if (options.kernel != "naive" && options.kernel != "tiled" &&
      options.kernel != "both") {
    throw std::invalid_argument("--kernel must be naive, tiled, or both");
  }
  return options;
}

std::size_t checked_elements(int rows, int columns, const char* name) {
  const auto left = static_cast<std::size_t>(rows);
  const auto right = static_cast<std::size_t>(columns);
  if (right != 0 && left > std::numeric_limits<std::size_t>::max() / right) {
    throw std::overflow_error(std::string(name) + " element count overflow");
  }
  const std::size_t elements = left * right;
  if (elements > static_cast<std::size_t>(std::numeric_limits<int>::max())) {
    throw std::overflow_error(std::string(name) +
                              " exceeds the kernel's signed indexing range");
  }
  if (elements > std::numeric_limits<std::size_t>::max() / sizeof(float)) {
    throw std::overflow_error(std::string(name) + " byte count overflow");
  }
  return elements;
}

float deterministic_value(std::size_t index, std::uint32_t seed) {
  const std::uint64_t mixed = index * 1315423911ULL + seed * 2654435761ULL;
  const int centered = static_cast<int>(mixed % 31ULL) - 15;
  return static_cast<float>(centered) / 16.0F;
}

void fill_input(std::vector<float>& values, std::uint32_t seed) {
  for (std::size_t index = 0; index < values.size(); ++index) {
    values[index] = deterministic_value(index, seed);
  }
}

void cpu_reference(const std::vector<float>& a, const std::vector<float>& b,
                   std::vector<float>& c, int m, int n, int k) {
  NvtxRange range("cpu_reference");
  for (int row = 0; row < m; ++row) {
    for (int column = 0; column < n; ++column) {
      double accumulator = 0.0;
      for (int inner = 0; inner < k; ++inner) {
        accumulator += static_cast<double>(a[row * k + inner]) *
                       static_cast<double>(b[inner * n + column]);
      }
      c[row * n + column] = static_cast<float>(accumulator);
    }
  }
}

__global__ void profiled_gemm_naive(const float* a, const float* b, float* c,
                                    int m, int n, int k) {
  const int row = blockIdx.y * blockDim.y + threadIdx.y;
  const int column = blockIdx.x * blockDim.x + threadIdx.x;
  if (row >= m || column >= n) {
    return;
  }
  float accumulator = 0.0F;
  for (int inner = 0; inner < k; ++inner) {
    accumulator += a[row * k + inner] * b[inner * n + column];
  }
  c[row * n + column] = accumulator;
}

__global__ void profiled_gemm_tiled(const float* a, const float* b, float* c,
                                    int m, int n, int k) {
  __shared__ float tile_a[kTile][kTile];
  __shared__ float tile_b[kTile][kTile];
  const int row = blockIdx.y * kTile + threadIdx.y;
  const int column = blockIdx.x * kTile + threadIdx.x;
  float accumulator = 0.0F;

  for (int base = 0; base < k; base += kTile) {
    const int a_column = base + threadIdx.x;
    const int b_row = base + threadIdx.y;
    tile_a[threadIdx.y][threadIdx.x] =
        row < m && a_column < k ? a[row * k + a_column] : 0.0F;
    tile_b[threadIdx.y][threadIdx.x] =
        b_row < k && column < n ? b[b_row * n + column] : 0.0F;
    __syncthreads();
    for (int inner = 0; inner < kTile; ++inner) {
      accumulator += tile_a[threadIdx.y][inner] *
                     tile_b[inner][threadIdx.x];
    }
    __syncthreads();
  }
  if (row < m && column < n) {
    c[row * n + column] = accumulator;
  }
}

void launch_kernel(const std::string& name, const float* a, const float* b,
                   float* c, int m, int n, int k) {
  const dim3 threads(kTile, kTile);
  const dim3 blocks((n + kTile - 1) / kTile, (m + kTile - 1) / kTile);
  if (name == "naive") {
    profiled_gemm_naive<<<blocks, threads>>>(a, b, c, m, n, k);
  } else {
    profiled_gemm_tiled<<<blocks, threads>>>(a, b, c, m, n, k);
  }
  CUDA_CHECK(cudaGetLastError());
}

KernelResult measure_kernel(const std::string& name, const Options& options,
                            const float* device_a, const float* device_b,
                            float* device_c,
                            const std::vector<float>& reference) {
  NvtxRange kernel_range(("kernel." + name).c_str());
  {
    NvtxRange warmup_range("warmup");
    for (int index = 0; index < options.warmup; ++index) {
      launch_kernel(name, device_a, device_b, device_c, options.m, options.n,
                    options.k);
    }
    CUDA_CHECK(cudaDeviceSynchronize());
  }

  KernelResult result;
  result.name = name;
  {
    NvtxRange measurement_range("measurement");
    if (options.correctness_only) {
      launch_kernel(name, device_a, device_b, device_c, options.m, options.n,
                    options.k);
      CUDA_CHECK(cudaDeviceSynchronize());
    } else {
      cudaEvent_t start = nullptr;
      cudaEvent_t stop = nullptr;
      CUDA_CHECK(cudaEventCreate(&start));
      CUDA_CHECK(cudaEventCreate(&stop));
      CUDA_CHECK(cudaEventRecord(start));
      for (int index = 0; index < options.iterations; ++index) {
        launch_kernel(name, device_a, device_b, device_c, options.m, options.n,
                      options.k);
      }
      CUDA_CHECK(cudaEventRecord(stop));
      CUDA_CHECK(cudaEventSynchronize(stop));
      float elapsed = 0.0F;
      CUDA_CHECK(cudaEventElapsedTime(&elapsed, start, stop));
      CUDA_CHECK(cudaEventDestroy(start));
      CUDA_CHECK(cudaEventDestroy(stop));
      result.milliseconds = elapsed / static_cast<float>(options.iterations);
      result.timing_recorded = true;
    }
  }

  {
    NvtxRange validation_range("validation");
    std::vector<float> observed(reference.size());
    CUDA_CHECK(cudaMemcpy(observed.data(), device_c,
                          observed.size() * sizeof(float),
                          cudaMemcpyDeviceToHost));
    result.correct = true;
    for (std::size_t index = 0; index < observed.size(); ++index) {
      if (!std::isfinite(observed[index]) || !std::isfinite(reference[index])) {
        result.correct = false;
        result.max_absolute_error = std::numeric_limits<float>::infinity();
        result.max_relative_error = std::numeric_limits<float>::infinity();
        break;
      }
      const float absolute = std::abs(observed[index] - reference[index]);
      const float denominator = std::max(std::abs(reference[index]), 1.0e-12F);
      const float relative = absolute / denominator;
      result.max_absolute_error = std::max(result.max_absolute_error, absolute);
      result.max_relative_error = std::max(result.max_relative_error, relative);
      if (absolute > kAbsoluteTolerance +
                         kRelativeTolerance * std::abs(reference[index])) {
        result.correct = false;
      }
    }
  }
  return result;
}

void print_json(const Options& options, const cudaDeviceProp& device,
                const std::vector<KernelResult>& results) {
  std::cout << "{\"record_kind\":\"teaching_kernel_observation\",";
  std::cout << "\"device\":" << std::quoted(device.name) << ',';
  std::cout << "\"compute_capability\":"
            << std::quoted(std::to_string(device.major) + "." +
                           std::to_string(device.minor))
            << ',';
  std::cout << "\"shape\":{\"m\":" << options.m << ",\"n\":"
            << options.n << ",\"k\":" << options.k << "},";
  std::cout << "\"launch\":{\"block\":[" << kTile << ',' << kTile
            << ",1],\"grid\":[" << (options.n + kTile - 1) / kTile << ','
            << (options.m + kTile - 1) / kTile
            << ",1],\"dynamic_shared_memory_bytes\":0},";
  std::cout << "\"mode\":"
            << std::quoted(options.correctness_only ? "correctness-only"
                                                    : "timed")
            << ',';
  std::cout << "\"seed\":" << options.seed << ",\"warmup\":"
            << options.warmup << ",\"iterations\":" << options.iterations
            << ",\"results\":[";
  for (std::size_t index = 0; index < results.size(); ++index) {
    if (index != 0) {
      std::cout << ',';
    }
    const KernelResult& result = results[index];
    std::cout << "{\"kernel\":" << std::quoted(result.name)
              << ",\"milliseconds\":";
    if (result.timing_recorded && std::isfinite(result.milliseconds)) {
      std::cout << std::setprecision(9) << result.milliseconds;
    } else {
      std::cout << "null";
    }
    std::cout << ",\"max_absolute_error\":";
    if (std::isfinite(result.max_absolute_error)) {
      std::cout << result.max_absolute_error;
    } else {
      std::cout << "null";
    }
    std::cout << ",\"max_relative_error\":";
    if (std::isfinite(result.max_relative_error)) {
      std::cout << result.max_relative_error;
    } else {
      std::cout << "null";
    }
    std::cout << ",\"finite_errors\":"
              << (std::isfinite(result.max_absolute_error) &&
                          std::isfinite(result.max_relative_error)
                      ? "true"
                      : "false")
              << ",\"correct\":" << (result.correct ? "true" : "false")
              << '}';
  }
  std::cout << "]}\n";
}

int run(const Options& options) {
  NvtxRange run_range("profiled_gemm");
  const std::size_t a_elements = checked_elements(options.m, options.k, "A");
  const std::size_t b_elements = checked_elements(options.k, options.n, "B");
  const std::size_t c_elements = checked_elements(options.m, options.n, "C");
  std::vector<float> host_a(a_elements);
  std::vector<float> host_b(b_elements);
  std::vector<float> reference(c_elements);
  float* device_a = nullptr;
  float* device_b = nullptr;
  float* device_c = nullptr;
  {
    NvtxRange initialization_range("initialization");
    fill_input(host_a, options.seed);
    fill_input(host_b, options.seed + 1U);
    cpu_reference(host_a, host_b, reference, options.m, options.n, options.k);
    CUDA_CHECK(cudaMalloc(&device_a, a_elements * sizeof(float)));
    CUDA_CHECK(cudaMalloc(&device_b, b_elements * sizeof(float)));
    CUDA_CHECK(cudaMalloc(&device_c, c_elements * sizeof(float)));
    CUDA_CHECK(cudaMemcpy(device_a, host_a.data(), a_elements * sizeof(float),
                          cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaMemcpy(device_b, host_b.data(), b_elements * sizeof(float),
                          cudaMemcpyHostToDevice));
  }

  std::vector<KernelResult> results;
  if (options.kernel == "naive" || options.kernel == "both") {
    results.push_back(measure_kernel("naive", options, device_a, device_b,
                                     device_c, reference));
  }
  if (options.kernel == "tiled" || options.kernel == "both") {
    results.push_back(measure_kernel("tiled", options, device_a, device_b,
                                     device_c, reference));
  }
  CUDA_CHECK(cudaFree(device_a));
  CUDA_CHECK(cudaFree(device_b));
  CUDA_CHECK(cudaFree(device_c));

  int device_index = 0;
  CUDA_CHECK(cudaGetDevice(&device_index));
  cudaDeviceProp device{};
  CUDA_CHECK(cudaGetDeviceProperties(&device, device_index));
  print_json(options, device, results);
  return std::all_of(results.begin(), results.end(),
                     [](const KernelResult& result) { return result.correct; })
             ? EXIT_SUCCESS
             : EXIT_FAILURE;
}

}  // namespace

int main(int argc, char** argv) {
  try {
    return run(parse_options(argc, argv));
  } catch (const std::exception& error) {
    std::cerr << "error: " << error.what() << '\n';
    return EXIT_FAILURE;
  }
}
