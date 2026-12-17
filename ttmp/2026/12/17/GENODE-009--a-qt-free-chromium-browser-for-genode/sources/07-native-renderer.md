# A native Content renderer process for Genode

## Design before implementation

The [transport guest](06-mojo-ipcz.md) proved standalone Chromium Mojo and ipcz across two seL4 protection domains. This experiment keeps one browser process and one renderer process, each running Chromium's own process main. The browser creates a `WebContents`, asks it to navigate to an embedded HTML document and waits for the renderer to report a JavaScript-generated title based on measured document layout. A shell displaying a bitmap from an independently embedded Blink instance would miss the browser-to-renderer protocol. This test specifically requires the Content protocol.

### Supported input domain

The first guest has one x86-64 browser, one renderer, one off-the-record browser context, one top-level document and no additional process launches. The document is local, has no guest network dependencies and runs no trusted desktop bindings. The kernel, init and VFS assets come from the same prepared depot as the preceding guest. The test uses no external credentials or web accounts.

The following events are separate checkpoints.

1. Both components enter their actual Chromium process paths. The browser must not have `--single-process`. The renderer receives the normal `--type=renderer` command line produced by the browser.
2. The browser launcher sends Content's original invitation, and the real `ChildThreadImpl` accepts it and extracts the child receiver, browser remote and legacy IPC bootstrap pipes.
3. An HTML document commits in a `WebContents`. JavaScript in the renderer reads a DOM layout dimension and updates the page title. The browser-side observer checks that value. A kernel boot, a successful link or a logged launch request alone cannot establish this outcome.

### Source-level path

```text
Genode init
  browser PD                                      renderer PD
  ContentMain                                     wait for launch metadata
    HeadlessBrowserImpl
      WebContents
        RenderProcessHostImpl::Init
          ChildProcessLauncherHelper  ---- argv --> ContentMain --type=renderer
            OutgoingInvitation::Send             RendererMain
                       \                          ChildThreadImpl
                        +---- ipcz + caps -----> IncomingInvitation::Accept
      WebContentsObserver <--- IPC / Mojo -------- Blink document and script
```

- `content/browser/renderer_host/render_process_host_impl.cc` already accepts an empty renderer executable on `OS_GENODE`. `Init` builds the command line, registers the renderer interfaces and chooses the process-launch path when `run_renderer_in_process()` is false. `InitializeChannelProxy` attaches the three initial pipes. Keep that logic.
- `content/browser/child_process_launcher_helper.cc` normally opens a platform channel, builds inherited POSIX files and starts a process. For Genode, give a pre-provisioned renderer PD the browser's actual command-line arguments through a bounded, sealed dataspace, then use the native endpoint for `OutgoingInvitation::Send`. Preserve the normal client callback and the renderer PID supplied by the separate component. A local `fork` or `exec` is unavailable in the Genode runtime. A second independent Blink embedder would not accept this invitation.
- `content/child/child_thread_impl.cc` currently recovers its invitation from `base::GlobalDescriptors::Get(kMojoIPCChannel)`. The native branch takes the local Genode endpoint and lets Chromium perform the normal acceptance. `content/app/content_main_runner_impl.cc` already dispatches `RendererMain`. `content/app/initialize_mojo_core.cc` chooses the browser as broker. The child can allocate shared memory through its session instead of a Unix socketpair.
- `content/public/browser/network_service_util.h` supplies `ForceInProcessNetworkService()`. Keep the network and GPU services inside the browser for the one-renderer experiment. These services do not need separate child launches to test an HTML document.
- `repos/gems/experiments/mojo_transport` supplies the tested packet streams, capability staging, native channel, region mapping and private Chromium patch set. A Content process also needs a running Genode entrypoint while its main loop blocks, a thread-safe transmit queue, delivery on Chromium's I/O sequence, a larger bounded packet budget and shared regions allocated from either endpoint. Use those concrete extension points.

### Build and resource plan

One compiler may run at a time. Keep new files under `build/mojo-renderer`, code in `repos/gems/experiments/mojo_renderer` and evidence here. Read the Chromium and diagnostic trees as inputs only. On the initial inspection `build/blink/out/obj/content/{app,renderer,child,browser}` contained no objects. Running the full GN graph again would duplicate the active controller build. The separate Headless diagnostic has a response file and the Chromium objects from the earlier port. That source set uses `TOOLKIT_QT` as a compile-time ABI choice and excludes Qt UI/link inputs. Report that limitation explicitly if the diagnostic is used. It is not the clean no-Qt rebuild.

The small transport probe introduced a new native platform handle member. Reusing thousands of objects requires checking how this affects size, alignment, field offsets and inline methods. First probe the installed ABI with the actual cross compiler. Keep native references out of descriptor fields, compile the affected Mojo and platform translation units privately, and validate the resulting symbol and dependency sets. Avoid manufacturing fake process endpoints or forwarding file descriptor numbers across protection domains.

A single executable can serve both role configurations. Link stripped output once. Before packaging, measure it and the image-building intermediates against the agreed additional disk budget of about 1 GiB. If copies would exceed that budget, discuss the measured bound with the controller before proceeding.

### Later

- Additional renderer PDs require a multi-session launcher and native endpoint delegation.
- Network navigation and web authentication require the separate browser, service and security milestones.
- A guest UI and screenshot capture belong to the browser integration after this process-boundary check.

## Step 1. Compile a Content launch path and measure the native handle layout

The previous test exercised a real invitation, shared pages and connection teardown. Its native handles were built together with the entire small test. A Content process brings in thousands of already-built translation units. An inline destructor or a by-value argument compiled with a different member layout would silently corrupt the process. I measured the installed layout, changed the native storage and identified the first additional Chromium translation units at both compile and link time.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Use the existing ipcz transport to launch an actual separate renderer through Chromium's Content API, with a local layout result reported by the browser. Keep the ongoing complete Chromium build and the GUI browser experiment untouched.

**Inferred user intent.** The project needs an independent renderer service before connecting a full browser to the desktop. Each measurement should state what crossed a process boundary and how to reproduce the evidence.

### What I did

