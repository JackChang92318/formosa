#!/usr/bin/env bash

FORMOSA_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

export FORMOSA_POCL_PREFIX="$FORMOSA_ROOT/formosa-pocl-a2/install-a2"

export OCL_ICD_VENDORS="$FORMOSA_POCL_PREFIX/etc/OpenCL/vendors/pocl.icd"

export POCL_DEVICES=formosa

export LD_LIBRARY_PATH="$FORMOSA_POCL_PREFIX/lib64:$FORMOSA_POCL_PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

export PATH="$FORMOSA_POCL_PREFIX/bin:$PATH"

echo "Local PoCL activated: $FORMOSA_POCL_PREFIX"
