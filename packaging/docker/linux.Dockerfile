# glibc 2.39: o executável roda no Bazzite, SteamOS 3.7+, Fedora 40+, Ubuntu 24.04+.
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    build-essential clang cmake ninja-build git python3 curl ca-certificates pkg-config file \
    zlib1g-dev libgl-dev libglx-dev libegl-dev libopengl-dev libgles-dev \
    libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev libxss-dev libxtst-dev libxkbcommon-dev \
    libwayland-dev wayland-protocols libdecor-0-dev libdrm-dev libgbm-dev \
    libasound2-dev libpulse-dev libpipewire-0.3-dev libudev-dev libdbus-1-dev libusb-1.0-0-dev liburing-dev \
    && rm -rf /var/lib/apt/lists/*
