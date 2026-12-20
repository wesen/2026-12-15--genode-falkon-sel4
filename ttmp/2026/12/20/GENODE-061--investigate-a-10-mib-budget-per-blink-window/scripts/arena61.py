"""Make a build-only copy of Genode::Heap with one policy change.

The ordinary class is a loader ABI. Never substitute an implementation for
other components or change the heap used internally by libc. Only the
non-forking test window gets the tuned class as malloc's backing store.
"""
from pathlib import Path
import re


def substitute(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def inputs():
    base = Path('repos/base')
    return base / 'include/base/heap.h', base / 'src/lib/base/heap.cc'


def prepare(dest, mode, change):
    header, impl = inputs()
    # Isolate the class already in Genode. Use its own Dataspace_pool,
    # Allocator_avl, release logic and synchronization verbatim.
    h = header.read_text()
    h = h[:h.index('\n};', h.index('class Genode::Heap :'))+3] + '\n#endif\n'
    h = h.replace('_INCLUDE__BASE__HEAP_H_', '_LOCAL__ARENA61_H_')
    cc = substitute(impl.read_text(), '#include <base/heap.h>', '#include <internal/arena61.h>')
    if mode in ('arena', 'middle'):
        # Test a ceiling of twice the allocator's 64 KiB large-object
        # boundary. Constants in this file are expressed in machine words.
        cc = substitute(cc, 'MAX_CHUNK_SIZE = 256*1024,', 'MAX_CHUNK_SIZE = 16*1024,')
    if mode == 'middle':
        # Only the 16 × 2048 byte class crosses the new limit.
        cc = substitute(cc, 'BIG_ALLOCATION_THRESHOLD = 64*1024', 'BIG_ALLOCATION_THRESHOLD = 32*1024')
    if mode == 'reclaim':
        # Hand the two largest slab classes (16 × 1024 or 2048 bytes) to an
        # individually returnable dataspace. Keep the small classes pooled.
        cc = substitute(cc, 'BIG_ALLOCATION_THRESHOLD = 64*1024', 'BIG_ALLOCATION_THRESHOLD = 16*1024')
    for filename, text in (('internal/arena61.h', h), ('arena61.cc', cc)):
        (dest / 'src/lib/libc' / filename).write_text(re.sub(r'\bHeap\b', 'Arena61', text))
    mk = dest / 'lib/mk/libc.mk'
    mk.write_text(substitute(mk.read_text(), 'kernel.cc component.cc', 'kernel.cc arena61.cc component.cc'))
    change('internal/kernel.h', [
        ('#include <internal/malloc_ram_allocator.h>',
         '#include <internal/malloc_ram_allocator.h>\n#include <internal/arena61.h>'),
        ('Constructible<Heap> _malloc_heap { };',
         'Constructible<Heap> _malloc_heap { };\n        Constructible<Genode::Arena61> _arena61 { };')])
    change('kernel.cc', [
        ('init_malloc(*_malloc_heap);',
         '_arena61.construct(*_malloc_ram, _env.rm());\n        init_malloc(*_arena61);')])
