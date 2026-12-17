---
Title: From the first allocator fault to a standalone Genode V8 build
Ticket: GENODE-004
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/scripts/06-audit-v8.py
      Note: Object selection and ELF checks
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/scripts/14-replay.sh
      Note: Offline checks
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/clean/sel4-replay.txt
      Note: Independent guest results
ExternalSources: []
Summary: How the two counter components execute their original scripts and how to verify what the native build contains.
LastUpdated: 2026-12-17T11:24:00-05:00
WhatFor: Read after the design guide and use with the lab commands and captured runs.
WhenToUse: Building the native profile, checking the V8 port or comparing the two implementations.
---

# From the first allocator fault to a standalone Genode V8 build

## How to read the experiment

Start with the [intern guide](../design-doc/01-building-a-qt-free-html-runtime-on-genode-and-sel4.md) for the desktop, Genode interfaces and original acceptance test. This chapter records where the implementation changed the design. Use the [laboratory instructions](../README.md) for the commands. The [diary](01-qt-free-runtime-investigation-diary.md) preserves the discovery order, including the failures.

The test input consists of two trusted local HTML documents generated from one template. The initial states are (41, 1) and (100, 10), where each pair contains a counter and the amount to add. The viewport is 464 by 480 CSS pixels. Each application has one form, one editable field, one button and one synchronous inline program. The script registers its own submission handler and performs the arithmetic. The fields accept decimal digits and Backspace. Enter in the focused field and a left press on Add request submission. The demonstration covers nonnegative integer amounts that fit the display and whose sums are exactly representable as JavaScript numbers. Clearing the field makes it ineligible for submission.

The runtime contains three distinct implementations. V8 executes JavaScript. Gumbo and litehtml parse the HTML and compute CSS layout. The Genode component supplies the document operations used by these pages, paints pixels and dispatches input. The two components have separate heaps, V8 isolates, contexts and GUI sessions. They use the same executable, font and ICU data. A second window therefore tests isolation of state and component lifetimes.

```text
                          Sculpt runtime init
                        /                     \
                 html_alpha                 html_beta
                 41 + input                 100 + input
                      |                         |
               native_html                 native_html
           +------------------+        +------------------+
           | V8 and host.js   |        | V8 and host.js   |
           | litehtml, Gumbo  |        | litehtml, Gumbo  |
           | Vera, framebuffer|        | Vera, framebuffer|
           +------------------+        +------------------+
                      |                         |
                   GUI session               GUI session
                      +------------+------------+
                                   |
                             wm and layouter
                                   |
                         desktop at 1024 x 768
```

The diagram shows the application connections. The actual policy, including the clock and region-map routes, lives in `repos/gems/sculpt/deploy/native_duo`. Each client executes on Genode with its libc, C++ library and VFS. The seL4 experiment runs inside QEMU/KVM. It does not demonstrate a POSIX-free browser, direct hardware boot or a general-purpose web platform.

## Follow one activation from input to the screen

The declarations in `repos/gems/experiments/native_html/src/app/native_html/main.cc` establish the lifetime of the application. `Libc::Component::construct` constructs one persistent `Native::Main` for the component. The view, GUI connection, framebuffer attachment and signal handler remain live after construction. The handler runs on an entrypoint and invokes `Libc::with_libc` before calling imported library code.

On startup, `litehtml::document::createFromString` parses `/index.html`. The container override `Screen::create_element` creates a specialized script element. Its `appendChild` method collects the source text supplied by the parser. `Engine::load` initializes the page globals, compiles `/host.js` and then compiles the inline program inside the same V8 context. The initial number and amount come from the parsed document. To check this boundary, `scripts/02-page.mjs` compares both inline programs to the previous experiment's program byte for byte and exercises them in distinct Node contexts.

When Beta has focus and the amount is 7, the following sequence produces the displayed value 107.

```text
Genode input signal
  Main::on_input
    gui.input.for_each_event
      KEY_ENTER -> Main::press -> Main::paint("enter")
        Engine::update enters the existing V8 context
          host.js activate("enter")
            field.valueAsNumber -> 7
            form.onsubmit(event)            original page function
              event.preventDefault()
              count.value = String(Number("100") + 7)
              events.textContent = "Input received"
          host.js displayed() -> [size, "107", "7", status]
        replace the changed text children
        document.render(464)
        document.draw(..., viewport)
        gui.framebuffer.refresh(viewport)
```

