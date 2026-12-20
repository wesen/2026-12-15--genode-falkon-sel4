---
Title: Where the first Blink window spends RAM and how to reduce it
Ticket: GENODE-061
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/base/src/lib/base/thread.cc
      Note: Initial stack growth and explicit thread backing
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/base/src/lib/ldso/include/file.h
      Note: Mapping ROM segments and allocating private writable dataspaces
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/10-libc.py
      Note: Three guest measurements from the instrumented libc
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/14-variant.py
      Note: Per-dependency and renderer build experiments
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/16-ledger.py
      Note: Displayed child charges and matched text controls
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/19-entry.py
      Note: Replay the native and Blink comparison
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/startup/difference.txt
      Note: Observed and modeled difference at component entry
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/startup/entry.json
      Note: Original per-stage guest observations
ExternalSources: []
Summary: Distinguish the cost of launching a process from starting Blink, executing a script and displaying a tile.
LastUpdated: 2026-12-20T16:03:44.378049-05:00
WhatFor: Quantify private startup costs and isolate changes in the renderer, C library and guest GUI.
WhenToUse: Before changing thread defaults, compiler flags, static resources or the Blink raster.
---

# Where the first Blink window spends RAM and how to reduce it

## What does it cost to start a process?

A native Genode component that opens five ROMs and handles a timer used **412 KiB**. The Blink process already used **6,428 KiB** on entering its libc component, before libc initialized its services. A comparison of their private writable program and library segments accounts for **5,760 KiB of that 6,016 KiB difference**. The executable format and the loader’s policy therefore deserve attention even if the application contains very little JavaScript.

A different question is how much RAM it takes to display a window. The child with 66 bytes of HTML and one constant JavaScript expression used **21,804 KiB** after display. The complete Tasks application used **40,676 KiB** after adding a task in this trial. Neither figure includes the separate JavaScript service that owns the task model. Replacing libc initialization alone cannot close the gap to 10 MiB.

**Experiment status.** The following measurements come from booted guests using the deployed renderer, a private instrumented libc, a reduced font list and a separate native control. Individual Chromium translation units compiled, and a host test verified copying and damage tracking for the new painting code. The full Chromium build was paused before linking the new renderer. Sections on those changes describe the experiments to run and make no claim of guest savings.

[The first study](01-how-close-can-an-independent-blink-window-get-to-10-mib.md) separates applications, workers and surfaces. [The second](02-how-memory-grows-with-html-css-and-simultaneous-genode-views.md) measures document complexity and concurrent views. This chapter follows the cost of a single client from the first loader allocations to the displayed tile.

### Scope of the measurement

The supported workload is a local packaged HTML application on the x86-64 Genode base-hw desktop, under QEMU with KVM and two virtual CPUs. All launches start from GENODE-060’s `mem62.img`. The source revision in the wesen fork is `e9d3b36147b8a225de9b015bdb1a540d7165bd02`. For each test the harness creates an overlay or a private copy populated with explicitly named files. The service and the UI run in different protection domains. A protection domain, abbreviated PD, has its own address space, capabilities and RAM account. Each capability authorizes operations on an object. A ROM session supplies a read-only memory object such as an executable or document.

Three details matter when reading the numbers.

- Fleet calls the UI `tasks_ui`, even when the HTML contains a blank page. The name comes from the application package ID. The package’s separate `tasks` worker is excluded.
- The graphical child starts at 800 × 768. Atlas gives it a 952 × 1023 tile. Most tables refer to the latter size. Measurements at the first paint refer to the former.
- RAM is in bytes or binary multiples. One MiB is 1,048,576 bytes. The guest records allocations and charges to an account. These measurements cannot identify the resident set of the host QEMU process or count the cache lines accessed by the CPU.

```text
Fleet supervisor
  |
  +-- tasks       js_service      V8 worker, task model
  |                  ^
  |                  | calls and state notifications
  +-- tasks_ui    blink_window    one guest PD measured here
                     |
                     +-- application code and private writable pages
                     +-- Blink document, V8 isolate, native allocations
                     +-- private pixels  -->  Gui session framebuffer
                                                   |
                                          window manager and display
```

