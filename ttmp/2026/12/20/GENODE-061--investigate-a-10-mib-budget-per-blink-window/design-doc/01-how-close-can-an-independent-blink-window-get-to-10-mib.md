---
Title: How close can an independent Blink window get to 10 MiB
Ticket: GENODE-061
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/src/app/blink_window/main.cc
      Note: Buffer allocation, presentation and growth policy
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/workspace/studio/fleet/policy.js
      Note: Child resource assignments and slab route
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/02-run.py
      Note: Controlled Tasks, document and geometry trials
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/04-budget.py
      Note: Recalculate memory deltas and check screenshots
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/budget.txt
      Note: Verified per-run calculations
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/image.txt
      Note: ELF headers and deployed file identities
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/trials.json
      Note: Ten guest runs with parent resource reports and serial evidence
ExternalSources: []
Summary: Ten KVM boots separate document cost, private RAM and retained GUI quota in a visible Blink view.
LastUpdated: 2026-12-20T14:19:48.800275435-05:00
WhatFor: Assess a 10 MiB target for the graphical protection domain of one Fleet app.
WhenToUse: Before changing the Studio client, Blink backing or window geometry policy.
---

# Can an independent Blink window fit in 10 MiB?

## 1. The question and the result

**None of the measured windows fit in 10 MiB.** The unit under study is the graphical process's Genode protection domain (PD), which has its own address space and RAM account. The amount charged is the amount the PD reports as used. The app's database worker has a separate account.

Open Tasks on the Atlas desktop, wait for the list to appear, then ask the worker to add **First light** through the operator interface. In this experiment the independent process drawing that single item consumed **39.85 MiB** on average. The worker that stored it used **5.75 MiB** in its own protection domain. A document that only changed background color when the same row appeared still cost **21.29 MiB**. A run counts only when the worker returns the new count and the client changes its output.

The first practical opportunity is the common Studio client. Replacing the task list with one React heading saved **0.53 MiB**. Replacing the entire client with a diagnostic document that drew the task title saved **17.81 MiB** relative to stock. The diagnostic document cannot edit or undo. This saving measures several changes together. It cannot establish the cost of any one library.

The next opportunity is the lifetime of pixel storage. After zoom and restore, the stock view still used 2.54 MiB more and its PD quota remained 3.83 MiB lower.

**Recommendation.** Preserve independent workers and the current process boundary during the next experiment. First recover the charge retained after reducing a window. In parallel with that analysis, measure the cost of adding the Studio client back to a small document one layer at a time. To reach 10 MiB in one process we will also have to change how the renderer, loader or graphics buffers consume memory. A separate goal, adding a view to a shared renderer for 10 MiB, permits a different architecture. It requires an explicit change to fault containment and trust.

### The supported experiment

This study concerns the local, trusted Tasks package on the source-built, Qt-free x86-64 Genode base-hw desktop in the retained GENODE-060 `mem62.img`. It uses QEMU/KVM with two virtual CPUs, 12,288 MiB of guest RAM, a memfd memory backend and a 1920 × 1080 display. It exercises one Tasks worker, one UI process, an initially empty list, one successful addition, a visible tile, and a separate zoom and restore sequence. Sketch and Atlas remain running. All HTML is local. No external website, remote model or real user data participates.

Use **10 MiB = 10,485,760 bytes** as the working target. A decimal 10 MB would be 485,760 bytes smaller. The primary metric is the nested init report's `ram.used` in `tasks_ui` after the data changes and the tile repaints. The 10 MiB goal is an engineering target. A benchmark pass requires the stock functions to work, so only the full UI is a candidate for acceptance here. The controls identify costs.

Keep four questions separate.

- **Per-view charge.** How many guest RAM bytes does the view's protection domain account for?
- **App charge.** What do its view and its independent worker account for together?
- **Desktop change.** How much additional guest memory is used by the system, including the GUI server and manager, when an app opens? This requires an outer measurement.
- **Live contents.** How many bytes hold JS objects, current pixels or recently accessed pages? Each needs a different probe.

The study answers the first two for this workload. It contains no measurement of host resident memory, a long interactive session, arbitrary websites, other CPU architectures or a worst-case peak.

## 2. Follow one task from storage to pixels

A **protection domain** (PD) is the Genode resource and address-space boundary we observe here. A **capability** is a handle that authorizes use of an object. A **dataspace** represents memory that a component can attach to a region of its address space. A component can map memory supplied by another component. Counting mappings alone cannot identify who paid for the RAM. The ROM service gives clients read-only access to data such as program images.

Blink turns HTML and CSS into a document tree, computes its layout and paints pixels. V8 executes JavaScript. A V8 **isolate** holds the engine state and managed heap for a running JavaScript environment. The native bridge connects document code to the Genode services available to that process.

Fleet is the part of this desktop that starts applications and wires together their services. Studio supplies the package format and the shared client for many graphical applications. Atlas is the desktop shell that decides where windows go. Each Tasks launch creates a separate V8 service and a Blink window. Blink also uses V8 internally to execute document scripts. That second execution environment is why the UI incurs engine costs even though the worker runs the application logic.

