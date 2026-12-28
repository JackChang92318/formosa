# A1 — Environment Setup and Version Pinning

## What had to stay fixed
A1 compares simulator counters across repeated executions. A checkout, a container and a workload each identify a different part of the experiment. The checkout records the model and test definitions. The container selects the installed tools and OpenCL runtime. The collector records the arguments, configuration and file hashes for each case.

## Host and checkout
The environment record in `results/versions.txt` starts at 2026-12-28T15:59:44+08:00. Ubuntu 26.04.1 LTS ran on WSL2 kernel `6.18.58.1-microsoft-standard-WSL2`. The x86_64 host exposed eight logical CPUs, 8,134,308 KiB RAM and 8,388,608 KiB swap. The ext4 workspace had 953 GiB available at verification.

The A1 checkout was clean and detached with no Git links. The following checks apply to the historical checkout. Leave the later development branch in place.

```sh
git rev-parse HEAD
git status --short --branch
git submodule status
sha256sum flake.lock
```

| Record | Expected value |
|---|---|
| FORMOSA HEAD | `8cfb9d9788acb808349ea19f29c368241af3bbe4` |
| LLVM | `f5837fa686b00a2dc4c8cdf79b900b39189e8fdb` |
| PoCL | `5d5b8b9e6184938bfe1a5817a48d3e6d8c5fb415` |
| Mesa | `a3dc4c344de16e4f7a016030415c343b0bceaaa5` |
| Lock file SHA-256 | `a37f135aea8b61f670102817cb61f224393f58872ece60041f747dff9c6c2ecb` |

The companion revisions come from `flake.nix` and `flake.lock`. The PoCL input includes submodules. See `results/logs/companions.txt` for the upstream lookups. These source pins alone cannot attest to the build history of every installed binary.

## Image and shell initialization
Docker Desktop 4.103.0 exposed Engine 29.10.2. The original shell lacked active Docker group membership. Starting a fresh Ubuntu login restored access without changing socket permissions. The image was already local. Inspect it from the repository root using the saved reference.

```sh
image=$(sed -n 's/^Image reference: //p' results/versions.txt)
docker image inspect "$image" --format '{{.Os}}/{{.Architecture}} {{.Id}} {{.RepoDigests}}'
```

The recorded image had 100 layers and occupied 9,319,297,004 bytes. Its linux/amd64 manifest digest was `sha256:a443b4248538a1fee79bb797a50a432bf1ea5ca84841057c88179a687e7a1573`. The registry tag includes a different SHA from the checkout. The bind mount supplies the source under test.

The helper in `results/tools/run` checks HEAD, the lock hash and image reference before invoking Docker. It hardcodes the original WSL location. On a separate replay checkout, review that path in a private copy first. Preserve the image entrypoint, `--pull=never`, `--rm`, the host UID/GID mapping and the working directory `/workspace`. The shell sources the unique Nix shell initialization file. Temporary paths and HOME point to an executable tmpfs at `/tmp` with mode 1777.

## Tool and runtime checks
| Tool | Recorded version |
|---|---|
| Xmake | 3.0.4+19800101 |
| Python | 3.13.11 |
| Clang | 20.1.8 |
| CMake | 4.1.2 |
| Ninja | 1.13.1 |
| Git | 2.51.2 |

```sh
xmake workflow check
xmake workflow list
clinfo -l
```

Both workflow checks returned zero and listed OpenCL and release support. The registered PoCL ICD resolved to a readable `libpocl.so.2.17.0`. The standalone query listed Portable Computing Language and returned zero while reporting a missing agent socket. No GPU appeared in that query. We retained the ICD configuration and deferred functional confirmation to the [simulator-backed test](A1-validation.md).

The temporary home also explained why a cold container could not retain Xmake repositories. [Build recovery](A1-build.md) describes the persistent cache and the separate dataset dependency.