The reported total covers the child’s PD. The GUI service also needs a surface. Client quota transferred to a session can decrease the child’s available quota without an equivalent increase in its own `used` counter. An optimization can move cost between the two. Retain the whole parent report when measuring a change.

## From the loader to the first application call

The executable in the retained image is 135,448,016 bytes long. Reading its size gives little information about the additional cost of a second instance. To find that cost, start with the loadable program headers. Genode’s dynamic linker in `repos/base/src/lib/ldso/include/file.h` distinguishes two paths.

1. `load_segment_rx` attaches the executable ROM at the prescribed virtual address. Multiple children can map the same immutable object.
2. `load_segment_rw` allocates a RAM dataspace. A dataspace is a memory object that a component can attach to its region map. This private copy holds writable program data, locations to update during relocation and zero-initialized globals.

The [original image survey](../sources/image.txt) gives 5,910,528 bytes of page-rounded writable extents for seven objects, or **5.637 MiB**. That includes 4,771,840 bytes for the main program. The measurement at entry includes further costs such as the loader, the entrypoint stack and bookkeeping. Subtracting those seven extents from the entry reading leaves 671,744 bytes. This difference is an accounting remainder. It cannot be assigned entirely to the loader.

`scripts/10-libc.py` inserts three calls in the private copy of `src/lib/libc/component.cc` from the cproc libc source archive. At each point the code queries the PD, then prints independent allocator counters. The implementation follows this sequence.

```text
Component::construct(env)
    record(loaded)
    initialize allocation, dynamic linking and sysctl support
    construct Libc::Kernel
    record(libc)
    run static constructors under Libc::with_libc
    record(ctors)
    call Libc::Component::construct in blink_window
```

The central API is `env.pd().stats()`. Its `ram.used.value` field gives the guest charge in bytes. Its `caps.used.value` field counts capabilities charged to the PD. The probes execute on the calling thread. The RAM reading and individual allocation counters are separate observations. A background thread can make progress between them.

| Control | Enter libc, KiB | After libc kernel, KiB | After constructors, KiB | Displayed UI, KiB |
|---|---:|---:|---:|---:|
| Empty body and one expression | 6,428 | 6,948 | 7,072 | 21,804 |
| One line of text | 6,428 | 6,948 | 7,072 | 22,564 |
| Grid of 1,024 cells | 6,428 | 6,960 | 7,076 | 30,880 |
| Color app after one update | 6,428 | 6,948 | 7,072 | 21,804 |
| Full Tasks after one update | 6,428 | 6,960 | 7,076 | 40,676 |

Each row represents one guest launch. These are the `entry` and `entryapp` runs in [the captured data](../sources/startup/). The grid and Tasks share the same constructor reading in this sample. This does not show that their documents caused a higher constructor cost. Neither HTML file has been read at this point. The early spread was only 4 KiB after constructors.

For the empty case, the subtraction is especially useful. Initializing the libc kernel added 520 KiB. Constructors added 124 KiB. From the last constructor to the displayed tile, the child grew by **14,732 KiB net** to reach 21,804 KiB. The corresponding Tasks growth was **33,600 KiB**. The 520 KiB increase occurred while the new malloc counters still read zero. After constructors, the malloc heap reported 32 KiB of backing and only 174 bytes of counted live object sizes. These figures show why looking at `malloc` alone misses most of the early charge. The kernel setup here is an initialization phase in the Genode C library. It runs after the base-hw kernel has booted.

### What libc does for this binary

This program runs on the base-hw kernel. Its libc implements interfaces in the guest, including code for files, clocks, synchronization, anonymous page mappings and the transition between application and kernel stacks. Replacing an allocation path changes only the calls on that path.

The deployed executable has 532 distinct undefined dynamic names in `nm -D`. The slab libc in the image exports 251 of them, of which 42 begin with `pthread_`. The [symbol inventory](../sources/loader.txt) is a set intersection. A name can be resolved by another library, be weak or never execute. Transitive imports of other libraries need a separate audit.

