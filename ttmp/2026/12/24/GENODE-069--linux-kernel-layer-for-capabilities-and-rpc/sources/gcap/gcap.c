// SPDX-License-Identifier: GPL-2.0-only
/* See gcap.h. The idea of handles, badges and answer tokens is that of caprpc.
 *
 * session   one open file: handle table and endpoints
 * endpoint  queue of calls, and the accepted calls that wait for an answer
 * object    belongs to an endpoint and has a badge, or is a regular file
 * request   one call. The caller, the queue and the accepted table each hold a reference.
 *
 * Locks: session->lock protects the handles, endpoint->lock the queue, the state of the
 * requests and whether an object is dead. No lock is held while user memory is accessed,
 * and never two at once. */
#include <linux/compat.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/hashtable.h>
#include <linux/kref.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/sched/signal.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/wait.h>
#include <linux/xarray.h>
#include "gcap.h"

#define INLINE_DATA 512
#define MAX_HANDLES (1u << 18)
#define MAX_ENDPOINTS 64

enum state { QUEUED, ACCEPTED, DONE, ABANDONED };

struct endpoint {
    struct kref ref;
    spinlock_t lock;
    struct list_head queue;
    wait_queue_head_t wait;
    struct xarray accepted;
    u32 next;
    bool closed;
};
struct object {
    struct kref ref;
    u64 owner; /* number of the session that made it */
    struct endpoint *ep;
    struct file *file;
    u64 badge;
    bool dead;
};
struct request {
    struct kref ref;
    struct list_head node;
    struct object *target;
    wait_queue_head_t wait;
    enum state state;
    int error;
    /* the question, later the answer. Whoever has the turn may touch it without a lock */
    u32 size, caps;
    struct object *cap[GCAP_MAX_CAPS];
    void *data;
    char small[INLINE_DATA];
};
struct entry {
    struct hlist_node node;
    struct object *object;
    u32 handle, count;
};
struct session {
    struct mutex lock;
    u64 number;
    struct xarray handles, endpoints;
    DECLARE_HASHTABLE(by_object, 10);
};
static const struct file_operations gcap_ops;
static struct kmem_cache *requests;
static atomic64_t sessions;

/* --- references --- */
static void endpoint_free(struct kref *ref)
{
    struct endpoint *ep = container_of(ref, struct endpoint, ref);

    xa_destroy(&ep->accepted);
    kfree(ep);
}
static void object_free(struct kref *ref)
{
    struct object *o = container_of(ref, struct object, ref);

    if (o->ep)
        kref_put(&o->ep->ref, endpoint_free);
    if (o->file)
        fput(o->file);
    kfree(o);
}
static void object_put(struct object *o)
{
    if (o)
        kref_put(&o->ref, object_free);
}
static void message_clear(struct request *r)
{
    for (u32 i = 0; i < r->caps; i++)
        object_put(r->cap[i]);
    if (r->data != r->small)
        kfree(r->data);
    r->data = r->small;
    r->size = r->caps = 0;
}
static void request_free(struct kref *ref)
{
    struct request *r = container_of(ref, struct request, ref);

    message_clear(r);
    object_put(r->target);
    kmem_cache_free(requests, r);
}
static void request_put(struct request *r)
{
    kref_put(&r->ref, request_free);
}

/* --- handles --- */
static struct object *lookup(struct session *s, u32 handle)
{
    struct entry *e;
    struct object *o = NULL;

