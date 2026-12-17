# Chromium renderer isolation on Genode

This is the source investigation for [GENODE-009](../index.md), dated 2026-12-17. It covers Chromium 122.0.6261.171 from the Genode port, rebuilt without the Qt embedder for x86-64 Genode on seL4. The tests in this note inspect the build graph, preprocessor and packaged ELF files. They do not establish that a renderer has started in a second protection domain.

## What can run before the renderer port

The immediate experiment is a separate `web_browser` component with its own Genode protection domain (PD), disposable storage and its own NIC session. In this diagnostic the browser, renderer and Chromium network service share that PD. A separate desktop and standalone V8 applications remain useful, provided that their privileged sessions and local `genode` binding never reach the browser. Treat everything inside that browser PD as exposed to the same web content. Use public pages and a controlled test origin, with no account data, durable profile or trusted indicators of page identity inside the diagnostic.

The target for isolation is a software-rendered tab, scripted navigation and ordinary HTTP(S) subresources. Web content is untrusted. The browser retains navigation and origin policy, the toolbar, GUI surface, profile and network service. A renderer gets a fresh PD, a dedicated bootstrap session, narrowly routed runtime dependencies and the Mojo endpoints and buffers appropriate to its job. The renderer has no GUI, NIC, shared profile filesystem, desktop control or application service routes. Additional renderers use the same launch mechanism under Content's site and process policies.

```text
desktop and V8 services           web_browser PD
(no application routes here)      ├─ Genode GUI, toolbar and WebContents
                                  ├─ in-process NetworkService → libc → lwIP → NIC
                                  ├─ Mojo broker, Content host and software compositor
                                  └─ Genode::Sandbox with restricted local sessions
                                       │ bootstrap, signals, packet streams and dataspaces
                                       ▼
                                  renderer PD for this Content child
                                  └─ ContentMain → RendererMain → Blink and V8
```

Use the existing browser network path. `content/browser/network/network_service_util_internal.cc:48` returns true for `--single-process`. `content/browser/network_service_instance_impl.cc:579–611` then connects the Mojo receiver to the local service. Once the renderer is external, call `content::ForceInProcessNetworkService()` from `content/public/browser/network_service_util.cc:21` before any network context starts. This preserves Chromium's URL loader factories, redirects, cookie policy and certificate checks. A separate page-fetching proxy would have to reproduce these behaviors and would still leave renderer IPC unsolved.

`repos/gems/experiments/web_browser/raw/web_browser.config` mounts `/socket` with lwIP and DHCP, `/shm` with `qtwebengine_shm`, `/tmp` in RAM, entropy, RTC, pipes and ROM assets. Its `pkg/runtime` lists GUI, NIC, RTC and RM. Verify the deployed route table too. The packaged libc derives `/socket/nameserver` from the socket path in `internal/config.h:45–71` and sets `libc_resolv_path` in `kernel.cc:534`. Chromium's `net/dns/public/scoped_res_state.cc:21` declines resolver-state initialization on Genode. Observe the actual system lookup through `net/dns/host_resolver_system_task.cc`, DHCP DNS, clock and certificate verification separately before attributing a navigation failure to IPC.

## What this build selects

Run the following short checks from the Genode source root. Chromium paths below are relative to `build/native-v8/chromium`. The configured overlay is `build/blink/tree` and the [original browser graph measurement](browser-graph.txt) records the pinned extra sources. References to libc use `depot/cproc/src/libc/2026-10-27-a/src/lib/libc`. Its `fs.cc`, `fork.cc` and `execve.cc` differ from the checkout's `repos/libports` copies.

```sh
cc=build/utils/usr/local/genode/tool/25.05/bin/genode-x86-g++
"$cc" -x c++ -std=gnu++20 -E -dM -nostdinc -D__GENODE__ -D__FreeBSD__=12 \
  -Ibuild/blink/tree -Ibuild/blink/out/gen -include build/build_config.h /dev/null |
  grep -E '^#define BUILDFLAG_INTERNAL_IS_(GENODE|FREEBSD|POSIX|BSD|LINUX)'
rg -o 'child_process_launcher_helper[_a-z]*\.cc|sandbox_(host|ipc)_linux\.cc' \
  build/blink/out/toolchain.ninja | sort -u
rg '^build .*/(channel_posix|channel_linux|base_shared_memory_service)\.o:' \
  build/blink/out/obj/mojo/core/impl_for_embedder.ninja
lib=depot/cproc/bin/x86_64/libc/2026-10-27-a/libc.lib.so
readelf --dyn-syms -W "$lib" |
  awk '$8 ~ /^(socketpair|sendmsg|recvmsg|fork|execve|waitpid|kill|mmap|dup2|pipe|fcntl)(@.*)?$/ {print $5,$8}'
```