Consider a request for thread stack space. The Chromium port in `base/threading/platform_thread_linux_base.cc` returns `(1 << 20) - 4 * 4096` for a default thread. `platform_thread_posix.cc::CreateThread` passes this nonzero value to `pthread_attr_setstacksize`. The Genode implementation in `src/lib/libc/pthread.cc` allows at most the virtual stack size minus four pages. The port selected the maximum. In `repos/base/src/lib/base/thread.cc`, `Thread::_alloc_stack` rounds the request to a page, allocates the dataspace and attaches it. A thread that touches very few bytes still owns this backing store.

The empty UI issued two 1,032,192-byte requests. Tasks issued four during the observation period. Two concurrent requests correspond to 1.969 MiB, and four to 3.938 MiB. A log of creation events alone cannot prove simultaneity. The diagnostic libc also maintains the requested sizes of live pthread objects, adding at construction and subtracting at destruction. The existing main entrypoint is outside this counter.

One test of this policy is to return zero from Chromium's default size function. That leaves the default in the Genode pthread attributes intact. The standard `Libc::Component::stack_size()` here is `32 * 1024 * sizeof(long)`, or 256 KiB on x86-64. Explicit stack requests remain unchanged. The expected change per continuing default thread is 752 KiB. It requires no replacement for pthreads. Even a successful desktop run cannot establish the maximum stack depth for every future script, typeface or codec.

## A control without libc

The [GENODE-062 migration study](../../GENODE-062--removing-libc-from-blink-on-genode/design-doc/01-how-to-run-blink-on-genode-primitives-without-libc.md) supplies a small application linked against Genode base. Its only dynamic dependency is `ld.lib.so`. It exercises a subset of the work that the Blink host performs. This distinction is essential for interpreting the result.

Atlas and the Fleet applications normally start from the same `blink_window` executable. Replacing that executable globally would also replace the window manager. The experiment added a ROM named `native62` to the Fleet package in a disposable disk. The experiment changed the Fleet ROM declaration and the manager’s choice of UI executable. The Tasks worker and Atlas remained intact.

The control uses `Genode::Attached_rom_dataspace` to attach five resources. A `Timer::Connection` delivers a signal to a `Genode::Signal_handler` registered on the component entrypoint. The handler reads the role, reports the five mapping sizes and samples the PD. The application opens no display surface and runs no JavaScript.

| Control observation | Used KiB | Capabilities |
|---|---:|---:|
| Component entry | 412 | 13 |
| Static constructors complete | 412 | 13 |
| ROMs attached and signal installed | 412 | 17 |
| Timer callback | 412 | 16 |
| Fleet parent after the callback | 412 | 16 |

The five mappings span 11,325,440 bytes in this run. The child’s reported private RAM did not grow by that amount. It attached ROM objects provided by other components. It read the role and checked the other mapping sizes. Neither parsing the documents nor using the fonts and ICU data was part of this control. The mapping for the six-byte role was 4,096 bytes long. Resource users must know the logical length of binary data independently of the attachment size.

Subtracting 412 KiB from the full Tasks result would remove nearly the entire application, including its graphics. It would be an invalid estimate of the cost of libc. The observed 520–532 KiB increase across the libc kernel setup is a useful bound on that particular phase’s net growth in these trials.

### Reconciling the two entry samples

An ELF file uses a program header to describe each loadable segment. ELF stands for Executable and Linkable Format. The header gives the number of bytes in the file and the length in memory. The second length includes storage for globals that start at zero. The [baseline survey](../sources/image.txt) and [diagnostic libc header](../sources/startup/probe-libc.txt) give the two relevant sets of sizes. In particular, the instrumentation changed libc’s writable length from `0x5d2a8` to `0x5d408`. Both round up to 376 KiB at the guest page size.