The JavaScript object associated with each supported selector holds the page-visible properties. `document.querySelector` in the host script returns one of those objects. The native side uses litehtml's `select_one` separately to find the nodes that will be drawn. This is a limited implementation of the operations this program observes. Mutating an arbitrary DOM subtree, dispatching a browser event through capture and bubble phases, loading another URL and running network requests are outside that implementation.

The renderer escapes ampersands and angle brackets before passing field text to `append_children_from_string`. That API parses markup. Escaping preserves text when a value contains a markup character. The last four strings let the host skip replacing unchanged children. The renderer still lays out and paints the entire small viewport. A client can repaint all 222,720 pixels while an image comparison finds changes in only the digits and status text.

The font comes from the existing Vera archive. `Screen::text` uses the same advance calculation for `text_width` and `draw_text`. `Screen::put` clips coordinates against the framebuffer and the active clip rectangles before blending coverage into an RGB pixel. `raw/native.css` appends explicit font, padding and control metrics for this viewport. The original page relies on browser-specific behavior for form controls, viewport-relative sizing and font selection. These differences explain why the two implementations have distinct typography.

For a pointer activation, `handle_absolute_motion` updates the local coordinates. A left press checks `button->get_placement().is_point_inside(mx,my)`. The button location follows layout. The application has no hard-coded desktop coordinates. A close takes a different path. The input handler records Ctrl+Q, finishes processing the input batch, releases the V8 context, isolate and platform, then calls `env.parent().exit(0)`. The independent confirmation is the runtime parent's line identifying the child and its exit value.

## Why the first seL4 boot stopped in V8

Both clients printed the V8 version. Neither printed Ready. Each logged a failed mapping lookup at `0x405e00000` followed by a user exception. The saved [fault excerpt](../sources/first-sel4-failure.txt) ties the instruction address `0x28d8b9e` to the original executable and disk digests. Use the unstripped binary for that link when resolving the address with `addr2line -Cfie`. The address maps to `v8::base::OS::Allocate`. Disassembly showed a trap immediately before the reported instruction pointer.

The original V8 implementation can obtain an aligned range by requesting extra space and discarding the prefix and suffix. For a mapping starting at B and an alignment A, the desired start P is the first multiple of A at or above B. With a requested length N, the intended retained interval is [P, P + N).

```text
B                  P                     P + N             end
|------prefix------|-----retained range----|------suffix-----|
^                                           ^
registered start                            interior address
```

In `repos/libports/src/lib/libc/file_operations.cc`, the anonymous mmap path inserts a registry entry keyed by the original address. Its munmap path looks up that address, removes the entry and frees the backing allocation by start. A nonempty prefix unmap at B can release the allocation containing the intended retained range. A suffix unmap at an interior address has no matching entry. Anonymous mappings with `MAP_FIXED` are also unsupported. These details matter even when the guest has ample RAM.

The experiment changes the V8 platform file in a private build tree. `v8-genode.patch` only changes Genode paths. The policy is expressed below in pseudocode.

```text
allocate(size, alignment, permission):
    mapping = request_anonymous_mapping(size, permission)
    if mapping exists and address(mapping) mod alignment differs from zero:
        free_whole_mapping(mapping)
        return no_mapping
    return mapping

release_tail(address, length):
    retain the backing until the original mapping is freed

decommit_pages(address, length):
    clear the specified bytes in the retained backing
```

`raw/native.config` uses the prior Genode browser configuration's `align_log2: 21`. Genode parses this as a 2 MiB alignment request. The application checks the actual address against the requested alignment on each allocation. Retaining whole allocations avoids invalid partial unmaps. Keeping the original setting controls one variable when comparing the new port with the earlier browser. The two working boots establish adequacy for these documents. They do not determine the minimum alignment required by other V8 workloads.

A released tail can remain charged to the client. Clearing bytes on decommit provides zero-filled contents for reuse and retains physical storage. The Genode port also has limited page-protection semantics. Full support for partial mappings in libc would benefit other allocators, but it would require changing shared mapping ownership and range tracking. The local change confines the current experiment to V8. It is appropriate for trusted ROM code in this research setup. Security and memory-reclamation properties for arbitrary sites would require separate work.

