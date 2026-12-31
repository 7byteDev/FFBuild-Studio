# syntax=docker/dockerfile:1
FROM ubuntu:26.04 AS compiler
ENV DEBIAN_FRONTEND=noninteractive
ENV PATH=/opt/ffmpeg/bin:/usr/local/bin:$PATH
ENV PKG_CONFIG_PATH=/usr/local/lib/pkgconfig:/usr/local/lib/x86_64-linux-gnu/pkgconfig:/usr/local/share/pkgconfig
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git build-essential cmake ninja-build pkg-config autoconf automake libtool \
    meson nasm yasm python3 xz-utils file binutils perl unzip patch libabsl-dev \
    libfontconfig-dev libfreetype-dev libpng-dev zlib1g-dev libjpeg-dev libexpat1-dev \
    libxml2-dev libfmt-dev nlohmann-json3-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /studio
COPY config/ config/
COPY engine/ engine/
ARG FFMPEG_VERSION=9.1
ARG PROFILE=full
ARG BUILD_JOBS=4
ARG DEBUG=0
ARG LINKAGE=shared
# Preflight before the expensive dependencies: a release lacking mandatory flags cannot pass.
RUN --mount=type=cache,id=ffstudio-sources,target=/work/downloads,sharing=locked python3 engine/build.py prepare "$FFMPEG_VERSION" "$PROFILE"
RUN --mount=type=cache,id=ffstudio-sources,target=/work/downloads,sharing=locked apt-get update && python3 engine/build.py deps "$PROFILE" && rm -rf /var/lib/apt/lists/*
RUN python3 engine/build.py compile "$PROFILE" "$BUILD_JOBS" "$DEBUG" "$LINKAGE"
FROM scratch AS export
COPY --from=compiler /out/ /