The two trials supplied the same Tasks package and selected a different UI executable. The loader is present on both sides. Leave it outside both segment sums so that differences in its own costs remain unassigned. Sum the page-rounded writable memory lengths for the files that each program brings into the address space.

| Quantity | Blink with diagnostic libc, KiB | Native control, KiB |
|---|---:|---:|
| Main executable | 4,660 | 12 |
| libc and VFS | 460 | 0 |
| NSS | 312 | 0 |
| Standard C++ library | 296 | 0 |
| Expat and libm | 44 | 0 |
| **Modeled writable span** | **5,772** | **12** |
| **Measured PD at entry** | **6,428** | **412** |
| Difference within each column | 656 | 400 |

The difference between the two measured values is 6,016 KiB. The difference between the two segment estimates is 5,760 KiB. The ratio is **95.74%**. This comparison concerns entry only. It combines static program headers with the loader implementation and the observed charges. It does not measure individual RAM allocations directly. Nor does it imply that all the writable bytes can safely be made read-only.

There is a useful reason to leave **256 KiB** unexplained. The default size requested by the libc component is also 256 KiB, but the loader in `repos/base/src/lib/ldso/main.cc` calls `Thread::stack_size` on an existing thread. In `repos/base/src/lib/base/thread.cc`, `Stack::size` allocates the page-rounded shortfall, if any. A requested size does not identify the increase. Loader metadata and the initial stack allocations need direct measurements to separate them.

[The replay](../scripts/19-entry.py) checks the package identity, image and test binaries and recomputes [the comparison](../sources/startup/difference.txt). The simplest alternative would have been to compare executable file lengths. File lengths include shared code and omit zero-filled storage, both material errors in this experiment.

## How to measure inside the renderer

A sample after the tile appears measures the displayed client’s total charge. Subtracting late observations for two documents answers how the content changes the charge. Both observations already include the rendering engine. To measure that earlier cost, `scripts/phases.py` inserts the following observations in a private copy of the real implementation. The calls below show the intended measurement locations. Only the three libc stages and the original first-frame and resize reports are available in this edition.

The main program sets up its native services in `repos/gems/experiments/blink/src/app/blink_window/main.cc`. It then calls the Blink embedder in `repos/gems/experiments/blink/renderer/document.cc`. At that boundary the process has a GUI connection, a surface and a buffer containing the HTML source. It still has to create the page that will consume the source.

```text
Libc::Component::construct
  Table_pages::instance, init_chromium_pool
  Window construction, GUI, raster, application channels, HTML read
  blink_start
    StartPlatform
      ICU, base::ThreadPoolInstance, Mojo, scheduler, resource packs
      blink::Initialize
        Platform::InitializeMainThread
        InitializeCommon
          initialize Blink core, set up the isolate holder
          register interfaces, memory observers and ArrayBuffer allocation
        V8Initializer::InitializeMainThread
          V8PerIsolateData::Initialize, InitializeV8Common
    InstallPage
      agent group, Page, LocalFrame, initial document, modules
      SharedBuffer, ForceSynchronousDocumentInstall
      main-world context callback when a script runs
  blink_paint
    lifecycle update, paint record, Skia playback, row publication
  resize and repaint under Atlas
```

An isolate is the V8 runtime instance with its own heap. The main-world context is the JavaScript global environment for the page. They are created at different points. The planned measurements in Chromium’s own `third_party/blink/renderer/controller/blink_initializer.cc` and `third_party/blink/renderer/bindings/core/v8/v8_initializer.cc` separate creation of the isolate from later installation of the HTML. The successful empty control executes `<script>0</script>`. The original embedder requires a valid context after installation. Removing the expression alone caused the original renderer to reject the document. The proposed `--static` build disables page script and checks that the binding remains empty. It is a control for measuring context cost and cannot run the interactive Tasks UI.

### Counter ownership

