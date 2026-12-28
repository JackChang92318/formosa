export FORMOSA_POCL_PREFIX=/workspace/.a1-cache/pocl-local
export OCL_ICD_VENDORS="$FORMOSA_POCL_PREFIX/etc/OpenCL/vendors/pocl.icd"
export POCL_DEVICES=formosa
export PATH="$FORMOSA_POCL_PREFIX/bin:$PATH"
test -s "$OCL_ICD_VENDORS"
cat "$OCL_ICD_VENDORS"
echo
sha256sum "$FORMOSA_POCL_PREFIX"/lib64/pocl/libpocl-devices-formosa.so
