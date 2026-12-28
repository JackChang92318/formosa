# How we verified kernel timing
The question was whether the kernel buffer slice was an accurate proxy for dispatch-to-retirement time. The first image-only run produced no slices. The PoCL device links firmware through the HAL (hal/README.md:98). After relinking the pinned driver with the traced SDK, K-means produced three buffer slices. Paired tracing showed starts 188 ns late and ends 601.5, 601 and 536 ns late. These offsets belong to that diagnostic workload.

```sh
python3 results/a2/slices.py results/a2/paired results/a2/paired
python3 results/a2/validate.py results/a2/accept-sm1:1 results/a2/accept-sm2:2
```

The dispatch code in fw/cp_kernel_dispatch.c marks entry before validation and sends a first-enqueue marker before the first ENQ_VALID. Both invalid exits abort. fw/cp_retire.c closes the interval before completion publication. The ledger excludes aborted launches and detects unclosed and out-of-order events. See lv/src/lv/bindings/cp/launch_ledger.h and results/a2/ledger_test.cc.

Across nine cases per geometry, both configurations recorded 116 valid intervals. SGEMM had one and SpMV had 50. The maximum activity change of any one SM fits each interval, including overlapping SM work. The four allowed fields are in results/a2/new-fields.txt. All 1,782 original numeric entries remained present. The 957 changed entries are retained in deltas.csv. Added firmware instructions can change issue timing. The counts do not identify a unique cause for every downstream difference. The A2 timing build is the reference for scaling.
