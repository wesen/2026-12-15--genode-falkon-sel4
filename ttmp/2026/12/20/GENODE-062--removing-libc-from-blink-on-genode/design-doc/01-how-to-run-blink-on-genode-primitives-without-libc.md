---
Title: How to run Blink on Genode primitives without libc
Ticket: GENODE-062
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/pool/pool.cc
      Note: Existing native PartitionAlloc backing
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/renderer/document.cc
      Note: Blink initialization and local document lifecycle
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/src/app/blink_window/main.cc
      Note: Current bootstrap and GUI event ownership
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/workspace/studio/fleet/policy.js
      Note: Actual labels and UI and worker boundaries
    - Path: repo://ttmp/2026/12/20/GENODE-062--removing-libc-from-blink-on-genode/scripts/01-dependencies.py
      Note: Recover the actual loader and audit each ELF edge
    - Path: repo://ttmp/2026/12/20/GENODE-062--removing-libc-from-blink-on-genode/scripts/probe/src/app/native62/main.cc
      Note: Minimal component with ROMs and Timer
ExternalSources: []
Summary: "How to remove libc from the local packaged Blink renderer one dependency at a time."
LastUpdated: 2026-12-20T16:12:37-05:00
WhatFor: "Trace the current Genode services and design the next isolated implementation change."
WhenToUse: "Before changing the browser build, resource paths or component runtime."
---

# How to run Blink on Genode primitives without libc

## 1. What you are changing

Open Tasks in the Atlas desktop and add a row. Blink lays out the new text and draws the row. V8 runs the JavaScript that updates the document. A separate Genode component owns the task list. The renderer already receives input and publishes pixels through Genode. It still uses a C library to start up, read resources, allocate memory, schedule work and support other libraries.

In this guide, `libc` means the C library supplied for Genode. It implements standard C operations and many POSIX interfaces, the Unix conventions for things like files, time and threads. For example, when the application opens a packaged file, its own libc can provide that file using Genode’s read-only memory (ROM) service. A direct ROM client can avoid this file interface. It still needs to know how many bytes to read and how long the mapping must live.

**Port one dependency at a time.** Start with an isolated link experiment on Network Security Services (NSS). The loader must load this library today. Yet no surviving object in the window’s static dependency graph imports a name defined by NSS. Then take the two Blink resource packs through ROM. Chromium already accepts these as memory buffers. Keep libc available to every caller that still needs it. Retire the libc startup code only after those callers have moved.

This guide assumes you can read C++ and are new to Genode. The dependency audit, a small native component test and a host experiment with the actual resource packs are complete. The renderer changes are proposals. The desktop still runs Blink with libc.

### The supported case

The starting point is the source-built x86-64 `blink_window` in the lab’s `mem62.img`, running on Sculpt with the base-hw kernel. Use the packaged Tasks example as the first end-to-end workload. Preserve a single trusted, self-contained UTF-8 document per component, its main script context, the supplied fonts and English language pack, software painting, normal input, resizing, clipboard and the existing worker protocol. The same executable also serves the Atlas shell and other packaged roles. Check these before releasing a shared binary change.

The scope ends at the user interface (UI) component’s protection domain (PD), the address space with its own resource accounts and service permissions. The JavaScript service process, Fleet manager and general Internet browser have separate functions and builds. They may continue to use libc. In particular, a page downloaded from the Internet must never receive the local application’s `genode.request` and `genode.publish` bindings. The local installer deliberately bypasses URL navigation.

### Three levels of progress

1. **Direct access to a service.** The resource loader, for example, obtains two read-only memory regions from Genode. Other subsystems can continue to use files, pthreads and libc.
2. **No libc runtime in the renderer.** No startup code, needed library, dynamically opened plugin or linked archive brings the Genode libc kernel, POSIX services or VFS-backed libc into the UI. A VFS is a virtual file system. In this package it presents ROMs and devices as files.
3. **An accounted-for C and C++ runtime.** The compiler can emit calls to `memcpy` or stack unwinding even in code that never includes a C header. Keep proven freestanding operations supplied by the compiler and Genode base. Port the remaining algorithms explicitly. If a build still compiles FreeBSD libc sources into a private archive, label it as retaining those helpers. It falls short of a source-level libc removal.

The final target here is levels two and three. It permits ordinary compiler support, Genode’s C++ runtime, a ported math library and a suitable C++ standard library. Counting every function with C linkage as libc would also reject `blink_paint`, the application’s own interface. Reimplementing a pretend filesystem or pthread API would preserve the exact contracts we want to remove.

### The order of work

Each row can end with a working application. The checks are cumulative. A row can take several commits.

| Slice | What changes | What still runs | Evidence to keep |
|---|---|---|---|
| A | Remove the local NSS link if proven unnecessary | Current libc, VFS, Expat, math, C++ | New ELF and paired guest results |
| B | Map the two packs, then HTML and role, then ICU | libc startup and fonts on VFS | Exact sizes, matching resources and pixels |
| C | Provide fonts from ROM, retire Fontconfig and its XML reader where possible | Existing heap, threads and codecs | Family, weight, fallback and XML coverage |
| D | Replace clock, logging, random-byte and remaining descriptor consumers | Existing threading and allocator until individually replaced | Call-site and route inventory |
| E | Finish native page and heap ownership | libc remains for unported services and dependent libraries | Release, alignment, fault and quota trials |
| F | Move waits, thread-local data, threads and event pumps | libc entrypoint still hosts remaining clients | Wakes, shutdown and stack bounds |
| G | Port math, C++ and the remaining C consumers | libc stays linked until the last real caller moves | New link maps, headers and helper provenance |
| H | Switch startup, remove libc and obsolete UI routes | Native component and reviewed runtime libraries | Independent boot plus a complete dependency check |

Start the C++ feasibility study in G2 alongside A. It tests the application binary interface (ABI), the contract for calling functions and exchanging compiled objects between libraries. A thread created in F3 cannot safely run a C++ library that still assumes its caller has pthread state. Move any required part of G2 ahead of that switch. Keep using the current thread factory for those callers in the meantime.

## 2. Follow one Tasks window from launch to repaint

A Genode component is a program with a parent that controls its resources and service access. The startup runtime gives it a `Genode::Env` object through which it reaches those services. It uses a typed connection to request a service. A **capability** grants access to a particular object, such as the session through which this child can talk to its GUI. The parent uses a routing policy and a label to decide which object the child gets. A **dataspace** is a memory object. A region map attaches it at an address where the local program can use its bytes.

The Fleet manager generates the child descriptions in `workspace/studio/fleet/policy.js`, function `graph(entries)`. A nested instance of Genode’s `init` creates the children. A package with a window has one worker and one UI. Both names refer to components with independent lifetimes, stacks, heaps and quotas.

```text
Atlas desktop and GUI services
          | input, geometry, framebuffer
          v
Fleet / tasks_ui                   Fleet / tasks
  blink_window                      js_service
  Blink + V8 + Skia                application V8
  local DOM and pixels             owns task state
          |                             ^
          +--- Report "call" ---------->|
          |<-- response signal + bytes -+
          +--- independent watch ------>|
          |<-- generation number -------+

Fleet manager supplies configuration and ROM routes
to each child. Only the UI receives its GUI route.
```

The Document Object Model, or DOM, is the live tree of elements a script can change. Skia turns Blink’s drawing commands into pixels. A Report session transfers a bounded byte sequence through shared memory. Here the same session interface also signals that a response can be obtained. The worker does not need access to GUI memory.

### The current startup path

Genode’s dynamic loader, `ld.lib.so`, loads the executable and its needed shared libraries. A name such as `libc.lib.so` is a ROM request. In this image the manager sends that request to `worker_libc.lib.so` **before** the UI and worker paths diverge. The older worker-only comment in `fleet/stage.py` is misleading. The deployed manager excerpt is in [the audit](../sources/dependencies.txt).

```text
ld.lib.so resolves the executable and its libraries
  |
  v
Component::construct(Genode::Env &)
  supplied by libc/src/lib/libc/component.cc
  creates heap, Libc::Kernel, thread and VFS support
  runs env.exec_static_constructors() inside with_libc
  |
  v
Libc::Component::construct(Libc::Env &)
  supplied by blink/src/app/blink_window/main.cc
  installs native pool state, reads desktop and atlas flags
  chooses Atlas::start or Local::Window
  Local::Window reads its role
  |
  v
blink_start -> StartPlatform -> InstallPage
  ICU -> thread pool -> Mojo -> scheduler -> packs
  -> Blink/V8 -> local page -> inline script context
  |
  v
blink_pump -> blink_paint -> GUI refresh
```