    mutex_lock(&s->lock);
    e = xa_load(&s->handles, handle);
    if (e) {
        o = e->object;
        kref_get(&o->ref);
    }
    mutex_unlock(&s->lock);
    return o;
}
static void drop_locked(struct session *s, struct entry *e, u32 count)
{
    if (e->count > count) {
        e->count -= count;
        return;
    }
    xa_erase(&s->handles, e->handle);
    hash_del(&e->node);
    object_put(e->object);
    kfree(e);
}
static int drop(struct session *s, u32 handle, u32 count)
{
    struct entry *e;

    mutex_lock(&s->lock);
    e = xa_load(&s->handles, handle);
    if (e)
        drop_locked(s, e, count);
    mutex_unlock(&s->lock);
    return e ? 0 : -EBADF;
}
/* The same object always has the same handle. This is how an owner recognizes its own. */
static int install(struct session *s, struct object *o, u32 *handle)
{
    struct entry *e;
    int err;

    mutex_lock(&s->lock);
    hash_for_each_possible(s->by_object, e, node, (unsigned long)o)
        if (e->object == o) {
            err = e->count == U32_MAX ? -EOVERFLOW : 0;
            if (!err) {
                e->count++;
                *handle = e->handle;
            }
            goto out;
        }
    err = -ENOMEM;
    e = kmalloc(sizeof(*e), GFP_KERNEL_ACCOUNT);
    if (!e)
        goto out;
    err = xa_alloc(&s->handles, &e->handle, e, XA_LIMIT(1, MAX_HANDLES), GFP_KERNEL_ACCOUNT);
    if (err) {
        kfree(e);
        goto out;
    }
    kref_get(&o->ref);
    e->object = o;
    e->count = 1;
    hash_add(s->by_object, &e->node, (unsigned long)o);
    *handle = e->handle;
out:
    mutex_unlock(&s->lock);
    return err;
}

/* --- messages --- */
static int message_from_user(struct session *s, struct request *r, const struct gcap_message *m)
{
    if (m->size > GCAP_MAX_DATA || m->caps > GCAP_MAX_CAPS)
        return -EMSGSIZE;
    if (m->size > INLINE_DATA) {
        r->data = kmalloc(m->size, GFP_KERNEL_ACCOUNT);
        if (!r->data) {
            r->data = r->small;
            return -ENOMEM;
        }
    }
    if (copy_from_user(r->data, u64_to_user_ptr(m->data), m->size))
        return -EFAULT;
    r->size = m->size;
    for (u32 i = 0; i < m->caps; i++) {
        struct object *o = m->cap[i] ? lookup(s, m->cap[i]) : NULL;

        if (m->cap[i] && !o)
            return -EBADF;
        r->cap[r->caps++] = o;
    }
    return 0;
}
/* m is a copy in the kernel. The caller still has to copy it out, and to call
 * message_undo() if that fails. */
static int message_to_user(struct session *s, struct request *r, struct gcap_message *m)
{
    u32 cap[GCAP_MAX_CAPS] = {};
    int err;

    if (r->size > m->size)
        return -EMSGSIZE;
    if (copy_to_user(u64_to_user_ptr(m->data), r->data, r->size))
        return -EFAULT;
    for (u32 i = 0; i < r->caps; i++) {
        err = r->cap[i] ? install(s, r->cap[i], &cap[i]) : 0;
        if (err) {
            while (i--)
                if (cap[i])
                    drop(s, cap[i], 1);
            return err;
        }
    }
    m->size = r->size;
    m->caps = r->caps;
    memcpy(m->cap, cap, sizeof(cap));
    return 0;
}
static void message_undo(struct session *s, struct gcap_message *m)
{
    for (u32 i = 0; i < m->caps; i++)
        if (m->cap[i])
            drop(s, m->cap[i], 1);
}

/* --- calls --- */
/* The one who wakes is about to sleep, which tells the scheduler to stay on this processor.
 * Servers wait interruptibly and callers killably. TASK_NORMAL reaches both. */