```text
Host experiment
  deploy.exchange() over QEMU operator socket
               |
               v
  Fleet manager and nested init --------> resource report
      |                       |
      | tasks                 | tasks_ui
      v                       v
  js_service              blink_window
  V8 service              Blink, V8, document
  SQLite database         local Studio client
      ^                       |
      +--- Report "call" -----+
            state, watch      |
                              v
                     private paint surface
                              |
                     compare and copy rows
                              |
                              v
                     GUI session framebuffer
                              |
                     window manager + display
```

### Creation and routing

Source paths beginning with `blink/`, `workspace/`, `services/` or `desktop_shell/` start at `repos/gems/experiments/`. Studio source names in this section are relative to `workspace/studio/`. Ticket scripts and evidence paths start at the ticket directory.

Start in `repos/gems/experiments/workspace/studio/fleet/policy.js`. In `graph(entries)`, the component helper constructs the start records. For a windowed package it creates `tasks` with binary `js_service` and `tasks_ui` with binary `blink_window`. The latter receives a GUI session and a Report session labelled `call` routed to the worker. The current library route selects `worker_libc.lib.so` for both children. The old experiment of changing UI libc to the slab implementation is already incorporated.

The app's view source travels inside the package built by `build.mjs`. For Tasks, the main client document comes from `/depot/lab/raw/fleet/local/index.html`. Some other packages, including Relay and Desktop Notes, select dedicated HTML ROMs in the policy. The magnitude of the Studio saving in this guide cannot be assigned to those other clients.

### Mutation, notification and snapshot

1. `deploy.py::build_package` runs the local builder. `exchange(path, command)` sends one JSON command and returns a response and a byte count. The experiment installs and starts the package, then checks `inspect`.
2. The host sends `{"op":"call","id":"tasks","method":"add","args":"First light"}`. In `apps/tasks/service.ts`, public `methods.add(title)` passes an object to `actions.add`, inserts the validated title through the SQL API and returns the count. The public method takes a string even though the internal action takes an object.
3. The worker increments the generation and signals change. `Channel::Watch` in `repos/gems/experiments/services/include/channel.h` subscribes on a second Report session and re-arms before calling `Window::changed_generation`. A change says to fetch state. It carries no task list.
4. Document code receives `genode.onstate("changed", text)`. It requests a read through `genode.request`. In `fleet/worker.js`, `view(r)` returns an independent snapshot including the instance, generation, package view, CSS and `service.snapshot()`. The underlying query orders tasks by completion status, then by descending ID. The UI has no direct SQL call in this flow.
5. `Window::response` calls `blink_state("state", ...)` and paints. The Studio client in `client.tsx` uses the supplied view function with React, ReactDOM and UI bindings. The probe uses only the row count and first title. Both still receive a serialized snapshot.

The bridge allows one outstanding request on a client. An experimental document that read immediately and again on the first watch notification produced `notebook request refused`. The name comes from the shared native callback. Restricting the probe to reads initiated by Watch removed the overlap for the single-update workload.

```text
on notification "changed"
    request JSON for {op: "read"}

on reply "state"
    parse snapshot
    rows = snapshot.state.tasks
    paint background for empty or populated list
    if text experiment
        display first title or "Ready" as text
    log generation and count
```

This is diagnostic pseudocode. A full interactive client should keep Studio's request serialization and instance checks, including when editing and refreshing overlap.

### Rendering and presentation

Read `blink/src/app/blink_window/main.cc` from the constructor through `resize`, `paint` and `response`.

The constructor reads the HTML and passes callbacks, paths to the ICU internationalization data and resource pack, and the initial 800 × 768 area to `blink_start`. In `blink/renderer/document.cc`, the process owns one global `Application* app`. The native API binds the bridge to the main world of the document. `blink_paint(pixels, stride_bytes)` renders to memory. `Blink_window::copy_changes` compares pixels with the GUI destination and the presenter refreshes the rectangle spanning the first and last changed rows. This is a CPU rendering path.

There are two sizes to record. `area` is the space the window currently displays. `canvas` is the capacity of its buffers. The code takes the maximum in each dimension independently. It can retain a canvas larger than any single layout requested.

```text
Window::resize(request)
    area = request
    if either dimension exceeds capacity
        canvas.w = max(canvas.w, area.w)
        canvas.h = max(canvas.h, area.h)
        allocate buffers
    resize Blink to area
    paint, then publish the view geometry
```

The framebuffer supplied by the GUI service is attached via `Attached_dataspace`. A separate `Attached_ram_dataspace` is allocated through `env.ram()` for the private raster. Its stride is four times **canvas** width. A small damage rectangle can cut copying while leaving both capacities unchanged.

## 3. What changed in the guest

