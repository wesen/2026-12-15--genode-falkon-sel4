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
    'twice': ('            hash_del(&r->accepted);\n            spin_unlock', '            spin_unlock'),
    # as in GENODE-069: only a deadly signal ends the wait
    'killable': ('wait_event_interruptible(r->wait,', 'wait_event_killable(r->wait,'),
    # every thread can continue every call
    'anyone': ('if (r && r->owner == task_pid(current))', 'if (r)'),
    # interrupted calls are sent again
    'again': ('r = c.pending ? kept(s, c.pending) : submit(s, &c);', 'r = c.pending ? kept(s, c.pending) : NULL;\n    if (IS_ERR(r))\n        return PTR_ERR(r);\n    if (r)\n        abandon(r);\n    r = submit(s, &c);'),
    # calls of threads that have ended are forgotten in the table when it is destroyed
    'pending': ('        xa_erase(&s->pending, i);\n        abandon(r);', '        xa_erase(&s->pending, i);'),
    # the server gives its processor away although more requests wait. Slower at most, not wrong
    'greedy': ('waits && list_empty(&ep->queue)', 'waits'),
    # callers wait in another state than the one that is woken
    'wake': ('__wake_up_sync_key(queue, TASK_NORMAL, NULL)', '__wake_up_sync_key(queue, TASK_KILLABLE, NULL)'),
}
old, new = faults[sys.argv[1]]
text = open(sys.argv[2]).read()
if text.count(old) != 1:
    sys.exit(f'{sys.argv[1]}: found {text.count(old)} times')
open(sys.argv[2], 'w').write(text.replace(old, new))
