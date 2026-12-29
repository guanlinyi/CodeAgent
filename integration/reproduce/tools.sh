#!/bin/bash
set -euo pipefail
cd /tmp
if [[ $1 = tc ]]; then
  curl --retry 3 -fLsS https://github.com/NoMore201/tricore-gcc-toolchain/releases/download/13.4.1/tricore-gcc-13.4.1-linux.tar.gz -o tc.tgz
  echo '22dbe2fc5195a24736b0b091a2f53f609ad0f6a35b45bfa8db8c2176c28f9a70  tc.tgz' | sha256sum -c -
  mkdir -p /opt/tc
  tar xzf tc.tgz -C /opt/tc --exclude='./mcs-elf' --exclude='./share' --exclude='./bin/*gdb*' --exclude='./bin/*qemu*'
  /opt/tc/bin/tricore-elf-gcc --version
  unlink tc.tgz
else
  apt-get download libstdc++-arm-none-eabi-newlib=15:14.2.rel1-1+29
  deb=(libstdc++-arm-none-eabi-newlib*.deb)
  dpkg-deb --fsys-tarfile "${deb[0]}" | tar -C / -xf - --wildcards './usr/lib/arm-none-eabi/newlib/thumb/v7e-m+fp/hard/*nano.a' './usr/lib/arm-none-eabi/newlib/thumb/v7e-m+dp/hard/*nano.a'
  unlink "${deb[0]}"
fi