The two `construct` names have different owners. The first creates the runtime in which the second can safely use libc. The implementation of `Libc::execute_in_application_context` in `kernel.cc` supports an application running on a secondary stack. Its main entrypoint can make progress on signals while an operation is suspended. It also has a nested-call path. Removing `Libc::with_libc` while a callback still performs blocking libc work changes control flow and stack ownership.

`Local::Window` opens a graphical user interface (GUI) session, attaches the framebuffer, sets up application and clipboard channels for Studio and reads `/index.html`. It passes the HTML and paths for the other resources to `blink_start`. In `renderer/document.cc`, `StartPlatform` initializes International Components for Unicode (ICU), the Chromium thread pool, Mojo’s in-process messaging support, the main scheduler, the image cache and resource packs. `InstallPage` constructs a non-ordinary page and local frame, copies the HTML into a `SharedBuffer` and calls `ForceSynchronousDocumentInstall`. The application binds the main JavaScript world through `AppFrameClient::DidCreateScriptContext`. Without the expected script context the installer logs `Blink document did not create a script context` and startup fails.

### How the row reaches the screen

1. A GUI signal invokes `Window::on_input` on `env.ep()`. This entrypoint dispatches signals and remote procedure calls. `renderer/local_input.h` translates a Genode input event to the functions declared in `renderer/document.h`.
2. Script calls `genode.request(text)`. `AppFrameClient::Send` converts the argument to UTF-8 and invokes the application callback. That pointer is borrowed for the call. `Channel::Client::send` copies the request into its own Report session and marks it pending before submission.
3. The worker receives the request. A normal reply travels through `obtain_response()`. A second `Channel::Watch` session starts by sending `@watch:-`. On a generation change it re-arms with the generation it received before notifying the UI. The normal reply and the notification can arrive in either order.
4. `Window::response` delivers `blink_state("state", ...)` and paints. `changed_generation` delivers the separate `"changed"` topic. The application decides when to request fresh state. A script can also schedule work between replies.
5. `blink_pump` runs Chromium’s queue until idle. `blink_paint` wraps the pixel buffer with Skia, drives animation and lifecycle updates, and plays the paint record. For the normal Studio private raster, `copy_changes` copies the changed rows and the GUI refreshes their range. Width can shrink while the backing canvas stays larger. Keep the allocated stride.

Keep all page, isolate and painting calls on the creating entrypoint. The isolate is V8’s execution environment for this renderer. An input callback and an asynchronous reply must never enter it concurrently. A closed window must stop accepting new page work before releasing the bindings.

### A less obvious dependency in the channel

`repos/gems/experiments/services/include/channel.h` includes libc itself. Both the provider’s `Session::dispatch` and the client’s `Client::receive` call `Libc::with_libc`. The client also constructs a `std::string` there. Replacing only the calls in `main.cc` would miss the context needed for this allocation. Keep one implementation of the Report protocol. Separate its client declarations from the libc-dependent provider, and keep the worker’s dispatch in its current context. While migrating, let the owning application enter the libc context around the complete receive operation, including the copy. Once allocation, callbacks and the standard library are ready, the UI can perform the same operation on its own entrypoint without libc. Preserve the wire format and watch ordering.

The client permits a single outstanding request per session. Its protocol limit is `16 × 4096` bytes, inherited from sixteen Report records. Keep the send checks against both the protocol capacity and the actual attachment. The current receiver checks the attachment. Enforce both bounds there too. Copy the reply, clear pending and only then notify the owner. A late or repeated signal is not itself a message. The owner must remain alive until the handler has been disarmed. This separation lets the worker remain on libc indefinitely.

## 3. Read the deployed dependencies before changing the build

An ELF file is the executable or shared library produced by the linker. A `DT_NEEDED` entry requests another shared object at load time. An **undefined dynamic symbol** is a name the object expects to find elsewhere. A **relocation** identifies a place the loader must adjust. A single function can have several relocation records and never be called in a particular run. An imported name can also have multiple possible definitions.

The starting graph below is from [scripts/01-dependencies.py](../scripts/01-dependencies.py). The script checks the retained disk digest, reads partition 3 with read-only `debugfs`, recovers the actual loader from the boot module table and follows required libraries from the UI executable. The label `libc` in the diagram denotes the routed slab build.

```text
blink_window
  |-- ld
  |-- libc ----------> vfs ----> ld
  |       +----------> ld
  |-- expat ---------> libc
  |-- nss3 ----------> libc
  |-- libm ----------> libc
  +-- stdcxx --------> libc
          +----------> libm

js_service is a different root
  +-- ld, libc, libm, stdcxx
```

Each line below counts distinct names imported by that row’s object. The libc column is the overlap with definitions in the routed libc. The last column is the subset beginning `pthread_`. The numbers overlap between rows.

| Consumer | Undefined | Match libc | pthread |
|---|---:|---:|---:|
| blink_window | 532 | 251 | 42 |
| expat.lib.so | 17 | 17 | 0 |
| libm.lib.so | 4 | 4 | 0 |
| nss3.lib.so | 188 | 171 | 35 |
| stdcxx.lib.so | 193 | 132 | 16 |
| vfs.lib.so | 102 | 1 | 0 |
| ld.lib.so | 0 | 0 | 0 |
| js_service, separate process | 329 | 138 | 33 |

All 251 direct candidate names have a dynamic relocation in the UI, 271 records in total. Across the UI’s reachable consumers there are **324 distinct names, including 73 missing from a direct-only audit**. The script compares unversioned names and prints bindings and types. Six also have definitions elsewhere. The loader defines `memcpy`, `memmove`, `memset` and `__cxa_atexit`. The math library defines `modf` and `__isinf`. The VFS row’s single match is `__cxa_atexit`. VFS has no direct libc dependency in this graph.

A weak definition is a fallback the linker can supersede. It can behave differently from a strong definition with the same name. In `repos/base/src/lib/cxx/misc.cc`, Genode’s weak `__cxa_atexit` does not register destructors. Leaving an identical name in the table therefore proves very little about teardown. Four unmatched imports in the UI are weak, including `sdallocx` and three OpenSSL allocation hooks. Record their actual optional behavior before treating a missing definition as harmless.

The four packaged VFS plugins for pipes, jitterentropy, xoroshiro and lwIP are outside this static UI graph. Some devices are configured in the UI, while lwIP belongs to networking configurations. Record opened ROM labels and plugin loads in each actual role. Neither a package list nor an absent `DT_NEEDED` entry settles that question.

### What happens if you remove one edge

I removed one direct edge at a time from the graph in memory, recomputed the reachable set and counted names and writable spans lost with each object. The experiment changed no binary.

| Omit one edge from Blink | Result in the graph | Distinct libc names lost | Writable span removed |
|---|---|---:|---:|
| libc | Four other libraries still require it | 0 | 0 |
| libm | Still reachable through stdcxx | 0 | 0 |
| Expat | Expat gone, eleven UI names still need a provider | 0 | 24 KiB |
| NSS | NSS gone, no surviving matching import | 34 | 312 KiB |
| stdcxx | C++ library gone, 133 UI names still depend on matching definitions | 34 | 296 KiB |

This is why the migration starts with NSS. A loader can run a library initializer even without a named import. Code can also obtain a function by name later. The graph nominates a test. It cannot certify removal. Compare a real link and a real launch before changing the default package.

### How much memory could this save

The [startup replay](../sources/replay.txt) uses two GENODE-061 traces with a specially instrumented libc. Each cell is the UI protection domain’s used RAM in bytes. The loaded marker runs at entry to libc’s `Component::construct`, after loading and before the instrumented initialization. The libc marker is just before static constructors. The last marker precedes the application’s `Libc::Component::construct`.

| Workload | Loaded | libc initialized | Constructors done |
|---|---:|---:|---:|
| Minimal document | 6,582,272 | 7,114,752 | 7,241,728 |
| Tasks | 6,582,272 | 7,127,040 | 7,245,824 |

The Tasks interval attributed to reaching the libc marker is 544,768 bytes. Constructors then add 118,784 bytes. Some jobs done in those intervals must survive the port. Conversely, the loader has already mapped libc’s writable region before the first sample. The 2,055,968-byte slab library file has a page-rounded writable load span of 385,024 bytes. Code mappings, private pages, allocated heaps and assigned quotas answer different questions. Do not add the file size to the initialization delta.

For the minimal document the probe logged two thread stack requests of 1,032,192 bytes each. Tasks logged four. Those are requests, not a measured change in RAM. A native replacement still needs stacks. Recompute them from the raw traces with `scripts/03-replay.py` before interpreting a later trial.

### A control that actually runs without libc

The [native62 component](../scripts/probe/src/app/native62/main.cc) uses `LIBS = base` and the depot’s Timer API. Its sole required shared object is `ld.lib.so`. The test harness placed it in `tasks_ui`, leaving Atlas on Blink and the independent worker on `js_service`. The two-vCPU base-hw guest reached every marker.