The earlier GENODE-060 desktop figures came from four windows plus five workers. Reprocessing its reports with the existing `fleet_db.children` parser gives the following totals. These are separate builds of the tiling experiment. They are useful context for the change from the earlier desktop.

| Build and run | Four views, MiB | Five workers, MiB | View caps |
|---|---:|---:|---:|
| p62a | 222.953 | 29.750 | 636 |
| p62b | 222.379 | 29.750 | 641 |
| m62a | 164.203 | 29.750 | 867 |
| m62b | 168.266 | 29.750 | 875 |

The memory build (m62) averaged 41.05 and 42.07 MiB per view in those runs. The p62 comparison used an earlier configuration. Its four windows differ in size and content. The change includes allocator routing and native memory options. Those totals cannot isolate a single allocator's effect. The cap count also grew. A smaller backing unit can require many more objects to map the same bytes.

### Controlled changes to the document

For this ticket I kept the deployed renderer and libraries fixed and gave each run its own empty disk overlay. The experiment uses one application so that opening another window cannot change its layout mid-sample.

| Case | Studio document | Tasks view and update |
|---|---|---|
| A | Original | Original task list, controls, styles and count |
| B | Original | Replace only the view function with a React heading |
| C | Small diagnostic document | Set background and show the title as text |
| D | Small diagnostic document | Set background only |

B keeps the Studio libraries and package CSS. C and D run JavaScript and parse the snapshot, but never evaluate the supplied view. C and D receive the same application package as A. `01-document.ts` sets the title via `textContent`. D can update pixels without drawing glyphs for app content. It still initializes a renderer that supports text. It does not remove all font initialization. These controls deliberately lack the stock editing features.

Each boot waits for the Fleet and desktop ready markers, the worker's ready state and generation zero. F12 dismisses the Sculpt overlay. The harness takes a nested init report and QEMU screenshot after 12 seconds, issues the one addition, checks that the returned count is one, waits for the next generation and repeats the 12-second observation. This interval follows GENODE-060's `14-memory.sh`. It defines a reproducible checkpoint, with no assumption that all caches have settled.

The first four runs used D, C, B, A and the next four reversed that order. Two boots per case give a direct repeat and some protection against order effects. They do not establish a probability distribution. The two zoom boots are separate. The serial timing records serve here as diagnostic markers. The experiment makes no CPU performance claim.

### Results after the first addition

Each pair lists run 1 followed by run 2. Memory is in MiB except for the last column. Caps count the capabilities in use by the view.

| Case | Empty | One row | Mean | Caps |
|---|---:|---:|---:|---:|
| A | 39.586 / 39.848 | 39.723 / 39.977 | 39.850 | 205 / 206 |
| B | 39.320 / 39.320 | 39.320 / 39.320 | 39.320 | 201 / 200 |
| C | 22.035 / 22.035 | 22.035 / 22.035 | 22.035 | 124 / 124 |
| D | 21.293 / 21.293 | 21.293 / 21.293 | 21.293 | 122 / 122 |

In every primary trial the worker used 6,033,408 bytes, or 5.754 MiB, after the change. For A the two child accounts therefore average **45.604 MiB** together. More windows may also consume resources outside these accounts.

Read the changes as controlled differences.

- **A to B saves 0.529 MiB on average.** The two individual savings were 0.402 and 0.656 MiB. Rewriting only the task list is unlikely to produce the required 29.850 MiB reduction.
- **B to C saves 17.285 MiB.** This changes the document, client libraries, JavaScript compilation and initialization, styles, rendering work and view evaluation together. It indicates where to investigate. It does not price React or Redux separately.
- **C to D saves 0.742 MiB.** This is the effect of displaying these strings in this document with this renderer. It gives no general cost per font or character.
- **D still exceeds the target by 11.293 MiB.** The smallest tested case is a control with fewer features. It is neither a lower bound for Blink nor a finished application.

For verification, compare `sources/screenshots/A1-before.png` with `A1-after.png`. The latter displays **1 task to do** and **First light**. The collector checks for a change within the right-hand client area, excluding the panel, title, pointer and divider. The bounding box records where the images differ. A bounding box alone cannot establish correct text. The worker reply, generation and screenshots supply different checks. For the color experiment the full sampled interior changes.

### At first paint

PartitionAlloc (PA) supplies storage for many Chromium allocations. The serial stream reports the native Chromium pool when `presented` is 1 or 12. The first sample occurs at the initial geometry, before Atlas finishes resizing the window and before the later operator report. Here are the first samples.

| Case | PA backed | Chunks | Superpages | Code backed |
|---|---:|---:|---:|---:|
| A and B | 7.500 MiB | 60 | 12 MiB | 0.500 MiB |
| C and D | 1.500 MiB | 12 | 6 MiB | 0 MiB |

In `blink/pool/pool.cc` the virtual pool has a 512 MiB extent. Superpages span 2 MiB. The deployed fine configuration uses one sixteenth of that, 128 KiB, as the unit of RAM backing. The counter walks valid backing capabilities. Sixty units therefore mean 7.5 MiB. The superpage figure describes an enclosing extent. Adding it to the chunk total would double count.

