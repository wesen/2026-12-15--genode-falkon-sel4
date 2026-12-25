---
Title: Capabilities and calls between Linux processes
Ticket: GENODE-069
Status: active
Topics:
    - linux
    - genode
    - sandbox
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/base-linux/src/lib/base/ipc.cc
      Note: The code that gcap would replace
    - Path: repo://ttmp/2026/12/24/GENODE-069--linux-kernel-layer-for-capabilities-and-rpc/sources/gcap/gcap.h
      Note: Interface
ExternalSources: []
Summary: What a kernel layer for capabilities gives Genode on Linux, why Binder does not fit, how gcap works, and the steps to use it in base-linux.
LastUpdated: 2026-12-24T19:08:30.125723694-05:00
WhatFor: ""
WhenToUse: ""
---

# Capabilities and calls between Linux processes

## Summary

Genode on Linux represents each capability by a pair of sockets. The Fleet desktop therefore needed 5,719 open files in Genode's core process with three applications, and ended at the sixth application at the limit of 8,191 (GENODE-065). `gcap` is a kernel module that keeps capabilities in a table for each process. 10,000 of them need no open file. It runs in a QEMU guest. Genode does not use it yet.

The plan is to replace the socket code in `repos/base-linux` by `gcap`, first with two test components, then with the whole desktop, always in the guest.

## 1. The problem

| Open files in core with three applications | Number |
|---|---|
| Sockets | 4,316 |
| Memory files, programs and ROM files | 1,398 |

Two of the sockets belong to each memory file, and the rest to other objects. When the limit is reached, core stops answering, and with it the whole desktop.

The second cost is time. Every call creates a pair of sockets for the answer, passes one end to the server and closes both afterwards. The server asks `epoll` which object was called. That makes 4.9 µs on one processor and 10.1 µs on two, where a call through a kept pair of sockets takes 2.1 and 6.5 µs.

## 2. What Genode needs from the kernel

| Requirement | Where Genode relies on it | Sockets | Binder | CapRPC | gcap |
|---|---|---|---|---|---|
| A capability cannot be guessed | everywhere | yes | yes | yes | yes |
| Capabilities without open files | core | no | yes | yes | yes |
| Up to four capabilities in a message | opening a session | yes | yes | no | yes |
| The owner recognizes its own | core, dataspaces and sessions | yes | yes | no | yes |
| Many callers wait for one thread | every entrypoint | yes | yes | no | yes |
| An object belongs to one entrypoint | every component | yes | no | yes | yes |
| Calls stay open and are answered later | signals in core | yes | no | no | yes |
| A single object can be withdrawn | closing a session | yes | yes | no, only all | yes |
| Memory without open files | core | no | no | no | yes |

`scripts/06-binder.c` and `scripts/07-gcap.c` test these points, except for Binder's choice of thread and its handling of memory, which follow from its source.

Signals show best why Binder does not fit. A component calls `wait_for_signal()` in core and waits. Core notes the caller with `omit_reply()` and answers when a signal arrives, perhaps minutes later. The same thread of core serves all other components in the meantime. A Binder thread with an unanswered call receives no new one.

## 3. How gcap works

An open `/dev/gcap` is a session with a table of handles. A handle is a small number that is only valid in its own table.

```
caller                        kernel                              server (one thread)
------                        ------                              ------------------
                                                                  SERVE(wait) sleeps
CALL(handle 7, data, caps) -> table of the caller: 7 = object O
                              copy data, look up caps
                              queue of O's endpoint          ---> SERVE returns
sleeps                                                            badge of O, token 12,
                                                                  caps as own handles
                              table of open calls: 12        <--- SERVE(answer 12, wait)
CALL returns the answer    <- copy answer
```

- **The badge** is a number that the owner gave its object. The kernel delivers it, so that a caller cannot claim to call another object.
- **The token** names an open call. The server may answer in any order, or never.
- **Handles translate.** The kernel replaces each capability in a message by a handle of the receiver. An object that is already in the table keeps its handle, which also tells an owner that its own object has come back.
- **Memory** is an object without an endpoint. `GCAP_FILE` puts a memfd into the table, and the owner can close its descriptor. `GCAP_OPEN` gives a component a descriptor when it maps the memory.

## 4. Decisions

### 4.1 A module of our own

