#!/usr/bin/env python3
"""From the prepared checkout, build one GENODE-061 Blink variant in the disposable tree."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess as sp
from phases import edit, host, renderer, controller, v8_initializer

here = Path(__file__).resolve().parent
local = here.parent / 'sources/local'
prev = here.parents[2] / '19'
work = Path.cwd().parent / 'b61-stage'
assert sp.check_output(['git', 'rev-parse', 'HEAD'], cwd=work, text=True).strip() == 'e9d3b36147b8a225de9b015bdb1a540d7165bd02'
repo = work / 'repos/gems/experiments'
blink = repo / 'blink'
out = work / 'build/blink/out'
original = out / 'obj/third_party/blink/genode/libdocument.a'
commands = work / 'build/commands61.json'
objects = {
    'document': 'obj/third_party/blink/genode/document/document.o',
    'threads': 'obj/base/base/base_jumbo_38.o',
    'gin': 'obj/gin/gin/v8_platform_page_allocator.o',
    'holder': 'obj/gin/gin/isolate_holder.o',
    'controller': 'obj/third_party/blink/renderer/controller/controller/controller_jumbo_1.o',
    'initializer': 'obj/third_party/blink/renderer/core/core/core_jumbo_8.o',
    'owner': 'obj/base/allocator/partition_allocator/src/partition_alloc/allocator_core/page_allocator.o',
}


def build_commands():
    # Like GENODE-059/01-pa.py. Limit Ninja to the actual compile edges.
    if not commands.exists() or set(json.loads(commands.read_text())) != set(objects.values()):
        lines = sp.check_output(['ninja', '-t', 'commands', '-s', *objects.values()],
                                cwd=out, text=True).splitlines()
        records = {argv[-1]: argv for line in lines if (argv := shlex.split(line))}
        assert set(records) == set(objects.values())
        commands.write_text(json.dumps(records))
    return json.loads(commands.read_text())


def compile_copy(name, source, flags=()):
    obj = objects[name]
    argv = build_commands()[obj]
    assert argv[-4] == '-c' and argv[-2:] == ['-o', obj]
    old = out / argv[-3]
    dst = source.with_suffix('.o')
    # Retain the real GN arguments, including the C++ ABI and generated headers.
    new = {obj + '.d': str(dst) + '.d', obj: str(dst), argv[-3]: str(source)}
    args = [argv[0], '-iquote', str(old.parent), *flags, *[new.get(x, x) for x in argv[1:]]]
    sp.run(args, cwd=out, check=True)
    print('compiled', name, sha256(dst.read_bytes()).hexdigest(), flush=True)
    return dst


def native_sources(args, tmp):
    files = ('renderer/document.cc', 'renderer/document.h', 'src/app/blink_window/main.cc',
             'src/app/blink_window/damage.h', 'src/app/blink_window/atlas.cc')
    if args.packs:
        files += ('renderer/local_input.h',)
    if not (args.bands or args.packs or args.schedule):
        return {f: (blink / f).read_text() for f in files}
    # Apply the commit in the ticket to a private source copy. Stock sources
    # in the ongoing Ninja build must remain byte-for-byte unchanged.
    overlay = tmp / 'overlay'
    tree = overlay / blink.relative_to(work)
    for f in files:
        (tree / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(blink / f, tree / f)
    for active, patch in [(args.packs, 'packs.patch'), (args.bands, 'bands.patch'),
                          (args.border, 'edge.patch'), (args.schedule, 'schedule.patch')]:
        if active:
            sp.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', here / patch],
                   cwd=overlay, check=True)
    return {f: (tree / f).read_text() for f in files}


def replacements(args, tmp, sources):
    changes = {}
    if args.rom_script:
        import studio_rom
        studio_rom.bind(sources, args.copy_script)
    if args.rom_script or args.measure or args.static or args.bands or args.packs or args.v8 or args.schedule:
        code = sources['renderer/document.cc']
        if args.static:
            # Atlas and Tasks use one program. Only opt the child out of JS.
            name = 'renderer/document.h'
            sources[name] = edit(sources[name], ('  const char *(*paste)(void *, size_t *);',
                                                '  const char *(*paste)(void *, size_t *);\n  int script_free;'))
            name = 'src/app/blink_window/main.cc'
            sources[name] = edit(sources[name], ('        if (!blink_start(&callbacks,',
                                                '        callbacks.script_free = 1;\n        if (!blink_start(&callbacks,'))
        (tmp / 'document.h').write_text(sources['renderer/document.h'])
        if args.measure:
            code = renderer(code)
        if args.static:
            code = edit(code,
                        ('settings.SetScriptEnabled(true);',
                         'settings.SetScriptEnabled(!app->callbacks.script_free);'),
                        ('  if (app->api.IsEmpty()) {', '''  if (app->callbacks.script_free) {
    if (!app->api.IsEmpty()) {
      app->Log("Static document unexpectedly bound the main world");
      return false;
    }
    app->Log("Static document has no main world binding");
  } else if (app->api.IsEmpty()) {'''))
        if args.detail:
            code = edit(code, ('namespace blink {', (here / 'detail61.h').read_text() + '\nnamespace blink {'),
                        ('  out->read<v8::HeapStatistics>(state->GetIsolate());',
                         '''  out->read<v8::HeapStatistics>(state->GetIsolate());
  partitions61("sample");
  spaces61(state->GetIsolate());'''))
            for phase in ('platform', 'controller', 'initial', 'buffer', 'context', 'document', 'paint'):
                token = 'phase61("' + phase + '");'
                code = edit(code, (token, '{ ' + token + ' partitions61("' + phase + '"); }'))
        if args.v8:
            flag = {'size': '--optimize-for-size', 'single': '--single-threaded',
                    'lite': '--lite-mode', 'lite-single': '--lite-mode,--single-threaded',
                    'together': '--optimize-for-size,--single-threaded'}[args.v8]
            code = edit(code, ('const char* argv[] = {"blink"};',
                               'const char* argv[] = {"blink", "--js-flags=' + flag + '"};'),
                        ('base::CommandLine::Init(1, argv);', 'base::CommandLine::Init(2, argv);'))
        path = tmp / 'document.cc'
        path.write_text(code)
        flags = ['-DFLEET_HEAP', '-iquote', str(repo / 'services/include')] if args.measure else []
        if args.pressure:
            flags.append('-DFLEET_PRESSURE')
        changes['document'] = compile_copy('document', path, flags)
    if args.inside:
        # Replace the two actual Blink initialization units in their GN batch.
        for name, rel, apply in [
            ('controller', 'controller/blink_initializer.cc', controller),
            ('initializer', 'bindings/core/v8/v8_initializer.cc', v8_initializer),
        ]:
            rel = 'third_party/blink/renderer/' + rel
            unit = out.parent / 'tree' / rel
            path = tmp / unit.name
            path.write_text(apply(unit.read_text()))
            jumbo = out / build_commands()[objects[name]][-3]
            translated = tmp / jumbo.name
            translated.write_text(edit(jumbo.read_text(), ('../tree/' + rel, str(path))))
            changes[name] = compile_copy(name, translated, ['-iquote', str(unit.parent)])
    if args.inside or args.decommit:
        # The optional request-side hook from GENODE-059 does not allocate.
        pa = out.parent / 'tree/base/allocator/partition_allocator/src/partition_alloc'
        header = tmp / 'partition_alloc/page_allocator_internals_posix.h'
        header.parent.mkdir(exist_ok=True)
        shutil.copyfile(pa / header.name, header)
        if args.inside:
            sp.run(['patch', '--batch', '-p1', '--fuzz=0', '-i',
                    next(prev.glob('GENODE-059--*/scripts/owner.patch'))], cwd=tmp, check=True)
        if args.decommit:
            import pa61
            header.write_text(pa61.decommit(header.read_text()))
        path = tmp / 'page_allocator.cc'
        shutil.copyfile(pa / path.name, path)
        changes['owner'] = compile_copy('owner', path, ['-I', str(tmp)])
    if args.threads:
        # Select libc's own default for the Chromium platform default. Do not
        # change pthread_attr_setstacksize or explicit thread requests.
        rel = 'base/threading/platform_thread_linux_base.cc'
        path = tmp / 'platform_thread_linux_base.cc'
        path.write_text(edit((out.parent / 'tree' / rel).read_text(),
                             ('return (1 * (1 << 20)) - (4 * 4096);', 'return 0;')))
        original_jumbo = out / 'gen/base/base_jumbo_38.cc'
        translated = tmp / original_jumbo.name
        translated.write_text(edit(original_jumbo.read_text(), ('../tree/' + rel, str(path))))
        changes['threads'] = compile_copy('threads', translated)
    if args.young_pages:
        # v8/src/heap/heap.cc divides the initial young generation between
        # two semi-spaces and one equal large-object allowance on this build.
        # x64, no huge pages, normal scavenger. Keep the maximum unchanged.
        tree = out.parent / 'tree'
        assert not any('ENABLE_HUGEPAGE' in arg for arg in build_commands()[objects['holder']])
        assert 'constexpr int kPageSizeBits = 18;' in (tree / 'v8/src/base/build_config.h').read_text()
        heap = (tree / 'v8/src/heap/heap.cc').read_text()
        assert 'int NumberOfSemiSpaces() { return v8_flags.minor_ms ? 1 : 2; }' in heap
        assert 'kNewLargeObjectSpaceToSemiSpaceRatio = 1;' in (tree / 'v8/src/heap/heap.h').read_text()
        token = '  params->allow_atomics_wait = true;'
        code = (tree / 'gin/isolate_holder.cc').read_text()
        path = tmp / 'isolate_holder.cc'
        path.write_text(edit(code, (token,
            '  params->constraints.set_initial_young_generation_size_in_bytes('
            f'3u * {args.young_pages}u * (1u << 18));\n' + token)))
        changes['holder'] = compile_copy('holder', path)
    if args.data:
        path = tmp / 'gin/v8_platform_page_allocator.cc'
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(out.parent / 'tree/gin' / path.name, path)
        # This old diff has asymmetric context. GNU patch --fuzz=0 rejects
        # the first hunk even when its three lines match. git apply checks
        # both insertions without relaxing the context or editing the input.
        sp.run(['git', 'apply', '--directory=' + str(tmp.relative_to(work)),
                next(prev.glob('GENODE-059--*/scripts/gin.patch'))], cwd=work, check=True)
        assert path.read_text().count('genode_v8_data(') == 2
        changes['gin'] = compile_copy('gin', path)
    return changes


def archive(changes, tmp):
    if not changes:
        return original
    assert original.open('rb').read(8) == b'!<thin>\n'
    files = sp.check_output(['ar', 't', original], cwd=out, text=True).splitlines()
    paths = [str((out / item).resolve()) for item in files]
    for name, obj in changes.items():
        old = str((out / objects[name]).resolve())
        assert paths.count(old) == 1, old
        paths[paths.index(old)] = str(obj)
    index = tmp / 'members'
    index.write_text(''.join(s+'\n' for s in paths))
    lib = tmp / 'libdocument.a'
    if lib.exists():
        lib.unlink()
    sp.run(['ar', 'crsT', lib, '@' + str(index)], cwd=out, check=True)
    return lib


def codec_layout(layout, reference, header, tmp):
    # Extend GENODE-056's private page-fault handler. Only these measured
    # NOBITS tables are late users. The pool itself must be available at startup.
    names = ['.lbss.' + n for n in ('dav1d_masks', 'smooth_interintra_mask_buf',
                                    'wedge_mask_buf', 'ff_table_4_3_value')]
    text = sp.check_output(['readelf', '-SW', reference], text=True)
    lengths = {}
    for sec in ['.ff_tables', *names]:
        row, = [line for line in text.splitlines() if '] ' + sec + ' ' in line]
        _, kind, _, _, n, _, flags, *_ = row.split(']')[1].split()
        assert kind == 'NOBITS' and 'WA' in flags
        lengths[sec] = int(n, 16)
    # Align each new table to its own page. The original boundary is already
    # aligned. The linker assertion catches any difference from the input list.
    extra = sum((lengths[n] + 4095)//4096 for n in names)
    size = lengths['.ff_tables'] + extra * 4096
    insert = ''.join('    *(' + n + ')\n    . = ALIGN(4096);\n' for n in names)
    updated = edit(layout.read_text(),
                   ('    __tables_end = .;', insert + '    __tables_end = .;'),
                   ('SIZEOF(.ff_tables) == ' + str(lengths['.ff_tables']),
                    'SIZEOF(.ff_tables) == ' + str(size)))
    script = tmp / 'codecs.ld'
    script.write_text(updated)
    print('codec extents', lengths, 'new pages', extra, 'total bytes', size, flush=True)
    return script, edit(header, ('/page + 1;', '/page + 1 + ' + str(extra) + ';')), size


def link(args, tmp, lib, sources):
    dst = local / args.name
    dst.mkdir(exist_ok=True)
    layout = work / 'build/blink/tables.ld'
    if args.fixed:
        # Local addresses resolve at static link time for this ET_EXEC. Route
        # only those sections through the normal read-only ROM load.
        rules = layout.read_text()
        fields = '*(.data.rel.ro.local* .gnu.linkonce.d.rel.ro.local.*)'
        extra = ''
        if args.vtables:
            # See 24-vtables.py. The OFStreamBase vtable in ostreams.o has
            # external C++ methods. All other candidates are locally bound
            # once we link the same pure call handler as Genode's loader.
            extra = ' *(EXCLUDE_FILE (*ostreams.o) .data.rel.ro._ZTV*)'
        rules = edit(rules, (fields, ''), ('  .rodata1 ', '  .fixed61 (READONLY) : { ' + fields + extra + ' } : ro\n  .rodata1 '))
        layout = tmp / 'fixed.ld'
        layout.write_text(rules)
    pool = blink / 'pool/pool.cc'
    flags = '-DFLEET_TRIM -DFLEET_NATIVE -DFLEET_PAGED_TABLES -DFLEET_RECLAIM -DFLEET_FINE_PA'
    if args.measure:
        flags += ' -DFLEET_HEAP -DFLEET_CAPACITY'
    if args.pressure:
        flags += ' -DFLEET_PRESSURE'
        if not args.manual:
            flags += ' -DFLEET_PRESSURE_REPLAY'
    if args.data:
        flags += ' -DFLEET_DATA'
    if args.inside:
        flags += ' -DFLEET_OWNER'
    if args.direct:
        flags += ' -DFLEET_DIRECT_PAINT'
    builder = next(prev.glob('GENODE-053--*/scripts/01-build.sh'))
    # This is the build worktree only. Restore source bytes even on a failed link.
    assert (local / 'stock61/blink_window').is_file()
    app = 'src/app/blink_window/main.cc'
    if args.measure:
        sources[app] = host(sources[app])
    if args.detail:
        sources[app] += '\n' + (here / 'detail-host61.h').read_text()
    if args.vtables:
        # Take the handler verbatim from the pinned Genode tree. Leave its
        # logging and std::terminate intact. The rest of misc.cc overrides
        # unrelated C++ runtime symbols and must stay out of the executable.
        misc = (work / 'repos/base/src/lib/cxx/misc.cc').read_text()
        start = misc.index('extern "C" void __cxa_pure_virtual()')
        stop = misc.index('\n}', start) + 2
        sources[app] += '\n#include <exception>\n' + misc[start:stop] + '\n'
    changed = {k: (blink / k).read_text() for k in sources
               if (k == app or args.bands or args.packs or args.static or args.rom_script or args.schedule) and k != 'renderer/document.cc'}
    if args.slots or args.unit:
        import pa61
        name = 'pool/pool.cc'
        changed[name] = pool.read_text()
        sources[name] = pa61.report(changed[name]) if args.slots else changed[name]
        if args.unit:
            parts = 2048 // args.unit  # superpage size in KiB
            sources[name] = edit(sources[name], ('long CHUNK = SUPER / 16;', f'long CHUNK = SUPER / {parts};'))
    if args.codecs:
        tables = 'src/app/blink_window/table_pages.h'
        changed[tables] = (blink / tables).read_text()
        layout, sources[tables], expected = codec_layout(layout, local / 'stock61/blink_window',
                                                        changed[tables], tmp)
    if args.no_nss:
        # Only this packaged local document target. Leave the browser and
        # the depot contents alone. Require the resulting ELF to confirm it.
        target = 'src/app/blink_window/target.mk'
        changed[target] = (blink / target).read_text()
        sources[target] = edit(changed[target], ('stdcxx expat nss3\n', 'stdcxx expat\n'))
    sp.run(['git', 'diff', '--exit-code', 'HEAD', '--', str(blink)], cwd=work, check=True)
    try:
        for f in changed:
            (blink / f).write_text(sources[f])
        pool.touch()
        sp.run(['bash', builder, '--output', tmp, 'gen61', 'blink_window',
                'LD_SCRIPT_DYN=' + str(layout), 'DOCUMENT=' + str(lib), 'CC_OPT_main=' + flags],
               cwd=work, check=True)
    finally:
        for f, data in changed.items():
            (blink / f).write_text(data)
        pool.touch()
    binary = tmp / 'gen61.blink_window'
    elf = sp.check_output(['readelf', '-lhSWd', binary], text=True)
    assert 'TEXTREL' not in elf and 'EXEC (Executable file)' in elf
    assert ('[nss3.lib.so]' in elf) != args.no_nss
    if args.fixed:
        assert '.fixed61' in elf
        assert re.search(r'LOAD .* R E .*', elf)
        assert re.search(r'^ +\d+ +\.text .* \.fixed61 ', elf, re.M)
        # Check each dynamic write against the real read-only segment.
        rx, = (line.split() for line in elf.splitlines() if 'LOAD ' in line and ' R E ' in line)
        first, length = int(rx[2], 16), int(rx[5], 16)
        relocs = sp.check_output(['readelf', '-rW', binary], text=True)
        for row in relocs.splitlines():
            if 'R_X86_64_' in row:
                assert not first <= int(row.split()[0], 16) < first+length, row
        if args.vtables:
            assert '__cxa_pure_virtual' not in relocs
    if args.codecs:
        section, = [line for line in elf.splitlines() if '] .ff_tables ' in line]
        _, kind, start, _, size, *_ = section.split(']')[1].split()
        base = int(start, 16)
        assert kind == 'NOBITS' and int(size, 16) == expected and base == 0x18000000
        assert '] .lbss.' not in elf
        for line in elf.splitlines():
            if line.lstrip().startswith('LOAD '):
                parts = line.split()
                assert int(parts[2], 16) + int(parts[5], 16) <= base
        # Nothing should require a dynamic relocation before the pager starts.
        for line in sp.check_output(['readelf', '-rW', binary], text=True).splitlines():
            if 'R_X86_64_' in line:
                assert not base <= int(line.split()[0], 16) < base + expected
    for line in elf.splitlines():
        if 'LOAD ' in line or re.search(r'\] \.(fixed61|data.rel.ro) ', line):
            print(line)
    shutil.copyfile(binary, dst / 'blink_window')
    for name in ['icudtl.dat', 'blink_resources.pak', 'blink_strings_en-US.pak']:
        shutil.copyfile(local / 'stock61' / name, dst / name)
    # Keep label and logical size selection coupled to this binary.
    info = dict(packs=args.packs, bands=args.bands, rom_script=args.rom_script,
                recipe=vars(args), digest=sha256(binary.read_bytes()).hexdigest())
    (dst / 'variant.json').write_text(json.dumps(info, indent=2) + '\n')
    print('linked', args.name, flags, sha256(binary.read_bytes()).hexdigest(), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('name')
    cli.add_argument('--objects-only', action='store_true')
    cli.add_argument('--schedule', action='store_true', help='service pending animation on the existing Studio timer')
    cli.add_argument('--manual', action='store_true', help='enable the GENODE-059 F6 pressure key without its scheduled pulse')
    cli.add_argument('--pressure', action='store_true', help='one existing GENODE-059 pressure request per UI')
    cli.add_argument('--measure', action='store_true', help='inside Blink and the native UI')
    cli.add_argument('--static', action='store_true', help='no main-world script permitted')
    cli.add_argument('--threads', action='store_true', help='use libc default stacks for default requests')
    cli.add_argument('--data', action='store_true', help='use GENODE-059 native V8 data pages')
    cli.add_argument('--codecs', action='store_true', help='defer the four additional NOBITS codec tables')
    cli.add_argument('--fixed', action='store_true', help='share local pointer tables')
    cli.add_argument('--vtables', action='store_true', help='--fixed plus the verified local C++ dispatch tables')
    cli.add_argument('--direct', action='store_true', help='existing direct-paint control')
    cli.add_argument('--border', action='store_true', help='overlap raster bands by one row at each edge')
    cli.add_argument('--bands', action='store_true', help='bound scratch with raster_rows from the UI config')
    cli.add_argument('--packs', action='store_true', help='give ResourceBundle both packs as native ROM spans')
    cli.add_argument('--rom-script', action='store_true', help='V8 reads Studio source from the original ROM')
    cli.add_argument('--copy-script', action='store_true', help='copy the same source into V8 after skipping inline parse')
    cli.add_argument('--slots', action='store_true', help='count occupied page groups inside the PA pool')
    cli.add_argument('--unit', type=int, choices=[8,16,32,64], help='KiB per Genode PA backing dataspace')
    cli.add_argument('--decommit', action='store_true', help='apply both PA accessibility changes on Genode')
    cli.add_argument('--detail', action='store_true', help='Blink partition totals, cppgc and V8 spaces')
    cli.add_argument('--inside', action='store_true', help='trace Core, main-thread V8 and page tags')
    cli.add_argument('--young-pages', type=int, choices=[1, 2],
                     help='initialize V8 at one or two 256 KiB pages per semi-space instead of four')
    cli.add_argument('--v8', choices=['size', 'single', 'lite', 'lite-single', 'together'])
    cli.add_argument('--no-nss', action='store_true', help='omit NSS in the local document link only')
    args = cli.parse_args()
    if args.manual:
        args.pressure = True
    if args.border:
        args.bands = True
    if args.copy_script:
        args.rom_script = True
    if args.unit and args.detail:
        args.slots = True
    if args.inside or args.detail or args.pressure:
        args.measure = True
    if args.vtables:
        args.fixed = True
    assert re.fullmatch('[a-zA-Z0-9_-]+', args.name) and args.name != 'stock61'
    tmp = work / 'build/variants61' / args.name
    tmp.mkdir(parents=True, exist_ok=True)
    sources = native_sources(args, tmp)
    changes = replacements(args, tmp, sources)
    if not args.objects_only:
        link(args, tmp, archive(changes, tmp), sources)
