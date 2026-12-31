# Hardware support

Hardware compilation requirements are part of every profile. The build host need not contain the target GPU; separate runtime libraries/drivers and compatible silicon are required to use the resulting binary.

| Capability | Vendor/use | Compile requirement |
| --- | --- | --- |
| amf | AMD Radeon / supported GPUs | AMF plus H.264/HEVC/AV1 encoder registration |
| cuda | NVIDIA | CUDA hardware context |
| cuvid | NVIDIA | CUVID plus H.264/HEVC decoder registration |
| nvdec | NVIDIA | NVDEC plus H.264/HEVC hwaccel registration |
| nvenc | NVIDIA | H.264/HEVC/AV1 NVENC encoders |
| libvpl | Intel oneVPL / QSV | H.264/HEVC/AV1 QSV encoders |
| vaapi | Intel/AMD and compatible drivers | H.264/HEVC VAAPI encoder registration |
| d3d11va | Windows Direct3D 11 | D3D11VA hardware acceleration |
| d3d12va | Windows Direct3D 12 | D3D12VA hardware acceleration |
| dxva2 | Windows DirectX | DXVA2 hardware acceleration |

Availability varies by version, architecture and toolchain. The audit uses explicit exceptions as described in [CAPABILITIES.md](CAPABILITIES.md).

## Intel

Use Intel oneVPL dispatcher (libvpl) and the appropriate runtime implementation. Intel Iris Xe, Arc integrated/discrete GPU families, and supported UHD graphics differ by generation. Older Intel graphics may require a legacy Intel Media SDK runtime behind the dispatcher; do not attempt to enable mutually exclusive FFmpeg build flags libmfx and libvpl simultaneously.

On Linux QSV typically derives from VAAPI, requiring the appropriate render node (/dev/dri/renderD*) and Intel media driver/runtime. On Windows oneVPL uses a suitable Direct3D device and vendor driver.

See [Intel libvpl](https://github.com/intel/libvpl) and [Intel media-driver](https://github.com/intel/media-driver).

## AMD and NVIDIA

AMD AMF compile support is separate from installing the AMD runtime and firmware. Linux AMF runtime support is distribution-dependent. VAAPI can be another AMD path where supported. NVIDIA NVENC/NVDEC/CUVID compile support depends on NVIDIA Video Codec SDK headers (ffnvcodec); new header versions can increase minimum driver or GPU requirements. Qualify the chosen SDK revision for older GPUs.

References: [AMD official build guide](https://github.com/GPUOpen-LibrariesAndSDKs/AMF/wiki/Build-FFmpeg-with-AMF-Support), [FFmpeg codecs](https://ffmpeg.org/ffmpeg-codecs.html), [FFmpeg hardware acceleration](https://ffmpeg.org/ffmpeg.html).

## Runtime inventory and tests

~~~bash
./ffbuild inspect /absolute/path/to/ffmpeg
python3 tools/gpu_probe.py --binary /absolute/path/to/ffmpeg --backend qsv
python3 tools/gpu_probe.py --binary /absolute/path/to/ffmpeg --backend nvenc
python3 tools/gpu_probe.py --binary /absolute/path/to/ffmpeg --backend amf
python3 tools/gpu_probe.py --binary /absolute/path/to/ffmpeg --backend vaapi --device /dev/dri/renderD128
~~~

These optional tests encode 30 synthetic H.264 frames using the requested hardware encoder without software fallback. A success is only a minimal runtime test for that encoder/machine, not every codec, decoding path, format, or GPU generation. GPU passthrough into Docker containers is configured separately. No driver is silently installed/replaced.

Compile-time manifests always report hardware_runtime_verified: false; the physical smoke test emits its own JSON report. Archive it alongside the matching manifest for release review.
