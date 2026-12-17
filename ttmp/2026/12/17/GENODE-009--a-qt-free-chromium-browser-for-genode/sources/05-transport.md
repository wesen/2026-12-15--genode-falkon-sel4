# A native transport for Chromium renderer isolation

## Step 1. Boot an independent Genode RPC pair and exercise real capability transfer

The [source analysis](04-isolation-analysis.md) found that the existing Chromium POSIX channel cannot pass descriptors on this libc. I built a separate seL4 guest with a Genode packet stream in each direction and a Genode session for moving capabilities. The initial probe transmitted ordered binary packets, applied backpressure, returned two capabilities to their issuer, observed writes in both directions and closed its session.

This is an isolated transport test. Both components are native Genode code built from this checkout. The image reuses the existing kernel, core archive, loader, init and GRUB assets. Chromium and Qt are absent from the two test components. Nothing in this experiment launches a Chromium renderer yet.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** is to establish the OS primitives needed by a renderer running in a separate protection domain (PD).

**Inferred user intent** is to keep ordinary web pages separate from trusted applications and services while retaining Chromium's web platform.

### What I did

- Created a private x86-64 Genode build under `build/transport`. The initial smoke run used the checkout's `repos/hello_tutorial` components and a private `msmoke.run` based on `repos/hello_tutorial/run/hello.run`.
- Staged `core-sel4.a`, `ld.lib.so` and `sel4-pc` from `depot/genodelabs/bin/x86_64/base-sel4-x86/2026-12-16` and `init` from `depot/genodelabs/bin/x86_64/init/2026-10-26` into a private run directory. Copied `build/boot/disk` into the private tree. The checkout's `tool/run/boot_dir/sel4` linked the image with these components. No Sculpt image or global depot update was required.
- Added a test repository under `repos/gems/experiments/mojo_transport`. Its `check` command configures just the base, base-sel4, OS and test repositories and invokes `make run/mojo_transport`. Its private `board/pc/qemu_args` selects Q35, `-cpu max` and `-nic none`. The boot uses QEMU TCG and a serial console in tmux.
- Implemented the session contract in `include/transport/session.h` and the shared framing and acknowledgements in `include/transport/channel.h`. The test data in `include/transport/probe.h` is independent of the transport's wire format.
- Placed the issuing broker and peer in `src/test/mojo_transport/{broker,peer}/main.cc`. Only the broker creates the two payload dataspaces. Both sides exercise capability RPC, data flow, acknowledgement and memory mapping.

### Why

The Genode Hello tutorial gives a small known RPC exchange to separate boot and compiler failures from transport defects. A pair of ordinary pipes would exercise bytes but could not transfer the memory objects that Mojo expects. The packet stream source and sink already provide submit and acknowledgement queues, signals and allocation. The session adds the capability association that the existing packet descriptors do not carry.

### What worked

The smoke run printed `added 2 + 5 = 7` and `hello test completed`. Its private build occupied 38 MiB. Both native transport ELFs then compiled and `readelf -d` reported only `ld.lib.so` as a needed library. The first successful transport image was 19,066,880 bytes. The guest identified itself as `Genode sculpt-26.10-2-gc0cc72e`. The run tool measured 21,383 ms from the QEMU launch step through success under simultaneous compilation. This includes the full boot.

The first pass reached `peer reached backpressure after 2 messages`, `broker verified returned pair and peer write` and `peer observed owner update on existing and fresh mappings`. It ended with `broker drained packets=5 staged=0`, `peer drained packets=5 replies=5`, `broker released session and dataspaces` and `Run script execution successful.` The tmux command reported `RESULT=0`. Ignored logs `sources/transport-01.log` through `transport-05.log` preserve the local run sequence.

### What didn't work

The initial smoke command used the following invocation from the Genode tree.

```sh
PATH=/home/manuel/code/others/sculpt-lab/source/build/utils/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin make -j2 -C build/transport KERNEL=sel4 run/msmoke
```

Its nested Make invocation attempted the default toolchain and failed while assembling the dynamic loader ABI.

```text
/usr/bin/bash: line 1: /usr/local/genode/tool/25.05/bin/genode-x86-gcc: No such file or directory
```

The second smoke run used the same explicit PATH with `make CROSS_DEV_PREFIX=/home/manuel/code/others/sculpt-lab/source/build/utils/usr/local/genode/tool/25.05/bin/genode-x86- -C build/transport KERNEL=sel4 run/msmoke`. That propagated the cross compiler through the nested build. The tracked `check` script passes the prefix on the command line.

The first `repos/gems/experiments/mojo_transport/check` compiled the broker. The peer failed with `error: ‘Transport::Peer::read_only’ should be initialized in the member initialization list` and `-Werror=effc++`. The same warning named `shared` and `Transport::Main::peer`. Added explicit empty initializers to the three `Genode::Constructible` members.

