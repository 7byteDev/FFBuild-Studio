# Source and library catalog

Official upstream archives were retrieved and hashed. Exact versions and commits are pinned in config/source-lock.json. The package resolver uses signed Ubuntu 26.04 repositories where suitable; source recipes cover missing integrations.

## Locked upstream source integrations

| Integration | Release | Official upstream | SHA-256 (first 12 chars) |
| --- | --- | --- | --- |
| libaribcaption | v1.1.2 | [libaribcaption](https://github.com/xqq/libaribcaption) | 9f91ac8f677f |
| libastcenc | 5.7.1 | [astc-encoder](https://github.com/ARM-software/astc-encoder) | 2dab18a2d896 |
| libdavs2 | 1.7 | [davs2](https://github.com/pkuvcl/davs2) | 6fe95220dd00 |
| libilbc | v3.0.4 | [libilbc](https://github.com/TimothyGu/libilbc) | 2408369f41cf |
| liblcevc-dec | 4.3.2 | [LCEVCdec](https://github.com/v-novaltd/LCEVCdec) | a981a7414cf4 |
| liboapv | v1.1.4.0 | [openapv](https://github.com/AcademySoftwareFoundation/openapv) | 9e6b3f1521db |
| libquirc | v1.2 | [quirc](https://github.com/dlbeer/quirc) | bae99cf0debe |
| libsvtjpegxs | v0.10.0 | [SVT-JPEG-XS](https://github.com/OpenVisualCloud/SVT-JPEG-XS) | 687d8179ea8f |
| libuavs3d | 1.2 | [uavs3d](https://github.com/uavs3/uavs3d) | 1c1eb778b608 |
| libvvenc | v1.14.0 | [vvenc](https://github.com/fraunhoferhhi/vvenc) | ff5fc731d0c1 |
| libxavs2 | 1.4 | [xavs2](https://github.com/pkuvcl/xavs2) | 48d69abb070e |
| libxevd | v0.8.0 | [xevd](https://github.com/mpeg5/xevd) | 7f1ba492190e |
| libxeve | v0.7.1 | [xeve](https://github.com/mpeg5/xeve) | 466013086a95 |
| amf | v1.5.3 | [AMF](https://github.com/GPUOpen-LibrariesAndSDKs/AMF) | 0f521ad98041 |
| ilbc-abseil | submodule | [abseil-cpp](https://github.com/abseil/abseil-cpp) | 6bb5efd152cb |
| fdk3 | v3.0.0 | [fdk-aac](https://github.com/mstorsjo/fdk-aac) | ac9682b35f6e |
| libmpeghdec | r4.0.1 | [mpeghdec](https://github.com/Fraunhofer-IIS/mpeghdec) | 2bb89e29027f |
| nvcodec | n12.1.14.0 | [nv-codec-headers](https://github.com/FFmpeg/nv-codec-headers) | e30d4791fd38 |

## Dependency catalog

| Feature | Ubuntu development package(s) | Source recipe when required |
| --- | --- | --- |
| amf | libamf-dev | amf (forced) |
| chromaprint | libchromaprint-dev | — |
| cuda | libffmpeg-nvenc-dev | nvcodec |
| cuvid | libffmpeg-nvenc-dev | nvcodec |
| frei0r | frei0r-plugins-dev | — |
| ladspa | ladspa-sdk | — |
| lcms2 | liblcms2-dev | — |
| libaom | libaom-dev | — |
| libaribb24 | libaribb24-dev | — |
| libaribcaption | libaribcaption-dev | libaribcaption |
| libass | libass-dev | — |
| libastcenc | libastcenc-dev | libastcenc (forced) |
| libbluray | libbluray-dev | — |
| libbs2b | libbs2b-dev | — |
| libcaca | libcaca-dev | — |
| libcdio | libcdio-paranoia-dev, libcdio-dev | — |
| libcodec2 | libcodec2-dev | — |
| libdav1d | libdav1d-dev | — |
| libdavs2 | libdavs2-dev | libdavs2 |
| libdvdnav | libdvdnav-dev | — |
| libdvdread | libdvdread-dev | — |
| libfdk-aac | — | fdk3 (forced) |
| libfdk-xhe-aac | — | fdk3 (forced) |
| libflite | flite1-dev | — |
| libfontconfig | libfontconfig1-dev | — |
| libfreetype | libfreetype-dev | — |
| libfribidi | libfribidi-dev | — |
| libharfbuzz | libharfbuzz-dev | — |
| libilbc | libilbc-dev | libilbc |
| libjxl | libjxl-dev | — |
| liblc3 | liblc3-dev | — |
| liblcevc-dec | liblcevc-dec-dev | liblcevc-dec |
| liblensfun | liblensfun-dev | — |
| libmodplug | libmodplug-dev | — |
| libmp3lame | libmp3lame-dev | — |
| libmpeghdec | libmpeghdec-dev | libmpeghdec |
| libmysofa | libmysofa-dev | — |
| liboapv | liboapv-dev | liboapv |
| libopencolorio | libopencolorio-dev | — |
| libopus | libopus-dev | — |
| libplacebo | libplacebo-dev, libshaderc-dev, glslang-dev, libvulkan-dev | — |
| libqrencode | libqrencode-dev | — |
| libquirc | libquirc-dev | libquirc |
| librabbitmq | librabbitmq-dev | — |
| librav1e | librav1e-dev | — |
| librist | librist-dev | — |
| libshine | libshine-dev | — |
| libsnappy | libsnappy-dev | — |
| libsoxr | libsoxr-dev | — |
| libsrt | libsrt-openssl-dev | — |
| libssh | libssh-dev | — |
| libsvtav1 | libsvtav1enc-dev | — |
| libsvtjpegxs | libsvtjpegxs-dev | libsvtjpegxs |
| libtwolame | libtwolame-dev | — |
| libuavs3d | libuavs3d-dev | libuavs3d |
| libvorbis | libvorbis-dev | — |
| libvpl | libvpl-dev, libdrm-dev, libva-dev | — |
| libvpx | libvpx-dev | — |
| libvvenc | libvvenc-dev | libvvenc |
| libwebp | libwebp-dev | — |
| libx264 | libx264-dev | — |
| libx265 | libx265-dev | — |
| libxavs2 | libxavs2-dev | libxavs2 |
| libxevd | libxevd-dev | libxevd |
| libxeve | libxeve-dev | libxeve |
| libzimg | libzimg-dev | — |
| libzvbi | libzvbi-dev | — |
| nvdec | libffmpeg-nvenc-dev | nvcodec |
| nvenc | libffmpeg-nvenc-dev | nvcodec |
| opencl | ocl-icd-opencl-dev, opencl-headers | — |
| openssl | libssl-dev | — |
| vaapi | libva-dev, libdrm-dev | — |
| vulkan | libvulkan-dev, libshaderc-dev, glslang-dev | — |
| whisper | libwhisper-dev | — |

Complete digests are in the JSON lock. Source recipe presence does not establish successful compilation. See [qualification status](VALIDATION.md).
