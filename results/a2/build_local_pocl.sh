#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

cd "$ROOT"

POCL_REV="5d5b8b9e6184938bfe1a5817a48d3e6d8c5fb415"

POCL_SRC="$ROOT/formosa-pocl-a2"
POCL_BUILD="$POCL_SRC/build-a2"
POCL_INSTALL="$POCL_SRC/install-a2"

export CMAKE_BUILD_PARALLEL_LEVEL=1

# Require an already-built FORMOSA HAL SDK.
test -f "$ROOT/outputs/out/lib/libformosa-hal.a"
test -f "$ROOT/outputs/out/lib/cmake/Formosa/FormosaConfig.cmake"

# Download the pinned PoCL source if necessary.
if [ ! -d "$POCL_SRC/.git" ]; then

    git init "$POCL_SRC"

    git -C "$POCL_SRC" remote add origin \
        https://github.com/FORMOSA-GPGPU/formosa-pocl.git

    git -C "$POCL_SRC" fetch --depth=1 origin "$POCL_REV"

    git -C "$POCL_SRC" checkout --detach FETCH_HEAD

    git -C "$POCL_SRC" submodule update \
        --init --recursive --depth 1 --jobs 1
fi

# Verify the pinned source revision.
test "$(git -C "$POCL_SRC" rev-parse HEAD)" = "$POCL_REV"

# Do not build modified tracked PoCL source files.
git -C "$POCL_SRC" diff --quiet HEAD --

# Exclude the local PoCL checkout from FORMOSA Git.
grep -qxF '/formosa-pocl-a2/' .git/info/exclude ||
    printf '\n/formosa-pocl-a2/\n' >> .git/info/exclude

# Configure PoCL using the locally built FORMOSA SDK.
cmake \
    -S "$POCL_SRC" \
    -B "$POCL_BUILD" \
    -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$POCL_INSTALL" \
    -DCMAKE_C_COMPILER="$(command -v gcc)" \
    -DCMAKE_CXX_COMPILER="$(command -v g++)" \
    -DFormosa_DIR="$ROOT/outputs/out/lib/cmake/Formosa" \
    -DWITH_LLVM_CONFIG="$(command -v llvm-config)" \
    -DLLVM_SPIRV="$(command -v llvm-spirv)" \
    -DFORMOSA_CLANG_PATH="$(command -v formosa-clang)" \
    -DLLC_TRIPLE=x86_64-unknown-linux-gnu \
    -DENABLE_SPIRV=ON \
    -DENABLE_ICD=ON \
    -DENABLE_FORMOSA=ON \
    -DENABLE_LOADABLE_DRIVERS=ON \
    -DENABLE_CUDA=OFF \
    -DENABLE_TCE=OFF \
    -DENABLE_HSA=OFF \
    -DENABLE_VULKAN=OFF \
    -DENABLE_LEVEL0=OFF \
    -DENABLE_LATEST_CXX_STD=ON \
    -DENABLE_LIBLLVMOPENCL=ON \
    -DENABLE_HOST_CPU_DEVICES=OFF \
    -DINSTALL_OPENCL_HEADERS=ON

# Build the runtime, Formosa driver and compiler tool.
cmake --build "$POCL_BUILD" \
    --target pocl-devices-formosa poclcc \
    --parallel 1

# Install without modifying the original Docker image.
cmake --install "$POCL_BUILD"

echo "Local PoCL installed at: $POCL_INSTALL"