- Created `repos/gems/experiments/mojo_renderer`. Its private build is `build/mojo-renderer`. It consumes the existing Genode compiler and the frozen `build/headless-lab/early/browser.rsp` as read-only inputs.
- Cross-compiled `abi.cc`. Arrays encode `sizeof` and `alignof` so `genode-x86-nm -S` obtains the target's answers directly from the ELF symbols.
- Stored the process-local native handle pointer in an anonymous union with `base::ScopedFD`. The tag distinguishes which member is live. Native handles remain real dataspace capabilities or channel endpoints. The former FD tag and its storage offset stay in place for the existing FD operations. The region handle records its granted byte extent and checks it again in `IsValid()`.
- Patched `ChildProcessLauncherHelper::LaunchOnLauncherThread` and `PostLaunchOnLauncherThread` in the private overlay. A pre-provisioned renderer receives a NUL-separated argument vector in a sealed RAM dataspace. The launch signal reaches an already registered renderer. The browser retains the original `OutgoingInvitation` and the normal launcher completion callback.
- Kept `ChildThreadImpl`'s actual invitation extraction. The native platform endpoint replaces the inherited descriptor lookup. The browser and renderer workers call `content::ContentMain` with their real argument vectors. Their Genode entrypoints continue to serve requests while the Chromium threads run.
- Added an asynchronous `mojo::core::Channel` for the native endpoint. The Genode entrypoint handles packet-stream signals. The Chromium I/O task runner performs `TryDispatchMessage` and error callbacks. One large ipcz frame can cross several bounded slots. Only its first slot carries attachments.
- Added a Headless browser probe. A CSS content width of 135 pixels and two 1-pixel borders yield a 137-pixel border box. The script reads the width and builds the title. The observer checks the committed URL, title and renderer process identifier. This makes the test independent of a video driver or a network service.
- Selected a single-protection-domain network service through `content::ForceInProcessNetworkService()`. The guest's QEMU configuration has no NIC. The renderer has no route to a network session. Both processes use temporary profiles and read-only asset ROMs.

### Why

Rebuilding Content's entire dependency graph a second time would duplicate the active clean build. The historical objects are a practical way to test the launch path before that finishes. Their configuration includes `TOOLKIT_QT`. This is a limitation of this early test. There are no Qt browser host or toolbar translation units in the response file for the test. Checking direct shared libraries is a separate link-time test.

The simpler approach of using a single blocking ContentMain on the Genode entrypoint would prevent that entrypoint from serving the transport RPCs. Running ContentMain on a pthread retains Genode's standard session dispatch. Passing an integer over the stream would not transfer a capability. The original per-session staging RPCs therefore remain in use.

### What worked

The logs here use the names `renderer-NN.log`. They are local, ignored build output.

| Object | Historical size | Standalone transport size | Content candidate size |
|---|---:|---:|---:|
| `mojo::PlatformHandle` | 24 | 48 | 24 |
| `mojo::PlatformChannelEndpoint` | 24 | 48 | 24 |
| `base::subtle::ScopedPlatformSharedMemoryHandle` | 32 | 24 | 32 |
| `base::subtle::PlatformSharedMemoryRegion` | 64 | 56 | 64 |

Each measured alignment is 8 bytes. Logs 01 and 03 show the two measurements. Logs 05–08 record successful compilation of 30 private Chromium objects, the native channel and region mapper, the embedder and the Genode entrypoint. A one-member `genode-x86-ar crsT` trial followed by `ar t` returned its original absolute object path and did not duplicate the object data.

### What didn't work

- `python3 repos/gems/experiments/mojo_renderer/compile.py` initially failed with `1 out of 2 hunks FAILED` in log 02. Giving GNU patch a real private input file fixed the input selection.
- `python3 repos/gems/experiments/mojo_renderer/compile.py --objects` failed in log 04 at `ipc/ipc_message_utils.cc:1102` with `conversion from ‘base::subtle::PlatformSharedMemoryHandle’ {aka ‘base::GenodeHandle*’} to non-scalar type ‘base::subtle::FDPair’ requested`. The platform-specific log path needed the same native guard as serialization.
- `repos/gems/experiments/mojo_renderer/check link` failed in log 09. GNU ld included the old `base_jumbo_46.o` from `libbase.a` despite the earlier private object, producing duplicate definitions including `PlatformSharedMemoryMapper::Unmap`. Legacy Mojo dispatchers also referenced `ExtractPlatformHandlesFromSharedMemoryRegionHandle(base::subtle::ScopedFDPair, ...)`. The build now generates private thin archives that omit the specific replaced members. Six older Mojo callers and `base_jumbo_11` also need a private compile.
- Log 10 shows `3 out of 3 hunks FAILED`. I attempted to apply an additional `base/metrics/field_trial.cc` change after the transport overlay already covered the same code. Removing the redundant change left the tested transport implementation in force.

### What I learned

A source-set object can be removed by its exact response-file path. An archive member can still enter through another unresolved symbol in the same translation unit. With Chromium jumbo files, the unrelated symbol may belong to a different subsystem. The replacement set needs to cover both categories.

### What was tricky to build

A peer can mutate packet-stream storage. The receiver first copies a bounded snapshot, then checks the outer sequence, fragment dimensions, capability count and ipcz header. The receive buffer grows from bytes actually received. Per-direction queue budgets and aggregate session grants use the configured maximum Mojo message size. Chromium Content sets this to 128 MiB in `content/app/initialize_mojo_core.cc` before use. An earlier reading of 256 MiB described the default before that initialization. The maximum of 64 attachments comes from the pinned `mojo/core/channel.cc`. The maximum argument payload comes from the Genode libc `ARG_MAX` of 262144 bytes.

### What warrants a second pair of eyes

A matching size and alignment probe does not prove that all precompiled inline accesses have compatible semantics. Review native handle release, transfer and ownership before reusing this arrangement. The preferred end state is rebuilding every consumer in the clean Chromium graph. The single-document session retains its granted RAM until the PD exits. A longer-lived browsing session will require explicit accounting and reclamation.

### What should be done in the future

- Link the resulting private object set, inspect dynamic dependencies, and run the boot test.
- Confirm entry into both Content paths, the actual invitation and the browser-observed layout result independently.

### Code review instructions

Read `compile.py` with `abi.cc` first. Follow `main.cc` from `Libc::Component::construct` through `Broker::launch_renderer` and `Peer::start`. Then read `patches/content`, `channel_genode.cc` and `content_main.cc`. The executable link recipe is `src/test/mojo_renderer/target.mk`. The system composition and success criteria live in `run/mojo_renderer.run`.