- The cross preprocessor returned `IS_GENODE=1`, `IS_FREEBSD=1`, `IS_BSD=1`, `IS_POSIX=1` and `IS_LINUX=0`. GN separately sets `is_linux` for FreeBSD in `build/config/BUILDCONFIG.gn:322–326`. `content/browser/BUILD.gn:2430–2469` adds Linux sources and subtracts `sandbox_ipc_linux.cc` for BSD.
- The generated jumbo inputs include `child_process_launcher_helper.cc`, `_linux.cc`, `_posix.cc` and `sandbox_host_linux.cc`. The generated embedder rules contain `channel_posix.o` and `base_shared_memory_service.o`. `content/public/common/zygote/features.gni:5` excludes BSD from `use_zygote`.
- The packaged ELF exports weak `socketpair`, `fork` and `execve`, and global `sendmsg`, `recvmsg`, `waitpid`, `kill`, `mmap`, `dup2`, `pipe` and `fcntl`. The implementation determines what each symbol can do. `readelf -d` on the packaged `vfs_qtwebengine_shm.lib.so` and `vfs_lwip.lib.so` under `depot/cproc/bin/x86_64` showed no `DT_NEEDED` entries. The pipe plugin lists `ld.lib.so`. The shared memory plugin's name reflects its original client. This check found no dynamic Qt dependency in it.

## Where the stock path fails

### Executable and launch

The diagnostic entry in `repos/gems/experiments/web_browser/gn/browser.cc:382–401` constructs a browser-only argument list containing `--single-process` and `--no-sandbox`. The port also changes `RenderProcessHostImpl::Init` in `content/browser/renderer_host/render_process_host_impl.cc:1619` to use an empty renderer path. The in-process branch at line 1695 avoids the external command line at line 1734. Reversing a single switch therefore cannot start the stock child.

`ChildProcessLauncherHelper` in `content/browser/child_process_launcher_helper.cc:121–225` creates a `mojo::PlatformChannel` before `GetFilesToMap()` and sends the outgoing invitation after successful launch. The POSIX helper maps a field-trial descriptor when present, `kMojoIPCChannel` and optional files. The Linux helper's BSD branch still prepares a sandbox socket mapping and calls `base::LaunchProcess`. The BSD sandbox setup in `content/browser/browser_main_loop.cc:568` is explicitly disabled. The original Genode patches are in `depot/cproc/src/qt6_webengine/2026-10-27-a/src/lib/qt6_webengine/patches-issue440/qtwebengine_genode_{render_process,no_sandbox}.patch`.

`base/process/launch_posix.cc` expects fork, descriptor remapping and exec. Genode libc has real clone and exec implementations. `fork.cc:136–250` serializes file state and copies memory, and `Forked_child` implements a parent policy for a libc clone. `execve.cc` loads a new image. These do not supply an inherited Mojo Unix socket or a restricted renderer policy. `signal.cc:152–177` rejects remote `kill` and forwards `waitpid` to `wait4`, whose `fork.cc:874` implementation tracks libc's forked children. An unrelated PD cannot be supervised through a made-up POSIX PID.

### Channel and handle transport

Mojo is the IPC interface used by Content. Its default driver here uses ipcz for routing and object transfer, selected by `mojo/core/embedder/features.cc:37` and `embedder.cc:42,96`. `content/app/initialize_mojo_core.cc:34–61` normally makes the browser the broker. A channel must carry an ordered stream of bytes with associated handles. Some of those handles bootstrap other channels.