| Stage | RAM used | Capabilities used |
|---|---:|---:|
| Enter native construct | 421,888 B | 13 |
| After static constructors | 421,888 B | 13 |
| Five ROMs and Timer set up | 421,888 B | 17 |
| Timer callback | 421,888 B | 16 |

The [serial excerpt](../sources/native-serial.txt) and [parent report](../sources/native.report) agree at the final sample. The parent’s later observation reads 412 KiB and 16 capabilities. This proves the component can start, attach the actual ROMs, read its role and receive a signal. It has no Blink, GUI buffers, JavaScript engine or rendering work. The 6,016 KiB entry difference between it and Blink cannot be called a libc saving.

The [paired entry comparison](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/startup/difference.txt) in GENODE-061 uses the actual instrumented C library’s load span. To verify the scale, add the non-loader writable spans in the UI graph and subtract the control’s 12 KiB writable span. The difference is 5,760 KiB. That leaves 256 KiB of the observed entry gap outside this arithmetic. It is not an attribution to any one subsystem. The control and renderer have different code, stack requests and metadata. A later paired change to the same renderer is the relevant savings experiment.

## 4. Where a change belongs

The Genode source revision is `e9d3b36147b8a225de9b015bdb1a540d7165bd02`. The reference disk digest and every audited module path appear at the start of `sources/dependencies.txt`. Paths beginning `scripts/` or `sources/` refer to this ticket unless another ticket is named. Use the following roots in the prepared Genode checkout.

| Short name used below | Directory |
|---|---|
| Blink port | `repos/gems/experiments/blink/` |
| Application | `src/app/blink_window/` inside the Blink port |
| Fleet | `repos/gems/experiments/workspace/studio/fleet/` |
| Chromium tree | `build/blink/tree/` |
| Genode base | `repos/base/` |
| Depot | `depot/cproc/` |
| libc source | `src/libc/2026-10-27-a/src/lib/libc/` inside the depot |

Prefixes `blink/` and `workspace/` start inside `repos/gems/experiments/`. Look for `renderer/` and `pool/` in the Blink port and `fleet/` in `workspace/studio/`. For Chromium paths starting with `base/`, `gin/`, `skia/`, `third_party/`, `ui/` or `v8/` start in the Chromium tree. A Genode base path starts with `repos/base/`.

The build has two independent decisions. GN, Chromium’s build generator, chooses source files, headers and feature macros. The Genode makefiles select the final executable’s objects, shared libraries and deployment contracts.

```text
native_html/gn/args.gn plus blink/gn/args.gn
                |
blink/configure.py -> generated overlay and GN graph
                |
Ninja -> libdocument.a + ICU data + two pack files
                |
application/target.mk + main.cc + atlas.cc + pool.cc
                |
        blink_window + window.map
                |
blink/stage -> desktop packages -> Fleet/stage.py
                |
        ROM names -> Fleet policy -> child
```

- **Chromium inputs.** `repos/gems/experiments/native_html/build-v8.py` prepares the underlying tree. Its sibling `gn/BUILD.gn` defines a Linux host toolchain for generators and an x86-64 Genode target using the FreeBSD platform selection, `__GENODE__`, `-nostdinc` and explicit depot libc and C++ headers. The platform selection explains the many POSIX source files. Editing a linker flag cannot change the headers already used to compile the archive.
- **Local renderer.** `blink/configure.py` overlays `blink/patches/` and links in `renderer/` and `pool/`. Change the checked-in patch inputs or their generating source. Generated copies in `build/blink/tree/` are disposable. `renderer/BUILD.gn` builds a complete static archive for the document and its dependencies. The final link extracts required members and can discard sections. An undefined name in an arbitrary archive member does not prove the executable retains it.
- **Application link.** `src/app/blink_window/target.mk` currently names `base libc libm stdcxx expat nss3`. It links `libdocument.a` and writes `build/blink/window.map`. The browser is separate. `web_browser/src/app/web_browser/target.mk` links its own `libbrowser.a`. Avoid global changes to NSS or network dependencies in their common toolchain.
- **Deployment.** `blink/used_apis`, `blink/pkg/archives` and `blink/pkg/runtime` name APIs, source archives and ROM content. `workspace/stage` and the subsequent application staging scripts derive additional packages. `fleet/stage.py` combines notebook and service assets. Removing a module from one UI cannot remove it from a package while another child consumes it. `fleet/build-worker-libc.sh` removes jemalloc from its private build and applies `worker.patch`. That change does not remove libc.
- **Reference options.** The memory variant in GENODE-060 `scripts/10-link.sh` adds `FLEET_TRIM`, `FLEET_NATIVE`, `FLEET_PAGED_TABLES`, `FLEET_RECLAIM` and `FLEET_FINE_PA` plus a table linker layout. The native flag here enables mapping probes. The linked program still imports `mmap` and `munmap`. Reproduce the same layout and switches in both trials. Save the map before the next link replaces it.

When making a local-only GN change, use a separate output directory and a narrowly scoped target configuration for the packaged renderer. The existing FreeBSD-backed browser and standalone V8 service are real consumers of the shared toolchain. Changing `target_os` for the entire tree would also change unrelated generated sources and platform assumptions. Keep the host generators on Linux.

## 5. Slice A, the first link experiment

The packaged UI displays a document already present as a ROM. Unlike the full browser, it does not navigate to a URL. This makes removing the explicit local link plausible. Treat the absence of matching imports as a reason to try the experiment, not as authority to change any networked application.

1. Save a control link, map, input digests and resource pack digests. Confirm the control has the dependency graph above. Use the same compiled `libdocument.a` for this comparison so the application link is the only variable.
2. In the packaged window’s `target.mk` change only the `LIBS` line to `LIBS = base libc libm stdcxx expat`. Keep the NSS headers and ROM available during the test. Retain `libc.lib.so` and its existing Fleet route. Do not remove `nss3` from the full browser.
3. Relink in the same prepared configuration and compare `readelf -Wd`, the undefined symbols, the map and any load-time diagnostics. Look for initializers, indirect calls and explicit requests for NSS. A successful link is only the first check.
4. Boot a disposable image. Confirm the shell starts, Tasks displays the same interior, a new row arrives after an update and the view resizes and closes. Repeat with other roles that share the binary. Record ROM requests, startup phase RAM and capabilities, and the same input and pixel hashes as the control.
5. Once both the static and behavioral checks pass, remove unused NSS content only from the packs that no longer consume it. Check generated `runtime` and `archives` and each role’s actual ROM requests. Restore the original single dependency if the loader, a retained feature or any shared role still needs it.

GENODE-061 provides a [local-only variant script](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/14-variant.py) and [guest driver](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/02-run.py). This **proposed** paired run requires the completed disposable `b61-stage` tree, its compiled archive and commands record, and the `stock61` output from the matching build. It has not been run for this guide. Set `peer` to the absolute GENODE-061 ticket directory and run from the prepared Genode root in an idle tmux session. Use fresh series names. The variant script temporarily edits its disposable build tree, so never run it concurrently with a build using that tree.

```sh
python3 -B "$peer/scripts/14-variant.py" nonss61 --no-nss
python3 -B "$peer/scripts/02-run.py" \
  --series stock_pair --window stock61 --zoom A1
python3 -B "$peer/scripts/02-run.py" \
  --series nonss_pair --window nonss61 --zoom A1
```

The driver uses the selected window binary for Atlas and the Tasks UI. Confirm both boots, the worker’s change of state and the before, after, zoom and restore captures. Check the other roles separately. `--native-control` selects a different experiment that runs no Blink in Tasks.

For a quick check from a directory containing the paired binaries, use the same GNU tools as the baseline audit.

```sh
readelf -Wd blink_window | grep NEEDED
readelf -W --dyn-syms blink_window | grep ' UND '
readelf -WDr blink_window | grep 'R_X86_64_'
readelf -Wl blink_window | grep LOAD
```

**Accept A** when the new graph lacks the NSS edge, the rendering and worker checks pass, and no required initialization or service lookup has been lost. Track the measured before/after difference even if it is zero. The graph predicts one fewer required object and 34 fewer distinct candidate names before any other relink effect. A 312 KiB writable span is a comparison point, not a promised reduction. Dropping the entire libc edge first would leave every object reachable.

## 6. Slice B, give the renderer memory instead of paths

This is the first change that moves a service call directly to Genode. The current route gives libc files named `/blink_resources.pak` and `/blink_strings_en-US.pak`. Those files are backed by ROMs that the window can open directly. The renderer already knows how to consume the same byte sequences.