The code range in `blink/pool/code_range.h` has its own block and permission tracking. A code reservation and its current backing answer different questions. A zero in the last column means that the native code-range counter saw no backed block at that instant. It does not mean that JavaScript failed to run.

The early PA difference is 6 MiB. It occurs before most of the task-specific work, which is consistent with a substantial common-client cost. There is no synchronized PA counter in the late reports. Subtracting the early 6 MiB from the late 17.285 MiB would give an unsupported attribution.

## 4. Construct a per-view memory budget

### Read the parent report first

A1 after the change provides a useful example. The report in `sources/trials.json` records the original base-1024 text. Read the `ram` line of the child whose name ends in `_ui`.

| Field | A1 value | Interpretation |
|---|---:|---|
| assigned | 704M | Configured resource assignment from Fleet |
| quota | 729,131,752 B | RAM limit reported by this PD at this instant |
| used | 40,676K | 41,652,224 B charged to this PD |
| avail | 687,479,528 B | Quota less used at this sample |
| caps used | 205 | Capability count, a separate resource |

The resource report in `repos/os/src/lib/sandbox/types.h` reads `stats.ram.limit` and `stats.ram.used`. The initial assignment also finances other resources including session donations. An increase in a session's quota can lower the amount available in the client PD. It need not appear as a matching increase in the client's `used` value. Lowering the assigned 704M alone would constrain growth. It would not remove one of the allocations below.

### Trace a real RAM allocation

```text
Window::allocate
  Attached_ram_dataspace(env.ram(), env.rm(), bytes)
    PD session alloc_ram
      core charges quota and creates a RAM dataspace
      physical allocator supplies guest memory
      core clears new RAM
    region map attaches the dataspace
  renderer writes pixels using canvas stride
  later destruction detaches and releases the private object
```

Read `repos/base/src/core/pd_session_component.cc::alloc_ram` with `repos/base/src/core/ram_dataspace_factory.cc`. In this ordinary RAM path, a physical range is acquired and cleared in the guest. Lazy establishment of CPU translations can coexist with allocated RAM. A successful allocation therefore does not reveal which pages application code subsequently read or wrote. Host backing for QEMU belongs to another layer.

Some parts of this build use explicitly sparse memory. `blink/src/app/blink_window/table_pages.h` attaches a managed region at the linker's table address. The installation message covers 1,009 pages. Its initial zero counters precede use. They do not prove those tables stayed untouched. The technique applies to that range. It gives no automatic demand paging to the ordinary raster.

### Read the executable as a loader would

The Executable and Linkable Format (ELF) describes how to load a program. Each loadable segment specifies its file size, memory size and permissions. Sections organize related data within a binary. Summing both the sections and the segments would count the same bytes twice.

`scripts/00-image.sh` reads the third disk partition without mounting it. The deployed `blink_window` file has 135,448,016 bytes. In `repos/base/src/lib/ldso/include/file.h`, the read-only path can map bytes from ROM. The writable path allocates `p_memsz`, copies `p_filesz` and clears the tail. The loader then performs relocations. Count the writable memory extent rounded to the guest's 4,096-byte page size for each loaded object. The following is a model of identifiable private allocations, based on the deployed program headers. It is not a full loader census.

| Object | Page-rounded writable bytes |
|---|---:|
| blink_window | 4,771,840 |
| worker_libc.lib.so, routed as libc | 385,024 |
| nss3.lib.so | 319,488 |
| stdcxx.lib.so | 303,104 |
| vfs.lib.so | 86,016 |
| expat.lib.so | 24,576 |
| libm.lib.so | 20,480 |
| **Sum** | **5,910,528** |

For example, Blink's writable segment holds 3,279,396 file bytes in a memory extent of 4,771,568 bytes. The rounded segment includes writable data, zero-initialized storage and relocation targets. Its `.data.rel.ro` section alone is 2,965,832 bytes. That name describes data intended to become read-only after relocation. It does not prove that all processes have identical pointer values. Even sharing that entire section would save at most about 2.83 MiB of payload. The large unwind sections already reside on the read-only side in this layout.

The subtotal omits the loader's own state, dynamic plugins, thread stacks and allocator metadata. It assumes each listed object is loaded once with the observed route. Treat it as a source-derived estimate until grant records and load events confirm the exact set.

### Work the arithmetic before choosing an optimization

```text
Target                                     10,485,760 B
Seven writable load extents                 5,910,528 B
Canvas payload = 952 * 1023 * 4             3,895,584 B
Private raster, rounded                     3,899,392 B
Extents plus private raster                 9,809,920 B
Remaining within target                       675,840 B
```

The private raster and writable extents alone account for an estimated **9.355 MiB**. For A the difference from the measured mean is 30.494 MiB. For D it is 11.938 MiB. These differences remain **unattributed** in the current image. They include multiple allocation mechanisms. Labelling them “V8 heap”, “graphics” or “allocator waste” would give a false level of precision.