### Technical details

Run from the Genode root in a dedicated tmux session.

```sh
python3 repos/gems/experiments/mojo_renderer/compile.py
python3 repos/gems/experiments/mojo_renderer/compile.py --objects
repos/gems/experiments/mojo_renderer/check link
```

The first command checks the target layout. The second compiles only the private translation units and writes the response file. The third links through the normal Genode ABI symbol lists. The integration command without `link` also boots the separate private x86-64 image.

## Step 2. Link the native browser and package two protection domains

The second link completed after replacing the remaining shared-memory callers. The executable has a browser and a renderer path. One image supplies both executable ROMs. Genode init chooses the role and assigns a separate address space, libc PID, RAM budget, capability budget, VFS, and service routes.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Confirm that the compiled launch code is present in a real Chromium executable and boot it with the original platform dependencies.

**Inferred user intent.** The project needs evidence about the operating-system boundary. An object build, a link and an observed child launch support different claims.

### What I did

- Rebuilt six legacy Mojo implementation files that remain in the captured GN response even though the selected runtime is ipcz. Set the number of native writable-region attachments to one. Used the native `ConvertToUnsafe()` transition for the two callers that dropped a secondary POSIX descriptor.
- Used the existing `mojo_transport` field-trial patch in `base_jumbo_11`. There is no inherited POSIX field-trial descriptor in this guest.
- Built five private thin archives by selecting their unchanged members using the recorded absolute paths. The new response contains 40 direct private objects and 5,519 retained input paths, including the revised archive paths. The Genode program recipe supplies `main.o` separately.
- Used `genode-x86-nm -C` on the private objects to check that `ChildProcessLauncherHelper` calls `genode_renderer::Launch`, `Endpoint` and `OutgoingInvitation::Send`. The child object calls `Endpoint`, `IncomingInvitation::Accept` and `ExtractMessagePipe`. The embedder calls `content::ContentMain`.
- Generated the init configuration with Tcl, checked it with `tool/hid check`, then packed the real executable and runtime modules. The first configuration preflight used the earlier browser's ELF size and verified all input paths before the private link completed.
- Linked one executable and referenced it by hard link when preparing the boot ROMs. The temporary boot-module aggregate is deleted as soon as the final core ELF is ready. This keeps the private experiment within the agreed disk budget.

### Why

The main diagnostic targets an offline document. A complete Sculpt deployment would also exercise networking, GUI composition, storage, and browser policy. Here the absence of those services makes each startup failure easier to locate. The standard Genode run tool still builds the seL4 module, validates the configuration and creates the disk image.

### What worked

- Log 12 records the last four compiles and the completed Genode program link. The output is 203,077,408 bytes. `readelf -d` reports exactly `expat.lib.so`, `ld.lib.so`, `libc.lib.so`, `libm.lib.so`, `nss3.lib.so` and `stdcxx.lib.so`. This is a historical Chromium-ABI diagnostic with no direct Qt library.
- The first real disk image was 260,136,960 bytes. Its embedded core ELF was 240,047,040 bytes. The private build occupied 691 MiB after packaging. A sampled point during image generation showed 797 MiB.
- The QEMU invocation uses `-machine q35 -cpu max -accel tcg -nic none -m 6144`. Each role receives the browser's existing 2 GiB RAM and 10,000 capability reservation plus one capability per ROM page. The 6 GiB guest leaves one such RAM allocation for the rest of the system. The calculated total was 68,095 capabilities per role.

### What didn't work

- `repos/gems/experiments/mojo_renderer/check link` in log 11 failed at `mojo/core/core.cc:667` and `mojo/core/shared_buffer_dispatcher.cc:272` with `‘class base::ScopedGenodeHandle’ has no member named ‘readonly_fd’`. The platform's actual mode transition replaced those FD manipulations.
- While the linker was running I changed its calling shell script to add a boot-only option. The already-running shell resumed at an offset in the edited script and reported `line 38: j1: command not found` after make had succeeded. A fresh `bash -n` check passed. A fresh `check boot` read and validated the complete ELF. I left the build script untouched during subsequent runs.
- In log 13 Bender printed `no memory for relocation found`. The selected Genode boot helper sets `phys_max=256M`. A 240 MB module cannot coexist with a second relocated copy in that range. I interrupted this failed private QEMU boot and removed the switch in the experiment's own generated GRUB file. The checked-out `build/boot/morbo/standalone/bender.c` sets the default to below 2 GiB. Its parser only recognizes the exact 256 MiB override.

### What I learned

The board's QEMU memory size and Bender's module relocation limit are independent. Increasing guest RAM alone leaves the low-address constraint in place.

### What was tricky to build

The former stock `libbase.a` member included both the POSIX implementation and unrelated base services. Removing a single source from the private jumbo input did not remove the duplicate archive member. The thin-archive replacement changes only private archive indexes. It avoids a full rebuild and preserves the original compiler settings.

### What warrants a second pair of eyes

This test deliberately uses the existing guest's direct software rendering configuration. The configured libc PIDs identify roles within Chromium. The process boundary comes from Genode init and independent session routes. A PID comparison alone could not prove that boundary.

### What should be done in the future

Track Bender, seL4, libc initialization, Content launch and title observation separately. Do not infer a later step from an earlier one.

### Code review instructions

Inspect the two role blocks generated by `run/mojo_renderer.run` and the read-only `.config` copy in `build/mojo-renderer/x86_64/var/run`. Compare `renderer-12.log` and `renderer-13.log` to distinguish the shell error from the successful make and the failed boot.

### Technical details

```sh
readelf -d build/mojo-renderer/x86_64/test/mojo_renderer/mojo_renderer
repos/gems/experiments/mojo_renderer/check boot
```

The private boot-only path is for repackaging after a run-script change. Use `check` without arguments whenever C++ or a Chromium patch changes.

## Step 3. Separate the Bender copy and seL4 temporary load regions

The original 256 MiB boot-loader setting prevented any relocation. Removing it exposed a second constraint. Bender and seL4 each choose an address according to different rules. I checked the actual low-memory ranges furnished by QEMU and reproduced the existing Bender build before changing the relocation option locally.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Fit the real executable and both process configurations in a standard Genode core image without altering the shared boot toolchain.