static void wake(wait_queue_head_t *queue)
{
    __wake_up_sync_key(queue, TASK_NORMAL, NULL);
}
/* Ends a request that is no longer in a queue or table, and gives back that reference. */
static void finish(struct endpoint *ep, struct request *r, int error)
{
    spin_lock(&ep->lock);
    if (r->state != ABANDONED) {
        r->error = error;
        smp_store_release(&r->state, DONE); /* the caller reads the message after this */
        wake(&r->wait);
    }
    spin_unlock(&ep->lock);
    request_put(r);
}
static long do_call(struct session *s, struct gcap_call __user *arg)
{
    struct gcap_call c;
    struct endpoint *ep;
    struct request *r;
    bool queued = false;
    long err;

    if (copy_from_user(&c, arg, sizeof(c)))
        return -EFAULT;
    if (c.reserved)
        return -EINVAL;
    r = kmem_cache_alloc(requests, GFP_KERNEL_ACCOUNT);
    if (!r)
        return -ENOMEM;
    kref_init(&r->ref);
    init_waitqueue_head(&r->wait);
    r->data = r->small;
    r->size = r->caps = 0;
    r->state = QUEUED;
    r->error = 0;
    r->target = lookup(s, c.handle);
    err = -EBADF;
    if (!r->target)
        goto out;
    ep = r->target->ep;
    err = -EINVAL;
    if (!ep)
        goto out;
    err = message_from_user(s, r, &c.out);
    if (err)
        goto out;

    spin_lock(&ep->lock);
    if (!ep->closed && !r->target->dead) {
        kref_get(&r->ref);
        list_add_tail(&r->node, &ep->queue);
        queued = true;
    }
    spin_unlock(&ep->lock);
    err = -ESTALE;
    if (!queued)
        goto out;
    wake(&ep->wait);

    /* Only a deadly signal ends the wait. Handlers of other signals run after the call.
     * Genode has calls that stay open for minutes. They are not load on the system. */
    if (wait_event_state(r->wait, smp_load_acquire(&r->state) == DONE, TASK_KILLABLE | TASK_NOLOAD)) {
        bool mine = false;

        spin_lock(&ep->lock);
        if (r->state == QUEUED) {
            list_del(&r->node);
            mine = true;
        }
        r->state = ABANDONED;
        spin_unlock(&ep->lock);
        if (mine)
            request_put(r);
        err = -EINTR;
        goto out;
    }
    err = r->error;
    if (!err)
        err = message_to_user(s, r, &c.in);
    if (!err && copy_to_user(&arg->in, &c.in, sizeof(c.in))) {
        message_undo(s, &c.in);
        err = -EFAULT;
    }
out:
    request_put(r);
    return err;
}
static long answer(struct session *s, struct endpoint *ep, u32 token, const struct gcap_message *m)
{
    struct request *r = xa_erase(&ep->accepted, token); /* only one answer can get it */
    int err;

    if (!r)
        return -ESRCH;
    message_clear(r);
    err = message_from_user(s, r, m);
    finish(ep, r, err ? -EIO : 0);
    return err;
}
static struct request *next_request(struct endpoint *ep)
{
    struct request *r;

    spin_lock(&ep->lock);
    r = list_first_entry_or_null(&ep->queue, struct request, node);
    if (r) {
        list_del(&r->node);
        r->state = ACCEPTED;
    }
    spin_unlock(&ep->lock);
    return r;
}
static long do_serve(struct session *s, struct gcap_serve __user *arg)
{
    struct gcap_serve v;
    struct endpoint *ep;
    struct request *r;
    long err;

    if (copy_from_user(&v, arg, sizeof(v)))
        return -EFAULT;
    ep = xa_load(&s->endpoints, v.endpoint); /* lives as long as the session */
    if (!ep)
        return -EBADF;
    if (v.answer_to) {
        err = answer(s, ep, v.answer_to, &v.out);
        if (err)
            return err;
        /* so that nobody answers twice after an interrupted wait */
        if (put_user(0, &arg->answer_to))
            return -EFAULT;
    }
    if (!v.wait)
        return 0;
    for (;;) {
        /* A refused message may have changed these. */
        u32 capacity = v.in.size;

        if (wait_event_interruptible_exclusive(ep->wait, (r = next_request(ep))))
            return -EINTR;
        v.badge = r->target->badge;
        err = message_to_user(s, r, &v.in);
        if (err == -EFAULT) {
            finish(ep, r, -EIO);
            return err;
        }
        if (err) { /* does not fit: a fault of this caller only */
            finish(ep, r, err);
            v.in.size = capacity;
            continue;
        }
        err = xa_alloc_cyclic(&ep->accepted, &v.from, r, xa_limit_31b, &ep->next, GFP_KERNEL_ACCOUNT);
        if (err < 0) {
            message_undo(s, &v.in);
            finish(ep, r, err);
            return err;
        }
        v.answer_to = 0;
        if (!copy_to_user(arg, &v, sizeof(v)))
            return 0;
        message_undo(s, &v.in);
        r = xa_erase(&ep->accepted, v.from);
        if (r)
            finish(ep, r, -EIO);
        return -EFAULT;
    }
}