There is a stronger test of the proposed target. Assume the entire private raster and all seven writable ELF extents could be removed from D at no other cost. The remaining charge would still be about 11.94 MiB. This calculation holds all other allocations fixed. Real changes can affect several categories at once. It explains why a single framebuffer or linker change cannot be our whole plan.

### Use the older heap sample correctly

GENODE-059's `sources/ui-libc.json` stores a different, instrumented Tasks process. In `runs.slab59a.samples.full.tasks_ui` its internal PD figure and the parent figure agreed at 39,964,672 bytes. The inner sample was 619,712 microseconds old. It is useful evidence about scale, with different code, geometry and workload.

| Counter in that sample | MiB | Accounting level |
|---|---:|---|
| PD used | 38.113 | Outer charge |
| PA backed | 6.375 | Native backing |
| Wrapped anonymous mapping bytes | 7.395 | Mappings crossing the executable's wrappers |
| Native code backed | 0.500 | Code backing |
| V8 used heap | 2.740 | Occupancy within engine storage |
| V8 total heap | 5.750 | Engine heap capacity |
| V8 physical estimate | 5.734 | V8's own metric |

V8's used heap is contained within storage acquired through lower layers. V8 also reports external allocations. Never add those V8 values to a total of backing allocations. The mapping wrappers in `mapping_probe.h` see selected direct calls, not every internal request made inside libc. The slab library lacks the jemalloc control interface. A missing allocator total is unknown.

Using that older 800 × 768 canvas, today's seven ELF sizes, and treating the three native categories as distinct gives an illustrative remainder of 15.863 MiB. This is a cross-build estimate. It motivates better instrumentation. It is not a measurement of the slab heap in either build.

## 5. Why a restored window still costs more

After the main series, two fresh guests each ran one additional operation. In the focused window, send Super+F, observe the larger client and send Super+F again. `desktop_shell/ui/tiles/commands.ts` maps the shortcut to the zoom command. Its implementation in `layout.ts` changes the geometry. The serial trace shows the sequence below in both trials.

```text
                tile          zoom          restore
visible      952 x 1023 -> 1918 x 1031 ->  952 x 1023
capacity     952 x 1023 -> 1918 x 1031 -> 1918 x 1031
```

The visible dimensions come from the serial trace. The capacity line follows from the grow-only code. The reporter provided the following independent checks at the same twelve-second interval.

| Case | After add | Zoom | Restore | Net change |
|---|---:|---:|---:|---:|
| A3, UI MiB | 39.723 | 42.266 | 42.266 | +2.543 |
| D3, UI MiB | 21.293 | 25.137 | 25.137 | +3.844 |

Two different byte counts are important.

1. **Private RAM.** Page-rounding each raster gives 7,913,472 bytes when zoomed and 3,899,392 at the tile size. The difference is 4,014,080 bytes. D3 increased by 4,030,464 bytes, 16,384 above this prediction. A3 increased by 2,666,496, which is 1,347,584 below it. Other allocations can change at the same time. We cannot identify them from a net total.
2. **Session quota.** The client quota dropped by exactly 4,014,248 bytes in each trial. This equals `4 × (1918 × 1031 − 952 × 1023)` before page rounding. Neither quota recovered on restore. Both raw reports show the same used and quota values at zoom and restore.

The second result follows directly from `repos/os/include/gui_session/gui_session.h::ram_quota` and `repos/os/include/gui_session/connection.h::buffer`. With alpha disabled the payload is four bytes per pixel. The connection remembers donated capacity and upgrades by the positive difference. This implementation has no inverse operation for a smaller mode. The window also never asks the GUI server for a smaller buffer.

For A3, the change in available RAM after restoration is `−4,014,248 − 2,666,496 = −6,680,744` bytes. That measures reduced **client headroom**. A measure of extra physical pages across the machine requires server-side accounting. Counting the entire donation as newly occupied server memory would overstate what these measurements establish.

This is retention over the measured interval, with one trial per case. It does not show an unbounded leak or repeated growth at a fixed size. The experiment suggests a specific regression test for a shrink implementation.

## 6. Implementation guide for the next engineer

The following changes are proposed. The size of the opportunity depends on the goal.

| Goal | Evidence | First experiment |
|---|---|---|
| Smaller fresh tile | A to C saved 17.81 MiB with features removed | Add back the shared client in stages |
| Recover RAM after zoom | The private raster grew by 3.83 MiB in the model | Use two row strides and shrink only the private raster |
| Explain the small control | D still has 11.94 MiB after subtracting modeled ELF and raster | Match grants and allocator backing at presentation |
| Add an inexpensive second view | No shared-renderer result yet | Measure the second active view in a trusted group |

The scripts in this ticket establish the baseline and controls. No production resizing, loader or allocator change is part of the measurement.

### Step A. Instrument the same moment in the same process