**Inferred user intent.** Reach the Chromium protocols on seL4. Preserve the independent browser build and its boot image for simultaneous work.

### What I did

- Read `build/boot/morbo/standalone/{bender.c,mbi2.c}` and `contrib/sel4-*/src/kernel/sel4/src/arch/x86/kernel/boot_sys.c`. Bender copies the module when it overlaps a kernel segment. The seL4 loader then starts searching for its own temporary expansion space at the page-aligned end of the boot modules.
- Ran the local QEMU monitor in suspended mode on the same 6 GiB guest size. `info mtree -f` located the actual low-memory boundary for three machine choices. No guest was executed in these memory-map probes.
- Compared a one-translation-unit private Bender link against the original binary before introducing a new option. Reused the existing assembly, plugin and library inputs. The recovered Genode linker configuration removes the extra AP reservation and uses the 0x180000 load address.
- Added `phys_max=1G` only to the private Bender and the generated GRUB file in `build/mojo-renderer/x86_64`. One GiB is the midpoint of the 2 GiB Q35 low-memory range. The 240 MB module and its roughly 267 MB expansion can now each fit within their respective halves with space left for firmware and alignment.

### Why

The simplest choice was removing the 256 MiB option. This made the initial relocation possible but placed the next allocation above the PCI memory gap. The next simplest choice was an unmodified QEMU machine with more low RAM. It made no serial progress in the first full attempt. A local Bender option keeps the Q35 setup that was already reaching the seL4 loader.

### What worked

| Test | Measured low RAM below the PCI gap |
|---|---|
| `-machine q35` | through 0x7fffffff |
| `-machine q35,max-ram-below-4g=3G` | through 0x7fffffff |
| `-machine pc` | through 0xbfffffff |

The original Bender and the fresh private baseline ELF both had SHA-256 `ce44d0669ab3b395d96f9ff40361192ed96e2bc2f7bab458e9bb4c2f42fe74ba`. The binary with the new option had SHA-256 `bee77f1a897a98310942a274a8b3077aa9ecf06019f27e564412dc32410634b2`. Its size is 29,044 bytes. The script checks the baseline with `cmp` every time.

### What didn't work

- Log 14 records a successful Bender relocation to `0x718e8000–0x7fdd53c0`. The seL4 loader then reported `p_start=0x100000000 p_end=0x10fec9000` for the initial user image. The machine restarted repeatedly immediately after that line. The log establishes where execution stopped. It does not identify the exact faulting instruction.
- Log 15 records `Boot process timed out` after 180 seconds on `-machine pc` with the stock loader. There was no Bender serial output during that interval. The run tool then reported `error writing "stdout": bad file number` while preparing a retry.
- Linking the unchanged Bender translation unit with the current stock `bender.ld` produced two ELF segments and entry point 0x101200. The prepared project boot loader has one segment and entry point 0x181200. Reproducing that layout and omitting the unneeded `AP_CODE` linker symbol made the files identical.

### What I learned

The RAM map determines where a load can be placed. The module's file length and its loaded memory extent also differ. `readelf -lW` records a large BSS segment that occupies RAM after loading but consumes almost no disk space.

### What was tricky to build

`phys_max=256M` is a literal token in this version of Bender. Passing an arbitrary numeric value cannot select a new limit without teaching the loader its meaning. The experiment extends the existing parser. It leaves the default and 256 MiB cases unchanged.

### What warrants a second pair of eyes

The recovered linker layout is specific to this source-built boot setup. The byte-for-byte comparison guards the exact input combination. The linker reports its existing executable-stack and RWX loader warnings. Those notices apply to the early 32-bit loader.

### What should be done in the future

If larger embedded ROM sets become normal in the project, choose a loader address based on the measured map and expansion size in the shared boot-layer project. This experiment keeps the change local.

### Code review instructions

Inspect `mojo_renderer/bender` and the `run_image` hook in `run/mojo_renderer.run`. Compare the generated `build/mojo-renderer/bender.c` to the prepared Bender source. Check the boot log's module placement and the userland load address independently.

### Technical details

```sh
printf 'info mtree -f\nquit\n' | qemu-system-x86_64 -machine q35 -m 6144 \
  -S -display none -nic none -monitor stdio
sha256sum build/boot/morbo/standalone/bender build/mojo-renderer/bender \
  build/mojo-renderer/x86_64/grub/boot/bender
```

## Step 4. Run the browser and renderer ContentMain functions

The private 1 GiB option moved the 240,047,040-byte image away from the kernel. The seL4 loader ran, Genode initialized the components, and two processes entered Chromium's own ContentMain. The first attempt reached the renderer immediately before the test harness expired.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Verify the real two-process launch first, then check the invitation and the document independently.

**Inferred user intent.** The project should distinguish process separation from successfully executing and displaying web content in that separate process.

### What I did

- Booted the 6 GiB Q35 guest with the local Bender option and inspected `renderer-16.log`.
- Checked every symbol reported by the Genode loader against the dynamic symbol table with `readelf --dyn-syms --wide`.
- Compared the generated browser launch metadata with the argument count printed by the renderer's Content entrypoint.
- Extended the post-boot harness interval to 360 seconds. Under TCG and concurrent host builds, the first attempt spent over two minutes between entering seL4 user space and creating the browser tab. The original 180 seconds covered browser initialization, leaving less than one minute for the renderer.

### Why

The separate roles must agree on the actual Chromium command line. The browser receives no `--single-process` switch. The renderer must parse `--type=renderer` before its ContentMain marker is emitted. The native process launch does not synthesize the expected child interface calls. The invitation, child process initialization and IPC remain in Chromium.

### What worked

The first successful loader run assigned the following ranges.

| Stage | Log 16 address interval |
|---|---|
| Bender module | `0x31909000–0x3fdf63c0` |
| seL4 temporary user image | `0x3fdf7000–0x4fcc0000` |
| final seL4 image start | `0xe3d000` |

Genode assigned 5,593 MiB of RAM and 523,288 capabilities to init. Both dynamic-loader instances listed seven absent optional symbols. `readelf` identifies those seven as weak undefined references. The browser continued through tab creation.

