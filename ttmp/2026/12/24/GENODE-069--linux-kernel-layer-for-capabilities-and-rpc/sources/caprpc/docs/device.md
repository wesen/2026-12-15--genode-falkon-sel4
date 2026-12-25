# Optional device backend

Use this only inside a disposable VM. The default scheduler, socket and shared-slot tests do not require a module. This kernel code is an experimental implementation for review. It has not been compiled or loaded in the packaging environment.

## Build with the same guest tree

First follow the [kernel build instructions](qemu.md). Complete a matching modules build to produce the symbol tables, then package the extra module.

```sh
make -C "$(realpath build/linux)" -j4 modules
make module
make qemu DEVICE=1
```

With a separate configured kernel build directory, supply `KBUILD=/absolute/kernel/build` and `KERNEL=/absolute/path/to/bzImage`. The tree must support modules and module unloading. Observe the kernel’s signing policy. The normal target does not install any module on the host.

PID 1 looks for `/kmod/caprpc.ko` in the archive. It loads the module using `finit_module`, runs [the device tests](../tests/device.c), creates 128 objects, runs a nested donation case and unloads it. Check the log for `CAPRPC_DEVICE_REQUESTED`, the kernel badge test and `CASE device`. The script also checks the device transfer count. In an interactive VM with the module already loaded, try `./build/objects device 128` and `./build/caprpc --transport device --policy tracked --depth 2`.

## Authority and protocol

Open `/dev/caprpc` once for each session. The file description is the authority. Duplicating or inheriting that file description shares its entire namespace. An unrelated open gets a new namespace. The bootstrap process owns both ends and mints two handles, then the workers close the unused ends **before** processing requests. A process holding only a client session cannot change the badge that its call delivers. A process holding a server session can mint more references to its own endpoint.

| Operation | Effect |
|---|---|
| `CAP_MINT` | Install a call-only reference to this endpoint in the session specified by `target_fd`. The minting side selects a badge. |
| `CAP_CALL` | Validate the caller-local index and generation and the endpoint epoch. Submit one word and wait until reply, cancellation or absolute deadline. |
| `CAP_RECV` | Accept queued work, obtain its trusted badge and a one-use token, and copy the input word. |
| `CAP_REPLY` | Commit the result if the token is still current, accepted and unexpired. |
| `CAP_DELETE` | Remove one handle. The next occupation of its slot uses a fresh generation. |
| `CAP_REVOKE` | Advance the endpoint epoch. Queued work fails and already accepted work may finish. |

The [UAPI](../include/caprpc_uapi.h) is a local experimental ioctl ABI. Each session has one receiving endpoint and 256 outgoing slots. Its handles encode a 32-bit generation and a 32-bit index. Slot reuse retires at generation exhaustion. Calls hold an endpoint reference independent of the table. An endpoint mutex serializes admission, acceptance and terminal decisions. No user copy spans that lock. Only the caller retires the request. A failed receive copy completes it with an error. A failed copy back to the caller cannot undo a completed effect.

Deadlines are absolute monotonic nanoseconds. One outstanding call per endpoint is allowed. Another gets `EBUSY`. Closing the last server file reference wakes an outstanding caller. A timeout does not prove that the operation did nothing. A stale reply cannot complete a replacement transaction.

This version uses bootstrap minting rather than arbitrary export/import. The table belongs to an open file description rather than a process-wide protection domain. Every worker in the benchmark can still write the cooperative scheduler mapping, so this device is not a security boundary for scheduling. The module requires additional review, kernel fault injection and concurrency testing before any non-lab use.

## Connecting a Genode experiment

The two badges 91 and 92 represent two objects at one receiving endpoint. The benchmark alternates the handles, then checks that the server received the correct badge independently of the transmitted word. The next integration point in a pinned [Genode source tree](https://codeberg.org/genodelabs/genode) is the hosted entrypoint’s native capability registration and scalar RPC transport. Preserve the existing framework’s serialization, bootstrap and seccomp rules. A real adapter would also need larger messages, delegation of capability arguments and teardown semantics. The included one-word protocol is not wire compatible with the stock Genode backend.

See the [external module guide](https://docs.kernel.org/kbuild/modules.html), [ioctl ABI guidance](https://docs.kernel.org/driver-api/ioctl.html) and [reference-counting rules](https://docs.kernel.org/core-api/kref.html).