Binder is maintained and part of Linux, so I tested it first. It would need one thread in core for every waiting component, and a second handover from the receiving thread to the right entrypoint. That contradicts the structure of Genode in the place that is used most.

### 4.2 No scheduler of our own

CapRPC contains a scheduler for the handover of the processor. Its effect is great against the simple queue of the lab, but the normal Linux scheduler already comes close to the unloaded time with a competitor. `gcap` only tells the scheduler that the caller is about to sleep. The shared CPU budget is left out as well.

### 4.3 The guest only

A mistake in a module can end the whole system or open it to an attacker. The laptop needs a separate decision after a review.

## 5. Changes in Genode

All of them are in `repos/base-linux`. Components do not change.

| File | Today | With gcap |
|---|---|---|
| `src/lib/base/ipc.cc` | `sendmsg`, `recvmsg`, new pair of sockets for each call | `GCAP_CALL`, `GCAP_SERVE` |
| `src/lib/base/native_thread.cc` | `epoll`, and a control message whenever another thread adds or removes an object | one endpoint. `GCAP_OBJECT` works from every thread |
| `src/include/base/internal/rpc_destination.h`, `capability_space_tpl.h` | socket | handle, `GCAP_DROP` instead of `close` |
| `src/core/native_pd_component.cc`, `platform.cc` | child inherits the parent's socket as descriptor 100 | child inherits its session as descriptor 100, with the parent as first handle through `GCAP_GRANT` |
| `src/core/include/dataspace_component.h`, `src/lib/base/runtime.cc` | descriptor and pair of sockets | `GCAP_FILE`, `GCAP_OPEN` |
| `src/lib/seccomp` | permits `sendmsg`, `epoll_wait` and others | permits `ioctl` only with the numbers of gcap |

## 6. Steps

| Step | Result | Done when |
|---|---|---|
| 1 | Two Genode components in the guest: calls, capabilities as arguments, memory, signals | The test runs with sockets and with gcap and gives the same output |
| 2 | Tests of base-linux in the guest | The same tests pass with both |
| 3 | The Fleet desktop of GENODE-065 in the guest | The sixth application starts. Open files and the time of a call are measured with both |
| 4 | Decision about the laptop | Review of the module and your permission |

The choice between sockets and gcap is made when Genode is built. Sockets remain the default.

## 7. What to expect

- **Open files in core.** All sockets for capabilities disappear, and memory files as well, because the table holds them. The calculation leaves some dozens instead of 5,719. Step 3 has to confirm it.
- **Time of a call.** GENODE-065 measured 15 µs for a real Genode call on the laptop. In the guest, the system calls of such a call take 4.9 to 10.1 µs, and with gcap 1.8 to 6.0 µs. So about 3 to 4 µs can be saved. Most of that would also be possible without a module, by keeping the socket for the answer.
- **The Linux desktop without Genode** (GENODE-066 to 068) gains little. A window's question to its worker takes 380 to 470 µs there, and each step through the kernel only a few of them. A pair of sockets for each window is also no problem for the number of open files.

## 8. Measurements

Median of three rounds with 30,000 calls each in the guest, 4 bytes, two processes:

| | one CPU | two CPUs | CPU kept busy by a third process |
|---|---|---|---|
| gcap | 1.75 µs | 5.99 µs | 1.74 µs |
| one kept pair of sockets | 2.14 µs | 6.53 µs | 2.23 µs |
| Genode, answer channel kept | 2.67 µs | 7.06 µs | 3.03 µs |
| Binder | 3.23 µs | 8.23 µs | 3.50 µs |
| Genode as it is | 4.85 µs | 10.09 µs | 5.26 µs |

## 9. Risks

| Risk | Answer |
|---|---|
| A mistake in the module endangers the whole system | Guest only. KASAN, lockdep and kmemleak in the tests. Review before anything else |
| The module has to follow each new kernel | It uses few and old functions. The guest pins 6.18.71 |
| Hybrid programs wait for sockets and calls at once | `gcap` has no `poll()` yet. Until then such a program needs a thread for each of the two |
| bus1, a similar system in Rust, was proposed for Linux again in 2026 | The interface to Genode is narrow, so the kernel part could be exchanged |

## 10. Where to start reading

1. `sources/gcap/gcap.h`, the interface
2. `scripts/07-gcap.c`, function `needs()`, as an example
3. `sources/gcap/gcap.c`
4. `repos/base-linux/src/lib/base/ipc.cc` in the Genode source