| Counter | Owner and interpretation |
|---|---|
| `PD61 used` | Total RAM charged to the guest PD at this call |
| `LIB61 heap` | Net bytes in dataspaces acquired by the malloc heap |
| `LIB61 objects` | Live allocation sizes including alignment and metadata room |
| `LIB61 chunks` | The same allocations after rounding small objects to slab classes |
| `LIB61 anon` | Live managed anonymous mappings in libc’s registry |
| `LIB61 stacks` | Requests of surviving pthread objects, excluding the initial thread |
| `PA backing_kib` | Backing units held by the native PartitionAlloc pool |
| `CODE_BACKED` and `DATA59 backed` | Attached RAM in the native V8 code and optional data windows |
| `RASTER61 bytes` | Requested bytes of the private raster, rounded to whole pages in the analysis |
| `JSHEAP used` | Bytes V8 reports occupied in the JavaScript heap |

Two traps are easy to avoid. First, `objects` and `chunks` describe memory already contained in `heap`. Second, JavaScript heap pages are acquired through other allocation paths shown in this table. Adding V8’s live count to those paths would count the same storage again. The anonymous count from the linker wrapper is also a cross-check. It overlaps the managed mappings in libc.

For a completed diagnostic trace, `scripts/16-ledger.py --profile` computes the following residual in bytes. It includes loading, other native allocations and anything the probes did not assign. Treat an increase in this number as a reason to inspect another owner.

```text
accounted = malloc_backing + managed_anonymous + live_pthread_requests
          + native_partition_backing + native_code + native_data
          + round_to_guest_page(private_raster)
rest = pd_used - accounted
```

The analysis also saves an independent observation from Fleet twelve seconds after the corresponding readiness event, matching GENODE-060. When an instrumented renderer supplies idle samples, a serial offset associates the report with the last completed sample already printed. A component can allocate between the two readings. The analysis preserves the difference.

## Which changes can reduce the charge?

### Remove one dependency at a time

Network Security Services (NSS) is one of the linked libraries. A dynamic library can load even if the UI never appears to call one of its functions. The loader follows each module’s list of required libraries, recorded in ELF as `DT_NEEDED`. The complete set reached by following those lists is the dependency closure. The [GENODE-062 audit](../../GENODE-062--removing-libc-from-blink-on-genode/sources/dependencies.txt) finds 251 libc name matches directly in the program and another 73 only in its dependencies. Deleting the program’s direct reference to libc leaves it reachable through Expat, libm, NSS and the C++ standard library.

The proposed first experiment changes only the local document target’s `src/app/blink_window/target.mk`. The audit found no surviving component in this closure with a dynamic import matching an NSS export. Removing `nss3` from the link could remove a 312 KiB writable segment and 34 libc names unique to that library. Static inspection cannot rule out a dynamic lookup or an initialization side effect. The network browser stays unchanged.

1. Build the ordinary local target and package it with its matching ICU data and resource packs. Boot Tasks, add a task and preserve both screenshots, the worker reply and the child charges.
2. Run `python3 -B "$S/14-variant.py" nonss61 --no-nss` on the same objects. Verify the new `DT_NEEDED` list and follow the remaining dependencies. A successful link establishes only that the link completed.
3. Boot the variant, check that Atlas and the Tasks tile both draw, and repeat the same interaction. Compare the exact client interior pixels and the recorded worker reply. Keep the loaded and displayed deltas separate. To measure entry in both trials, supply the same diagnostic libc to both.
4. For the next dependency, take one resource at a time from the ROM session already granted to the component. Start with the role label. For binary files, preserve the logical length independently of the mapped extent. Verify parser output before removing the original file access.

This order keeps the local application testable between changes. Replacing the process entrypoint first would remove the initialization still required by the existing libraries. [The migration guide](../../GENODE-062--removing-libc-from-blink-on-genode/design-doc/01-how-to-run-blink-on-genode-primitives-without-libc.md) gives the remaining interfaces and checks.

### VFS and fonts

The virtual file system (VFS) exposes nine font files to this UI. `fonts.conf` selects the Vera families for the generic defaults in this configuration. Removing Inter, Lato and DejaVu entries from only the application’s `notes.config` leaves Vera Sans and Vera Mono. This changes which resources can be opened. It does not change the executable.