## Two builds answer different questions

The first successful build, `998a75b`, used the V8, ICU, zlib and Abseil subset of an existing WebEngine build and a privately recompiled platform object. That answered whether the running applications and guest disks could avoid Qt. The static link map and disk checks were essential because a successful boot alone could also have been produced by the previous WebEngine package.

A second question concerns the build host. An intern should be able to start with the source archive, cross toolchain and ordinary host tools without first compiling QtWebEngine. Chromium's `//v8:v8_monolith` target provides an existing solution for embedders. Setting the GN root to this target also avoids the unrelated missing policy and sync inputs found during the Headless investigation.

```text
cproc/src/qt6_webengine/2026-10-27-a
  src/lib/qt6_webengine/src/3rdparty/
    gn/        -> Python bootstrap -> Ninja -> Linux gn
    chromium/  -> private source tree with V8 platform patch
                              |
              GN reads gn/v8.gn and gn/args.gn
                   |                      |
          //genode:host             //genode:target
          Linux C++ tools           genode-x86-g++
          Torque, mksnapshot        Genode libc and stdcxx
                   |                      |
                   +-- generated inputs ->+
                                          |
                               libv8_monolith.a
                                          |
          litehtml + Gumbo + native host -+
                                          |
                                      native_html
```

The source archive name is significant for provenance. It identifies the publisher's distribution of Chromium 122 and its Genode-specific modifications. `build-v8.py` uses the sibling `gn` and `chromium` source directories. The GN source provided by this distribution prints a version string supplied by `--qt-version`. That argument creates a version header. The host executable built in 200 Ninja actions and its dynamic section listed the Linux loader, libgcc and libc.

The Linux compiler builds the programs that execute during the build. Torque translates V8's builtin descriptions into generated sources. The snapshot generator creates initial engine data for the target. Both target and host use x64 here. Mixing Linux-generated object files directly into the Genode link would introduce the wrong ABI. `gn/BUILD.gn` defines the two toolchains separately using Chromium's `gcc_toolchain` template. The target selects the BSD configuration used by the Genode port, defines `__GENODE__` and uses the Genode cross compiler, API headers and large x86-64 code model.

`gn/args.gn` selects V8 lite mode and internal startup data. In this tree `V8_JITLESS` makes the jitless flag read-only and true. The default lite configuration omits WebAssembly and TurboFan. The host still requests a single-threaded platform. ICU is a separate data file. Disabling internationalization in this source archive caused a GN list operation to fail on `src/objects/js-display-names.cc`. Keeping ICU allowed the graph to generate without editing V8's file lists. The measured data file is 10,717,680 bytes.

The private tree construction only descends along `v8/src/base/platform/platform-posix.cc`. Each sibling is a symbolic link to its original source. The patch is applied to a temporary file before publishing the replacement. This keeps the signed depot tree reusable for the previous experiments and avoids copying the entire Chromium tree. `target.mk` places the monolith inside Genode's linker group with `--no-whole-archive`. The linker can select archive members needed by this application. An explicit target dependency ensures a changed archive triggers a new application link.

## Running and checking the finished implementation

The final Genode revision is `e0f1fc43202885fb2348217676490a0f2725f8fd`. The working source directory in the lab is `/home/manuel/code/others/sculpt-lab/source`. In a fresh research checkout the corresponding source is the `genode` submodule. For the commands below set `ticket` to the absolute path of GENODE-004 and launch a tmux session in a prepared Genode source tree.

```sh
./tool/build-sculpt-source "$ticket/sources" native
node "$ticket/scripts/02-page.mjs"
python3 "$ticket/scripts/06-audit-v8.py"
```

The directory argument is important. The native profile has its own list of 15 roots, 95 resolved binary archives and 197 source, API, package and data entries. The first native build used the previous browser manifest during development. Use the ticket manifest for the final implementation. See the laboratory instructions in the ticket README for preparing the cross compiler, boot components, build directories and source packages.

