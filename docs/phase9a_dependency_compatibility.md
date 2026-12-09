# Phase 9A dependency compatibility

First target is the current PlantPal Apple Silicon environment with Python 3.11 and CPU inference. Keep the application lock and resolve a separate optional recognition layer. The assessment uses installed distribution metadata from both venvs, the Lab's `requirements-phase8.txt` and publisher package indexes. It establishes declared compatibility and wheel availability. Lock resolution, native imports and inference parity in the integrated application are pending Phase 9B.

## Compatibility by package

| Component | PlantPal baseline | Lab API / checkpoint evidence | Phase 9B proposal |
| --- | --- | --- | --- |
| Python | 3.11.18, target 3.11 | 3.12.16 | Keep 3.11. The inference stack supports it with the NumPy and NetworkX changes below. |
| Django | 5.2.18 | 5.2.20 | Keep 5.2.18 for this integration. The inference engine has no Django patch dependency, and Django 5.2 supports both Python versions. [Django compatibility](https://docs.djangoproject.com/en/5.2/releases/5.2/#python-compatibility) |
| DRF / dotenv | 3.18.3 / 1.2.4 | Standalone service uses Django views and does not include either package | Keep both and use DRF for the application endpoint. |
| Torch | Absent | 2.15.0, requires Python ≥3.11 | Start with the same version and native CPU-capable wheel. Use matching official `+cpu` builds where published for the target. [Torch release files](https://pypi.org/project/torch/2.15.0/#files) · [CPU index](https://download.pytorch.org/whl/cpu/torch/) |
| TorchVision | Absent | 0.29.2, requires Python ≥3.10 (excludes 3.14.1), Torch ≥2.14.0, NumPy and Pillow ≥5.3.0 excluding 8.3.* | Start with 0.29.2 paired with Torch 2.15.0 as tested in the Lab. Check native imports and transforms from the target platform build. [TorchVision release files](https://pypi.org/project/torchvision/0.29.2/#files) · [CPU index](https://download.pytorch.org/whl/cpu/torchvision/) |
| timm | Absent | 1.0.31, requires Python ≥3.10 | Use 1.0.31 with its declared Torch, TorchVision, PyYAML, huggingface-hub and Safetensors dependencies. Instantiate the local architecture with pretrained disabled. |
| Safetensors | Absent | 0.8.0, requires Python ≥3.10 | Use 0.8.0 and strict local CPU load before moving model state to the selected device. |
| Pillow | 13.0.0 | 13.0.0, requires Python ≥3.11 | Reuse 13.0.0 for both existing covers and the inference decoder. Test native JPEG/PNG/WebP decoding, EXIF and corruption handling. |
| NumPy | Absent | 2.5.5 requires Python ≥3.12 | Use `numpy==2.4.6` as the first Python 3.11 candidate, required by TorchVision even with standard-library ranking. Verify preprocessing and score parity. [NumPy 2.4.6 metadata](https://pypi.org/project/numpy/2.4.6/#files) |
| NetworkX | Absent | 3.7 requires Python ≥3.12 (excludes 3.14.1) | Use `networkx==3.6.1` as the first Python 3.11 candidate. It meets the installed Torch wheel's `networkx>=2.5.1` requirement. [NetworkX 3.6.1 metadata](https://pypi.org/project/networkx/3.6.1/#files) |
| Django support pins | asgiref 3.12.1, sqlparse 0.6.0, tzdata 2026.5 | asgiref 3.13.0, sqlparse 0.6.1, tzdata 2026.6 | Preserve the existing application pins. They support the current Django environment and the inference code has no dependency on the Lab revisions. |

## Proposed dependency files

`backend/requirements-recognition.txt` will list four direct dependencies. On macOS arm64, start with:

```text
torch==2.15.0
torchvision==0.29.2
timm==1.0.31
safetensors==0.8.0
```

`backend/requirements-recognition-lock-macos-arm64.txt` will resolve those pins alongside `backend/requirements-lock.txt`, with the existing application versions constrained and one resolved version per package. Include the compatible NumPy and NetworkX pins and record exact wheel filenames, hashes and package sources. The Lab's wheel metadata identifies the following supporting dependency groups to carry into resolution:

| Dependency group | Supporting packages |
| --- | --- |
| Torch | filelock, typing-extensions ≥4.13, setuptools ≥77.0.3, SymPy ≥1.13.3 with mpmath, NetworkX, Jinja2 with MarkupSafe, fsspec. Read target-wheel markers for any additional platform-specific dependencies. |
| TorchVision | NumPy, Torch and the existing Pillow pin. |
| timm | PyYAML, huggingface-hub and Safetensors plus Torch and TorchVision. |
| Lab's huggingface-hub 2.5.0 candidate | click, filelock, fsspec, architecture-marked hf-xet, httpx2, packaging, PyYAML, tqdm and typing-extensions. The observed httpx2 closure adds httpcore2, anyio, h11, idna and truststore with platform markers. Reuse compatible Lab pins where they resolve. |

The package keeps test execution in Django's existing test runner. The inference layer excludes plotting, pandas, SciPy/scikit-learn, joblib, pytest, training tools and torchvision model-zoo weights. The default setup still uses the baseline lock on hosts that only need manual guides. Apply the optional layer in an isolated candidate venv before selecting it for the application's local launcher. Record resolution and `pip check`, then verify that JPEG/PNG/WebP decoding, strict state loading and the frozen preprocess/rank contracts hold under the Python 3.11 wheel set. This phase performed metadata inspection only.

## Platform and serving constraints

| Target | Evidence and constraints |
| --- | --- |
| Apple Silicon macOS | Publisher files list CPython 3.11 Torch 2.15.0 and Python 3 TorchVision 0.29.2 arm64 wheels tagged macOS 14+. CPU is the initial execution profile. Explicit MPS requires a compatible Metal runtime and an available MPS backend. Current PyTorch 2.15 docs cite macOS 15+ for MPS availability. Validate `torch.backends.mps.is_built()` and `is_available()` and run separate same-device parity. [Torch wheel files](https://pypi.org/project/torch/2.15.0/#files) · [TorchVision wheel files](https://pypi.org/project/torchvision/0.29.2/#files) · [PyTorch MPS documentation](https://docs.pytorch.org/docs/stable/notes/mps.html) |
| Linux glibc x86-64 / arm64 | Official indexes list the candidate CPU pair using manylinux glibc 2.28+ tags. Resolve explicit CPU wheel sources and verify native imports on the chosen distro and architecture. Alpine/musl or older glibc have no matching wheels in this proposed set. [Torch CPU wheels](https://download.pytorch.org/whl/cpu/torch/) · [TorchVision CPU wheels](https://download.pytorch.org/whl/cpu/torchvision/) |
| Windows x86-64 | The official CPU pair is listed. Needs a Windows-specific lock and runtime smoke test before claiming recognition support. Install matching builds of both Torch packages. [Torch CPU wheels](https://download.pytorch.org/whl/cpu/torch/) · [TorchVision CPU wheels](https://download.pytorch.org/whl/cpu/torchvision/) |
| Intel macOS / Windows ARM64 | The inspected versions lack a complete matching native CPU pair for these targets. Check availability independently before extending recognition support. Manual preview and guides can run on the existing application stack. [Torch release files](https://pypi.org/project/torch/2.15.0/#files) · [TorchVision release files](https://pypi.org/project/torchvision/0.29.2/#files) · [TorchVision CPU wheels](https://download.pytorch.org/whl/cpu/torchvision/) |

An already provisioned PlantPal instance should recognize with network access unavailable. Package installation and local artifact provisioning happen before enablement. The 6.18 MB checkpoint measures only the weight file. Native wheels, libraries, decoded images and per-process model state increase disk and memory needs. Measure resident memory and cold/warm response time in the intended server, keep worker and thread counts bounded, and configure ingress body and read time limits before any network-facing deployment. This assessment targets a local coursework runtime.