```text
[init -> content_browser] Content native endpoint pid=1
[init -> content_renderer] Content native endpoint pid=2
[init -> content_browser] ContentMain role=browser pid=1 argc=11
[init -> content_browser] Content dispatching renderer argc=13 bytes=260
[init -> content_browser] Content ipcz send bytes=152 caps=1
[init -> content_renderer] ContentMain role=renderer pid=2 argc=13
[init -> content_browser] Content browser created local tab using ipcz
```

### What didn't work

The run ended at `Error: Test execution timed out` just after the renderer's libc emitted `minherit: minherit not implemented`. The same warning had already occurred in the browser before the tab opened. Log 16 therefore does not identify that warning as a cause. The absence of a child acceptance marker at this stage left the invitation unverified.

### What I learned

The `run_log` implementation waits separately for the seL4 user-space boot marker and then for the test completion expression. The latter timer includes Genode init, both program loads and Chromium's two startup paths. Runtime during a large simultaneous build can differ materially from the small transport probe.

### What was tricky to build

Moving worker startup behind the session registration guarantees the receiving PD exists before the launcher constructs the invitation. Packet delivery must still wait for the renderer's native Mojo driver. The stream holds the initial frame while Content initializes its I/O thread.

### What warrants a second pair of eyes

The process identifier supplied to `base::Process` comes from the role's Genode libc configuration. It is metadata for Chromium's process host. Neither process has a POSIX child relationship. The browser does not have a working POSIX child termination or general process-reaping implementation.

### What should be done in the future

Once the child has established its IPC channel, check that a committed document and JavaScript-generated title reach the browser. A pre-provisioned renderer does not yet provide restart or multi-site process allocation.

### Code review instructions

Compare `run/mojo_renderer.run` with `main.cc`. Follow the sealed argument grant, `Worker::start`, `genode_renderer::Run`, and the launcher patch. Look for the independent `content_browser` and `content_renderer` init labels and the argument and frame counts in the log.

### Technical details

The guest's DNS watcher and file-limit calls log errors because this test supplies neither a network nor POSIX resource management. The browser continued after both events. The next evidence must come from the child invitation, renderer-generated messages and the WebContents observer.

## Step 5. Trace the first browser-to-renderer file attachment

The longer guest run reached a committed navigation and then lost the Mojo channel. I traced the services used during layout and changed the renderer's font configuration to read the packaged font ROMs directly. The transport continues to reject POSIX file descriptors.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Verify that the two Content processes exchange a real document and observable JavaScript effects.

**Inferred user intent.** Preserve the browser's ordinary IPC and rendering behavior wherever Genode has a native way to provide the resource.

### What I did

- Repeated `repos/gems/experiments/mojo_renderer/check boot` with the same program and a longer test deadline. Recorded the serial output in `sources/renderer-17.log`.
- Followed the renderer's Fontconfig setup through `content/renderer/renderer_blink_platform_impl.cc`, `components/services/font/public/cpp/font_loader.cc` and `components/services/font/font_service_app.cc`.
- Added `patches/content/renderer/renderer_blink_platform_impl.cc.patch` to keep Skia's direct Fontconfig implementation on Genode. Included the affected jumbo object in `compile.py` and removed its original member from the private thin archive.
- Added `fstat` diagnostics before the existing attachment rejection. Moved the invitation success marker to stderr, after checking the three pipes.
- Ran `repos/gems/experiments/mojo_renderer/check link`, recording the build in `sources/renderer-18.log`.

### Why

Both PDs have explicit read-only routes to `Vera.ttf`, `VeraMono.ttf` and `fonts.conf`. Chromium's Linux and BSD font loader calls a browser-side service whose `OpenStream` returns a `base::File`. Sending the numeric descriptor would refer to an unrelated entry in the renderer's libc file table. Direct Fontconfig already exists in Skia and can read exactly the packaged files without additional routes.

### What worked

The renderer returned its first 48-byte ipcz frame and accepted the invitation. The browser then sent 4,896, 9,056 and 5,368-byte frames. The last frame carried one capability. `WebContentsObserver::DidFinishNavigation` reported `Content browser committed expected document=1`.

`genode-x86-nm -C` on `obj/content/renderer/renderer/renderer_jumbo_6.o` found four lines matching `FontService|SkFontConfigInterface|FontLoader|WebSandboxSupportLinux` in the original object and none in the private build. This checks that the private rebuild removed the remote loader registration.

### What didn't work

The run ended without the expected title. The browser logged `Error: transport unsupported Mojo attachment`, then `Warning: submitting signals to remote processes via 'kill' not supported`. The harness timed out with `RESULT=2`. The log did not identify which producer supplied the attachment. Font loading is a hypothesis at this point.

### What I learned

A navigation commit verifies URL acceptance and frame progress. The title check is a separate test for script evaluation, DOM access, layout and an update back to the browser.

### What was tricky to build

`BUILDFLAG(IS_BSD)` selects Chromium's remote Fontconfig implementation in this build. The Genode branch must leave Skia's initial interface alone. `third_party/skia/src/ports/SkFontConfigInterface.cpp` returns `GetSingletonDirectInterface()` when no global interface has been installed.

### What warrants a second pair of eyes

The browser logged `Warning: attempt to handle the same signal context twice (nested)`. The Genode entrypoint takes a reference to a pending signal before deciding whether to defer it. `repos/base/src/lib/base/entrypoint.cc` defers application-level signals during a libc I/O wait. This warning alone does not establish that two pump callbacks overlapped. The renderer also logged a failed `munmap` lookup. Neither warning is resolved by the font patch.

### What should be done in the future

Confirm the title with the direct font implementation. Keep independent checks for the invitation, committed document and computed result. If another descriptor reaches the channel, identify its origin from the new diagnostics.

### Code review instructions

Read the font patch and compare the two VFS configurations in `run/mojo_renderer.run`. Check the receiver's and sender's validation paths in `channel_genode.cc`. No file descriptor is serialized into a native capability.

### Technical details

The renderer receives the browser's generated command line. The Genode role still uses `--no-sandbox` for Chromium's POSIX sandbox. The separate PDs, ROM service rules and kernel capabilities are responsible for native process separation in this prototype.

## Follow-up design for pixels, input and guest networking

### Supported input and expected result

