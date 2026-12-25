#!/usr/bin/env python3
"""Sum up a log of 03-guest.sh profile by task. Functions outside of the list are 'other'."""
import re, sys
groups = [
    ('table nodes of the old gcap', r'slab_free$|radix_tree|xas_|xa_|rcu_|call_rcu|new_slab|___slab_alloc|kmem_cache_(free|alloc_lru)|idr|shuffle|setup_object|__alloc_pages|free_unref'),
    ('module', r'^(do_call|do_serve|submit|finish|wake|lookup|accept|take_accepted|message_|request_|object_put|next_request|gcap_|answer)|mutex_|kmem_cache|_copy_(to|from)_user|check_object|usercopy|__get_user_4|__put_user_4|memset|memcpy|kfree'),
    ('run queue', r'enqueue|dequeue|update_(load|curr|se|rq|cfs|min|entity)|__update_load|vruntime|pick_|place_entity|set_next|put_prev|rb_|cpuacct|wakeup_preempt|try_to_wake|ttwu|select_task|avg_|entity|reweight|psi_|decay_load|hrtick|sched_clock|pvclock|cgroup|resched|dl_server|fair'),
    ('switch', r'^(__schedule|schedule|__switch|switch_mm|finish_task|save_fpregs|restore_fpregs|fpregs|__rdgsbase|__wrgsbase|rseq|__rseq|__get_user_8|__put_user_8|native_|load_|switch_fpu|fpu|context_switch|exit_to_user_mode_loop|switch_)|perf_event_task|prepare_task'),
    ('wait queue and locks', r'spin_|wait|wake_function|__wake_up'),
    ('system call', r'entry_|syscall|do_vfs|ioctl|fdget|fput|avc_|selinux|security|clear_bhb|return_thunk|sysret|x64_sys|inode_has|__fget'),
]
total, rest, sums = 0.0, [], {}
for line in open(sys.argv[1]):
    m = re.match(r'PROFILE\s+([\d.]+) ns\s+[\d.]+ %\s+(\S+)', line)
    whole = re.match(r'PROFILE (\d+) ns for each', line)
    if whole:
        total = float(whole[1])
    elif m:
        name = 'user program' if m[2] == 'user' else next((g for g, p in groups if re.search(p, m[2])), 'other')
        sums[name] = sums.get(name, 0) + float(m[1])
        if name == 'other':
            rest.append(m[2])
print(f'{total:.0f} ns for each call, with the cost of the measurement')
for name, ns in sorted(sums.items(), key=lambda x: -x[1]):
    print(f'  {ns:6.0f} ns {100 * ns / total:5.1f} %  {name}')
print(f'  {total - sum(sums.values()):6.0f} ns        functions that are not listed')
if '-v' in sys.argv:
    print('other:', *rest)