/* Ends all queued calls, or those to one object. */
static void refuse(struct endpoint *ep, struct object *only)
{
    struct request *r, *next;
    LIST_HEAD(ended);

    spin_lock(&ep->lock);
    if (only)
        only->dead = true;
    else
        ep->closed = true;
    list_for_each_entry_safe(r, next, &ep->queue, node)
        if (!only || r->target == only) {
            list_move_tail(&r->node, &ended);
            r->state = ACCEPTED;
        }
    spin_unlock(&ep->lock);
    list_for_each_entry_safe(r, next, &ended, node) {
        list_del(&r->node);
        finish(ep, r, -ESTALE);
    }
}

/* --- objects --- */
static struct object *object_new(struct session *s)
{
    struct object *o = kzalloc(sizeof(*o), GFP_KERNEL_ACCOUNT);

    if (o) {
        kref_init(&o->ref);
        o->owner = s->number;
    }
    return o;
}
static long do_endpoint(struct session *s, u32 __user *arg)
{
    struct endpoint *ep = kzalloc(sizeof(*ep), GFP_KERNEL_ACCOUNT);
    u32 number;
    int err;

    if (!ep)
        return -ENOMEM;
    kref_init(&ep->ref);
    spin_lock_init(&ep->lock);
    INIT_LIST_HEAD(&ep->queue);
    init_waitqueue_head(&ep->wait);
    xa_init_flags(&ep->accepted, XA_FLAGS_ALLOC1 | XA_FLAGS_ACCOUNT);
    err = xa_alloc(&s->endpoints, &number, ep, XA_LIMIT(1, MAX_ENDPOINTS), GFP_KERNEL_ACCOUNT);
    if (err) {
        kref_put(&ep->ref, endpoint_free);
        return err;
    }
    return put_user(number, arg); /* after a fault it stays unused until the session ends */
}
static long do_object(struct session *s, struct gcap_object __user *arg)
{
    struct gcap_object a;
    struct endpoint *ep;
    struct object *o;
    long err;

    if (copy_from_user(&a, arg, sizeof(a)))
        return -EFAULT;
    ep = xa_load(&s->endpoints, a.endpoint);
    if (!ep)
        return -EBADF;
    o = object_new(s);
    if (!o)
        return -ENOMEM;
    kref_get(&ep->ref);
    o->ep = ep;
    o->badge = a.badge;
    err = install(s, o, &a.handle);
    object_put(o);
    if (!err && copy_to_user(arg, &a, sizeof(a))) {
        drop(s, a.handle, 1);
        err = -EFAULT;
    }
    return err;
}
static long do_file(struct session *s, struct gcap_file __user *arg)
{
    struct gcap_file a;
    struct object *o;
    struct file *f;
    long err = -EINVAL;

    if (copy_from_user(&a, arg, sizeof(a)))
        return -EFAULT;
    f = fget(a.fd);
    if (!f)
        return -EBADF;
    /* A memfd is a regular file. A socket or a session could hold itself alive for ever. */
    if (!S_ISREG(file_inode(f)->i_mode))
        goto out;
    err = -ENOMEM;
    o = object_new(s);
    if (!o)
        goto out;
    o->file = f;
    f = NULL;
    err = install(s, o, &a.handle);
    object_put(o);
    if (!err && copy_to_user(arg, &a, sizeof(a))) {
        drop(s, a.handle, 1);
        err = -EFAULT;
    }
out:
    if (f)
        fput(f);
    return err;
}
static long do_open(struct session *s, struct gcap_file __user *arg)
{
    struct object *o;
    u32 handle;
    int fd;

    if (get_user(handle, &arg->handle))
        return -EFAULT;
    o = lookup(s, handle);
    if (!o)
        return -EBADF;
    if (!o->file)
        fd = -EINVAL;
    else if (READ_ONCE(o->dead))
        fd = -ESTALE;
    else
        fd = receive_fd(o->file, &arg->fd, O_CLOEXEC);
    object_put(o);
    return fd < 0 ? fd : 0;
}
static long do_revoke(struct session *s, u32 __user *arg)
{
    struct object *o;
    u32 handle;
    long err = 0;

    if (get_user(handle, arg))
        return -EFAULT;
    o = lookup(s, handle);
    if (!o)
        return -EBADF;
    if (o->owner != s->number)
        err = -EPERM;
    else if (o->ep)
        refuse(o->ep, o);
    else
        WRITE_ONCE(o->dead, true);
    object_put(o);
    return err;
}
static long do_grant(struct session *s, struct gcap_grant __user *arg)
{
    struct gcap_grant a;
    struct object *o = NULL;
    struct file *f;
    long err = -EBADF;

    if (copy_from_user(&a, arg, sizeof(a)))
        return -EFAULT;
    f = fget(a.session);
    if (!f)
        return -EBADF;
    if (f->f_op != &gcap_ops)
        goto out;
    o = lookup(s, a.handle);
    if (!o)
        goto out;
    err = install(f->private_data, o, &a.there);
    if (!err && copy_to_user(arg, &a, sizeof(a))) {
        drop(f->private_data, a.there, 1);
        err = -EFAULT;
    }
out:
    object_put(o);
    fput(f);
    return err;
}