The pixel test covers one local, fixed-size HTML document in a single renderer. A 135-by-135 CSS content box with a one-pixel border measures 137 CSS pixels per side. A viewport twice that size in each dimension puts the element in the upper left quadrant and leaves three white quadrants for reference. The browser accepts completion only after the script computes the expected title, Viz returns a red center pixel and a white control pixel, Blink receives a browser-generated click, and a subsequent frame contains a blue center pixel with the same white control. The test uses exact opaque primary colors in flat regions, away from borders and text.

This is the scope of the first interactive check. The separate deployment plan below describes a public, anonymous HTTP(S) navigation that requires one renderer. It does not cover personal accounts, persistence, arbitrary subframe process allocation or renderer restart.

### Pixel observation

The simplest static test would use `RenderWidgetHostView::CopyFromSurface` after navigation. The single-tab browser's current `web_browser/gn/browser.cc` uses `content::DevToolsVideoConsumer` to receive renderer damage from Viz. Reusing its subscription makes the second frame observable without polling or another assumption about paint timing. The private probe uses the same API and validates a much smaller region. `sources/renderer-20.log` records the successful cross-compilation against the captured browser ABI.

```text
browser WebContentsObserver
   DidFinishNavigation             TitleWasSet
          |                             |
          v                             v
   subscribe to Viz               layout title observed
          |                             |
          +---- red + white frame ------+
                          |
                     down + up
                          |
                RenderWidgetHost  --Mojo-->  renderer Blink
                                                  |
                                             onclick JS
                                                  |
                    Viz consumer  <--frame--  compositor
                          |
                  blue + white frame
```

`DevToolsVideoConsumer::OnFrameCaptured` in `content/browser/devtools/devtools_video_consumer.cc` maps the received read-only shared-memory region, wraps it in a `media::VideoFrame` and holds the mapping through frame destruction. On x86-64 `PIXEL_FORMAT_ARGB` gives BGRA bytes. The test samples the center of each of two adjacent quadrants using `visible_data(0)` and `stride(0)`. The browser sends a down and up event through `RenderWidgetHost::ForwardMouseEvent` only after both the first matching frame and the title arrive. The document handles `onclick` to change the square's background.

### Changes to move the browser to these two protection domains

1. Retain the Genode entrypoint and `Transport::Root` in `mojo_renderer/main.cc`. Move `web_browser/src/app/web_browser/main.cc`'s `Window` construction into the browser branch. Keep `Gui::Connection` and `Genode::Reporter` there. The browser worker uses `Browser_view` to drain input and present pixels. `Window::closed` must be atomic or marshalled onto the worker's queue because the window-info handler now runs on the Genode entrypoint. Keep the existing validations on the frame dimensions, stride and metadata length.
2. Split the browser's `browser_main` into common Content setup and its browser-specific `Browser::Start`. The browser branch creates the ordinary single-tab UI, temporary profile and frame consumer. The renderer enters `ContentMain` with the command line from `ChildProcessLauncherHelper`. Both use the same native platform handle and memory mappings. Keep `ForceInProcessNetworkService()` and the in-process GPU service so the only external child required for this test is the renderer.
3. Use an init package with two explicitly routed starts for the same executable. Install `web_browser/raw/web_browser.config`'s lwIP socket filesystem and libc socket route in the browser only. Keep the guest NIC, RTC, entropy, NSS modules, temporary profile and GUI there. The renderer needs the transport session, explicitly listed loader, library, font, locale and resource ROMs, local pipes, time, entropy and private RAM files. Route no Internet, GUI, desktop document or proposal service to the renderer. The direct `PlatformSharedMemoryRegion` implementation replaces the Qt-specific shared-memory plugin for these IPC regions. Check for residual callers before dropping its runtime dependency.
4. Use a direct public URL as the first navigation for this trial. The local start page is `file:///assets/start.html` in `web_browser/gn/toolbar.h`. `content/browser/site_instance_impl.cc` explicitly excludes file URLs from the default SiteInstance. `RenderProcessHostImpl::GetProcessHostForSiteInstance` checks suitability even when the renderer count reaches the configured limit. Skipping the local file for this first measurement avoids depending on process reuse across that boundary. Preserve the suitability check and record any additional launch request.
5. Check anonymous main-frame HTTP status and title, the PID attached to `GetPrimaryMainFrame()->GetProcess()`, two different page frames, and in-page input. A useful second check is an ordinary same-origin fetch changing the DOM. Inspect DNS and TLS failures in the browser PD, then resource transfers to the renderer. Keep all trust and certificate checks enabled.

### Later

- **Multiple renderers.** Give each launch its own Genode session, invitation endpoint and process lifecycle. Normal Chromium site isolation can require additional processes on a single tab.
- **Shared-memory reclamation.** Release grants when all transferred handles, in-flight messages and mappings are gone. This proof retains backing pages to session end under the configured aggregate bound.
- **Lifecycle.** Replace POSIX child termination, liveness and reaping with native Genode supervision before attempting renderer restart.
- **Clean graph.** Apply the selected source changes to the project-owned Chromium GN definitions and rebuild every dependent unit with one consistent header and compiler configuration.

## Step 6. Observe a browser title generated by the renderer

The dedicated renderer accepted the launch, committed the document and produced the expected layout-dependent title. The change to direct Skia font access removed the earlier attachment failure in this test.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Obtain an observable result through the ordinary browser API, with the renderer isolated in a Genode PD.

**Inferred user intent.** Confirm that the separate component actually runs Blink and JavaScript and that the browser sees the resulting document state.

### What I did

I ran `repos/gems/experiments/mojo_renderer/check boot` on the successfully linked program from `sources/renderer-18.log`. The harness completed on the first attempt. `sources/renderer-19.log` contains the full QEMU and seL4 output. I then added the pixel and click probe described above. `python3 repos/gems/experiments/mojo_renderer/compile.py --objects` rebuilt its single changed object and verified the link response file in `sources/renderer-20.log`.

### Why

A browser-side observation of a value derived from the document demonstrates more than a process launch or an invitation. The observer only accepts the expected committed URL and exact computed title. It also checks which `RenderProcessHost` owns the primary main frame.

### What worked

