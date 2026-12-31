# Capability policy

The single source of truth is [config/capabilities.json](../config/capabilities.json). The Full profile includes the common streaming baseline below, all 47 requested additions, and the ten requested GPU/API components.

## Essentials baseline

libaom libass libfreetype libfribidi libharfbuzz libmp3lame libopus libvorbis libx264 libx265 libvpx libwebp libzimg libsrt libssh libdav1d libsvtav1.

It is a minimum policy, not an exact excluded-feature list in this release. Some libraries overlap the Full additions and are deduplicated. Optional LGPL omits x264/x265.

## Mandatory Full additions

~~~text
chromaprint frei0r ladspa lcms2 libaribb24 libaribcaption libastcenc
libbluray libbs2b libcaca libcdio libcodec2 libdav1d libdavs2
libdvdnav libdvdread libflite libilbc libjxl liblc3 liblcevc-dec
liblensfun libmodplug libmysofa liboapv libopencolorio libplacebo
libqrencode libquirc librabbitmq librav1e librist libshine libsnappy
libsoxr libsvtav1 libsvtjpegxs libtwolame libuavs3d libvvenc libxavs2
libxevd libxeve libzvbi opencl vulkan whisper
~~~

Full + NonFree additionally requires libfdk-aac. BtbN GPL is not synonymous with this stricter Full profile.

## Historical gap analysis — not an inventory of current releases

The exact requested list corresponds to the additions in [Gyan's full-build specification](https://www.gyan.dev/ffmpeg/builds/). We compared it with a reported BtbN Windows x86_64 GPL FFmpeg 8.1.2 build, July 22, 2026: [BtbN issue #641](https://github.com/BtbN/FFmpeg-Builds/issues/641).

| Status in sample | Features |
| --- | --- |
| Enabled (25) | chromaprint, frei0r, libaribb24, libaribcaption, libbluray, libdav1d, libdavs2, libdvdnav, libdvdread, libjxl, liblcevc-dec, liboapv, libplacebo, librav1e, librist, libsnappy, libsoxr, libsvtav1, libtwolame, libuavs3d, libvvenc, libxavs2, libzvbi, opencl, vulkan |
| Disabled (1) | whisper |
| Not observed enabled (21) | ladspa, lcms2, libastcenc, libbs2b, libcaca, libcdio, libcodec2, libflite, libilbc, liblc3, liblensfun, libmodplug, libmysofa, libopencolorio, libqrencode, libquirc, librabbitmq, libshine, libsvtjpegxs, libxevd, libxeve |

This is historical build-configuration evidence. Features may have been added/removed since; different OS, architecture, FFmpeg version or link variants have different results. The actual source tree and compiled configuration are authoritative. These 22 historical gaps are tracked as **qualification targets**, not confirmed currently missing integrations.

## Verification phases

1. Recipe coverage: find literal --enable-feature declarations in checked-out scripts.d. This indicates recipe presence, not whether enabled for the target. Hardware flags can be autodetected and remain pending.
2. Build: BtbN creates Docker image and compiles FFmpeg. Strict build auditing cannot be disabled.
3. Compiled verification: parse actual CONFIG_* macros. Hardware components require relevant registered encoder/decoder macros. Review mappings when upstream changes them.
4. Packaging: only verified archives reach the normal output directory. Failed builds are not published as successful.
5. Runtime qualification: separate opt-in tests with compatible vendor drivers and physical GPUs.

## Target exceptions

Direct3D11/12 and DXVA2 are Windows APIs and not applicable on Linux. For ARM64, BtbN documents limitations for davs2/xavs2 and Intel-related recipes; unqualified AMD/NVIDIA ARM combinations are also classified as platform limitations.

By default missing applicable required features, even those on the exception list, fail. --allow-platform-exceptions explicitly permits only the documented exception entries and records them as PASS_WITH_EXCEPTIONS; arbitrary missing libraries still fail. Macro evidence of support can supersede an exception.

References: [BtbN README](https://github.com/FFmpeg-Builds/FFmpeg-Builds) · [Intel oneVPL upstream recipe](https://github.com/BtbN/FFmpeg-Builds/blob/master/scripts.d/50-onevpl.sh).