Removing this dependency may save little private RAM. In `base/files/memory_mapped_file_posix.cc`, Chromium’s `READ_ONLY` mapping keeps `MAP_SHARED`. In the depot’s libc `fs.cc`, `Libc::Fs::mmap` on that path holds a second file handle for the mapping lifetime, asks `_vfs.dataspace` for the memory object and attaches it. Direct ROM attachment removes a file handle lifetime and a dependency on VFS for each pack. It does not necessarily remove a private copy of either pack. Compare the same renderer with and without the two file nodes, recording RAM and capabilities at startup and after repaint.

### The length belongs to the package

`Genode::Attached_rom_dataspace` opens a named ROM session and owns an attachment in the component’s region map. `local_addr<T>()` supplies a local pointer. `size()` gives the attachment extent. The [control](../sources/native-serial.txt) and the [disk comparison](../sources/rom-data.txt) measured different extents and file sizes.

| Label | Actual bytes | Mapped bytes | Padding |
|---|---:|---:|---:|
| role | 6 | 4,096 | 4,090 |
| index.html | 356,589 | 360,448 | 3,859 |
| icudtl.dat | 10,717,680 | 10,719,232 | 1,552 |
| blink_resources.pak | 231,280 | 233,472 | 2,192 |
| blink_strings_en-US.pak | 4,279 | 8,192 | 3,913 |

The first zero byte in every binary row occurs at offset one. A C-string length would return one. Trimming trailing zeroes can also discard valid data. The host experiment used Chromium’s `tools/grit/grit/format/data_pack.py` on the two unmodified packs and on copies padded with zeros to the measured extents. GRIT returned identical resource values in both runs, with 42 resource IDs and 173 locale IDs including 10 locale aliases. This does not establish that a padded length is safe. GRIT uses the offsets stored inside the pack. Chromium’s C++ `DataPack::SanityCheckFileAndRegisterResources` checks offsets against the span supplied by its caller. A padded span would enlarge that bound.

At staging, generate the resource byte counts from the exact files copied beside this executable. Use the current configuration ROM and Genode’s existing node parser. For example, add attributes `resources_bytes` and `strings_bytes` to the root configuration. The sample values for this build are `231280` and `4279`. They are observations, never constants in the renderer. Record module digests with the test run. Regenerate the counts whenever a pack changes.

During B, use the present `Libc::Env::with_config`. Later read `Attached_rom_dataspace(env, "config").node()` through a persistent configuration owner. Do not source sizes or label names from JavaScript. Use fixed labels selected by the trusted parent. For roles that route different HTML and role ROMs, generate matching per-role configuration at staging and route it with the same selection logic in `policy.js`. The alternate Relay HTML cannot reuse the Tasks length.

### B1. Move the two resource packs

The role is the smallest of these resources. The native control already proved that a direct bounded read of it works. The two packs are a more informative first renderer change because they exercise an existing Chromium byte-buffer API, a lifetime constraint and an observable effect on styling and localized controls. They leave ICU, fonts and the allocator untouched.

1. Update `blink/stage` and the consumers producing final desktop configs. Follow `workspace/stage`, `workspace/notes/stage` and `fleet/stage.py` to the deployed `notes.config`. Inspect the configuration used by Atlas as well. A change to the original `blink.config` alone will miss derived roles.
2. Add two owning `Attached_rom_dataspace` members to the application state shared by lifetime, or to each existing owner, `Local::Window` and Atlas’s `Desktop`. These are the two real consumers of the same borrowed byte contract. A small shared reader belongs beside `renderer/local_input.h`, where the two applications already share file input. It needs no file descriptors.
3. In `renderer/document.h` change `blink_start` to take the existing HTML pointer and length, the existing ICU path for this step, and two borrowed pointer-and-length values for the locale and resource packs. Update `main.cc`, `atlas.cc` and `renderer/document.cc` together. Replace the path-taking pack parameters in place. Do not add parallel APIs.
4. In `StartPlatform` replace the locale file and the resource path load with the existing Chromium buffer functions. Keep the scale factors of the original file API. Install both before outside callers access the shared resource bundle.

The following is pseudocode. `open_asset` describes the proposed use of existing Genode APIs. The C interface carries bytes and counts so Chromium’s C++ types stay on its side.

```text
open_asset(owner, label, bytes_from_config)
    bind owner.rom to Attached_rom_dataspace(env, label)
    length = bytes_from_config
    if the ROM is invalid or length is missing or zero
       or length exceeds owner.rom.size()
        log "invalid <kind> ROM length"
        stop document startup
    return borrowed(owner.rom.local_addr<unsigned char>(), length)

StartPlatform(icu_path, locale, resources)
    run the existing ICU and scheduler initialization
    ResourceBundle::InitSharedInstanceWithBuffer(
        span(locale.data, locale.bytes), ui::k100Percent)
    bundle = ResourceBundle::GetSharedInstance()
    bundle.AddDataPackFromBuffer(
        span(resources.data, resources.bytes),
        ui::kScaleFactorNone)
    check GetLocalizedString(IDS_FORM_RESET_LABEL) == u"Reset"
    check that IDR_UASTYLE_HTML_CSS is nonempty
    continue the existing Blink initialization
```

Read `ui/base/resource/resource_bundle.h` and `resource_bundle.cc` in the Chromium tree. The buffer calls return `void` and can log an error on invalid contents. A successful function return does not prove a valid pack. Exercise a known localized control as well as the existing `AppPlatform::GetDataResourceString(IDR_UASTYLE_HTML_CSS)` check. The HTML user-agent stylesheet is the browser’s default styling before application CSS.

`ui/base/resource/data_pack.h` states that `LoadFromBuffer` does not copy its source. Keep the two attachments alive for the whole bundle lifetime. For these process-wide resources, retain them until the component terminates. Never call `update()` on a live backing attachment. It can replace the mapping. Use a new component for a package upgrade.

**Accept B1** after a build where those two file paths are absent from the UI’s VFS configuration while the raw ROMs remain available. Both entry roles must start, load localized strings, produce the reference pixels and repaint later. In separate disposable packages, test an excessive configured size at the ROM boundary and a truncated buffer whose final resource offset is beyond the supplied span at the pack reader. Expect `invalid resources ROM length` for the first check on that pack and `Failed to load data pack from buffer` for the malformed resource pack. A valid pack from a different build can still parse. Verify the packaged digests against the build record independently. The worker and other VFS users continue unchanged.

**A concrete trial.** GENODE-061 contains a [test patch](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/packs.patch) and [configuration and locale test](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/20-packs.py). The experiment compiled the changed document object against the actual buffer methods and checked both generated configurations. Its host test resolves `IDS_FORM_RESET_LABEL` from the build’s generated `blink_strings.h` and confirms the English value is `Reset`. These checks do not prove that the full window links or paints. Those trials were pending at review.

Use the same disposable tree, control build and `peer` setting as in A. Test B1 on its own without the NSS change. The negative case sends the first byte count beyond the resource attachment to Tasks only.

```sh
python3 -B "$peer/scripts/14-variant.py" packs_trial --packs
python3 -B "$peer/scripts/02-run.py" \
  --series packs_pair --window packs_trial --zoom A1
python3 -B "$peer/scripts/02-run.py" \
  --series packs_bad --window packs_trial --bad-pack-size A1
```

Watch for `Blink native packs en-US ready` from both Atlas and Tasks in the normal run. For the bad size, check that Atlas starts and Tasks reports the diagnostic before trying to paint.

### B2. Move the role and document

Replace `Local::read` for `/role` and `/index.html` with the same mapping and logical-length contract. The `role` controls feature selection. Keep it stable for the window lifetime. `InstallPage` already appends `html, length` into a `SharedBuffer`, so the HTML mapping can be released after the synchronous copy if no other consumer retains it. Leaving it attached until component exit is a simpler first implementation. Neither choice eliminates Blink’s own copy.

Verify default Studio and the special `relay`, `desktop_notes` and `relay_preview` routes, along with the separate Atlas branch. Editing the harness’s HTML override now also requires generating the corresponding logical length. **Accept B2** when the correct role and document load without either VFS node and no code opens them by path.

### B3. Move ICU

`base/i18n/icu_util.cc` implements `InitializeICUWithFileDescriptor`. Follow `LoadIcuData` through `udata_setCommonData`, `udata_setFileAccess(UDATA_ONLY_PACKAGES, ...)` and `DoCommonInitialization`. The latter includes time-zone initialization. There is no matching public buffer entrypoint in this checkout’s `icu_util.h`.

Add a target-specific initialization function in that shared ICU utility and factor the common registration sequence once. The input is the immutable, matching `icudtl.dat` from this build. The ICU API takes an address without a byte count. Validate the trusted artifact and extent before registration. `third_party/icu/source/common/unicode/udata.h` requires at least 8-byte alignment and recommends 16. A page-aligned ROM base meets both. Register it before any ICU consumer and keep it live for the component lifetime. Preserve the existing success checks and common initialization. Do not supply a fake descriptor to `GetIcuDataFileHandle`. Find and port or exclude any retained caller.