| Requirement in Chromium | What Genode provides in this build |
| --- | --- |
| `mojo/public/cpp/platform/platform_channel.cc:128` checks `socketpair(AF_UNIX, SOCK_STREAM, 0, fds)` and then enables nonblocking I/O. | `dummies.cc:152` returns `ENOSYS` from `socketpair`. `socket.cc:696,1185` implements IPv4 networking with TCP and UDP. |
| `mojo/core/channel_posix.cc:210,291,357` watches the socket and calls `SocketRecvmsg` and `SendmsgWithHandles`. `mojo/public/cpp/platform/socket_utils_posix.cc` carries handles with `SCM_RIGHTS`. | `lib/mk/libc-net.mk:20,60` links a strong `sendmsg.c:56–78` over the dummy. It flattens iovecs and calls `_sendto` without the control data. `socket.cc:912` receives bytes and addresses without reconstructing attached descriptors. |
| `mojo/core/ipcz_driver/invitation.cc:81–110` requires one handle for the initial transport. `driver.cc:99` and `transport.cc:230` later create endpoint pairs for other connections. | `base/sync_socket_genode.cc` packs two pipes into a process-local handle. That helps synchronous byte I/O in one process. It cannot convey endpoint ownership to another PD. |
| `mojo/core/ipcz_driver/invitation.cc:313,428` creates a shared memory service and client on a reserved portal even when the child is configured for direct allocation. | The POSIX client in `ipcz_driver/base_shared_memory_service.cc` creates a second `PlatformChannel`. `mojo/core/broker_posix.cc` blocks on socket reads with descriptor transfer. Fixing only the launch channel leaves this second path active. |

### Shared memory and access rights

`base/memory/platform_shared_memory_region_posix.cc:169–264` creates a temporary file and unlinks the path. The port selects `/shm` in `base/files/file_util_posix.cc:1230`. A writable region also has a separately opened read-only file descriptor. `mojo/core/ipcz_driver/shared_buffer.cc:170–240` serializes its mode, size and GUID with two handles for a writable region or one for a read-only or unsafe region.

`depot/cproc/src/vfs_qtwebengine_shm/2026-10-22/src/lib/vfs/qtwebengine_shm/vfs.cc:65–91,168,259` allocates a RAM dataspace on the first resize, returns the same dataspace on lookup, and defers deletion until the last close. This gives mappings within a VFS instance shared backing. Mounting another instance at the same path in a child creates a separate namespace. The packaged libc `fs.cc:2004–2054` takes another reference by path for `MAP_SHARED` and requests a writable local mapping of the supplied dataspace. The read-only FD flag alone does not enforce a read-only capability across PDs.

Use `Genode::Pd_session::seal_ram` for a RAM dataspace that is to become read-only. `repos/base/include/pd_session/pd_session.h:135–143` documents that the creator can retain an existing writer mapping. The allocator owning the dataspace must perform the seal, as checked in `repos/base/src/core/ram_dataspace_factory.cc:183`. Subsequent attachments lose write permission in `repos/base/src/core/region_map_component.cc:255`. `repos/os/include/os/dynamic_rom_session.h` uses this pattern. The browser must distinguish a read-only view of changing data from immutable data. A read-only recipient can still observe changes through an existing writer mapping. If the producer needs further writable mappings, test a broker-owned managed region map containing an explicitly read-only attachment and export just its dataspace. The rights intersection is in `repos/base/src/core/include/region_map_component.h:161,451` and `repos/base/src/test/sub_rm/main.cc` demonstrates submaps.

## Implementation sequence

Apply engine changes through `repos/gems/experiments/blink/configure.py` and its `patches/<chromium-relative-path>.patch` overlay. Add new Chromium-side files through the existing overlay links and GN targets. Keep Genode session objects and their entrypoints alongside the native browser wrapper. The generated tree links into the prepared Chromium source, so direct edits there would affect other builds.

### 1. Start and stop a real child before bringing up Chromium

Use `Genode::Sandbox` in the browser component. `repos/os/src/test/sandbox/main.cc:43,132,143–167` demonstrates `apply_config` and `Local_service` request, upgrade and close handling. Reuse that lifecycle with a restrictive per-role route list. Omit the example's catch-all parent route. A fixed child declared in the outer init config is simpler for a one-off process test, but cannot represent the creation and replacement of renderers by Content.

