// SPDX-License-Identifier: GPL-2.0-only
/* See gcap.h. The idea of handles, badges and answer tokens is that of caprpc.
 *
 * session   one open file: handle table and endpoints
 * endpoint  queue of calls, and the accepted calls that wait for an answer
 * object    belongs to an endpoint and has a badge, or is a regular file
 * request   one call. The caller, the queue and the accepted table each hold a reference.
 *           While a signal handler of the caller runs, the pending table has that of the caller.
 *
 * Locks: session->lock protects the handles and pending calls, endpoint->lock the queue, the
 * state of the requests and whether an object is dead. endpoint->lock can be taken inside of
 * session->lock. No lock is held while user memory is accessed. */
#include <linux/compat.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/hash.h>
#include <linux/hashtable.h>
#include <linux/kref.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/pid.h>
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
    /* By token. The requests contain the links, so that a call allocates nothing here. */
    DECLARE_HASHTABLE(accepted, 6);
    u32 last;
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
    struct list_head node;       /* in the queue */
    struct hlist_node accepted;  /* in the table of accepted calls */
    u32 token;
    struct object *target;
    wait_queue_head_t wait;
    struct pid *owner; /* the thread that may continue a pending call */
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
    struct xarray handles, endpoints, pending;
    DECLARE_HASHTABLE(by_object, 10);
};
static const struct file_operations gcap_ops;
static struct kmem_cache *requests;
static atomic64_t sessions;
#ifdef __wake_up_on_current_cpu /* the patched kernel of GENODE-070 exports it */
static int handover = 1;
module_param(handover, int, 0644);
MODULE_PARM_DESC(handover, "0: only a hint, 1: wake on this processor, 2: and run next (experiment)");
#endif