Change the last path parameter of `blink_start` to the borrowed ICU byte range. **Accept B3** after removing the ICU VFS node and exercising Unicode case conversion, line breaking, non-ASCII input, locale formatting and JavaScript dates against the control. Direct registration changes how bytes arrive. It does not remove ICU’s own allocation, synchronization or time dependencies.

## 7. Slices C and D, remove the remaining file and device clients

### C1. Choose fonts without walking a directory

Text layout needs a family, weight, style, character coverage and rendering parameters. Today `blink/gn/args.gn` enables bundled Fontconfig. `blink/raw/fonts.conf` points at `/fonts` and a cache in `/tmp`. It aliases sans-serif and serif to Bitstream Vera Sans, and monospace to Bitstream Vera Sans Mono. Fleet adds DejaVu Sans, Lato and Inter files. Merely mapping those bytes will not preserve family matching.

The simplest complete path for a fixed catalogue is to use Skia’s existing memory font manager and implement the missing package-specific selection rules in the existing font selection code.

- Add the custom manager and embedded data implementation to the local target’s `skia/BUILD.gn`. The factory is declared in `third_party/skia/include/ports/SkFontMgr_data.h` and defined in `third_party/skia/src/ports/SkFontMgr_custom_embedded.cpp`. A declaration in the header does not mean this target compiled the implementation.
- Map the staged fonts with their logical lengths. Keep the ROM owners live while `SkData::MakeWithoutCopy` and any derived typeface can reference the data. Call `SkFontMgr_New_Custom_Data` and install with `skia::OverrideDefaultSkFontMgr` **before the first** `skia::DefaultFontMgr()`. The resource bundle initializes a default font list, so installing it after loading the packs can already be too late.
- Preserve the aliases, the requested family and nearest available weight. Inspect `third_party/blink/renderer/platform/fonts/linux/font_cache_linux.cc`, `fonts/skia/sktypeface_factory.cc`, `ui/gfx/font_fallback_linux.cc` and `ui/gfx/font_render_params_linux.cc`. A default-manager override alone leaves paths to Fontconfig and filename loading.
- In this tree `SkFontMgr_Custom::onMatchFamilyStyleCharacter` in `SkFontMgr_custom.cpp` returns `nullptr`. Add a bounded search over the package’s ordered fallback families at the platform fallback site. Test for a glyph in the chosen typeface and preserve missing-glyph behavior when no supplied face contains it. Keep shaping with HarfBuzz and rasterization with FreeType. A deliberately limited font set is a separate product decision.

**Accept C1** once the supplied font set gives matching family selection, text advances, wrapping, bold and regular styles, fallback glyphs, caret locations and reference screenshots without font directory operations. Include mixed scripts and a character absent from the primary family. Record and explain any changed pixels before making the new default. A single font is a useful diagnostic but changes the workload.

### C2. Remove Expat only when the map permits it

Expat parses XML. The UI imports eleven names matching the library, including `XML_ParserCreate_MM`, `XML_ParseBuffer` and `XML_SetElementHandler`. Its seventeen libc matches all overlap other users. A smaller count of distinct libc names is therefore the wrong success measure for this step.

Use the link map to attribute each XML name. Fontconfig is a candidate, not proof that it is the only caller. If the last consumer vanishes after C1, remove `expat` from the application link and then from unneeded package content. If another retained parser needs it, keep that dependency and port the actual caller or the library. `depot/cproc/src/expat/2026-10-27/lib/mk/expat.mk` explicitly links libc. Expat’s memory-suite API can select allocation functions, but the build also imports random bytes, diagnostics and string operations. Resolve those individually. Do not substitute a parser that silently drops XML behavior.

**Accept C2** after checking the actual XML clients and the new link. If Expat remains, track it as an open edge until its own dependency on libc has gone.

### D1. Keep elapsed time and calendar time separate

Chromium uses increasing ticks for deadlines and calendar time for dates. In `base/time/time_now_posix.cc`, `TimeTicksNowIgnoringOverride` uses `CLOCK_MONOTONIC` while `TimeNowIgnoringOverride` uses `gettimeofday` and converts to Chromium’s epoch. A wall-clock adjustment must not make an animation run backwards.

Use a long-lived `Timer::Connection` as a monotonic source. Use one time origin for all readers and convert units once. Use `Rtc::Connection::current_time()` for the calendar sample, interpret the supplied calendar in accordance with the existing RTC service, preserve the epoch conversion, and refresh the correlation on `set_sigh` notification. Add the RTC session API to the window’s `used_apis`. Fleet already routes `Rtc`. Source declarations are in `repos/os/include/rtc_session/{connection,rtc_session}.h` and the installed Timer header in `depot/cproc/api/timer_session/2026-08-24/include/timer_session/connection.h`.

Implement this in Chromium’s time platform selection. Then inspect V8 time calls, ICU’s time-zone initialization and the retained calendar conversion routines separately. A CPU-time query cannot use elapsed wall time as a substitute. Preserve the port’s existing unsupported behavior where no CPU clock is supplied. **Accept D1** after checking forward ticks under a wall-clock adjustment, timer delivery, JS dates, a time-zone transition and both relative and absolute waits.

### D2. Diagnostics, settings and random bytes

- Use `Genode::log`, `warning` and `error` at the target logging sinks. Keep caller-provided lengths and log the subsystem and phase. A diagnostic on an allocation failure must not recurse into the failing allocator. Remove standard streams only after tracing `__stderrp`, `fprintf`, `fwrite` and the other imported stream objects.
- Get package policy from the existing config ROM. Trace each retained `getenv`, `sysconf`, `sysctl`, `getrlimit` or process-identity query to the value the consumer actually needs. Obtain stack bounds from the executing Genode thread and quotas from the PD. Keep a selected feature disabled by its build option if its only callers concern a browser facility absent from this local product.
- The BSD path in `base/rand_util_posix.cc` uses `arc4random_buf`. The current libc’s `getrandom.cc` reads a configured device. Both `blink_window` and `stdcxx.lib.so` import `getentropy` directly. Preserve the requirement for a working random-byte source. The existing Genode port in `repos/libports/src/lib/jitterentropy/` and its VFS consumer in `repos/libports/src/lib/vfs/jitterentropy/vfs_jitterentropy.h` are the places to evaluate direct use of the existing library with a Genode allocator. Its test component itself links libc. Verify availability and the resulting link separately. Never replace the random-byte path with timestamps, fixed output or a success stub.

Leave the configured device path in place until all consumers have a reviewed source and tests for initialization, complete delivery and source failure. The goal of this slice is removing the device-file dependency while preserving the caller’s behavior. It is not a redesign of cryptographic algorithms.

### D3. Find the real descriptor users

A local document can still need a pipe. `base/task/thread_pool/thread_pool_impl.cc` chooses an I/O message pump for the POSIX service thread. `base/message_loop/message_pump_for_io.h` selects `MessagePumpLibevent` for this configuration. The wake path in `message_pump_libevent.cc` is distinct from the main document’s default pump. Record watcher registrations before cutting file descriptors. A successful first frame does not exercise every timeout or wakeup.

The UI image also imports `socket`, `poll`, `getaddrinfo` and related names. The manager gives a network interface to a network-enabled service child, not to the local UI. Attribute those references to actual archive members and runtime uses. Remove unreachable browser-only features through the local GN graph. For a live application service use the existing typed Report channel. Do not add a network interface to the renderer to satisfy a link. Leave the service-thread wake path alive until F replaces it.

**Accept D** when each migrated device and file node can be removed individually from a test UI config and the relevant workloads still pass. Keep VFS, its plugins and the libc package until every remaining consumer is identified. If a plugin remains in the combined package for a worker, check the UI’s actual ROM requests instead of counting package files.

## 8. Slice E, give memory a single owner at each boundary

A change to `malloc` cannot replace virtual memory management. A Blink window has several distinct ways to obtain storage. Draw the owner and the release operation next to each allocation before changing it.

```text
GUI service ----- framebuffer ---> refresh
application ----- raster RAM ----> release on resize or exit
ROM service ----- assets --------> detach after last reader
ordinary heap --- objects -------> matching allocation family
PartitionAlloc -- aligned pool --> attach or detach pages
Gin and V8 ------ reservations --> permissions and lifetime
Skia caches ----- purgeable RAM -> lock, unlock and purge
loader ---------- program data --> component lifetime
```

### E1. Extend the page owners already present

A reservation chooses a range of virtual addresses. Backing it allocates real RAM. Attaching a dataspace makes some of that RAM visible at particular addresses. Detaching a page can release the mapping while a neighboring page keeps the same RAM object alive.