The first command produces two disks and checks each extracted depot. The second command compares both packaged scripts with the original program and runs them under Node. This is a host check. The third command reads the compilation rules, compiler dependency data, static archive, link map and ELF dynamic sections. These stages answer different questions. A reliable review should include the guest trace as well.

The final audit identified 6,521 Ninja input lines and 2,115 commands. The V8 archive contains 770 object members, including one `platform-posix.o`. Extracting that member and comparing its contents with the Genode compiler output established the exact match. The linker map then confirmed that the application took that archive member. The final client is 16,296,280 bytes. Its only direct dynamic dependencies are `ld.lib.so`, `libc.lib.so`, `libm.lib.so` and `stdcxx.lib.so`.

In the recorded runs both disks had the same 32 binary-directory paths and digests. The image checker inspected all depot paths, checked 28 ELF files on each disk, compared the read-only inputs and verified the boot loader. The separate disk digests identify each kernel configuration. The in-memory application does not require a Qt plugin or a QML engine. The local HTML runtime still uses the Genode C library, including its filesystem and anonymous mapping implementation.

### A short guest experiment

Start one kernel at a time in the lab. Use `sel4` for the single-CPU configuration or `hw` for the two-CPU base-hw case. The launch script creates a new tmux session and connects QEMU's monitor to a Unix socket. The image is opened in snapshot mode.

```sh
kernel=sel4
bash "$ticket/scripts/01-boot-native.sh" "$kernel"
tmux -L sculpt-lab capture-pane -pt "native-$kernel"
```

Wait until the serial output contains both loaded messages. Use F12 to display the windows. The desktop's focused title bar is brighter than the other one. The recorded seL4 run begins with Alpha focused. If Beta has focus, use Meta+Tab once before the first numbered observation to match that order.

```sh
mkdir -p "$ticket/sources/local"
frames=$(mktemp -d "$ticket/sources/local/frames.XXXXXXXX")
capture="$ticket/scripts/03-capture.py"
python3 "$capture" "$kernel" start --frames "$frames" \
    --settle 1.2 --sequence f12
```

At this point inspect the initial frame. The optional focus switch uses the same capture command with a new prefix and the key name `meta_l-tab`. For an ordinary replay either initial focus works. Continue with the complete sequence.

```sh
python3 "$capture" "$kernel" "$kernel-final" \
    --frames "$frames" --settle 1.2 \
    --sequence frame ret meta_l-tab ret meta_l-tab ctrl-q ret ctrl-q
python3 "$ticket/scripts/04-check-native.py" "$kernel" \
    "$ticket/sources/native-$kernel.log" --frames "$frames"
printf 'quit\n' | socat - "UNIX-CONNECT:../native-$kernel.sock"
```

The capture program uses the 20 ms key holds that avoided duplicate input in earlier trials. The 1.2 second interval gave the recorded machine time to repaint. A faster or slower development machine may need a different interval. The checker compares the two 464 by 480 rectangles beginning at (24, 140) and (536, 140). A change to the title bars has no effect on those regions.

| Observation | seL4 | base-hw |
|---|---|---|
| First client submitted | Alpha 42 | Beta 110 |
| Second client submitted | Beta 110 | Alpha 42 |
| First parent-confirmed exit | Alpha 0 | Beta 0 |
| Next submission | Beta 120 | Alpha 43 |
| Final parent-confirmed exit | Beta 0 | Alpha 0 |
| RAM per client before the first close | 36.14 MiB | 34.68 MiB |
| Capabilities per client at that sample | 418 | 59 |

Both of the original native traces and the two standalone traces have the same complete image bytes for corresponding frames. These sixteen comparisons use the same kernel, input order and geometry on each side. The comparison with the older Qt browser concerns behavior. The new renderer changes the appearance.

A separate base-hw test edited Beta from 10 to an empty field. Pressing Enter left the displayed count at 100. Entering 7 and submitting produced 107. Clicking Add in Alpha produced 42 without changing the Beta rectangle. Closing Alpha and submitting Beta again produced 114. This sequence tests the entered amount and the lifetime of the page state. The [captured click](../sources/screenshots/click-alpha-01-frame.png) and [survival frame](../sources/screenshots/edited-close-02-ret.png) are in the ticket.