The next `check` reached `Booting all finished, dropped to user space`, then `Error: Test execution timed out` while core was still listing device memory. The ten-second Hello test wait proved insufficient under concurrent load. I reused the 60-second deadline from `repos/os/run/rtc.run`, added elapsed-time measurement and repeated the run.

### What I learned

The seL4 backend supports sending the same dataspace back to its issuer and comparing native capability identity on that side. The successful two-handle request uses two one-capability RPCs, as required by `repos/base-sel4/src/lib/base/ipc.cc`. The transfer does not encode selector values or process-local descriptor numbers in shared bytes.

### What was tricky to build

A packet may become visible before its signal is consumed. Each sender stages the capabilities first, publishes one packet, then flushes wakeups. Receivers copy a bounded snapshot before inspecting its fields. They collect the associated handles before acknowledging the packet. Senders release only the locally saved descriptor for the oldest matching acknowledgement. A single handler per peer drains all four flow-control events.

### What warrants a second pair of eyes

The broker seals a RAM dataspace while keeping its writer mapping and the peer observes a subsequent update. This checks continued visibility. It does not test a prohibited write by the peer. The `Dataspace::writeable()` RPC returns the backing object's property, while `Region_map_component` also checks the seal at attachment time. The test uses cooperating peers and is not a complete security validation of the transport.

### What should be done in the future

Exercise reconnection and compare broker resource counts across close. Require init to observe a successful child exit and remove the broad parent-service matches from the test configuration.

### Code review instructions

Start with `Channel::send`, `Channel::receive` and `Channel::retire`. Then read `Broker::offer`, `Broker::take`, `Broker::finish` and `Peer::inspect`. Compare the session RPC signatures with the single-capability limit in seL4. The following step describes the final run command.

### Technical details

Each direction uses one 4,096-byte page. The Genode queues each contain three descriptors, which leaves two usable entries after the empty/full distinction. Their aligned metadata occupies 128 bytes. Dividing the rest into two equal allocations gives 1,984 bytes per packet, of which the header occupies 16. Payload lengths are 1, 1,968, 1,967, 8 and 0 bytes. The test fills both outstanding slots, recycles both and sends an empty final frame. This covers the payload limit, a short payload, a machine word, a zero-length payload and queue wrap. The cap limit of two reflects the writable-buffer example in this pinned version of Chromium.

## Step 2. Restrict the launch policy and verify a second session

I restricted the two boot entries to explicit runtime services and repeated the full packet and capability exchange after destroying the first session. The first restricted boot reached init but both components stopped before their entrypoints. The dynamic runtime needs a configuration ROM even when the program has no application settings.

Adding an empty configuration to each start node allowed the same binaries to run. Init then reported that the peer exited normally. Two sessions closed with matching broker resource use. The first close left 16,384 bytes and four capabilities above the initial baseline.

### Prompt Context

