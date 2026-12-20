#!/usr/bin/env python3
"""Build a private Fleet slab libc with phase counters. Run from the prepared source tree."""
from pathlib import Path
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
out = here.parent / 'sources/local'
fleet = Path("repos/gems/experiments/workspace/studio/fleet")


def change(name, pairs):
    path = Path(sys.argv[1]) / 'src/lib/libc' / name
    body = path.read_text()
    for before, after in pairs:
        assert body.count(before) == 1, (name, before)
        body = body.replace(before, after)
    include = '#include <internal/ledger61.h>\n'
    if mode in ('plain', 'cleanfont') or name == 'internal/ledger61.h' or body.startswith(include):
        include = ''
    path.write_text(include + body)


def instrument(mode):
    # Keep this diagnostic outside the system ABI. Only the probe binary calls
    # ledger61 through the same RTLD_DEFAULT lookup used for Fleet's mallctl.
    header = Path(sys.argv[1]) / 'src/lib/libc/internal/ledger61.h'
    header.write_text("""#pragma once
namespace Trace61 {
    using Count = unsigned long;
    extern Count heap, objects, chunks, anon, stacks, threads;
    static inline void add(Count &n, Count d) { __atomic_fetch_add(&n, d, __ATOMIC_RELAXED); }
    static inline void sub(Count &n, Count d) { __atomic_fetch_sub(&n, d, __ATOMIC_RELAXED); }
    static inline Count read(Count &n) { return __atomic_load_n(&n, __ATOMIC_RELAXED); }
}
""")
    change('component.cc', [
        ('extern char **environ;', """extern char **environ;
namespace Trace61 { Count heap, objects, chunks, anon, stacks, threads; }
extern "C" void ledger61(char const *stage);
extern "C" void ledger61(char const *stage)
{
    using namespace Trace61;
    Genode::log("LIB61 stage=",stage," heap=",read(heap)," objects=",read(objects),
                " chunks=",read(chunks)," anon=",read(anon)," stacks=",read(stacks),
                " threads=",read(threads));
}
static void point61(Genode::Env &env, char const *stage)
{
    auto const s = env.pd().stats();
    Genode::log("PD61 stage=",stage," used=",s.ram.used.value," caps=",s.caps.used.value);
    ledger61(stage);
}
"""),
        ('/* initialize the global pointer', 'point61(env,"loaded");\n\t/* initialize the global pointer'),
        ('/* finish static construction', 'point61(env,"libc");\n\t/* finish static construction'),
        ('/* construct libc component', 'point61(env,"ctors");\n\t/* construct libc component')])
    if mode in ('system', 'filemeter', 'fontrom'):
        # This heap owns the libc kernel and its VFS allocations. It is a
        # different instance from the malloc backing store in kernel.cc.
        # The region visitor holds Heap's mutex. Sum there and log afterwards.
        change('component.cc', [
            ('extern "C" void ledger61(char const *stage);', '''static Genode::Heap *system_store61;
extern "C" void ledger61(char const *stage);'''),
            ('static Genode::Heap heap { env.ram(), env.rm() };', '''static Genode::Heap heap { env.ram(), env.rm() };
    system_store61 = &heap;'''),
            ('    using namespace Trace61;', '''    using namespace Trace61;
    Count regions=0, bytes=0, largest=0;
    if (system_store61)
        system_store61->for_each_region([&](void *, Genode::size_t size) {
            ++regions;
            bytes+=size;
            if (size>largest) largest=size;
        });
    Genode::log("INTERNAL61 stage=",stage," bytes=",bytes," regions=",regions," largest=",largest);''')])
    # Heap::consumed() does not include spare room in an arena. Count actual
    # allocations at the existing malloc-specific RAM wrapper instead.
    change('internal/malloc_ram_allocator.h', [
        ('a.deallocate = false;', 'Trace61::add(Trace61::heap,size);\n\t\t\t\ta.deallocate = false;'),
        ('if (a.cap == ds.cap)\n\t\t\t\t_release(ds);', """if (a.cap == ds.cap) {
                Trace61::sub(Trace61::heap,a.num_bytes);
                _release(ds);
            }""")])
    # Metadata stores real_size, including alignment and header room.
    change('malloc.cc', [
        ('return aligned_addr;', """Trace61::add(Trace61::objects,real_size);
            Trace61::add(Trace61::chunks,msb > SLAB_STOP ? real_size : (1UL << msb));
            return aligned_addr;"""),
        ('if (md->offset == 0)', """Trace61::sub(Trace61::objects,real_size);
            Trace61::sub(Trace61::chunks,msb > SLAB_STOP ? real_size : (1UL << msb));
            if (md->offset == 0)""")])
    if mode != 'probe':
        # Compare identical counters on both stores. Amounts are the actual
        # data space requests, including page rounding and store metadata.
        change('internal/ledger61.h', [
            ('extern Count heap,', 'extern Count acquired, released, requested, returned;\n    extern Count heap,')])
        change('component.cc', [
            ('namespace Trace61 { Count heap,',
             'namespace Trace61 { Count acquired, released, requested, returned; Count heap,'),
            ('" threads=",read(threads));', '''" threads=",read(threads));
    Genode::log("STORE61 stage=",stage," acquired=",read(acquired),
                " released=",read(released)," requested=",read(requested),
                " returned=",read(returned));''')])
        change('internal/malloc_ram_allocator.h', [
            ('Trace61::add(Trace61::heap,size);', '''Trace61::add(Trace61::heap,size);
                Trace61::add(Trace61::acquired,1);
                Trace61::add(Trace61::requested,size);'''),
            ('Trace61::sub(Trace61::heap,a.num_bytes);', '''Trace61::sub(Trace61::heap,a.num_bytes);
                Trace61::add(Trace61::released,1);
                Trace61::add(Trace61::returned,a.num_bytes);''')])
    if mode in ('arena', 'reclaim', 'middle', 'plain'):
        import arena61
        arena61.prepare(Path(sys.argv[1]), mode, change)
    if mode == 'sliced':
        # Only the non-forking UI uses this test library. Keep Heap in the
        # fork wiring, which is outside this experiment. Sliced_heap::Block
        # consumes the head of the slice, so leave that space inside a slab
        # block's existing page budget.
        change('internal/kernel.h', [
            ('Constructible<Heap> _malloc_heap { };',
             'Constructible<Heap> _malloc_heap { };\n        Constructible<Genode::Sliced_heap> _slices61 { };')])
        change('kernel.cc', [
            ('init_malloc(*_malloc_heap);',
             '_slices61.construct(*_malloc_ram, _env.rm());\n        init_malloc(*_slices61);')])
        change('malloc.cc', [
            ('return align_addr(block_size, AT_PAGE);',
             'return align_addr(block_size, AT_PAGE) - Genode::Sliced_heap::meta_data_size();')])
    # Only managed mappings in these measurements. Count actual inserts and
    # removes, since a failed lookup can still return zero from munmap.
    change('file_operations.cc', [
        ('//Genode::log("mmap() finished:', 'Trace61::add(Trace61::anon,range.num_bytes);\n//Genode::log("mmap() finished:'),
        ('_ram->free(attr.cap);', 'Trace61::sub(Trace61::anon,attr.num_bytes);\n\t\t\t\t\t_ram->free(attr.cap);')])
    change('internal/pthread.h', [
        ('_pthread(pthread)\n\t\t\t{ }', """_pthread(pthread), _request61(stack_size)
            {
                Trace61::add(Trace61::stacks,_request61);
                Trace61::add(Trace61::threads,1);
                Genode::log("THREAD61 requested=",_request61);
            }
            size_t _request61;
            ~Thread_object() {
                Trace61::sub(Trace61::stacks,_request61);
                Trace61::sub(Trace61::threads,1);
            }""")])