For the repeated test we used the number of submissions required to reach the next digit width. It takes 90 additions of 10 to go from 100 to 1,000. We verified every intermediate value, observed the closing of Beta, submitted Alpha once and closed it. In 22 reported samples per component Alpha stayed at 37,896,192 bytes and Beta went from 37,896,192 to 37,904,384. The change was 8 KiB and two capabilities. These are manager samples. They do not bound unobserved peaks or prove that all memory is reclaimed. The [four-digit capture](../sources/screenshots/native-series-90-ret.png) shows the final layout.

The final clients still reported that `minherit` was unimplemented. During the shorter seL4 boot the kernel-specific Genode mapping code also logged 16 cache flushes, including six with the depot ROM service and the reason out of RAM. In `repos/base-sel4/src/core/include/vm_space.h`, follow `_map_frame` to the branch after `insert_page_frame` fails. The code can flush page entries and retry insertion. The clients later completed their traces. These messages are separate from the failure in V8's partial unmap.

## What a clean application build established

The original source tree already contained a WebEngine build. This made it necessary to test the application in a new directory without access through its expected build paths to the old products. The clean test supplied the ten Genode API directories, the imported source directories and tools, the existing font header and layouter descriptions, the application itself and the shared HTML template. It left out the host Qt tools, cproc binary archives and all previous GN output.

From the main prepared Genode root these are the three commands that implement the check. They require new clean build and staging directories.

```sh
bash "$ticket/scripts/07-clean-build.sh"
python3 "$ticket/scripts/13-compare-v8.py"
bash "$ticket/scripts/12-clean-image.sh"
```

The first packaging attempt exposed an error in the clean test setup. It flattened the path `raw/index.html` to `index.html`. Correcting that copy and resuming in the same directory let the HTML generation and audit run. The resulting GN, snapshot generator, ICU data and all 848 host objects agreed with the ordinary build. The two target sets of 770 objects differed only in `v8_snapshot_jumbo_1.o`.

The comparison reads the generated startup byte array, locates it in each linked executable and checks the full contents. In each client it is 328,147 bytes long. The programs differ at 11,014 positions inside that data and in the four-byte debug-file checksum. The comparison checks each debug checksum against the actual debug file before excluding it. Every remaining executable byte agrees. Running the same snapshot generator and seed again produced a third different array. We have localized the difference, but its underlying cause in the generator remains open.

The third command uses the existing Genode run option `--depot-dir` to select the clean application packages, then creates another seL4 disk. The program was the only changed entry in the 32-file binary inventory. Starting the launcher in `build/native-clean-guest` selected this new image. The initial input, focus sequence, observed values, parent exit statuses and eight complete screenshots agreed with the ordinary seL4 run. This is a successful behavioral repeat with different program digests.

## How close is this to keeping Blink?

The running desktop uses Chromium's V8. It does not run Blink, the Content embedder or the Chromium compositor. It therefore supplies a narrower environment than the original WebEngine desktop. This choice allowed us to take the exact form script all the way to a Genode window without building Qt.

The survey for the old Headless shell originally counted 263 missing Chromium source paths. Six were quoted by Ninja and were present on disk. After decoding the shell paths we found 257 missing out of 29,193. A second measurement used a distinct GN graph rooted at Blink core. The probe uses headless Ozone, private edits for Screen AI and Rust QR selection and an existing host Node binary. It disabled optional graphics and DevTools features whose inputs were unavailable. That graph declared 19,704 source paths, all present, and produced a dry run of 20,051 actions.

The successful dry run ends at a planned static archive. Only compiling it would expose missing transitive headers and porting problems in C++. A host would still have to supply scheduling, document initialization, input, layout and presentation, and the appropriate browser services. No application in this ticket is a general web browser. Further work to eliminate libc or to run on physical hardware is independent of Qt removal.

For a compact review use `bash scripts/14-replay.sh` from the ticket. The two full research chapters include annotated source references and screenshots. The [application chapter](../design-doc/02-running-html-applications-on-sel4-with-v8-and-litehtml.md) covers input, text and lifetime. The [build chapter](../design-doc/03-building-standalone-v8-for-genode-without-compiling-qt.md) covers the cross toolchains, allocator and experiment with Blink.