| Content in the 952 × 1023 tile | Original KiB | Two fonts KiB | Saved KiB |
|---|---:|---:|---:|
| Empty body | 21,804 | 21,796 | 8 |
| One line of text | 22,564 | 21,956 | 608 |
| 1,024 cells | 30,880 | 30,276 | 604 |

The RGB digests of the tile interior matched for each pair. The test compares columns 970 through 1909 and rows 56 through 1069 of the 1920 × 1080 desktop. This crop excludes the window frame and pointer. Each result comes from one boot with each configuration. The earlier [static workload](../sources/static.json) and the [diagnostic libc trial](../sources/startup/entry.json) also matched in both pixels and late UI charge. The font result depends on the actual glyphs and requested families. Removing fonts globally could change language coverage and the typography of real applications. The simpler change is a per-application resource list for documents whose coverage is known.

### Read-only tables

The executable’s `.data.rel.ro` section is 2,965,832 bytes long. It contains addresses, some of which the dynamic loader must write. There are 723 full 4 KiB pages wholly inside this section. The relocation ranges inspected by `scripts/11-elf.sh` intersect 176 of them. The remaining 547 pages span 2,240,512 bytes. This count describes the deployed layout. It does not establish that every byte without a relocation is safe to share.

The simplest option is to leave the entire section in the writable segment. That incurs one copy per application. The proposed linker experiment places compiler-designated local pointer sections in the existing read-only segment of the fixed-address executable. The intent is to leave `.root_cap`, relocated pointers and other mutable data writable. The driver checks for dynamic text relocations and inspects the segment mapping after linking. The full link and runtime comparison are pending. The two-pointer test in `scripts/13-layout.sh` confirms this cross-linker supports the required placement directive.

### Pixel storage

The private raster allows the client to compare a newly painted row with the GUI buffer before copying. Its size grows with the canvas. The 952 × 1023 client requests 3,895,584 bytes for four-byte pixels. Rounding to 4 KiB charges 3,899,392 bytes. Painting directly into the GUI surface eliminates the private allocation but loses the previous row needed for the change test.

