#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
if [ ! -d input/ecu/.git ]; then
  git clone --no-checkout https://github.com/damienmaguire/Stm32-vcu.git input/ecu
  git -C input/ecu checkout --detach b061f840ea05aa3e6c761953e746dabed9d9a375
fi
cd input/ecu
test "$(git rev-parse HEAD)" = b061f840ea05aa3e6c761953e746dabed9d9a375
git submodule update --init libopeninv
