"""GENODE-061. Test sharing the nine immutable ROM fonts of this image."""
FONTS = (
    'Vera.ttf', 'DejaVuSans.ttf', 'Lato-Regular.ttf', 'Inter-Bold.otf',
    'Inter-Medium.otf', 'Inter-Regular.otf', 'Lato-Bold.ttf',
    'Lato-Black.ttf', 'VeraMono.ttf',
)


def verify(config):
    # The probe and the experiment share the exact same font configuration.
    start = '  + dir fonts\n'
    assert config.count(start + '    + rom Vera.ttf\n') == 1
    subtree = config.split(start, 1)[1].split('\n  + ', 1)[0]
    assert subtree.splitlines() == ['    + rom ' + name for name in FONTS]


def prepare(mode, change):
    trace = mode != 'cleanfont'
    if trace:
        change('internal/ledger61.h', [('extern Count heap,', 'extern Count filepool, heap,')])
        change('component.cc', [
            ('namespace Trace61 { Count acquired, released, requested, returned; Count heap,', 'namespace Trace61 { Count acquired, released, requested, returned; Count filepool, heap,'),
            ('" largest=",largest);', '" largest=",largest," pool=",read(filepool));')])
        change('libc_mem_alloc.cc', [
            ('insert(ds);', '''insert(ds);
            Trace61::add(Trace61::filepool,range.num_bytes);
            Genode::log("FPOOL61 bytes=",range.num_bytes);'''),
            ('_ram->free(ds_cap);', '''Trace61::sub(Trace61::filepool,range.num_bytes);
        _ram->free(ds_cap);''')])
    checks = ' ||\n        '.join(
        f'Genode::strcmp(fd.path.string(), "/fonts/{name}") == 0' for name in FONTS)
    # Only the named immutable, whole, read-only files in the checked VFS.
    # The existing MAP_SHARED branch holds the VFS reference and detaches
    # on munmap. No change to writable or anonymous mappings.
    selection = '''bool const font = (''' + checks + ''');
    struct stat font_stat { };
    bool const borrow = font && (flags & MAP_PRIVATE) && (prot == PROT_READ) &&
        offset == 0 && (fd.flags & O_ACCMODE) == O_RDONLY &&
        stat(fd.path.string(), font_stat) == 0 && font_stat.st_size > 0 &&
        size_t(font_stat.st_size) == length;
'''
    if mode == 'filemeter':
        selection = 'bool const borrow = false;\n'
    if trace:
        selection += '''    Genode::log("FILE61 file=",fd.path.string()," length=",length," offset=",offset,
                " read=",int(prot == PROT_READ)," private=",int((flags & MAP_PRIVATE)!=0),
                " borrow=",int(borrow));
'''
    change('fs.cc', [
        ('if (flags & MAP_PRIVATE) {', selection + '    if ((flags & MAP_PRIVATE) && !borrow) {'),
        ('} else if (flags & MAP_SHARED) {', '} else if ((flags & MAP_SHARED) || borrow) {'),
        ('.writeable  = true\n\t\t}).convert<void *>', '.writeable  = !borrow\n\t\t}).convert<void *>')])
