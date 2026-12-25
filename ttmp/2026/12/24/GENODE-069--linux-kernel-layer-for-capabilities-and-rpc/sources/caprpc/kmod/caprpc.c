// SPDX-License-Identifier: GPL-2.0-only
/* Deliberately bounded lab device. A file description owns an endpoint
 * and a namespace. A handle grants CALL only. No client controls a badge.
 * Each endpoint admits one request, including the wait for its reply. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/kref.h>
#include <linux/slab.h>
#include <linux/mutex.h>
#include <linux/uaccess.h>
#include <linux/wait.h>
#include <linux/ktime.h>
#include <linux/hrtimer.h>
#include <linux/sched/signal.h>
#include <linux/compat.h>
#include <linux/nospec.h>
#include "caprpc_uapi.h"

enum phase { IDLE, QUEUED, TAKEN, COMPLETE };
struct endpoint {
    struct kref ref;
    struct mutex lock;
    wait_queue_head_t inbox, answer;
    enum phase state;
    bool closed;
    u64 epoch, token, badge, until;
    u32 word;
    int error;
};
struct entry {
    struct endpoint *ep;
    u64 badge, epoch;
    u32 generation;
    bool reserved;
};
struct session {
    struct endpoint *rx;
    struct mutex table;
    struct entry slots[CAP_SLOTS];
};
static const struct file_operations cap_ops;

static void free_ep(struct kref *ref)
{
    kfree(container_of(ref, struct endpoint, ref));
}
static void put_ep(struct endpoint *ep)
{
    kref_put(&ep->ref, free_ep);
}

static int cap_open(struct inode *node, struct file *file)
{
    struct session *s = kvzalloc(sizeof(*s), GFP_KERNEL_ACCOUNT);
    struct endpoint *ep;

    if (!s)
        return -ENOMEM;
    ep = kzalloc(sizeof(*ep), GFP_KERNEL_ACCOUNT);
    if (!ep) {
        kvfree(s);
        return -ENOMEM;
    }
    kref_init(&ep->ref);
    mutex_init(&ep->lock);
    init_waitqueue_head(&ep->inbox);
    init_waitqueue_head(&ep->answer);
    mutex_init(&s->table);
    s->rx = ep;
    file->private_data = s;
    return nonseekable_open(node, file);
}
static int cap_release(struct inode *node, struct file *file)
{
    struct session *s = file->private_data;
    struct endpoint *ep = s->rx;
    unsigned int i;

    mutex_lock(&ep->lock);
    WRITE_ONCE(ep->closed, true);
    mutex_unlock(&ep->lock);
    wake_up_all(&ep->answer);
    wake_up_all(&ep->inbox);
    /* Last fput: no more table operations. Entry refs never hold files. */
    for (i = 0; i < CAP_SLOTS; i++)
        if (s->slots[i].ep)
            put_ep(s->slots[i].ep);
    put_ep(ep);
    kvfree(s);
    return 0;
}

/* Reserve, copy out, then publish. No lock spans a user memory access.
 * The caller has both FDs during bootstrap. No global PID lookup. */
static int mint(struct endpoint *ep, struct cap_msg *req, void __user *arg)
{
    struct file *dst = fget(req->target_fd);
    struct session *s;
    unsigned int i;
    struct entry *e;
    struct cap_msg out = {};
    u64 epoch;
    int err = -EBADF;

    if (!dst)
        return -EBADF;
    if (dst->f_op != &cap_ops)
        goto done;
    s = dst->private_data;
    mutex_lock(&ep->lock);
    epoch = ep->epoch;
    mutex_unlock(&ep->lock);
    mutex_lock(&s->table);
    for (i = 0; i < CAP_SLOTS; i++) {
        e = &s->slots[i];
        if (!e->ep && !e->reserved && e->generation != U32_MAX)
            break;
    }
    if (i == CAP_SLOTS) {
        mutex_unlock(&s->table);
        err = -ENOSPC;
        goto done;
    }
    e->reserved = true;
    out.handle = ((u64)++e->generation << 32) | i;
    mutex_unlock(&s->table);
    err = copy_to_user(arg, &out, sizeof(out)) ? -EFAULT : 0;
    mutex_lock(&s->table);
    e->reserved = false;
    if (!err) {
        kref_get(&ep->ref);
        e->ep = ep;
        e->epoch = epoch;
        e->badge = req->badge;
    }
    mutex_unlock(&s->table);
done:
    fput(dst);
    return err;
}

