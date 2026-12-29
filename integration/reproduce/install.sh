#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources
apt-get update
if [[ ${1:-} == nag52 && $# == 1 ]]; then
  apt-get install -y --no-install-recommends git g++
  python -m pip install --no-cache-dir pyelftools==0.33
  exit 0
fi
apt-get install -y --no-install-recommends git openssl make gcc libc6-dev g++ curl unzip xz-utils cmake ninja-build gcc-arm-none-eabi=15:14.2.rel1-1 binutils-arm-none-eabi libnewlib-arm-none-eabi=4.5.0.20241231-1 libstdc++-arm-none-eabi-dev
python -m pip install --no-cache-dir -r requirements.txt