- Associate each launch with its Content child identity, unique generation, restricted role and private bootstrap session. Provide the executable and required libraries, read-only resource packs, ICU, fonts and configuration ROM, CPU, PD, timer, memory management, local VFS and required clock and entropy services. Measure quota use in the guest before assigning per-child budgets.
- Start with a child that returns a benign readiness message. Record its PD and actual routes. Close and replace it through the Sandbox configuration, confirm session closure and measure RAM and capability recovery. Run the Genode entrypoint independently of Chromium's I/O sequence to avoid a circular wait.
- Implement Genode process state behind `base/process/process_handle.h`, `process_posix.cc` and the launcher's status and termination hooks. Use a browser-owned record for the live Genode child. Associate it with a numeric identifier only where Content needs one. Process exit, forced termination and wait must follow the actual child lifecycle. Discard stale callbacks on replacement.

### 2. Exercise a bidirectional channel and transfer a buffer

Reuse the source, sink and signal interfaces of `repos/os/include/os/packet_stream.h` and `packet_stream_{rx,tx}/client.h`. `repos/os/include/nic_session/nic_session.h` shows a pair of channels. A report session can publish the latest value but cannot preserve Mojo's stream order, backpressure and transferred object ownership.

One kernel-specific constraint matters here. `repos/base/include/base/ipc_msgbuf.h:34` permits four capabilities in the generic buffer. `repos/base-sel4/src/lib/base/ipc.cc:90–95` asserts `msg.used_caps() <= 1` because the seL4 receiver has one slot. Use at most one capability in each control RPC. Stage the attachments in order and expose the complete frame to Mojo only after the corresponding bytes and all attachments are present.

```text
sender queues a Mojo message and its owned platform handles
for each handle in order
    stage one authorized capability for this session, frame and index
submit bounded data chunks when packet space is available
receiver copies each descriptor and chunk to private storage
receiver checks sequence, sizes, permissions and complete handle count
deliver the assembled frame and handles on Chromium's I/O sequence
acknowledge consumed chunks and recycle only matched outstanding allocations
on disconnect release staged references and notify Channel of disconnection
```

Use session quotas and the configured Mojo limits to bound pending bytes and handles. Validate offset and length against the actual dataspace before every copy. Confirm acknowledgements against sender-owned records before freeing memory. Neither a frame number nor an index in shared bytes confers authority. Only capabilities minted or admitted by the browser's session implementation can refer to shared objects. Stage attachments from a child against known objects rather than invoking an arbitrary child-supplied service.

First test a known payload, an attached RAM dataspace, a message with several attachments, and an orderly disconnect with queued data. Verify sender and receiver agree on content and order. Exercise queue saturation and recovery using the actual configured ring capacity. Check that a late reader sees the intended data, that its mapping has the intended rights, and that a surviving owner retains its mapping when the sending handle closes.

### 3. Connect the channel to Mojo and ipcz

Keep generated Mojom bindings, ipcz routing, endpoint invitations, message validation, attribution and disconnect handling. Replacing them with a custom RPC per browser feature would require a second implementation of Content's interface graph.

1. Add a Genode platform-handle variant in `mojo/public/c/system/platform_handle.h` and `mojo/public/cpp/platform/platform_handle.{h,cc}`. Follow the existing native-handle distinction for Fuchsia. A `MojoPlatformHandle` contains a type and a 64-bit value. Use a process-local owned reference at this C boundary only. A value copied between address spaces cannot substitute for an actual capability transfer.
2. Implement native endpoint creation in `mojo/public/cpp/platform/platform_channel.cc` and the endpoint handoff. Cover both the initial invitation and `ipcz_driver/driver.cc::CreateTransports`. Use `mojo/core/channel_fuchsia.cc` as a reference for native handles and fragmented writes. Select a Genode `Channel` implementation in `mojo/core/BUILD.gn` in place of the POSIX factory for this target. `Channel::CreateForIpczDriver` funnels into `Create` here.
3. Implement queued writes, signal delivery to the owning I/O task runner, `GetReadBuffer`, `OnReadComplete`, `GetReadPlatformHandlesForIpcz`, and shutdown via the contracts in `mojo/core/channel.h:402–467`. Keep the common parser. Match each handle list to exactly its frame before dispatch. Keep callbacks outside shared queue locks.
4. Add a Genode-backed handle, region and mapper under `base/memory/platform_shared_memory_{handle,region,mapper}` and select them in `base/BUILD.gn`. Track object ownership, mapping references and outstanding transfers independently. Preserve writable, read-only and unsafe modes, byte extent, offset and GUID. Validate incoming mode and extent against the broker's object record. Route demotion to the owning allocator. A writable handle can be moved, while unsafe and read-only handles can be duplicated under Chromium's existing rules.
5. Teach `mojo/core/ipcz_driver/shared_buffer.cc` and `mojo/core/platform_handle_utils.cc` to move a native region handle. Update both serialized dimensions and reconstruction. Select the Genode allocator in `content/app/initialize_mojo_core.cc`. In `mojo/core/ipcz_driver/base_shared_memory_service.cc` treat Genode like a platform with direct native allocation, closing unused reserved service portals on both sides. Verify that no POSIX broker hooks are installed. The actual allocator can request broker-managed RAM over the dedicated Genode session with quota checks.
6. Inventory any ordinary file handles that cross `mojo/public/cpp/base/file_mojom_traits.cc`. Expose known read-only resources via explicit child ROM routes or the existing browser service for the resource. Implement restricted transfer for actual remaining file uses. A shared file name or the same libc FD number in two PDs cannot establish object identity.

