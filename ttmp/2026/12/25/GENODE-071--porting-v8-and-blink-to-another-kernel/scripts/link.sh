# Runs in the container, in the directory of Ninja's files: libdocument.a names
# its members relative to it.
set -euo pipefail
work=/tmp/work tree=../tree
document=obj/third_party/blink/genode/libdocument.a
flags=(-std=gnu++20 -O2 -Wall -Wextra)
v8=(-fno-exceptions -fno-rtti -DU_USING_ICU_NAMESPACE=0 -DU_STATIC_IMPLEMENTATION -DU_ENABLE_DYLOAD=0
    -DUSE_CHROMIUM_ICU=1 -isystem $tree/v8/include -isystem gen/v8/include -isystem $tree/third_party/icu/source/common)
end=(-Wl,--gc-sections -s -lexpat -lm -ldl -lpthread)
shared=(-static-libstdc++ -static-libgcc)
# One file at a fixed address, as a small kernel loads it.
fixed=(-static -no-pie -Wl,-Ttext-segment=0x400000,-z,max-page-size=4096,-z,noseparate-code,-z,norelro)
gcc -O2 -c $work/09-static-dlsym.c -o $work/dlsym.o
g++ "${flags[@]}" "${v8[@]}" $work/01-v8-minimal.cc $document -o $work/v8-minimal "${shared[@]}" "${end[@]}" & a=$!
g++ "${flags[@]}" "${v8[@]}" $work/01-v8-minimal.cc $document -o $work/v8-static "${fixed[@]}" "${end[@]}" 2> $work/static-warnings.txt & b=$!
g++ "${flags[@]}" "${v8[@]}" -I$work $work/02-blink-minimal.cc $document -o $work/blink-minimal "${shared[@]}" "${end[@]}" & c=$!
g++ "${flags[@]}" "${v8[@]}" -I$work $work/02-blink-minimal.cc $work/dlsym.o $document -o $work/blink-static "${fixed[@]}" "${end[@]}" 2> $work/static-warnings-blink.txt & d=$!
wait $a; wait $c; wait $d || { cat $work/static-warnings-blink.txt; exit 1; }; wait $b || { cat $work/static-warnings.txt; exit 1; }