The Blink port already implements this distinction in `pool/pool.cc`. PartitionAlloc is Chromium’s page-based allocator. `genode_pa_reserve` accepts the fixed 512 MiB core reservation in this build. A managed `Rm_connection` supplies an inner region map, whose dataspace is attached to the component’s outer address space. `Pool::attach` can place one 4 KiB page at a time within it. An allocation of RAM can back many such attachments. The memory variant uses a 2 MiB superpage divided into sixteen 128 KiB backing units. The normal window build instead uses four 512 KiB units. These are existing trade-offs in `pool.cc`. A smaller unit can return backing earlier but consumes more capabilities at full occupancy.

Use the existing `genode_pa_set`, `genode_pa_zero` and `genode_pa_release` contracts. In `base/allocator/partition_allocator/src/partition_alloc/page_allocator_internals_posix.h` only specific reservations take that route. Other cases can still reach `mmap`, `munmap` or a fallback. Zero from a range operation in `pool.h` means unrelated memory. It is not proof that permissions changed. The diagnostic `mapping_probe.h` wraps executable calls and cannot count all calls inside a shared library.

Gin integrates V8 with Chromium. Its `gin/v8_platform_page_allocator.cc` patch redirects the matching 64 MiB code reservation to `Genode_code::reserve` and routes subsequent operations through `apply`. The constant is in `pool/code.h`. `pool/code_range.h` implements the mapping, permission changes and release. Its additional data range is conditional on `FLEET_DATA`. Do not assume that optional path is active in the reference link.

For every remaining reservation, record the caller, ownership, alignment, requested rights, committed subranges and release operation. Extend the current page owner when the semantics match. Use a dedicated `Attached_ram_dataspace` for a fixed, wholly released buffer. Replacing all allocations with whole dataspaces cannot preserve guard pages or independent decommit.

```text
for a request from a retained allocator
    look up the reservation that owns the entire interval
    validate length, alignment and bounds before offset arithmetic
    apply the requested operation to that owner
    on decommit, remove access and mark bytes to clear
    on recommit, clear any retained dirty bytes before exposure
    on release, free backing once no live page uses it
    count mappings, RAM and capabilities separately
```

The existing PA path rolls back new attachments on a failed enable. `Page_window::change` in the V8 path iterates individual pages. Do not rely on a transaction across that loop. Exercise partial failures before expanding its remit. Retain the VM’s required code permission transitions and cache maintenance. `libc/genode.cc` currently forwards `genode_cache_coherent` to `Genode::cache_coherent` from `repos/base/include/cpu/cache.h`. Move the call into the real page operation on the Genode side. Keep data and code permissions distinct.

**Accept E1** with forced allocation and cap pressure, failed attachments, guarded gaps, neighboring live pages, repeated decommit and recommit, zero-before-reuse and whole-range release. Start from `pool/reclaim_test.h`. Check the mapped and backed counters and the parent’s PD measurements. Verify V8 compilation, execution and garbage collection after each change.

### E2. Port the discardable cache

`StartPlatform` installs `base::MadvFreeDiscardableMemoryAllocatorPosix` for Skia’s scaled-image cache. There is already a target extension point in `base/memory/discardable_memory_allocator.h`. Implement the Genode backing there and install it through `DiscardableMemoryAllocator::SetInstance`. Follow `base/memory/discardable_memory.h` for lock and purge semantics.

Initially retain unlocked storage unless a purge actually discards it. A locked object must remain readable. If an unlocked buffer was discarded, the next `Lock()` must report that the contents were lost so the image can be regenerated. A zeroed image reported as still cached is wrong. Test image scaling, unlock, forced eviction, re-lock and repaint. Compare cache counters against backing returned to the PD.

### E3. Establish ordinary allocation ownership

The inherited GN configuration turns off both `use_partition_alloc_as_malloc` and `use_allocator_shim`. The routing of `malloc` to the slab libc and the existence of a native PartitionAlloc pool can therefore both be true.

Use `Genode::Heap(env.ram(), env.rm())` for native host objects and explicit allocator-aware interfaces. For a high-volume existing PartitionAlloc client keep its allocator. Bind ordinary C++ allocation and deallocation for the ported standard library to one chosen implementation. Migrate a producer and every free site for the same pointer together. Preserve alignment, checked byte counts, zero initialization, resizing, array allocation, sized delete and over-aligned delete for the operations actually used. An allocator change visible to only one side of a library boundary can break destruction long after a successful paint.

Genode’s `repos/base/src/lib/cxx/malloc_free.cc` supplies private storage for runtime work such as exceptions. It is not the renderer’s public heap. `new_delete.cc` supports allocation with an explicit allocator. `stdcxx_delete.cc` contains weak diagnostic definitions for ordinary delete. Link success against those definitions is insufficient. Exercise construction, destruction, reallocating containers, aligned objects, allocation failure and cross-library ownership with the candidate runtime.

A process-wide interception layer would hide which callers still depend on libc and could route unrelated pointers to the wrong heap. Prefer the supported allocator hooks of each retained library. Where a real C library still needs its C allocation ABI, keep the dependency recorded until its allocation sites or allocator contract have been ported.

## 9. Slice F, replace pthread responsibilities in the right order

The window’s 42 `pthread_*` name matches describe several separate jobs. Chromium, V8, PartitionAlloc and C++ libraries each use some of them directly. Begin with the operations that can run on today’s threads. Change how those threads are created only when the code they run no longer assumes a pthread exists. This avoids making a Genode thread enter a library that expects libc-specific thread state.

### F1. Locks, conditions and timeouts

Start with Chromium’s `base/synchronization/lock_impl_posix.cc` and `condition_variable_posix.cc`. Its `waitable_event_posix.cc` already implements waiter registration and manual versus automatic reset. Keep that behavior and change the underlying primitives. V8 has its own `v8/src/base/platform/mutex.cc`, `condition-variable.cc` and `semaphore.cc`. Audit both families.

`Genode::Mutex` and `Mutex::Guard` serve nonrecursive exclusive access. The current public mutex API has no general try-lock, recursive or reader/writer contract. Use `Genode::Semaphore::up/down` for a counting permit and `Genode::Blockade::block/wakeup` for one waiting thread. Neither is a complete condition variable. If both Chromium and V8 require the same missing timed wait, implement it once at their shared Genode platform boundary. Do not export `pthread_cond_timedwait` under another name.

The critical race is a signal arriving after the caller tests its predicate but before it sleeps. A condition wait must publish the waiter while it still holds the caller’s mutex. A timeout and a notification must agree on which one removed the waiter. This sketch uses a queue lock distinct from the caller’s mutex and a fresh blockade per wait.

```text
wait(user_mutex, deadline)       # entered with user_mutex held
    create a waiter with a locked blockade
    under queue lock
        enqueue waiter in WAITING state
        if timed, arm its one-shot deadline
        release user_mutex
    waiter.blockade.block()
    if timed, discard its timeout outside the queue lock
    cross the queue lock once to observe the winning result
    acquire user_mutex
    return the result to the caller's predicate loop

complete(waiter, reason)         # notify, expiry or shutdown
    under queue lock
        if no longer WAITING, return
        unlink waiter and record reason
        wake its blockade
        release queue lock before doing any other work
```

Select a notification target while holding the queue lock. Do not retain a pointer to a stack waiter after releasing that lock. The woken thread’s final pass through the lock keeps the record alive while the notifier finishes. The scheduler can deliver a timeout early within its accuracy interval. Check the monotonic deadline before reporting expiry. Treat early delivery as a possible spurious wake where the caller permits one. For a strict timed wait, recheck its predicate and wait again for the original deadline if still needed. Do this in the waiting thread after discarding the old timeout. Callers must recheck their own predicate under their mutex. Broadcast selects all current waiters, not future arrivals.

A timer cannot wake a thread if that same thread must first process the timeout signal. Route timeouts needed by blocking work to an independently running `Genode::Entrypoint` via `Timer::Connection(env, timer_ep)` and `Timer::One_shot_io_timeout`. Keep callbacks short. `repos/base/src/lib/timeout/timeout.cc` shows `Timeout::discard` takes the scheduler’s handler lock, also used during callbacks. Discarding under the queue lock could deadlock against a timeout trying to enter the queue. Discard from the waiting thread only, never from the callback. The existing `repos/dde_rump/src/include/rump/timed_semaphore.h` is a useful reference for this lifetime problem. It is private to that subsystem and its semaphore contract does not replace a condition wait.

Use a separate connection from the existing Studio pulse. The Timer header documents a switch from the raw session interface to timeout mode. Do not mix `sigh/trigger_periodic` with framework timeouts on one connection. **Accept F1** with forced notification before blocking, simultaneous expiry and notification, broadcast, shutdown during a wait and a signal immediately after a timeout. Check exactly one completion and a reacquired caller mutex. Exercise lock contention and nonblocking attempts separately.