Use the existing instrumentation first. The memory link recipe in GENODE-060 `scripts/10-link.sh` supplies `FLEET_TRIM`, `FLEET_NATIVE`, `FLEET_PAGED_TABLES`, `FLEET_RECLAIM` and `FLEET_FINE_PA`. It does not request the periodic heap and capacity samples. `FLEET_TRIM` exports a jemalloc configuration when compiled in. Its presence says nothing about which allocator answered a particular request.

For a diagnostic build use the feature combination from the fine case in GENODE-059 `scripts/02-build.sh`. Recompile the renderer translation unit with `FLEET_HEAP` and the services include directory so it exports `blink_heap_sample`. Recompile the window with `FLEET_HEAP` and `FLEET_CAPACITY` as well as the deployed memory flags. Keep the native linker wrappers from `blink_window/target.mk` and pair the renderer with its matching resources. The old build scripts reference local build objects that may have been cleaned. Rebuild those prerequisites from the matching tree before relinking. Never mix pack files from a different renderer build.

| Existing hook | Question it answers |
|---|---|
| `Window::sample_heap` in `main.cc` | Which counters can be read in one entrypoint invocation? |
| `blink_heap_sample` in `renderer/document.cc` | Which isolate belongs to the current main world? |
| `services/include/fleet_heap_sample.h` | Which V8 statistics were copied? |
| `services/include/fleet_memory.h` | What did the PD report, and was mallctl available? |
| `report_chromium_pool` in `pool/pool.cc` | How many PA chunks and native code bytes were backed? |
| `report_mappings` in `mapping_probe.h` | What do direct wrapped anonymous mappings cover? |
| `Table_pages::instance(env).tables.report` | What happened to the managed table range? |

Tag the existing sample with the last presented frame and current area, canvas and stride. Add a separate monotonic presentation sequence for diagnostics. The current `presented` counter increments only during the first twelve sampled frames. Correlate state generation at the document bridge. Preserve the raw PD report and the difference in event times. The existing pulse samples every fourth 250 ms tick in the diagnostic configuration. Prefer event-triggered samples for the resize experiment so the viewer can distinguish the allocation before a resize from the one after presentation. Do not force a collection during a baseline.

```text
on first complete presentation of each requested state
    record component, epoch, generation, frame and geometry
    record PD used, PD limit and cap counts
    read engine, pool, code, mapping and pager counters
    record PD used again and sample sequence
    associate the nearest parent report in this epoch
    preserve the two times and any discrepancy
```

A timestamp join alone is the simplest alternative. It is unsafe across a restart because the new window can have the same name. Use the version and child ID from the parent report, the Fleet launch event and the frame sequence. Reuse GENODE-010's serial SQLite importer and GENODE-053 `scripts/08-ownership.py` to relate live RAM grants to these checkpoints. Distinguish allocations from attachments. Match release to the allocation lifetime and count a shared owner only once.

There is one specific missing counter. `capacity_sample` uses `mallctl`. A slab run cannot provide jemalloc statistics. Instrument the existing slab path in `repos/libports/src/lib/libc/malloc.cc` at backing acquisition and release, and separately at successful client allocation and free. Record requested bytes, size-class capacity, live backing and peaks per class. Include the large-request path and reallocations. Use preallocated counters without allocating or logging in the hot path. Export them once at the sample boundary. Distinguish allocator-owned bytes from the amount handed to callers. A libc-only trace will miss PA, direct Genode allocations and other routes.

Use GENODE-057's optional translation activity probes only for a remaining ownership question. Reconcile charged, observed-accessed and observed-written pages by interval. A quiet interval cannot justify discarding live state. Pair a diagnostic run with an uninstrumented run to quantify profiler cost. The new workload already produces occasional libc warnings, including a failed munmap lookup. Treat a failed release as an investigation lead. Verify matching grant lifetimes before calling it a leak.

### Step B. Recover private raster capacity on restore

Start with the measured 1918 × 1031 to 952 × 1023 transition. Exact sizing after each geometry change is the simplest experimental policy. It has an analytic prediction of 4,014,080 bytes returned from the private object on that transition. Avoid a guessed shrink threshold. Test rapid resizes separately before choosing whether to coalesce them.

The critical implementation detail is pitch, the byte distance between corresponding pixels in adjacent rows. Today `copy_changes` accepts **one** stride for both source and destination. Reducing the private raster while leaving the original destination pitch would give incorrect addresses unless the function changes too. For the restored tile, the second row starts at byte 3,808 in a compact raster and at byte 7,672 in the retained framebuffer. A single stride cannot point to both.

1. Keep the existing GUI framebuffer capacity. Maintain a distinct private raster area. Use the raster pitch for `blink_paint` and GUI pitch for destination addressing.
2. Extend the existing `blink/src/app/blink_window/damage.h::copy_changes` to accept both pitches. Compare only visible bytes. Validate the last row against each mapping's capacity with checked size arithmetic. The visible dimensions already have bounds in `Window::resize`.
3. Prepare the replacement before exposing it. Paint the complete visible area and invalidate prior damage on geometry change. Keep the old valid frame until the new one is ready. Account for the transient peak when both allocations exist.
4. Switch the published view and release the old private dataspace. Verify the old grant actually disappears, then compare the post-restore client quota separately.