/* --- device --- */
static int gcap_open(struct inode *inode, struct file *file)
{
    struct session *s = kvzalloc(sizeof(*s), GFP_KERNEL_ACCOUNT);

    if (!s)
        return -ENOMEM;
    mutex_init(&s->lock);
    s->number = atomic64_inc_return(&sessions);
    xa_init_flags(&s->handles, XA_FLAGS_ALLOC1 | XA_FLAGS_ACCOUNT);
    xa_init_flags(&s->endpoints, XA_FLAGS_ALLOC1 | XA_FLAGS_ACCOUNT);
    hash_init(s->by_object);
    file->private_data = s;
    return nonseekable_open(inode, file);
}
/* No other call can run in this session any more. */
static int gcap_release(struct inode *inode, struct file *file)
{
    struct session *s = file->private_data;
    struct endpoint *ep;
    struct request *r;
    struct entry *e;
    unsigned long i, k;

    xa_for_each(&s->endpoints, i, ep) {
        refuse(ep, NULL);
        xa_for_each(&ep->accepted, k, r) {
            xa_erase(&ep->accepted, k);
            finish(ep, r, -EPIPE);
        }
    }
    xa_for_each(&s->handles, i, e) {
        xa_erase(&s->handles, i);
        object_put(e->object);
        kfree(e);
    }
    xa_for_each(&s->endpoints, i, ep)
        kref_put(&ep->ref, endpoint_free);
    xa_destroy(&s->endpoints);
    xa_destroy(&s->handles);
    kvfree(s);
    return 0;
}
static long gcap_ioctl(struct file *file, unsigned int command, unsigned long address)
{
    struct session *s = file->private_data;
    void __user *arg = (void __user *)address;

    switch (command) {
    case GCAP_CALL: return do_call(s, arg);
    case GCAP_SERVE: return do_serve(s, arg);
    case GCAP_ENDPOINT: return do_endpoint(s, arg);
    case GCAP_OBJECT: return do_object(s, arg);
    case GCAP_REVOKE: return do_revoke(s, arg);
    case GCAP_FILE: return do_file(s, arg);
    case GCAP_OPEN: return do_open(s, arg);
    case GCAP_GRANT: return do_grant(s, arg);
    case GCAP_DROP: {
        struct gcap_drop a;

        return copy_from_user(&a, arg, sizeof(a)) ? -EFAULT : a.count ? drop(s, a.handle, a.count) : -EINVAL;
    }
    }
    return -ENOTTY;
}
static const struct file_operations gcap_ops = {
    .owner = THIS_MODULE,
    .open = gcap_open,
    .release = gcap_release,
    .unlocked_ioctl = gcap_ioctl,
    .compat_ioctl = compat_ptr_ioctl,
};
static struct miscdevice gcap_device = {
    .minor = MISC_DYNAMIC_MINOR,
    .name = "gcap",
    .fops = &gcap_ops,
    .mode = 0600,
};
static int __init gcap_init(void)
{
    int err;

    /* Messages are copied to and from the field small. */
    requests = kmem_cache_create_usercopy("gcap_request", sizeof(struct request), 0, 0,
                                          offsetof(struct request, small), INLINE_DATA, NULL);
    if (!requests)
        return -ENOMEM;
    err = misc_register(&gcap_device);
    if (err)
        kmem_cache_destroy(requests);
    return err;
}
static void __exit gcap_exit(void)
{
    misc_deregister(&gcap_device);
    kmem_cache_destroy(requests);
}
module_init(gcap_init);
module_exit(gcap_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Capabilities and calls between processes, for Genode on Linux");
