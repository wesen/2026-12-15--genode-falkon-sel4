#!/usr/bin/env python3
"""Plant one fault in a copy of gcap.c, to see whether the tests find it."""
import sys
faults = {
    # the queue does not hold a reference: use after free
    'reference': ('        kref_get(&r->ref);\n        list_add_tail', '        list_add_tail'),
    # capabilities of a message are never given back: leak
    'leak': ('        object_put(r->cap[i]);\n    if (r->data', '        ;\n    if (r->data'),
    # memory is requested while a spinlock is held: may sleep
    'sleep': ('    r = list_first_entry_or_null', '    kfree(kmalloc(8, GFP_KERNEL));\n    r = list_first_entry_or_null'),
    # two answers can get the same request
    'twice': ('= xa_erase(&ep->accepted, token);', '= xa_load(&ep->accepted, token);'),
    # the first version: callers are never woken
    'wake': ('__wake_up_sync_key(queue, TASK_NORMAL, NULL)', '__wake_up_sync_key(queue, TASK_INTERRUPTIBLE, NULL)'),
}
old, new = faults[sys.argv[1]]
text = open(sys.argv[2]).read()
if text.count(old) != 1:
    sys.exit(f'{sys.argv[1]}: found {text.count(old)} times')
open(sys.argv[2], 'w').write(text.replace(old, new))