**User prompt** is linked in [step 1](#step-1-boot-an-independent-genode-rpc-pair-and-exercise-real-capability-transfer).

**Assistant interpretation** is to verify orderly teardown and explicit routing with the actual seL4 implementation.

**Inferred user intent** is to establish which parts of a future renderer boundary have guest evidence.

### What I did

- Rebuilt in a new `build/transport/x86_64` directory. The tracked `check` script creates this directory using `tool/create_builddir` and supplies the independent build configuration.
- Replaced the generic parent route in `run/mojo_transport.run` with explicit CPU, PD, LOG, executable ROM and loader ROM matches. The peer alone additionally requests the broker's `Transport` session.
- Used `Genode::Pd_session::stats()` before creating each session, just before destruction and after destruction. The client opens a new connection only after destroying the preceding one. The second run checks whether the first close left incremental state.
- Required matching staged capability counts, cleared unused bytes within each outgoing packet and checked that acknowledged packets had no outstanding attachment claims.
- Waited for the peer's successful exit as observed by init. `repos/os/src/lib/sandbox/child.h:736–763` closes child sessions and invokes `Child_policy::exit`.

### Why

A successful request on an open session cannot demonstrate that acknowledgements are retired or that the next session can safely reuse the same service. Reopening once after a full close distinguishes an initial allocation from a second sustained increase. A long-run resource leak test would require additional observations.

### What worked

`repos/gems/experiments/mojo_transport/check` completed the restricted test in 23,258 ms of boot and guest time in `transport-07.log`. The QEMU command used `-display none -accel tcg -serial mon:stdio -m 800 -machine q35 -cpu max -nic none` and a private disk. The run measured these broker PD stats.

| Session | Before open | Before close | After close |
| --- | --- | --- | --- |
| First | 733,184 B and 26 caps | 778,240 B and 38 caps | 749,568 B and 30 caps |
| Reopened | 749,568 B and 30 caps | 778,240 B and 38 caps | 749,568 B and 30 caps |

Each close reduced measured use by 28,672 bytes and eight capabilities. The first opening cost 45,056 bytes and twelve capabilities. I used the latter measured delta for the test's quota donation. The numbers describe this build's PD accounting, including setup overhead. There is no measurement here attributing the initial residual to a particular allocator or an intentional cache.

### What didn't work

`repos/gems/experiments/mojo_transport/check` in the fresh directory compiled both test binaries. With the first explicit route lists the guest in `transport-06.log` printed the following lines, reproduced without terminal color escapes.

```text
[init] Warning: transport_broker: no route to service "ROM" (label="transport_broker -> config")
[init -> transport_broker] Error: stop because parent denied ROM-session: label="config", , ram_quota=6K, cap_quota=3
[init] Warning: transport_peer: no route to service "ROM" (label="transport_peer -> config")
[init -> transport_peer] Error: stop because parent denied ROM-session: label="config", , ram_quota=6K, cap_quota=3
```

`repos/os/src/lib/sandbox/child.cc:521–529,826–827` handles a child's `config` label locally when the start node contains a config subnode. The two empty `+ config` lines satisfy this dependency without exposing the parent's general ROM namespace.

### What I learned

The peer's runtime dependencies include its private configuration. The restricted test uses neither NIC nor GUI. It also uses no libc implementation of file descriptors. `readelf -d` on each rebuilt ELF listed `ld.lib.so` alone.

### What was tricky to build

The server-side packet-stream RPC objects register their own capabilities with the entrypoint. Their lifetime must end before destroying their backing RAM and range allocator. On the peer, the progress handler outlives each connection. A pending signal can then check whether the connection still exists.

### What warrants a second pair of eyes

The final resource comparison covers one reopen with a single client and static, trusted launch roles. It does not model untrusted renderer traffic, multiple renderer generations or a process disappearing during a transfer. The two dataspaces used by this test remain owned by the broker for the lifetime of the session.

### What should be done in the future

Bind the tested transport to a native `mojo::core::Channel` and exercise an actual ipcz invitation. Real Chromium also needs bounded fragmentation and reassembly for larger messages, independent region references, endpoint transfer, child supervision and the full memory-mode contract. The [isolation analysis](04-isolation-analysis.md) locates those interfaces.

### Code review instructions

Run from the Genode source root with the prepared toolchain, local boot assets and pinned base archives. The first line creates a dedicated test session. Capture the output while it is running or use tmux logging in the ticket.

```sh
tmux -L sculpt-lab new-session -d -s bdoc_transport_check -c "$(pwd)" \
  'repos/gems/experiments/mojo_transport/check'
tmux -L sculpt-lab capture-pane -pt bdoc_transport_check -S -80
cat build/transport/x86_64/var/run/mojo_transport.config
readelf -d build/transport/x86_64/bin/transport_broker
readelf -d build/transport/x86_64/bin/transport_peer
```

### Technical details

The test includes local predicate checks for payload and attachment overflows, wrong serial, a metadata offset, a negative offset and an extent crossing the mapped end. All packets sent across PDs follow the supported protocol. The real request and reply queues each wrap once per session. The send window, attachment window and serial checks are independent of the payload contents. Serial numbering restarts only on a new connection.

The final `repos/gems/experiments/mojo_transport/check` invocation used the measured donation of eleven pages and twelve capabilities. The run tool now checks both drain records, both session releases, identical post-close counts, the peer's completion marker and init's exit report. It passed in 20,389 ms with the same table values as above. `bash -n repos/gems/experiments/mojo_transport/check` and `shellcheck repos/gems/experiments/mojo_transport/check` both passed. The private x86-64 build occupies 43 MiB and the whole experiment including the earlier smoke tree occupies 112 MiB. The final disk image is 19,070,976 bytes.

The following excerpt from ignored `sources/transport-08.log` covers the second session and final checks. Terminal carriage returns are normalized.

```text
[init -> transport_peer] peer reopening a fresh session
[init -> transport_broker] broker before open RAM=749568 caps=30
[init -> transport_broker] broker ready, slot=1984 payload=1968
[init -> transport_peer] peer reached backpressure after 2 messages
[init -> transport_peer] peer mapped two dataspaces and wrote the shared object
[init -> transport_broker] broker verified returned pair and peer write
[init -> transport_peer] peer observed owner update on existing and fresh mappings
[init -> transport_broker] broker drained packets=5 staged=0
[init -> transport_peer] peer drained packets=5 replies=5
[init -> transport_broker] broker before close RAM=778240 caps=38
[init -> transport_broker] broker after close RAM=749568 caps=30
[init -> transport_broker] broker released session and dataspaces
[init -> transport_peer] transport test passed
[init] child "transport_peer" exited with exit value 0
Transport boot and probe took 20389 ms

Run script execution successful.
```

The tested binaries remain under `build/transport/x86_64/bin`. Their SHA-256 values identify this local build.

| ELF | Bytes | SHA-256 |
| --- | ---: | --- |
| `transport_broker` | 130,320 | `6584a05024d428b7788c63d8208c9e9d1599b126894c3aa6ec59fb6dc31971cc` |
| `transport_peer` | 87,136 | `c882b9c5da610eee7aa613d209ab87cd5b2dec5552b29d92dc036d12e7975edc` |