### F2. Thread-local storage and the active stack

Thread-local storage (TLS) gives each thread its own value for a variable. Genode already implements compiler-emitted TLS access in `repos/base/src/lib/cxx/emutls.cc`. Its `repos/base/src/test/tls/main.cc` is a starting test. This does not deliver pthread key deletion or the per-thread cleanup callbacks used by Chromium.

- Follow `base/threading/thread_local_storage_posix.cc` to `PlatformThreadLocalStorage::OnThreadExit`, and the allocator’s `partition_alloc/partition_tls.h` to the allocator cache destructor. Check V8’s separate keys in `v8/src/base/platform/platform-posix.cc`. Bind the retained state to the native thread’s lifetime. Preserve cleanup ordering, including data re-established by a cleanup callback. Run cleanup before releasing the thread’s stack and metadata.
- Update Blink’s `third_party/blink/renderer/platform/wtf/stack_util.cc` and V8’s `v8/src/base/platform/platform-freebsd.cc`. They currently obtain the stack bounds through pthread attributes. `Genode::Thread::mystack()` returns the **current** stack’s base and top. Genode libc’s own `pthread.cc` already uses this operation. The main application may still be on a secondary libc stack while migrating.
- Verify that a local variable lies within the reported bounds and that the upper address matches the runtime’s exclusive stack-start convention. Run the check on the entrypoint and every thread type. Test deep JavaScript calls followed by collection under load. An incorrect upper bound can cause a conservative garbage collector to miss references held on a stack.

### F3. Create, join and retire threads

In `base/threading/platform_thread_posix.cc`, `CreateThread` sets attributes, calls `pthread_create` and hands a delegate to `ThreadFunc`. Preserve that delegate’s naming, entry and cleanup responsibilities. The Genode branch in `platform_thread_linux_base.cc` computes a default of one MiB minus four 4 KiB pages. This equals the measured 1,032,192 bytes. Preserve the existing requests initially. A later stack reduction needs per-role high-water evidence and headroom for the deepest supported call path.

Use a derived `Genode::Thread` with `Thread(env, name, Stack_size{bytes})`, an `entry()` implementation, `start()` and `join()`. Publish a handle only after successful start. A parent-owned record must outlive the running thread. For detached callers, signal completion to a non-self owner that joins the completed thread and destroys its record. `repos/base/src/lib/base/thread_start.cc` signals join after `entry()` returns. `thread.cc` explicitly disallows a thread destroying itself. Keep stable IDs until all observers release the record. Audit V8’s own `Thread::Start` and `Join` and the C++ library’s thread backend as well.

**Accept F2 and F3** with independent TLS values, cache destructors, completed joins, detached completion, creation denied by quota and orderly exit during background activity. Compare the thread list with the control. The external application worker is a different PD and must not be counted as a Chromium thread.

### F4. Reuse Chromium’s scheduling model

Keep `blink_pump` and the existing GUI-triggered dispatch initially. Reuse `MessagePumpDefault` on top of the ported `WaitableEvent` wherever the workload has no file-descriptor watcher. The background service thread is the first place to test this selection. In `base/task/thread_pool/thread_pool_impl.cc` change the target’s pump choice only after checking every surviving registration. A required watcher must first move to its actual native service signal. Keep the I/O pump until then.

The document’s entrypoint must return to Genode to receive GUI, Report and Timer events. Do not replace `RunUntilIdle` with a permanently blocking `Run` there. If a cross-thread task needs a prompt wake, have the scheduler’s `ScheduleWork` submit an entrypoint signal, coalesce duplicate wakeups and drain the existing task queue on that entrypoint. Route delayed work through the scheduler’s next deadline. Keep the deadline and the queued work authoritative, since multiple signals can coalesce. This is an extension to the current pump boundary, not a second scheduler.

```text
worker posts -> enqueue in Chromium -> signal UI entrypoint
                                           |
GUI event or timer ------------------------+
                                           v
                              drain runnable tasks
                              arm earliest deadline
                              paint if requested
                              return to Genode
```

**Accept F4** by posting work while idle, firing a delayed JS timer with no pointer activity, receiving a worker reply during layout and closing while a wake is queued. Verify progress and idle CPU behavior. Then remove `/dev/pipe` from the candidate UI config and repeat. Retain independent service routes.

## 10. Slice G, finish the runtime libraries and compiler boundary

A native GUI and a native scheduler can still link libc through a single library. Audit each retained library exactly as the main executable. A library’s own archive recipe and headers must change when its platform requirements change.

### G1. Port the math library as a unit

The executable has 64 undefined names matching `libm.lib.so`. The deployed math library imports just four names that match libc, namely `_DefaultRuneLocale`, `__mb_sb_limit`, `ldexp` and `memset`. The first two are data objects. Replacing function calls alone cannot supply those globals.

In the depot’s `src/libc/2026-10-27-a/lib/mk/` inspect `spec/x86_64/libm.mk` and `libm.inc`. The recipe explicitly says `LIBS = libc` and collects many math sources. Build a local target-specific math library from the existing math implementation. Attribute the four references to object files and header expansions. Remove unused locale-dependent consumers through source selection, or port the needed conversion deliberately. Select the actual `ldexp` implementation and the reviewed memory primitive. Avoid placeholder locale objects.

Keeping the existing library is correct until the replacement passes tests. Hand-writing approximations for dozens of functions would trade a dependency for uncertain numerical behavior. Check the new library’s own imports, ABI, rounding and floating-point behavior against the same reference build, including signed zero and the JS math cases used by layout. `stdcxx` also needs math. Change both consumers to the same validated provider before retiring the original from the UI.

### G2. Treat the standard C++ library as a port

The current binary imports 133 names matching `stdcxx`. Its library has 132 libc matches, of which 34 are exclusive to this consumer in the UI graph. These include locale, directory, stream and wide-character functions. The depot recipe `src/stdcxx/2026-10-27/lib/mk/stdcxx.mk` pulls in C++98, C++11, C++17 and C++20 modules as well as libc and libm. Genode’s small C++ runtime cannot replace that library.

Begin with an isolated target-specific build of the existing standard library, preserving the selected compiler and binary interface. Use a separate application profile in the build inputs. Inventory the required instantiations and runtime pieces in the map. Port the allocation, locks, TLS, time and locale dependencies through the mechanisms above. Exclude file streams, filesystem and unsupported facilities only after identifying every consumer and demonstrating that the supported document and its libraries do not require them. A second standard library implementation would force an additional ABI and header migration.

Compile a small consumer of strings, containers, the actual condition variable, TLS and the required exception and deletion paths against the new headers and implementation first. This checks the library independently of a long Blink build. Rebuild every object that shares changed layouts or configuration macros. Mixed C++ library headers can change an inline object’s layout even when symbol names still match. The application’s C interface limits exposure across that boundary. It cannot protect C++ objects exchanged inside Chromium.

**Accept G2** when the focused program and full window pass, no surviving standard-library object imports a required POSIX provider, and a map shows one coherent allocation, TLS and unwind implementation. Until then, record the remaining library as a blocker to the final link.

### G3. Close the remaining C references

Use the committed per-name table to assign each remaining caller to an owner. For final attribution use the new linker map and the target compiler’s object files. GNU `nm` on a complete archive also lists discarded code. Inspect the retained members, not the archive total.

| Remaining group | Where to start | Completion test |
|---|---|---|
| Memory and strings | Genode `util/string.h`, loader exports and compiler output | Correct overlap and length behavior, known source for each emitted call |
| Formatting, parsing and Unicode | Chromium’s existing number and string utilities, ICU and linked third-party code | No hidden return to `strtod`, `vsnprintf` or locale state in the chosen implementation |
| Process identity and failures | Logging, platform assertions, `abort`, exit and static cleanup | Useful fatal diagnostics, no swallowed failures |
| Decoder errors | Skia `SkJpegCodec.cpp` and `SkJpegUtility.cpp` use `setjmp/longjmp` | Valid and malformed images follow the decoder contract |
| C library globals | `__error`, stdio pointers, rune locale and thread flags | An owner for every retained datum, no fake values |

A compiler-provided or existing freestanding implementation may already serve an operation. Check its actual interface, ownership and emitted machine references first. For a retained decoder that depends on nonlocal jumps, preserve the matching toolchain/runtime implementation until a tested decoder path removes that dependency. A fabricated successful jump or an error function that returns can corrupt control flow.

The last compile-time step is to audit target include dependencies, generated build rules and imported depot APIs. Classify standard type declarations separately from dependencies on FreeBSD internals. Remove the old target’s libc include directories once the new target headers and library build actually support the retained surface. Keep the explicit cross-toolchain include search so host headers cannot silently satisfy target calls. Check host tools and the independent browser build are unchanged.