The experimental branch [genode-061-startup](https://github.com/wesen/genode-sculpt/tree/genode-061-startup/repos/gems/experiments/blink) introduces `Blink_raster`. It describes a buffer, its byte stride, its byte capacity and a callback that consumes the painted rows. Atlas can still supply its complete display with no consumer. For an application the host can set the top-level `raster_rows` attribute in `notes.config` to bound the temporary storage. With no limit it retains the existing height.

```text
update animation and lifecycle once
record = frame_view.GetPaintRecord()
available_rows = min(height, capacity / stride)
for each full or partial group of available_rows
    wrap the same scratch pixels as a Skia surface
    translate the document by minus the first row
    replay record onto this surface
    compare valid rows with the destination at the full GUI stride
    copy changed rows and append their indices to the damage range
refresh the final range once
```

The callback receives the first document row and a count. Its first source row is always at the start of the buffer. The next iteration can overwrite the same bytes. The caller must consume them synchronously. When the client shrinks, the GUI buffer can retain a larger stride. Using the visible width as a destination stride would address the wrong row after a restore.

The implementation reuses `Blink_window::copy_changes` and adds `Damage::append`. Tests in `scripts/15-damage.cc` compared complete and segmented copies in 7,232 cases. These include all change patterns up to eight rows, a shortened final band, padded rows and the measured window dimensions. The host test checks the merging and copying of known pixels. A separate rendering test is required because replaying one record into a clipped surface can change drawing behavior. Repeated playback can also take longer than a single large draw.

### Native memory and thread policy

The existing interface `gin::PageAllocator` owns V8’s requests for pages. GENODE-059 already implemented a native data window and a separate code window. Reusing those paths changes which requests require libc’s managed anonymous mappings. It leaves the ordinary allocator and file interfaces in place. The planned isolated tests compare the same workload with one change at a time before combining candidates. The detailed dependency-by-dependency approach belongs in GENODE-062.

## Reproduction

Read the commands as operating from the prepared Genode source checkout. The variable `S` names this ticket’s absolute `scripts` directory. Keep builds and guest runs in tmux. Use a single guest at a time because the harness owns the Fleet console and operator endpoints. The builds depend on the pinned cproc source archive, Genode toolchain, Chromium preparation from GENODE-016 and the retained desktop disk from GENODE-060. A fresh source clone alone lacks these inputs.

### Inspect the evidence without a build

```sh
python3 -B "$S/19-entry.py"
python3 -B "$S/16-ledger.py"
python3 -B "$S/12-samples.py" entry entryapp vera
python3 -B "$S/08-growth.py"
```

The first command compares both entry observations using the committed GENODE-062 evidence. The second checks the hashes and reports for the initial controls. The third reads individual launch records. The fourth verifies the original multi-window curves. To reproduce the loader and import survey on the retained image, run `bash "$S/11-elf.sh"` and compare stdout with [loader.txt](../sources/loader.txt).

### Build and run the controls

```sh
python3 -B "$S/10-libc.py"
python3 -B "$S/02-run.py" --series entry --probe-libc --static empty plain grid
python3 -B "$S/02-run.py" --series entryapp --probe-libc A1 D1
python3 -B "$S/02-run.py" --series vera --vera --static empty plain grid
python3 -B "$S/12-samples.py" --collect entry entryapp vera
```

Use fresh series names if these folders already exist. Keep the original `entry`, `entryapp` and `vera` files for the published replay. A1 selects the ordinary Tasks view. D1 replaces the view with the small color application that still calls the worker. For the base-only test, first follow GENODE-062 to build `native62`, then supply the resulting program path with `--series nativea --native-control /path/to/native62 A1`. GENODE-062 records the observed program hash and the resource mapping lengths. To inspect a fresh diagnostic libc, run the commands below and compare the two loadable segments and both required libraries against [the recorded header](../sources/startup/probe-libc.txt).

```sh
so="$S/../sources/local/probe_libc/worker_libc.lib.so"
sha256sum < "$so" | cut -d' ' -f1
readelf -ldW "$so" | grep -E '^(  LOAD |.*NEEDED)'
```

The replay checks the recorded binary’s digest. A new build can differ in its binary representation. Compare the new digest with the one stored in the new series before interpreting its results.

### Rebuild the renderer

The following sequence is the plan for a **new** build. The compile step remains incomplete in this study. Use `prepare` only for a new worktree. An existing suspended Ninja must finish or be stopped before another process writes to its output directory. Run one link at a time. The paths below assume the prepared Genode tools and the Blink build virtual environment are on the command search path.

```sh
bash "$S/09-build.sh" prepare
bash "$S/09-build.sh" compile
bash "$S/09-build.sh" link stock61
python3 -B "$S/14-variant.py" trace61 --inside
python3 -B "$S/02-run.py" --series phases --window trace61 --probe-libc --static empty
python3 -B "$S/12-samples.py" --collect phases
python3 -B "$S/16-ledger.py" --profile phases
```

The build driver creates a detached worktree at the tested revision. It reuses GENODE-060’s GN preparation and distcc setup, including a comparison of one object compiled locally and on uu. `scripts/17-link.sh` gives the remote jobs fixed slots across the four SSH connections. An interrupted compilation can repeat the compile step against the same tree. The link driver recreates the GENODE-056 table layout from the original Genode linker script and checks its SHA-256.

`14-variant.py` reads the actual translation-unit commands from Ninja. It replaces selected objects in a private thin archive, compiles the UI host with the same baseline options and links the application. Preserve the corresponding resource packs because the generated IDs can differ between builds. The driver restores edited source bytes in the build worktree after the link.

## Later

- Build a representative workload for stack high-water measurements before making smaller default threads a browser policy.
- Measure language coverage before narrowing the resource set of any general-purpose UI.
- Test complete browsing, network traffic and persistent user profiles separately from the trusted local HTML application.
