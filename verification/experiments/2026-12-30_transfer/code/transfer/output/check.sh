set -e
d="$PWD"
python3 generate.py > output/cases.inc
cd ../../input/ecu
g++ -std=c++17 -Iinclude -Ilibopeninv/include -I"$d/output" "$d/adapter.cpp" test/{my_string,params,throttle}.o -o "$d/output/check"
for i in {1..12}; do echo "$i"; "$d/output/check" "$i" || echo failed; done