Before launching a full renderer, link a small two-PD test to the existing Mojo embedder target. Send a real `OutgoingInvitation`, accept a named pipe, exchange a request and response, pass a read-only region and a writable region, transfer another endpoint, and then close the peer. Check the browser receives disconnect and recovers staged resources. Run with ipcz enabled as in the generated graph.

### 4. Start Content in the child

Implement a Genode launcher in `content/browser/child_process_launcher_helper*` and its `BUILD.gn`. Follow the role and endpoint handoff in `child_process_launcher_helper_fuchsia.cc`. Give `RenderProcessHostImpl::Init` an explicit executable for the external path. Select the packaged browser ELF in a child role before constructing any GUI or NIC client. The parent owns the role and Chromium-generated arguments, including `--type=renderer` and the renderer identity. Deliver the remote endpoint through the child's private bootstrap session. Export field-trial data and any required preloaded resources as bounded, read-only objects. Update the corresponding consumers in `base/metrics/field_trial.cc`, `content/app/content_main_runner_impl.cc:852` and `content/child/child_thread_impl.cc:208–250`. Retain the normal invitation and Content child initialization after endpoint recovery.

`headless/app/headless_shell.cc:192` provides the direct precedent for the child entry. Construct `HeadlessContentMainDelegate(nullptr)` and call `content::ContentMain` with the child arguments. `headless/lib/headless_content_main_delegate.cc:400` returns the main parameters for a nonempty process type. `content/app/content_main_runner_impl.cc:738–789` dispatches the renderer role to `RendererMain`. Let exit return to the real child lifecycle and report it to Content.

Account for other processes when removing `--single-process`. `content/browser/gpu/gpu_process_host.cc:580,608,748` also checks `--in-process-gpu`. Use that explicit setting for the software compositor experiment if a GPU service is requested. `content/browser/utility_process_host.cc:263` launches utilities separately once `run_renderer_in_process()` is false. Record the roles actually requested by the test page. Add their restricted policies to the same launcher as needed. This revision already runs the certificate verifier factory locally in `content/browser/network_service_instance_impl.cc:855–879`.

### 5. Define what counts as a successful guest test

- Show the running browser and renderer PDs, their launch generations, effective service routes and quotas. Logs of thread names or process switches alone cannot establish this.
- Observe a controlled origin commit, script execution and an ordinary HTTP(S) subresource loaded through the browser network service. Record the committed origin from the browser, a page reporting `typeof globalThis.genode` as `undefined`, and the displayed frame. Verify the renderer has no route to the desktop services or NIC.
- Exercise keyboard, pointer, scrolling, back and reload. Validate the size, stride, pixel format and extent again at the browser's compositor boundary. Preserve Chromium's origin checks and certificate verification.
- Stop the renderer via the supervisor with the browser still live. Observe Mojo disconnect, child teardown and replacement on reload. Compare memory and capability counts after cleanup. Verify a separate disposable context does not inherit the controlled test cookie.
- Record Chromium version, actual sandbox settings and remaining compatibility gaps. A Genode process boundary is measurable independently of Linux sandbox flags. This revision and these tests do not qualify a browser for account use.

## Later

- Move the network service to its own restricted utility PD once the shared launcher and transport have been measured.
- Defer accelerated GPU, media and additional device policies until the software path has a verified lifecycle.
- Keep account qualification in GENODE-010, which requires an appropriate engine, isolation evidence and separately authorized account testing.
