#!/usr/bin/env bash
set -eu
e=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$1"
arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -nostdlib -O0 -T "$e/input/controller.ld" "$e/input/controller.c" -o "$1/controller.elf"
python -m codeagent topology "$1/controller.elf" "$e/input/controller.resc" "$1/fixture" reset:sample sample:apply