```text
[init -> content_browser] ContentMain role=browser pid=1 argc=11
[init -> content_browser] Content dispatching renderer argc=13 bytes=260
[init -> content_renderer] ContentMain role=renderer pid=2 argc=13
[init -> content_renderer] Genode ChildThreadImpl accepted Content invitation pipes=3
[init -> content_browser] Content browser committed expected document=1
[init -> content_browser] Content browser pid=1 renderer pid=2 title=Genode split 137
Content document smoke test took 343064 ms
Run script execution successful.
RESULT=0
```

The renderer logged file access to its own `/fonts/Vera.ttf` and `/fonts/VeraMono.ttf` mounts after the commit. The unsupported attachment diagnostic disappeared. The resulting program occupied 203,069,192 bytes, and the private build occupied 692 MiB after the boot image was packed. The largest observed intermediate directory size was 942 MiB during image generation. The statistics reflect this host and build snapshot.

### What didn't work

The renderer still reported a failed `munmap` lookup and a nested signal context. Genode's libc also logged incomplete support for several file operations. These warnings did not prevent the checked title. The test supplied no NIC, so the browser logged DNS configuration errors.

### What I learned

The browser's original invitation path, including the legacy bootstrap pipe, is sufficient for this two-PD startup when the child receives the native endpoint. The renderer's browser-observable result survived the actual Chromium navigation lifecycle.

### What was tricky to build

The title and the first Viz frame may arrive in either order. The next test waits for both before sending input. A browser-side script that sets a title would weaken this evidence. The fixture contains the only JavaScript in the process test.

### What warrants a second pair of eyes

The role IDs in `libc` are fixed by the Genode init configuration. The independent `content_browser` and `content_renderer` service starts, their separate launch paths and the Mojo transport carry the process-separation evidence. The numeric PIDs alone cannot establish that property.

### What should be done in the future

Test the first visible page frame and a click-dependent repaint. Run the integrated package with a public network target only after routing NIC access exclusively to the browser.

### Code review instructions

Check `Probe::DidFinishNavigation` and `Probe::TitleWasSet` in `content_main.cc`. Trace the observer's URL, title and PID checks against the corresponding assertions in `run/mojo_renderer.run`. The interactive version adds a square and a click listener to the fixture while retaining the same computed title.

### Technical details

`sources/renderer-18.log` records 41 private response-file entries plus the Genode entry object, six private thin archives among the 5,519 remaining inputs and the six direct shared-library dependencies. The browser and renderer share the same executable ROM. Each component received a 2 GiB RAM reservation and 68,093 capabilities for the title-only run.

## Step 7. Verify input and a changed renderer frame through Viz

The browser observed a real, script-driven repaint from the separate renderer. One Viz subscription delivered the first frame and the repaint. The test passed on its first interactive boot.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Check the API used by the single-tab browser for rendered content and the path used to deliver mouse input.

**Inferred user intent.** Demonstrate a graphical service that can respond to input while its content logic runs in a separate Genode protection domain.

### What I did

- Extended `content_main.cc` with the square fixture, `content::DevToolsVideoConsumer`, a frame callback and `ClickWhenReady`.
- Changed the Genode run script to require the repaint marker and independently assert the process, invitation, document, title, frame size and initial color markers.
- Ran `repos/gems/experiments/mojo_renderer/check`. The harness linked the private program, packaged a new seL4 guest and executed QEMU. `sources/renderer-21.log` contains the trace.
- Checked the proposed patches against private inputs read from the clean Chromium source tree. All 25 patches over 23 distinct paths applied using `patch --fuzz=0`. The Chromium originals for these files had identical contents in both source trees. See `sources/renderer-22.log`.

### Why

A page title proves a renderer-to-browser state update. Compositor output and browser-to-renderer input require additional IPC. Sampling both a changed and an unchanged pixel checks that the returned damage is consistent with the document's click handler. The probe deliberately uses the same browser APIs as `web_browser/gn/browser.cc`.

### What worked

```text
[init -> content_renderer] Genode ChildThreadImpl accepted Content invitation pipes=3
[init -> content_browser] Content browser committed expected document=1
[init -> content_browser] Content browser pid=1 renderer pid=2 title=Genode split 137
[init -> content_browser] Content Viz ARGB frame=274x274 stride=1096 pixel=0,0,255,255
[init -> content_browser] Content Viz initial red control white sending click
[init -> content_browser] Content Viz repaint blue control white after click
Content interactive document smoke test took 334581 ms
Run script execution successful.
RESULT=0
```

The pixel values in the first frame are BGRA bytes, so `0,0,255,255` denotes opaque red. The second frame must have `255,0,0,255` at the same point. The control sample must have four 255 channels on both frames. The test only supplies mouse events after the expected title and red frame arrive. The only code that changes the square to blue is the page's own `onclick` handler.

### What didn't work

The renderer again emitted a `munmap` lookup warning and a nested signal warning. The latter appeared between dispatching the click and receiving the repaint. There was no rejected attachment, timeout or failed assertion in this run. The clean graph preparation separately exposed missing generated Mojo headers, described below.

### What I learned

Chromium's browser-side frame consumer can observe the renderer's live surface across the native process boundary. The renderer occupied its own PD. Viz, GPU and network service code remained in the browser PD. The test measured browser-visible pixels inside the guest. It did not create a Sculpt GUI window or a screenshot.

### What was tricky to build

Presentation order is asynchronous. `Probe::Frame` may receive a frame before `TitleWasSet`. Both callbacks feed the same readiness check. `clicked_` prevents a repeated red frame from sending another input pair.

### What warrants a second pair of eyes

The Genode entrypoint pumps packets using `Libc::with_libc`. A possible next experiment is a dedicated `Genode::Entrypoint` for the transport session and its packet handlers. Keeping the broker's RPCs and packet callbacks on that same entrypoint would preserve serialization. The main entrypoint could then handle VFS and timer progress without retrieving a second pending packet notification for the same signal context. This remains a suggestion pending measurement.

### What should be done in the future

Use the public-browser integration plan above. Verify its normal GUI output, browser-only NIC route, anonymous network navigation and renderer lifecycle. A second independently routed renderer is needed for sites whose process suitability checks forbid reusing the first renderer.

### Code review instructions

Inspect `content_main.cc`, then the final assertions in `run/mojo_renderer.run`. Reproduce from the prepared checkout with `repos/gems/experiments/mojo_renderer/check`. The `link` subcommand stops after linking. The `boot` subcommand repacks the already linked binary.

