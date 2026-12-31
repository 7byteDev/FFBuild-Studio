# GPU support

| Capability | Linux AMD64 | Condition |
| --- | --- | --- |
| AMF | Required | Official AMD headers; matching driver/runtime |
| CUDA | Required | CUDA driver API, not CUDA SDK/NVCC |
| CUVID | Required | Compatible NVIDIA decoder and driver |
| NVDEC | Required | H.264/HEVC acceleration registered |
| NVENC | Required | H.264/HEVC/AV1 encoders registered |
| libvpl | Required | Intel oneVPL/QSV, H.264/HEVC/AV1 encoders registered |
| VAAPI | Required | libva/libdrm; H.264/HEVC encoders registered |
| D3D11VA, D3D12VA, DXVA2 | Not applicable | Windows APIs |
| OpenCL, Vulkan | Required for Full | Loader/headers and compatible ICDs |

Intel oneVPL/QSV and VAAPI cover compatible Arc and Intel iGPU generations (Iris Xe, UHD etc.) according to actual driver/hardware capability. AV1 acceleration is not supported by every GPU generation.

```bash
./bundle/ffmpeg -hwaccels
./bundle/ffmpeg -encoders | grep -E '(_nvenc|_amf|_qsv|_vaapi)'
./bundle/ffmpeg -decoders | grep -E '(cuvid|qsv)'
```

Actual physical GPU tests are separate; vendor drivers aren't installed automatically. Windows DirectX qualification is deferred.

References: [AMD AMF build documentation](https://github.com/GPUOpen-LibrariesAndSDKs/AMF/wiki/Build-FFmpeg-with-AMF-Support), [NVIDIA codec headers](https://github.com/FFmpeg/nv-codec-headers), [FFmpeg external libraries](https://ffmpeg.org/general.html).