## 11. Slice H, change startup and remove the last route

Do this only when the remaining use of libc is genuinely the host entrypoint, its wrappers and its own setup. `repos/base/src/lib/ldso/main.cc` looks up `Component::stack_size()`, adjusts the initial stack when requested, calls `Component::construct(Genode::Env &)` and can diagnose pending constructors when that function returns. The existing libc component implementation performs the explicit constructor call on the application stack. The native port takes over that responsibility.

The tested [probe source](../scripts/probe/src/app/native62/main.cc) gives a working minimal example. Blink needs additional initialization before the constructor sweep. In particular, a global constructor can allocate memory or read a clock. Inspect the constructor list and remove dependencies on uninitialized global objects. Keep early storage valid until the last possible user. Use explicitly constructed owners for the heap, pools and required services. `pool/pool.cc` already accounts for startup before global constructors with function-local state.

```text
Component::construct(Genode::Env &env)       # proposed
    construct native host state with component lifetime
    initialize ordinary allocation and basic platform services
    initialize required table mappings and page owners
    env.exec_static_constructors()           # exactly once
    inspect config ROM and select Atlas or Local::Window
    let that owner open its assets and GUI, then start Blink
    attach input, geometry, timer and response handlers
    return to the Genode entrypoint
```

Leave GUI and Report setup with their current owners. The last two lines describe what those owners do. The actual order must match the requirements of constructors in each target. The probe uses no Blink constructors and cannot settle that order or the renderer’s entry stack size. If the measured native maximum requires a larger stack, provide `Component::stack_size` and justify it from measurements before shipping.

Change `main.cc`, `atlas.h`, `atlas.cc` and all retained client-side callbacks together to use `Genode::Env &`. Drop the libc include and `with_libc` only when these callbacks no longer call into its application context. Keep the service-side runtime and protocol intact. Remove the legacy `FLEET_NATIVE` mmap wrapper from the final link when no wrapped calls remain. Do not accidentally keep old probe references in the no-libc build.

### Close the document deliberately

The current `blink_stop` calls `WillBeDestroyed`, releases bindings, clears persistent page references and shuts down the scheduler. The application uses `base::NoDestructor<Application>` and contains a Chromium `AtExitManager`. Neither the word “stop” nor a weak `__cxa_atexit` definition guarantees process-wide teardown.

1. Mark the owner closing, stop accepting new input and requests, disarm callbacks and ignore any pending signals against closed state. Ensure no callback can use a destroyed owner.
2. Perform page and isolate-facing cleanup on the owner entrypoint. Stop producers that could post new work to the closed page. Drain any required work before waiting for its producer. No join can depend on an entrypoint blocked in that same join.
3. Follow `base/task/thread_pool/thread_pool_instance.h`. `Shutdown()` can leave `CONTINUE_ON_SHUTDOWN` tasks running. Retain process-wide mappings until all consumers have stopped or the PD terminates. Do not free ICU data or a resource bundle just because the page scheduler stopped.
4. Detach owned view resources after their final access and use the existing parent exit protocol. This application creates a single document per component. An in-place second startup would require a separate lifetime design.

### Prove the link and the routes

Recompute the actual UI dependency graph and compare it with the map. Remove the original `libc` from `target.mk`, and remove its `used_apis` entry only after the target no longer needs the headers. Replace the stage’s unconditional slab route with a route limited to the remaining worker consumers in `policy.js`. The generic parent ROM route can still supply `libc.lib.so`. Simply deleting the special route could silently load the regular library.

For a conclusive trial, give the isolated UI an explicit list of required ROM labels and withhold both libc labels and unneeded plugins. Keep required worker ROMs available to that separate child. A denied lookup during startup identifies an unresolved dependency even if a fallback makes the first paint appear correct. Inspect all retained prebuilt objects for required symbols and the map for copied-in libc archives. A static library can hide its provenance from `DT_NEEDED`.

**Accept H** only when the UI runs under those routes, the ELF and link map explain every retained library and helper, and the workload checks pass. A shared mathematical library with no libc dependency is compatible with this goal. The worker continuing to use its own slab libc is expected.

## 12. Reproduce the evidence and decide whether to merge

The lab checkout contains this ticket under `ttmp/2026/12/20/GENODE-062--removing-libc-from-blink-on-genode`. The prepared Genode source tree in the tested lab is `/home/manuel/code/others/sculpt-lab/source`. The repository pins source code but omits the prepared depot, toolchain, disk and generated Chromium objects. Only the offline replay below needs no such inputs.

### Offline checks

From the ticket directory, run the following commands. They read committed measurements and the neighboring ticket’s two startup JSON files. No compilation or guest is involved.

```sh
/usr/bin/python3 scripts/03-replay.py
/usr/bin/python3 scripts/03-replay.py | \
  diff -u sources/replay.txt -
```

With the original GENODE-060 disk present, `/usr/bin/python3 scripts/01-dependencies.py` repeats the extraction. Its boot offsets are guarded by the exact image hash. Use GNU readelf, `sgdisk`, `debugfs` and Python 3.11 or newer. Expect temporary ticket-local ELF copies while it runs. For a different image, first inspect the actual module table and labels. The script is deliberately tied to the original evidence.

For the host pack comparison, start in this ticket and save its absolute path as shown. The test uses the prepared tree’s own GRIT reader.

```sh
ticket=$(pwd -P)
cd /home/manuel/code/others/sculpt-lab/source
/usr/bin/python3 -B "$ticket/scripts/04-rom-data.py"
```

### Native smoke test

From the prepared source root, use a tmux session for the lab runs. Set `ticket` as above and `peer` to the neighboring GENODE-061 directory. The build creates a private temporary depot and uses the installed base, shared-object and Timer APIs. `--retain` keeps one local binary for the guest. The guest harness requires the prepared Tasks package tools, KVM, the retained image and exclusive access to the lab guest slot. Use a fresh series name.

```sh
peer=$(realpath "$ticket"/../GENODE-061--*)
bash "$ticket/scripts/02-probe.sh" --retain
python3 -B "$peer/scripts/02-run.py" \
  --series native_repeat --native-control \
  "$ticket/sources/local/native62" A1
```

Check `ld.lib.so` is the only needed library, the final `NATIVE62 stage=callback` marker is present and the parent names `native62` in `tasks_ui`. Compare the role and mapping sizes. The tested binary digest matches the recorded deployment. A clean rebuild produced a different file digest. The cause is unresolved. Use the new run’s digest to identify its own binary, then compare the loader dependencies and behavior. Do not claim byte-identical builds.

### Release checks for each dependency

- **Control the comparison.** Record the source revision, exact build flags, linker layout, executable and pack digests, template, application package, viewport, CPU count and selected routes. Vary one dependency per pair. The program, ICU data and resource packs must come from the same build.
- **Check rendering and behavior.** Keep a minimal document with a script context, formatted text, a grid and the normal Tasks flow. Compare cropped reference pixels at the same stage for each case. Exercise input, Unicode, focus, copy and paste, resize, zoom and restore. Show a worker-driven update and a subsequent timer-driven update. A scripted page and a script-free failure case are different workloads.
- **Check ownership.** Compare UI and worker PD RAM and capabilities separately at entry, constructor completion, first paint, idle and after a row update. Include mapped versus backed page counts, thread requests and peak stack use when available. Test close and relaunch, a missing resource, allocation denial and a reply racing closure. Keep the existing clipboard and Report size checks.
- **Check attribution.** Look at the new graph, map and actually requested ROM labels. A dependency may cease to be used before its import disappears. Conversely a name can disappear when its code is statically linked. Keep a short ledger for each remaining name with caller, provider, replacement and test.
- **Check the other roles.** Boot Atlas as the shell as well as the changed application, and test the distinct service worker. If a change touches a shared GN file or depot API, check the separate browser and standalone V8 builds against their previous configuration. No browser functionality is being traded for a smaller local window.

A failed slice should be reversible by restoring its previous source selection and matching package artifacts. Keep one implementation of each migrated operation. Roll back the individual change instead of keeping a hidden fallback to the old service.

## 13. Later

- **Whole-browser conversion.** Navigation, network services and certificate processing require their own browser workload and design.
- **Standalone workers and the manager.** Their memory and I/O contracts are independent. Preserve their working libc routes during the UI port.
- **Other kernels and architectures.** Revalidate stack layout, virtual address policy, timing and code-memory behavior before transferring the base-hw x86-64 results.
- **Stack tuning and a specific RAM budget.** Measure the same renderer with each dependency removed before setting a memory target. The 412 KiB control is not a renderer estimate.
- **Live resource replacement and in-process restart.** The current design keeps resources immutable for one component lifetime. Reloading would need ownership and shutdown rules for every retained reference.
