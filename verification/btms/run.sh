#!/usr/bin/env bash
# Run only on a disposable Linux worker. No physical CAN interfaces are used.
set -euo pipefail
cd "$(dirname "$0")/../.."
base=$PWD
# Optional local, trusted source preparation program. It must return a fresh tree.
prepare=${1:-}
if [[ -n "$prepare" ]]; then prepare=$(realpath "$prepare"); fi
work=$base/verification/runs/btms
mkdir -p "$(dirname "$work")"
mkdir "$work" # forbid stale reports
out=$work/output
mkdir -p "$out" "$work/input"
cd "$work/input"
rev=03f9ee0b2529bc52127cd2da3f67958051c48c5b
git clone -q https://github.com/TheModelStudent/btms-ecu.git btms
git -C btms checkout --detach "$rev"
test "$(git -C btms rev-parse HEAD)" = "$rev"
git -C btms submodule update --init --depth=1 --jobs=4
git -C btms submodule status | tee "$out/submodules.txt"
if grep -q '^[^ ]' "$out/submodules.txt"; then exit 1; fi
curl --retry 3 -fsSL https://github.com/renode/renode/releases/download/v1.17.0/renode-1.17.0.linux-portable.tar.gz -o renode.tar.gz
echo '4ba7c68b59e2447f188ef4b4b112fcccd2802582c460beedceb63b84e5605a5f  renode.tar.gz' | sha256sum -c -
mkdir renode
tar xzf renode.tar.gz -C renode --strip-components=1
python3 -m venv env
env/bin/pip install -q -r btms/tests/vehicle/requirements.txt -r renode/tests/requirements.txt
export BTMS_PYTHON=$PWD/env/bin/python PATH=$PWD/env/bin:$PWD/renode:$PATH
unset BTMS_CAN
cd btms
if [[ -n "$prepare" ]]; then
  python "$prepare" "$PWD" "$work/input/prepared"
  for folder in app services board drivers bootloader; do
    test -d "$work/input/prepared/$folder"
    cp -R "$work/input/prepared/$folder/." "$folder/"
  done
fi
python -m pip freeze > "$out/python.txt"
git rev-parse HEAD > "$out/revision.txt"
arm-none-eabi-gcc --version > "$out/compiler.txt"
for p in fw-release fw-next fw-hang host-tests; do
  cmake --preset "$p" -DPython3_EXECUTABLE="$BTMS_PYTHON"
  cmake --build --preset "$p" -j3
done
make -C node/csn
cmake -S external/canforge -B external/canforge/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCANFORGE_BUILD_TESTS=OFF -DCANFORGE_BUILD_TUI=OFF
cmake --build external/canforge/build --target canforge -j3
cmake -S external/avrcore -B build/avrcore -G Ninja -DCMAKE_BUILD_TYPE=Release -DAVRCORE_BUILD_TESTS=OFF
cmake --build build/avrcore --target avrcore-node -j3
sha256sum build/fw-release/*.elf dist/{current,next,hang}/slot*.bin node/csn/build/csn.hex > "$out/firmware.sha256"
status=0
ctest --preset host-tests --output-junit "$out/host.xml" || status=1
timeout 25m tests/renode/run.sh || status=1
cp tests/renode/results/robot_output.xml "$out/renode.xml" || status=1
if ip -details link show vcan0 | grep -qw vcan && python -c 'import socket as s; s.socket(s.AF_CAN,s.SOCK_RAW,s.CAN_RAW).bind(("vcan0",))'; then
  export SCENARIO_SHORT=0
  timeout 25m python -m pytest tests/vehicle -v --junitxml="$out/vehicle.xml" || status=1
  trap 'cd "$work/input/btms" && sim/stop_vehicle.sh --quiet || true' EXIT
  if sim/run_vehicle.sh --headless; then
    timeout 40m python -m pytest tests/vehicle/test_scenarios.py -v --junitxml="$out/scenarios.xml" || status=1
    sim/stop_vehicle.sh --quiet
    trap - EXIT
  else
    status=1
  fi
else
  echo 'Missing vcan0' | tee "$out/blocker.txt"
  status=1
fi
cd "$base"
python -m codeagent verify "$out" | tee "$out/summary.json" || status=1
exit "$status"