static int lookup(struct session *s, u64 handle, struct entry *out, bool remove)
{
    u32 i = (u32)handle;
    struct entry *e;

    if (i >= CAP_SLOTS)
        return -ESTALE;
    i = array_index_nospec(i, CAP_SLOTS);
    mutex_lock(&s->table);
    e = &s->slots[i];
    if (!e->ep || e->generation != (u32)(handle >> 32)) {
        mutex_unlock(&s->table);
        return -ESTALE;
    }
    *out = *e;
    if (remove)
        e->ep = NULL; /* transfer the table's reference */
    else
        kref_get(&e->ep->ref);
    mutex_unlock(&s->table);
    return 0;
}
static void complete_locked(struct endpoint *ep, int error)
{
    ep->error = error;
    WRITE_ONCE(ep->state, COMPLETE);
}
static int revoke(struct endpoint *ep)
{
    int err = 0;

    mutex_lock(&ep->lock);
    if (ep->epoch == U64_MAX)
        err = -EOVERFLOW;
    else {
        ep->epoch++;
        if (ep->state == QUEUED)
            complete_locked(ep, -ESTALE);
    }
    mutex_unlock(&ep->lock);
    wake_up_all(&ep->answer);
    return err;
}
static int wait_result(long rv)
{
    /* No automatic restart of a submitted transaction. */
    return rv == -ETIME ? -ETIMEDOUT : (rv < 0 ? -EINTR : 0);
}