```text
src_pitch = 4 * private_width
dst_pitch = 4 * framebuffer_width
row_bytes = 4 * visible_width
for y in visible rows
    src = raster + y * src_pitch
    dst = framebuffer + y * dst_pitch
    if invalidated or visible bytes differ
        copy row_bytes from src to dst
        extend the existing damage interval
refresh the damaged interval once
```

Unit-test equal pitch and unequal pitch with nonzero row padding. Change the last pixel of the last visible row, then change padding only. The first must refresh and the second must leave visible pixels unchanged. Replay the exact zoom experiment, repeat the same zoom size to test a plateau, and exercise fast changes of aspect ratio. Check screenshots for stale rows, missing content and a blank frame. Compare frame time, changed rows and peak live RAM before accepting the saving.

Direct painting is simpler in terms of allocation count. GENODE-053 found a six-view saving of 15.40 MiB in one comparison, accompanied by 39,852 reported rows versus 2,851 in 50 matched frame ordinals. That counter describes rows selected by the guest. The bounding refresh rectangle can span additional rows, and the counter cannot measure host traffic. Keep the selective path until there is evidence that an alternative preserves both memory and presentation quality. The GUI quota is a separate question. Returning that donation requires support in the GUI session or a carefully measured session replacement. Releasing the private buffer alone cannot do it.

### Step C. Find out which client functionality costs memory

The low-cost controls are useful only if they guide an implementation that restores the necessary behavior. Use the existing Studio builder. Keep its TypeScript, React, Redux Toolkit and RTK Query paths for the real client. The diagnostic document in this ticket exists solely to measure their combined absence.

- Start with C and the same message bytes. Add the existing React root and the one-heading view. Compare with C.
- Add the existing store and request path, keeping identical content and no task list. Compare at the same generation and geometry.
- Add the actual shared styles, UI bindings and font use. Record the CSS, script and payload hashes so the comparison can be repeated.
- Add the stock view and editing behavior. Check add, toggle, clear and undo, keyboard focus, clipboard, resize and a worker restart. Confirm the UI reflects persisted state after opening it again.

For each change, capture component usage, caps, grant ownership, PA and code backing, heap usage and the first successful display of the new generation. Retain the small client as a diagnostic control. An arbitrary rewrite of the Tasks component would reproduce the limited A-to-B experiment. If the biggest increase appears when loading the full client before any task content, split optional features in the builder and measure again. Reducing compressed package bytes alone gives no estimate of the saving in private runtime memory.

### Step D. Choose the architectural goal from measured costs

The inexpensive alternative is to stop a hidden UI process and recreate it from the worker snapshot on activation. That can reduce a desktop total when many apps are dormant. It does not meet an active-window target. Save drafts and selection state first and measure restore latency. Keep headless workers separate so background services continue to run.

For independent windows, prioritize large allocations repeated across processes. Check whether they contain the same immutable bytes. A candidate for shared read-only data must have identical bytes at the point of sharing, compatible relocations and permissions, and an explicit lifetime owner. Keep mutable data and process-specific pointers private. A linker section name alone is insufficient. Test two independent launches with different address layouts and compare the candidate pages before proposing a provider. The simpler alternative of sharing more executable text has limited scope where ROM mappings already exist.

For a **marginal** 10 MiB target, the first controlled experiment would be two mutually trusted application documents in one renderer. That is the smallest number that exposes the cost of a second view. It changes the safety properties. Today `blink_start` checks the global application pointer. Calling it twice cannot create a second independent document. Separate JavaScript globals also provide no memory protection against a renderer defect.

```text
Isolated               Shared renderer trial
worker A <-> PD A      worker A <-> [ view A  ]
worker B <-> PD B      worker B <-> [ view B  ]
                                    [ one PD  ]
```

A prototype would retain process-wide engine initialization, move page, frame, bindings, callbacks, geometry and focused input into per-view objects, and bind an explicit view identifier to each worker session. Authorize these associations in Fleet. A document must never select arbitrary service sessions by naming a target. Destruction must remove callbacks and outstanding replies for that view. Test a renderer restart with both workers still alive. Exclude remote browsing, untrusted documents and credential-bearing views from this experiment.

Define `R(n)` as the charged total for the renderer group with n simultaneously active equal-size documents. Publish `R(1)`, `R(2)`, `R(2) − R(1)` and the corresponding total across guest owners, holding the worker population fixed. Count each shared owner once. Compare with two isolated renders of the same documents at the same geometry. If the increment falls below 10 MiB, report exactly that. The original single-PD target is still a different test. The shared approach also couples failures and may serialize painting, so check responsiveness and failure recovery before considering it for the desktop.

### Decision criteria