if __name__ == '__main__':
    font_modes = ('filemeter', 'fontrom', 'cleanfont')
    mode = sys.argv[-1] if len(sys.argv)>1 else 'probe'
    if mode not in ('probe', 'metered', 'sliced', 'arena', 'reclaim', 'middle', 'plain', 'system', *font_modes):
        raise SystemExit('use probe, metered, sliced, arena, reclaim, middle, plain, system, filemeter, fontrom or cleanfont')
    if len(sys.argv) > 2:
        if mode in ('plain', 'cleanfont'):
            import arena61
            # The measured middle policy uses fewer backing calls and
            # retains less than the 16 KiB-only variant in the A1 test.
            arena61.prepare(Path(sys.argv[1]), 'middle', change)
        else:
            instrument(mode)
        if mode in font_modes:
            import font61
            import arena61
            if mode != 'cleanfont':
                arena61.prepare(Path(sys.argv[1]), 'middle', change)
            font61.prepare(mode, change)
    else:
        # Use Fleet's build rules. Generate a uniquely keyed script so changes
        # to the diagnostic cannot reuse the last unmodified build.
        from hashlib import sha256
        script = out / (mode + '_libc')
        script.mkdir(exist_ok=True)
        shutil.copyfile(fleet / 'worker.patch', script / 'worker.patch')
        src = (fleet / 'build-worker-libc.sh').read_text()
        assert src.count('mv "$tmp" "$src"') == 1
        src = src.replace('mv "$tmp" "$src"',
                          f'python3 -B "{Path(__file__).resolve()}" "$tmp" {mode}\n        mv "$tmp" "$src"')
        src = src.replace('out="$PWD/build/fleet-libc/$key"', 'out="$here/build/$key"').replace('-j4','-j2')
        build = script / 'build.sh'
        inputs = [Path(__file__)]
        if mode in font_modes:
            import font61
            inputs.append(Path(font61.__file__))
        if mode in ('arena', 'reclaim', 'middle', 'plain', *font_modes):
            import arena61
            inputs.extend([Path(arena61.__file__), *arena61.inputs()])
        stamp = sha256(b''.join(p.read_bytes() for p in inputs)).hexdigest()
        build.write_text(src + '\n# ' + stamp + '\n')
        so = script / 'worker_libc.lib.so'
        subprocess.run(['bash', build, so], check=True)
        symbols = subprocess.check_output(['nm', '-D', so], text=True)
        assert (' T ledger61\n' in symbols) == (mode not in ('plain', 'cleanfont'))
        print(so, sha256(so.read_bytes()).hexdigest())