static int call(struct entry *ref, struct cap_msg *m)
{
    struct endpoint *ep = ref->ep;
    s64 left;
    int err;

    mutex_lock(&ep->lock);
    if (ep->closed)
        err = -EPIPE;
    else if (ref->epoch != ep->epoch)
        err = -ESTALE;
    else if (ep->state != IDLE)
        err = -EBUSY;
    else if (ep->token == U64_MAX)
        err = -EOVERFLOW;
    else if (ktime_get_ns() >= m->deadline_ns)
        err = -ETIMEDOUT;
    else {
        ep->token++;
        ep->until = m->deadline_ns;
        ep->badge = ref->badge;
        ep->word = m->word;
        WRITE_ONCE(ep->state, QUEUED);
        mutex_unlock(&ep->lock);
        wake_up_all(&ep->inbox);
        left = (s64)m->deadline_ns - (s64)ktime_get_ns();
        err = left <= 0 ? -ETIMEDOUT
                        : wait_result(wait_event_interruptible_hrtimeout(
                              ep->answer, READ_ONCE(ep->state) == COMPLETE || READ_ONCE(ep->closed),
                              ns_to_ktime(left)));
        mutex_lock(&ep->lock);
        if (ep->state == COMPLETE) {
            err = ep->error;
            m->word = ep->word;
        } else if (ep->closed) {
            err = -EPIPE;
        } else if (!err) {
            err = -EIO;
        }
        /* The client alone retires this token. Late replies are stale. */
        WRITE_ONCE(ep->state, IDLE);
    }
    mutex_unlock(&ep->lock);
    return err;
}
static int receive(struct endpoint *ep, struct cap_msg *m, void __user *arg)
{
    struct cap_msg out = {};
    int err;
    s64 left;

    for (;;) {
        left = (s64)m->deadline_ns - (s64)ktime_get_ns();
        if (left <= 0)
            return -ETIMEDOUT;
        err = wait_result(wait_event_interruptible_hrtimeout(
            ep->inbox, READ_ONCE(ep->state) == QUEUED, ns_to_ktime(left)));
        if (err)
            return err;
        mutex_lock(&ep->lock);
        if (ktime_get_ns() >= m->deadline_ns) {
            mutex_unlock(&ep->lock);
            return -ETIMEDOUT;
        }
        if (ep->state == QUEUED) {
            if (ktime_get_ns() < ep->until)
                break;
            complete_locked(ep, -ETIMEDOUT);
            wake_up_all(&ep->answer);
        }
        mutex_unlock(&ep->lock);
    }
    WRITE_ONCE(ep->state, TAKEN);
    out.word = ep->word;
    out.badge = ep->badge;
    out.token = ep->token;
    out.deadline_ns = ep->until;
    mutex_unlock(&ep->lock);
    if (!copy_to_user(arg, &out, sizeof(out)))
        return 0;
    mutex_lock(&ep->lock);
    if (ep->state == TAKEN && ep->token == out.token)
        complete_locked(ep, -EFAULT);
    mutex_unlock(&ep->lock);
    wake_up_all(&ep->answer);
    return -EFAULT;
}
static int reply(struct endpoint *ep, struct cap_msg *m)
{
    int err = -ESTALE;

    mutex_lock(&ep->lock);
    if (ep->state == TAKEN && m->token == ep->token) {
        err = ktime_get_ns() < ep->until ? 0 : -ETIMEDOUT;
        ep->word = m->word;
        complete_locked(ep, err);
    }
    mutex_unlock(&ep->lock);
    wake_up_all(&ep->answer);
    return err;
}
static long cap_ioctl(struct file *file, unsigned int cmd, unsigned long address)
{
    struct session *s = file->private_data;
    void __user *arg = (void __user *)address;
    struct cap_msg m;
    struct entry ref;
    int err;

    if (cmd == CAP_REVOKE)
        return revoke(s->rx);
    if (cmd != CAP_MINT && cmd != CAP_DELETE && cmd != CAP_CALL && cmd != CAP_RECV &&
        cmd != CAP_REPLY)
        return -ENOTTY;
    if (copy_from_user(&m, arg, sizeof(m)))
        return -EFAULT;
    if (m.flags || m.reserved)
        return -EINVAL;
    if ((cmd == CAP_CALL || cmd == CAP_RECV) && (!m.deadline_ns || m.deadline_ns > S64_MAX))
        return -EINVAL;
    switch (cmd) {
    case CAP_MINT:
        return mint(s->rx, &m, arg);
    case CAP_RECV:
        return receive(s->rx, &m, arg);
    case CAP_REPLY:
        return reply(s->rx, &m);
    case CAP_DELETE:
    case CAP_CALL:
        err = lookup(s, m.handle, &ref, cmd == CAP_DELETE);
        if (err)
            return err;
        if (cmd == CAP_CALL)
            err = call(&ref, &m);
        put_ep(ref.ep);
        if (!err && cmd == CAP_CALL && copy_to_user(arg, &m, sizeof(m)))
            return -EFAULT;
        return err;
    default:
        return -ENOTTY;
    }
}
static const struct file_operations cap_ops = {
    .owner = THIS_MODULE,
    .open = cap_open,
    .release = cap_release,
    .unlocked_ioctl = cap_ioctl,
#ifdef CONFIG_COMPAT
    .compat_ioctl = compat_ptr_ioctl,
#endif
};
static struct miscdevice cap_dev = {
    .minor = MISC_DYNAMIC_MINOR,
    .name = "caprpc",
    .fops = &cap_ops,
    .mode = 0600,
};
module_misc_device(cap_dev);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("CapRPC single-request lab endpoints");
MODULE_AUTHOR("CapRPC contributors");