### Technical details

The final program occupied 203,073,288 bytes, and the disk image was 254,044 KiB. Init assigned each role 68,094 capabilities. Browser startup had 12 arguments, the child received 13 in a 260-byte sealed payload. The renderer-bound 5,592-byte frame carried one capability. The test used `-display none -accel tcg -m 6144 -machine q35 -cpu max -nic none`. The measured runtime includes boot and application startup under concurrent host load.

## Step 8. Check clean GN inputs and identify the smallest Sculpt deployment

The passing guest uses the captured diagnostic objects. I also checked the modified browser and platform sources under the new GN target's compiler flags, outside its active output directory. The distinction matters because some generated interfaces have not yet been produced by the main build.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Identify the minimum work needed for a visible single-tab browser on Sculpt, while keeping the passing local test unchanged.

**Inferred user intent.** Move from a controlled rendering test to anonymous public navigation without exposing the renderer to GUI, network or desktop capabilities.

### What I did

- Inspected `build/blink/tree/{base,content/browser,mojo/core}/BUILD.gn` and the current browser's `pkg/runtime`, `raw/web_browser.config`, `stage` and `gn/browser.cc`. Compared them with `repos/gems/sculpt/deploy/web_browser` and the `repos/gems/recipes/pkg/motif_wm` init package.
- Searched the clean tree for `ScopedFDPair` and direct file-descriptor access to region handles. See `sources/renderer-23.log`.
- Probed eight translation units serially. Resolved the `rule cxx` command from `build/blink/out/toolchain.ninja` using the selected target's `defines`, `include_dirs`, `cflags` and `cflags_cc`. Required `-D__GENODE__` and absence of `-DTOOLKIT_QT`. Replaced compilation with `-fsyntax-only` in the private work directory. Native platform sources also use the existing Genode includes and exception settings.
- Used `-MD -MF` on the last two probes to identify exactly which generated interfaces came from the older output directory. Compared the original `.mojom` inputs in both source trees byte for byte.

### Why

A second full-engine build would compete with the active GN controller. The probe checks source compatibility while leaving the main output tree untouched. The browser's existing deployment already supplies the GUI, NIC, clock and region manager. A nested init package can keep those outer routes and distribute capabilities to the two application PDs.

### What worked

- `sources/renderer-25.log` records the browser entry point with the extra generated-header directory `build/headless-lab/out/gen`.
- `sources/renderer-26.log` records successful checks for `channel_genode.cc`, `main.cc`, `platform_shared_memory_genode.cc`, `initialize_mojo_core.cc` and `child_process_launcher_helper.cc`.
- `sources/renderer-27.log` records successful checks for `child_thread_impl.cc` and `renderer_blink_platform_impl.cc`. These two checks additionally read generated interfaces from the earlier locally built WebEngine output. The former used 20 headers from four Mojom input files, the latter 98 headers from 22. No other files came from that fallback directory. None contained the `TOOLKIT_QT` token and all corresponding `.mojom` inputs matched across source trees.

### What didn't work

The browser entry point failed with `content/public/common/extra_mojo_js_features.mojom.h: No such file or directory` using only the available main-graph headers in `sources/renderer-24.log`. Adding the separate Headless output left `content/common/synthetic_trial_configuration.mojom.h` and `content/common/media/media_log_records.mojom.h` missing in `sources/renderer-26.log`. The successful syntax probes do not replace the required new-graph link and boot.

### What I learned

For the clean GN integration, replace `memory/platform_shared_memory_mapper_posix.cc` and `memory/platform_shared_memory_region_posix.cc` in the Genode branch of `base/BUILD.gn`. Keep the ordinary POSIX file types used inside a PD. `content/browser/BUILD.gn` already removes `sandbox_ipc_linux.cc` on BSD. The native channel is selected by a native endpoint in `mojo/core/channel.cc`. The clean target must include its implementation, the Genode mapper, the Genode transport headers and the browser/renderer entry code with their correct exception settings.

### What was tricky to build

The existing browser GUI loop runs under the component's main libc invocation. Moving the engine to a worker frees the entrypoint for transport RPC and packet notifications. The GUI close flag then crosses threads and needs synchronization. Preserve the framebuffer bounds checks and keep GUI access out of the renderer entirely.

### What warrants a second pair of eyes

The additional generated headers are diagnostic inputs only. Regenerate them through the main graph before reporting a clean source build. The legacy POSIX sandbox is disabled in the prototype. The two application PDs and the explicit service routes are the native isolation mechanism being tested.

### What should be done in the future

Create an independent snapshot of `web-browser-pc.sculpt`. In its private depot keep `lab/pkg/web_browser/local` so `deploy/web_browser` still selects the same package. Change the private runtime to `binary: init`, keep `config: web_browser.config`, add the `init` ROM and `genodelabs/src/init/2026-10-26` archive. Run both roles from one `web_browser` binary. Use the existing two 2 GiB role budgets plus the init component's own allocation, then measure actual Sculpt quota pressure. The old runtime's 10,000 caps covered only one browser. Recompute both role budgets from the final binary and asset extents, as in the passing private run script.

The browser role receives `Gui`, `Nic`, lwIP, the temporary profile, time, entropy and the native transport broker. The renderer has no socket VFS, NIC, GUI or proposal route. Use the direct `https://genode.org/` initial URL already observed in `sources/wb02.log`. Verify a successful main-frame response, renderer PID, page title, a frame, and a screenshot from the guest. Then follow a same-origin link, go Back, and try an independent public origin. Report any request for another renderer separately. Do not override Chromium's process-suitability checks.

### Code review instructions

Compare `web_browser/src/app/web_browser/main.cc` and `web_browser/gn/browser.cc` with the private launcher. Trace `Gui`, `Nic`, `Rtc` and `RM` under `repos/gems/sculpt/deploy/web_browser`, then review the proposed two-start config. The frozen local test contains no NIC or GUI route.

### Technical details

The proposed package uses two application PDs plus an ordinary Genode init supervisor. `repos/os/recipes/pkg/init/runtime` specifies a 4 MiB, 100-cap baseline for init. The package's outer reservation must also cover both application starts and the supervision overhead observed under Sculpt.
