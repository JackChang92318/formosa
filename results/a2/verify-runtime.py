from pathlib import Path
import hashlib
driver=Path('.a1-cache/pocl-local/lib64/pocl/libpocl-devices-formosa.so').read_bytes()
for d in ['build-opencl','build-opencl-trace']:
    fw=Path(d+'/.gens/gpufw-embedded/gpufw.bin').read_bytes()
    print(d, hashlib.sha256(fw).hexdigest(), 'embedded',fw in driver)
    assert (fw in driver)==(d=='build-opencl')