/* --- references --- */
static void endpoint_free(struct kref *ref)
{
    kfree(container_of(ref, struct endpoint, ref));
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
    put_pid(r->owner);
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
/* sleeps: the caller of this function sleeps immediately afterwards. Only then the woken task
 * may take over this processor. Otherwise it would wait for it although another one is idle.
 * Servers wait exclusively, so this wakes one of them. */
static void wake(wait_queue_head_t *queue, bool sleeps)
{
#ifdef __wake_up_on_current_cpu
    int how = READ_ONCE(handover);

    if (how && !sleeps)
        __wake_up(queue, TASK_NORMAL, 1, NULL);
#ifdef __wake_up_handover
    else if (how == 2)
        __wake_up_handover(queue, TASK_NORMAL);
#endif
    else if (how)
        __wake_up_on_current_cpu(queue, TASK_NORMAL, NULL);
    else
#endif
        __wake_up_sync_key(queue, TASK_NORMAL, NULL);
}
/* Ends a request that is no longer in a queue or table, and gives back that reference.
 * waits: this server waits for the next request afterwards. */
static void finish(struct endpoint *ep, struct request *r, int error, bool waits)
{
    spin_lock(&ep->lock);
    if (r->state != ABANDONED) {
        r->error = error;
        smp_store_release(&r->state, DONE); /* the caller reads the message after this */
        wake(&r->wait, waits && list_empty(&ep->queue));
    }
    spin_unlock(&ep->lock);
    request_put(r);
}
/* Gives up a call whose answer nobody will collect, and the reference of the caller. */
static void abandon(struct request *r)
{
    struct endpoint *ep = r->target->ep;
    bool queued;

    spin_lock(&ep->lock);
    queued = r->state == QUEUED;
    if (queued)
        list_del(&r->node);
    r->state = ABANDONED;
    spin_unlock(&ep->lock);
    if (queued)
        request_put(r);
    request_put(r);
}
/* A signal handler has to run. Keeps the call until this thread continues it. */
static long keep(struct session *s, struct request *r, u32 __user *pending)
{
    struct request *other;
    unsigned long i;
    u32 number;
    long err = -EINTR;

    if (fatal_signal_pending(current))
        goto give_up;
    if (!r->owner)
        r->owner = get_pid(task_pid(current));
    mutex_lock(&s->lock);
    xa_for_each(&s->pending, i, other) {
        bool ended;

        rcu_read_lock();
        ended = !pid_task(other->owner, PIDTYPE_PID);
        rcu_read_unlock();
        if (ended) { /* by its signal handler. It never comes back */
            xa_erase(&s->pending, i);
            abandon(other);
        }
    }
    err = xa_alloc(&s->pending, &number, r, xa_limit_31b, GFP_KERNEL_ACCOUNT);
    mutex_unlock(&s->lock);
    if (err)
        goto give_up;
    if (!put_user(number, pending))
        return -EINTR;
    xa_erase(&s->pending, number); /* only this thread takes it out while it lives */
    err = -EFAULT;
give_up:
    abandon(r);
    return err;
}
static struct request *kept(struct session *s, u32 number)
{
    struct request *r;

    mutex_lock(&s->lock);
    r = xa_load(&s->pending, number);
    if (r && r->owner == task_pid(current))
        xa_erase(&s->pending, number);
    else
        r = NULL;
    mutex_unlock(&s->lock);
    return r ? r : ERR_PTR(-ESRCH);
}
static struct request *submit(struct session *s, const struct gcap_call *c)
{
    struct request *r = kmem_cache_alloc(requests, GFP_KERNEL_ACCOUNT);
    struct endpoint *ep;
    bool queued = false;
    long err;

    if (!r)
        return ERR_PTR(-ENOMEM);
    kref_init(&r->ref);
    init_waitqueue_head(&r->wait);
    r->data = r->small;
    r->size = r->caps = 0;
    r->owner = NULL;
    r->state = QUEUED;
    r->error = 0;
    r->target = lookup(s, c->handle);
    err = -EBADF;
    if (!r->target)
        goto fail;
    ep = r->target->ep;
    err = -EINVAL;
    if (!ep)
        goto fail;
    err = message_from_user(s, r, &c->out);
    if (err)
        goto fail;

    spin_lock(&ep->lock);
    if (!ep->closed && !r->target->dead) {
        kref_get(&r->ref);
        list_add_tail(&r->node, &ep->queue);
        queued = true;
    }
    spin_unlock(&ep->lock);
    err = -ESTALE;
    if (!queued)
        goto fail;
    wake(&ep->wait, true);
    return r;
fail:
    request_put(r);
    return ERR_PTR(err);
}
static long do_call(struct session *s, struct gcap_call __user *arg)
{
    struct gcap_call c;
    struct request *r;
    long err;

    if (copy_from_user(&c, arg, sizeof(c)))
        return -EFAULT;
    r = c.pending ? kept(s, c.pending) : submit(s, &c);
    if (IS_ERR(r))
        return PTR_ERR(r);
    if (wait_event_interruptible(r->wait, smp_load_acquire(&r->state) == DONE))
        return keep(s, r, &arg->pending);
    err = r->error;
    if (c.pending && put_user(0, &arg->pending))
        err = -EFAULT;
    if (!err)
        err = message_to_user(s, r, &c.in);
    if (!err && copy_to_user(&arg->in, &c.in, sizeof(c.in))) {
        message_undo(s, &c.in);
        err = -EFAULT;
    }
    request_put(r);
    return err;
}
/* Returns a token that no other open call has. 0 means none. The caller must not touch r
 * afterwards, because another thread can guess the token and answer. */
static u32 accept(struct endpoint *ep, struct request *r)
{
    struct request *other;
    u32 token;

    spin_lock(&ep->lock);
again:
    if (!++ep->last)
        ep->last = 1;
    hash_for_each_possible(ep->accepted, other, accepted, ep->last)
        if (other->token == ep->last)
            goto again;
    r->token = token = ep->last;
    hash_add(ep->accepted, &r->accepted, token);
    spin_unlock(&ep->lock);
    return token;
}
/* Only one answer can get it. */
static struct request *take_accepted(struct endpoint *ep, u32 token)
{
    struct request *r;

    spin_lock(&ep->lock);
    hash_for_each_possible(ep->accepted, r, accepted, token)
        if (r->token == token) {
            hash_del(&r->accepted);
            spin_unlock(&ep->lock);
            return r;
        }
    spin_unlock(&ep->lock);
    return NULL;
}
static long answer(struct session *s, struct endpoint *ep, u32 token, const struct gcap_message *m, bool waits)
{
    struct request *r = take_accepted(ep, token);
    int err;

    if (!r)
        return -ESRCH;
    message_clear(r);
    err = message_from_user(s, r, m);
    finish(ep, r, err ? -EIO : 0, waits && !err);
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
        err = answer(s, ep, v.answer_to, &v.out, v.wait);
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
            finish(ep, r, -EIO, false);
            return err;
        }
        if (err) { /* does not fit: a fault of this caller only */
            finish(ep, r, err, false);
            v.in.size = capacity;
            continue;
        }
        v.from = accept(ep, r);
        v.answer_to = 0;
        if (!copy_to_user(arg, &v, sizeof(v)))
            return 0;
        message_undo(s, &v.in);
        r = take_accepted(ep, v.from);
        if (r)
            finish(ep, r, -EIO, false);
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
        finish(ep, r, -ESTALE, false);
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
    hash_init(ep->accepted);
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
    xa_init_flags(&s->pending, XA_FLAGS_ALLOC1 | XA_FLAGS_ACCOUNT);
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
    struct hlist_node *next;
    unsigned long i;
    int bucket;

    xa_for_each(&s->pending, i, r) {
        xa_erase(&s->pending, i);
        abandon(r);
    }
    xa_for_each(&s->endpoints, i, ep) {
        refuse(ep, NULL);
        hash_for_each_safe(ep->accepted, bucket, next, r, accepted) {
            hash_del(&r->accepted);
            finish(ep, r, -EPIPE, false);
        }
    }
    xa_for_each(&s->handles, i, e) {
        xa_erase(&s->handles, i);
        object_put(e->object);
        kfree(e);
    }
    xa_for_each(&s->endpoints, i, ep)
        kref_put(&ep->ref, endpoint_free);
    xa_destroy(&s->pending);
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