Keep a change only when its accounting identity and its user-visible behavior agree. A useful outcome can be a smaller measured charge with unchanged isolation, or a quantified reason that one specific architecture misses 10 MiB. The simplest acceptance test is the stock app at the specified geometry after a real action. Pair it with a restore and a restart. Preserve the larger observations instead of reporting only the minimum. Evaluate uncertainty using the observed run-to-run differences and the size of the effect. Two identical rounded samples do not establish zero variance.

## 7. Reproduce the study

### Offline verification

This path needs Python 3, the ticket repository and the checked-in GENODE-010, GENODE-059 and GENODE-060 evidence. It needs no guest. Run from the root of GENODE-061.

```sh
python3 -B scripts/04-budget.py | cmp - sources/budget.txt
```

The calculator uses the existing child parser, verifies the ordered runs and screenshot hashes for retained frames, checks the identities in each pair of reports, checks the zoom geometry and reconciles the quota change. Python assertions must be enabled. A successful comparison produces no output. To inspect all numbers, run the Python command without the pipe.

### Guest replay

The two working directories and starting revisions were as follows.

```text
Genode
/home/manuel/code/others/sculpt-lab/source
e9d3b36147b8a225de9b015bdb1a540d7165bd02

Ticket repository
/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4
8556187
```

The image and renderer identities in `sources/image.txt` are authoritative for this run. Git revision alone does not specify a disk. The renderer is a retained source build of the Genode Blink port. This investigation rebuilt the Tasks package and diagnostic documents and reused that renderer with its matching resource files.

The original lab has the ignored `GENODE-060/sources/local/mem62.img`. A source-only clone lacks that input. If rebuilding, follow that ticket's `08-prepare.sh`, `09-compile.sh`, `10-link.sh` memory mode and packaging notes with a prepared checkout. Record new identities and treat differing images as new baselines.

Use a working copy with fresh local run labels. The runner creates a directory for each tag and expects that name to be unused. The exporter writes the ticket's evidence files, so keep independent replays in a separate ticket-repository checkout with the image available at the expected path. The live replay uses KVM, QEMU, the Fleet lock and localhost forwarding on port 8082, the workspace Node dependencies, Python with Pillow, ImageMagick, GNU binutils, sgdisk, debugfs and e2fsck. It needs no mounted filesystem.

In a tmux shell, start in GENODE-061 and run the following in order. Each Python invocation waits for its own guests to exit.

```sh
ticket=$PWD
s=$ticket/scripts
cd /home/manuel/code/others/sculpt-lab/source
bash "$s/00-image.sh" > "$ticket/sources/image.txt"
python3 -B -u "$s/02-run.py" D1 C1 B1 A1 A2 B2 C2 D2
python3 -B -u "$s/02-run.py" --zoom A3 D3
python3 -B "$s/03-evidence.py" D1 C1 B1 A1 A2 B2 C2 D2 A3 D3
python3 -B "$s/04-budget.py" > "$ticket/sources/budget.txt"
```

The image survey reads the deployed ELF files with debugfs and readelf. The runner uses `deploy.py`, the GENODE-010 boot script and GENODE-006 monitor. The text and color cases compile `01-document.ts` with the workspace esbuild. They substitute only `index.html` in a temporary image. The copy of the GENODE-060 image helper skips its directory-creation loop because all parents exist. Creating them again produced an unconnected directory in the pilot. Each modified volume passes readback comparison and a read-only filesystem check. Only the disposable overlay receives guest writes.

### Evidence and code map

| Location | What to inspect |
|---|---|
| `sources/image.txt` | Image digest, deployed objects, dynamic dependencies and writable segment headers |
| `sources/trials.json` | One entry per boot with raw reports, screen fingerprints, selected serial events and warning counts |
| `sources/screenshots/` | Unmodified before and after screens for A1 through D1, plus the A3 sequence |
| `sources/budget.txt` | Recomputable per-run numbers, means, paired differences and quota checks |
| `reference/01-investigation-diary.md` | Commands, pilot failures, fixes, commit references and delivery record |
| GENODE-010 `scripts/10-serial/fleet_db.py` | Parse the nested report with `children(report)` |
| GENODE-053 `scripts/08-ownership.py` | Reconstruct outstanding grants at a recorder event |
| GENODE-055 `scripts/07-account.py` | Earlier reconciliation with the allocator control interface |
| GENODE-057 `scripts/05-export.py` | Optional page-activity evidence |
| GENODE-059 `sources/ui-libc.json` | Previous heap snapshots and allocator comparison |
| GENODE-060 `sources/memory/` | Original four-view reports and worker totals |

### Later

- Profile Relay and Desktop Notes separately because their HTML and update paths differ from Tasks.
- Measure compositor and GUI server allocation lifetimes to calculate a whole-desktop physical delta.
- Compare CPU latency on a quiet host after a memory change passes the functional checks.
- Test stronger isolation designs separately if a shared renderer becomes a product requirement.
