---
Title: Qt free runtime investigation diary
Ticket: GENODE-004
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/scripts/02-page.mjs
      Note: Host-side execution of the packaged scripts
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/clean-comparison.txt
      Note: Startup data comparison
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/first-sel4-failure.txt
      Note: Original fault and binary identities
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/series-summary.txt
      Note: Long-run accounting
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/standalone-build.txt
      Note: Build sequence and packaging failure
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-17T10:17:14.965033601-05:00
WhatFor: ""
WhenToUse: ""
---

# Qt free runtime investigation diary


## Step 1: Identify the page contract and deliver the intern guide

I created the ticket and compared the existing browser graph with the two actual pages. The aim is an interactive HTML form running its original JavaScript. I chose litehtml with the retained V8 target objects for this experiment. This changes layout engines and leaves a full Blink port for separate work. I delivered the guide before implementing the guest.

### Prompt Context

**User prompt (verbatim)**

> /goal build the same demo but without qt. Create docmgr ticket + Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>  then implement and commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Baseline `fbd6d925b86900954e22a923b847aeef0bde3afd`. The guide and input survey are in this documentation commit.

### What I did

- Read the baseline code, V8 generated inputs, litehtml v0.10 at `9bc84b8b8d15a4e50f18b327aa30955048b441c2` and Genode GUI clients. Ran `ninja -C <output> -t inputs headless_shell` in tmux, extracted unique Chromium paths and compared against the source inventory. Wrote a guide with diagrams, references and an explicit acceptance trace.

### Why

- Headless would keep Blink but the measured graph still requires unavailable inputs. Reusing V8 keeps the original page computation and the previous engine build history.

### What worked

- The target has 163 direct V8 objects, embedded startup data and `icudtl.dat`. The retained Genode depot has Vera fonts and the TrueType reader. Docmgr doctor passed. `OK: uploaded GENODE-004 Building a Qt free HTML runtime on Genode and seL4.pdf -> /ai/2026/12/17/GENODE-004`.

### What didn't work

- `ls -l /dev/kvm` inside the sandbox gave `No such file or directory`. The host check found the device. `git ls-remote --tags https://github.com/litehtml/litehtml.git` returned `ssh: Could not resolve hostname github.com: Name or service not known` inside the sandbox. The authorized network retry succeeded.

### What I learned

- The 39 Headless subtree files were insufficient. Of 29,193 named paths in the wider inventory 263 were absent. The selected source archive can support a separate V8 link if its auxiliary libraries are supplied.

### What was tricky to build

- V8's platform libraries are thin archives and reference the original build directory. The guest must use the target objects, not tools compiled for the build host.

### What warrants a second pair of eyes

- Check that the native port keeps the inline script unchanged and that the final image check inspects plugin names and dynamic libraries.

### What should be done in the future

- Build the native app, test the live page and prove that Qt is absent from the disk.

### Code review instructions

- Start at `design-doc/01-building-a-qt-free-html-runtime-on-genode-and-sel4.md` and `sources/headless-survey.txt`.

### Technical details

- The guide is 3,863 whitespace-delimited words with frontmatter. The upload receipt verifies delivery to the cloud. Physical tablet synchronization was not tested.

## Step 2: Cross-link the retained V8 engine without Qt

I isolated the target inputs and built a minimal Genode application against V8. I then started the complete client build. A successful link says nothing about whether the guest can start V8, execute the script or draw. The disk and guest checks remain separate.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Guide commit `ca0f827`. Guest changes are still under test.

### What I did

- Created `repos/gems/experiments/native_html` with an x86-64 depot build, imported litehtml and its Gumbo parser, and selected target object and archive paths for V8, ICU, zlib and Abseil. Started the application via `Libc::Component::construct`. Ran `./repos/gems/experiments/native_html/build` in tmux.

### Why

- The Linux tools used when generating the snapshot cannot run in the guest. The paths need to point at the target object group in the retained build. The port's original ABI and C++ runtime have to agree across the boundary.

### What worked

- The probe linked and `readelf -d depot/lab/bin/x86_64/native_html/local/native_html` listed only ld.lib.so, libc.lib.so, libm.lib.so and stdcxx.lib.so. The response file has 308 paths. After sharing role generation, both old documents passed cmp against the installed Qt demo.

### What didn't work

- The second invocation compiled every dependency again despite KEEP_BUILD_DIR. `tool/depot/mk/build_bin_archive` depends on `wiped_build_dir`. I changed subsequent invocations to run make in the retained application tree when the declared APIs are unchanged.

### What I learned

- The depot front end's keep flag retains output on completion. Its initial rule still recreates the build directory. Incremental builds need the generated build Makefile.

### What was tricky to build

- Genode expects a .cc suffix. The build maps litehtml's .cpp files into the private build directory with symlinks and uses its bundled Gumbo .c files directly.

### What warrants a second pair of eyes

- Verify the C++ preprocessor choices against the target GN file and ensure the final executable is the current build, not the minimal probe.

### What should be done in the future

- Finish the full client link, prepare the images and record evidence from the guest.

### Code review instructions

- Inspect `native_html/build`, `src/app/native_html/target.mk` and the common `html_window/counters.inc`. Repeat `readelf -d` after the final link.

### Technical details

- The initial link used the existing source-built V8 and a fresh Genode build of litehtml. No prebuilt Qt library was linked. The diagnostic map is in `build/native-objects/native.map`.

## Step 3: Test the full host and isolate a V8 mapping fault on seL4

The two native components reached V8 startup under seL4. Both stopped in the same memory allocation routine before producing the Ready state. I recorded the fault address with the original disk identity, then changed the private V8 platform build so it could use Genode's actual mapping semantics.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — `77ca6fc` links the native host. `1167657` deploys it and verifies the extracted depot. The V8 source patch is a separate change.

### What I did

- Implemented a litehtml document container, supplied the requested page operations from host.js and connected input, framebuffer and lifecycle code. Built with `./tool/build-sculpt-source build native`. Compared the script bytes and exercised the two programs with `node scripts/02-page.mjs` from the worktree using the ticket's absolute script path. Read back both disks. Booted the seL4 image and captured fault evidence.

### Why

- Dependency names alone cannot demonstrate successful browser execution. The guests, not the host runtime, have Genode libc and the embedded V8 snapshot.

### What worked

- Both generated programs produced the expected results in the host unit test, including an edited amount of 7, a blank field and button activation. Both original disk inventories matched. The stricter audit reported 28 ELF files and rejected a synthetic libQt6Core.lib.so. Each guest client reached `native V8 12.2.281.28`.

### What didn't work

- During compilation `native_html/build` failed with `error: use of deleted function ‘void Genode::print(Output&, char*)’`. I used a const pointer for the exception message. At runtime both children reported `munmap: failed to lookup mmap region for address 0x405e00000` and `exception 3` at `ip=0x28d8b9e`. See `sources/first-sel4-failure.txt`. The new platform build has yet to pass guest testing.

### What I learned

- `addr2line -Cfie <unstripped-native_html> 0x28d8b9e` identified `v8::base::OS::Allocate`. The link map placed its start at 0x28d8a60. Disassembly showed int3 at 0x28d8b9d followed by ud2. The routine rounds and unmaps partial ranges. Genode's anonymous munmap expects an original start address and frees that allocation.

### What was tricky to build

- This failure is in the standalone V8 platform, separate from the earlier Chromium PartitionAlloc message. Rebuilt one object via `ninja -t commands obj/v8/v8_libbase/platform-posix.o` in the original GN directory, substituting a private patched source and output. The exploratory build disables JIT and retains the 2 MiB libc alignment.

### What warrants a second pair of eyes

- Check that the old platform object does not also enter the link. Tail release retains backing until full free. Confirm that V8 executes the original inline script in the actual guest.

### What should be done in the future

- Rerun on both kernels and check the event sequence, visible values, input edits and the parent records.

### Code review instructions

- Compare `repos/libports/src/lib/libc/file_operations.cc` with V8's `src/base/platform/platform-posix.cc`. Review the old disk hashes before interpreting instruction addresses from another link.

### Technical details

- First seL4 boot used KVM, q35, a single virtual CPU and 8192 MiB. The first application executable had digest `67e8d3c9fd51ea18476b26e50290dc635541828826367330a146f9fe6336b37e`.

## Step 4: Recover V8 startup and exercise both independent windows

The patched V8 allocator reached the application script in both guests. The first complete run used selected objects from the GENODE-002 target build. Neither disk contained a Qt runtime. I kept this run under `sources/reused-v8` so a later rebuild of the engine cannot change its evidence.

The keyboard trials began in opposite windows. A separate base-hw trial exercised a blank amount, a new amount and a real pointer click. After Alpha closed, Beta still added the edited amount.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Genode `998a75b6e3de6d38d456fa4c24c0517a32e01060`. Ticket scripts 03 through 05 and guest captures accompany this entry.

### What I did

- Recompiled `platform-posix.cc` with the cross toolchain and placed its object before the thin platform archive. A link map search found the replacement and no original platform object. I enabled `--single-threaded --jitless`, built both images with `./tool/build-sculpt-source build native` and ran each in its own tmux session using `scripts/01-boot-native.sh`.
- Recorded eight 1024 by 768 screenshots per guest with `scripts/03-capture.py`. Ran `scripts/04-check-native.py` on each complete serial log and again on the numbered excerpts from `scripts/05-events.py`. The two reports matched byte for byte.

### Why

- The original aligned allocation could release more than the requested prefix on Genode. This build asks libc for alignment, retains whole allocations until full free and clears decommitted bytes in place. The scope is a single-threaded interpreter for trusted local documents. This code makes no claim about an unrestricted JavaScript workload.

### What worked

- On one seL4 vCPU, Alpha went from 41 to 42, Beta from 100 to 110, Alpha exited, then Beta reached 120 before exiting. On two base-hw vCPUs, Beta went first and the surviving Alpha reached 43. The parent recorded exit value 0 for both children in each run. The first changes involved 1,448 Alpha pixels and 1,982 Beta pixels. The inactive rectangle had zero changed pixels on every submission.
- In a third boot I cleared Beta with two Backspaces. Enter kept 100 and Ready. Enter after 7 gave 107. With the pointer over Alpha's Add button, `mouse_button 1` and `mouse_button 0` produced 42. Closing Alpha and pressing Enter in Beta gave 114. See `sources/reused-v8/edited-events.txt` and the [post-click frame](../sources/reused-v8/screenshots/click-alpha-01-frame.png).

### What didn't work

- On startup the serial console printed `Warning: Libc RNG not configured`, `Warning: minherit: minherit not implemented` and `Warning: disabling flag --expose_wasm due to conflicting flags`. No illegal access or pager exception recurred. The unconfigured RNG uses the timestamp fallback in `repos/libports/src/lib/libc/getrandom.cc` even though the VFS already exports an entropy-backed device.

### What I learned

- The last manager samples before the first close on seL4 charged each client 37,310,464 bytes (35.58 MiB) and 416 capabilities. The base-hw clients each used 35,811,328 bytes (34.15 MiB) and 61 capabilities. The 2 GiB configured ceiling is a separate quantity. The old WebEngine applications also differed in layout, graphics, service and JavaScript configurations, so these figures cannot isolate a Qt overhead.

### What was tricky to build

- Sculpt's pointer filter applies acceleration to relative PS/2 movement. The sequence `mouse_move -10 4`, `mouse_move -96 23`, `mouse_move 16 -16` put the pointer near (419,402) inside the left Add rectangle. I inspected each frame before sending the press. A held key can repeat. The 20 ms hold from GENODE-003 and a 1.2 second observation interval yielded one change per Enter in all recorded traces.

### What warrants a second pair of eyes

- Review the mapping changes, in particular the resident tail until full release and the absence of ordinary page protection on this Genode port. The component closes a V8 context and isolate before sending its exit request. Only the parent's record proves that the process exited.

### What should be done in the future

- Configure libc's RNG, then try building V8 from the extracted Chromium sources without using the previous WebEngine objects. The runtime already excludes Qt. This additional check addresses build provenance.

### Code review instructions

- Read `sources/reused-v8/disks.txt`, compare `sel4-events.txt` and `hw-events.txt` there, and replay each with `python3 scripts/04-check-native.py sel4 sources/reused-v8/sel4-events.txt --frames sources/reused-v8/screenshots`, substituting hw for the control. Inspect the visible values in frames 01, 04 and 07 independently.

### Technical details

- The two readbacks each checked 28 ELF files, all depot paths and 32 binary-archive files. The native executable digest was `07b37d64d8d81a1f5a46c0047dda9f80eac0aea229c6ab5df82ad8358c0f1041`. The four direct libraries were `ld.lib.so`, `libc.lib.so`, `libm.lib.so` and `stdcxx.lib.so`.

## Step 5: Separate the V8 build from WebEngine's build products

The first working guest linked target objects that had been compiled during GENODE-002. Those objects had no Qt runtime dependencies, but an intern following that recipe would still need a WebEngine build directory. I tested Chromium's V8 static library target in its own GN graph, then bootstrapped the matching GN executable directly from source.

The new graph uses only the GN and Chromium subdirectories of the Genode WebEngine source archive. The guest library build is still in progress at the time of this entry. The separate run records for the working version remain under `sources/reused-v8`.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Genode `ea373182347bc3dcaf054478f33d3a828de11032`. The two original guest traces are in research commit `eca7776722e41457e114ead73b0a9e556ffcceaf`.

### What I did

- Set the GN dotfile's root to `//v8:v8_monolith` and used Chromium's `gcc_toolchain` template for the Linux build programs and Genode target. Selected V8 lite mode, embedded startup data and ICU. Set a separate output root, `build/native-v8`. Kept the publisher's original files untouched by linking sibling directories and applying the platform patch to one private source file.
- Ran `ninja -C build/native-v8/verify -n v8_monolith icudtl.dat` and compared `ninja -t inputs` against the first standalone graph. Derived a new native depot manifest with the existing `tool/depot/dependencies` command. It includes the local application and removes the Falkon root.

### Why

- The previous response files contained WebEngine and Chromium objects together. Selecting V8 by path was useful to bring up the first two components. A dedicated static V8 target lets GN compute its own dependencies, including code generators, for the new build.

### What worked

- GN compiled and linked in 200 Ninja actions. `readelf -d build/native-v8/gn/gn` showed only libgcc_s.so.1, libc.so.6 and ld-linux-x86-64.so.2. Both the original host GN and the new one produced the same 6,521 input paths and identical target V8 base rules. The configured graph generated 1,641 targets from 363 files and a 2,115 step dry run. A Python digest of ICU data matched `sha256sum`.
- The revised manifest has 15 roots, 95 binary archives including the native client and 197 source, API, package and data archives. The sole qt6 entry in the latter is the source container for Chromium and GN. The former 113 binary archives lose 19 and gain one.

### What didn't work

- With `v8_enable_i18n_support=false`, GN reported `ERROR at //v8/BUILD.gn:5778:5: Item not found` trying to remove `src/objects/js-display-names.cc`. Setting `use_jumbo_build=false` alone produced the same error. Keeping ICU removed it. Chromium also asserted `Chromium does not use BRP without PA-E`, which required turning off backup reference pointer support when using Genode libc allocation.
- An initial `python3 .../gn/build/gen.py --out-path ... --no-last-commit-position --allow-warnings --cc /usr/bin/cc --cxx /usr/bin/c++` ended with `TypeError: can only concatenate str (not "NoneType") to str` in WriteGenericNinja. Providing `--ld /usr/bin/c++ --ar /usr/bin/ar` fixed generation. The distribution's `gn_main.cc` requires a version header, so the bootstrap also passes its original version label.

### What I learned

- Specifying `use_qt=false` was unnecessary here. GN reported that the argument had no effect because this graph never loaded the Qt toolkit configuration. I removed the unused argument and checked the generated commands. V8's `src/flags/flag-definitions.h` makes jitless read-only and true for this build.

### What was tricky to build

- The Chromium tree sets `-g2` even under its `no_symbols` configuration. The compiler commands confirmed that the toolchain's trailing `-g0` takes precedence. This matters with 8.6 GiB of filesystem space initially available. I retained the original merge limit of eight source files, and four concurrent Ninja jobs as in the stable Genode client build. The separate GN probe ran two host jobs concurrently.

### What warrants a second pair of eyes

- Check that the startup data and generated Torque code use the Linux compiler for the programs that run during the build. They must describe the same V8 flags and x64 layout used by the Genode archive. Confirm that the standalone monolith supplies the only linked platform object.

### What should be done in the future

- Finish the standalone archive, link it to the GUI client, recheck both disks against the new manifest and repeat the input and closure checks. The dedicated build should supersede the old object selection in the main script.

### Code review instructions

- Start with `repos/gems/experiments/native_html/gn/v8.gn`, `gn/args.gn`, `gn/BUILD.gn` and `build-v8.py`. Compare `sources/roots` and `sources/closure` to GENODE-002. Inspect `scripts/06-audit-v8.py` for the separate link and compiler checks.

### Technical details

- The private V8 target build consumes the cproc C library API from 2026-10-27 and C++ library API from 2026-09-28. GN uses the freebsd OS label with Genode cross-compiler flags, headers and the Genode-specific V8 platform implementation. The label selects BSD conditionals in Chromium.

## Step 6: Exercise repeated submissions and correct the Headless comparison

A longer seL4 run crossed the first change in the width of Beta's decimal output. I also found and corrected a six-file overcount in the initial Headless investigation while preparing the requested vault reports. These are separate measurements. One describes a running Genode component, the other describes an old Chromium build graph.

### Prompt Context

See Step 1 for the original request.

**User prompt (verbatim)**

> don't forget to write vault reports.

> are you removing the render stack of chromium?

**Assistant interpretation** — Preserve the working runtime evidence in the vault and identify precisely what replaced the Chromium renderer.

**Inferred user intent** — Distinguish a JavaScript engine port from a browser port and make each test independently reproducible.

**Commit (code)** — Measured guest built at Genode `998a75b`. Build-graph investigation at `ea37318`. This research commit contains the serial and inventory checks.

### What I did

- Booted the original working native seL4 disk again. Beta had the brighter title. Sent one Enter per frame using `scripts/03-capture.py`, 90 times. Closed Beta, submitted Alpha once and closed Alpha. Used `scripts/08-check-series.py` on the full log and on a reduced log made with `scripts/05-events.py --series` (the log path precedes the option). Compared the reports with `cmp`.
- Recomputed the old Headless inventory using `python3 scripts/09-headless-inputs.py` from the Genode root, resolving every path relative to the original GN build directory.

### Why

- The threshold 1,000 is the first four-digit value reached from 100 using steps of 10. That gives exactly (1000 − 100) / 10 = 90 inputs. A larger width tests layout as well as the sequence of V8 updates. The desktop manager's samples also let us look for an increase in the charge to the active component.
- An inventory of missing browser inputs can affect a choice of renderer. It should be checked against individual files, including names containing shell punctuation.

### What worked

- The trace contained all 90 consecutive values and the parent confirmed both exits. In 15 samples per client, Alpha remained at 37,310,464 bytes and 416 capabilities. Beta rose from the same baseline to 37,597,184 bytes and 421 capabilities. The difference was 286,720 bytes or 280 KiB. [The last submission](../sources/reused-v8/screenshots/reuse-series-90-ret.png) showed 1,000 without clipping. The surviving Alpha displayed 42.
- After shell decoding, 28,936 of the 29,193 Headless source paths existed. The 257 missing paths comprised 233 sync, 22 invalidation, one policy and one omnibox file. The [corrected inventory](../sources/headless-inputs.txt) contains every name.

### What didn't work

- The original `ninja -t inputs headless_shell` comparison included a final apostrophe in six filenames containing @. The uncorrected total of 263 in Step 1 and the first delivered PDF is too high. A direct file lookup of each decoded path succeeded. I amended the design guide and retained the original raw count for the history.
- A first Mermaid label probe using Node alone returned `DOMPurify.addHook is not a function`. Using the installed jsdom to provide a document before importing Mermaid let the same labelled flowchart parse.

### What I learned

- A growing charge is compatible with heap growth, caches or retained backing. One series of manager samples cannot locate an allocation or prove a leak. The native renderer uses litehtml and a local paint implementation. It omits Blink, Chromium compositing and Qt. The original WebEngine deployment remains separate.

### What was tricky to build

- The serial and screen records answer different questions. Comparing the two empty-input frames byte for byte showed that Enter left the visible document unchanged. Comparing the Beta rectangles before and after the Alpha pointer press yielded zero changed pixels. The independent runtime record then confirmed each component's lifetime.

### What warrants a second pair of eyes

- Review `scripts/09-headless-inputs.py`, particularly the use of `shlex.split` before extracting the portion below the Chromium source root. Review `scripts/08-check-series.py` to see the exact sample window. The samples do not include startup or the sibling's post-exit state.

### What should be done in the future

- Publish the revised guide and results together so the corrected inventory is available on the tablet. Complete the source build and repeat the same test on the final executable. Describe the rendering substitution explicitly in both reports.

### Code review instructions

- From the ticket directory run `python3 scripts/08-check-series.py sources/reused-v8/series-events.txt`. Inspect the 89th, 90th and 92nd frames. Compare the rendered values to the verified arithmetic rather than relying on their presence alone.

### Technical details

- The 90 inputs and the three later actions used the same 20 ms holds and 1.2 s settling interval as the shorter trace. The original captures remain in the ignored `sources/local/reuse-series` directory. Three representative frames, all measured client samples, and the event records are versioned.

## Step 7: Separate retaining Blink from running the counter application

The question about removing Chromium's rendering code led to a narrower experiment. Can the same source distribution generate a Qt-free build graph for Blink core? The existing WebEngine build had already compiled Blink with its own configuration. That cannot answer the question for a different configuration. I kept the new graph independent from both running counters and the V8 build.

The second part of this step moved the native client from the earlier WebEngine object list to the newly defined standalone V8 target. The application link and guest tests for this revision are pending at this checkpoint.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Genode `ea373182347bc3dcaf054478f33d3a828de11032` and `e0f1fc43202885fb2348217676490a0f2725f8fd`. The graph probe and its receipts live here in GENODE-004.

### What I did

- Used a private GN root for `//third_party/blink/renderer/core:core`. Imported the Chromium dotfile, selected headless Ozone, removed the V8-only lite and monolithic overrides, and retained the Genode target toolchain. Ran `scripts/10-blink-core.py` again from a fresh probe directory with the host Node executable.
- Switched `target.mk` to `libv8_monolith.a` and deleted the old one-off platform compiler. Configured the libc RNG path, kept the existing VFS random device and dropped the redundant runtime jitless flag. Extended the disk inspector to catch QML files and Qt prefixes after file-name separators.

### Why

- The old Headless shell inventory covers services that a lower-level layout library might never need. Computing the direct graph answers a narrower dependency question. Separating the two source trees keeps changes to a possible future renderer out of the tested client.

### What worked

- GN generated 19,584 targets from 3,182 files. Ninja planned 20,051 actions ending with `libblink_core.a`. I decoded 66,449 named inputs, including 19,704 paths below the probe source root. Each of those source paths existed. The generated core rule contained neither `-DTOOLKIT_QT` nor `QtWebEngineCore`. The [dry run](../sources/blink-core-dry-run.txt) records the terminal actions.
- `bash -n tool/check-sculpt-image` passed. The new regular expression caught all eight Qt-related samples including `example.qml` and `vfs_qtwebengine_shm.lib.so` and passed four controls.

### What didn't work

- The [earlier attempts](../sources/blink-core-obstacles.txt) encountered a missing Linux Screen AI resource group, Rust QR bindings, Dawn's Vulkan dependency, a missing dependency edge for `visual_debugger.h` and the DevTools esbuild executable. The first generated inventory was short by 282 source paths, comprising 280 SwiftShader inputs and two host programs.

### What I learned

- The 257 absent paths for the older browser shell do not prevent generating this particular graph. A zero count from `ninja -t inputs` only tests named sources. Headers discovered by compiling, generated file contents, linker requirements, compositor output and renderer startup remain untested.

### What was tricky to build

- I disabled the SwiftShader targets and fast DevTools bundle, supplied the existing host Node path, removed the test-only Linux Screen AI data dependency and made the QR generator's Rust selection depend on `enable_rust`. The last two edits apply only to the probe's private files. Disabling a runtime service alone had left GN resolving the test dependency.

### What warrants a second pair of eyes

- Check the effect of importing `//.gn` before selecting the target and the two GN edits in `scripts/10-blink-core.py`. Inspect the distinction between the GN target count and Ninja's execution plan. Calling a successfully generated graph a working Blink port would be inaccurate.

### What should be done in the future

- Test a compiled Blink target and a native embedder in a separate experiment. For the present ticket finish both builds of V8, check the selected platform object and repeat the original GUI traces with the independent build.

### Code review instructions

- From the Genode root locate `build/native-v8/gn/gn` and run `python3 "$ticket/scripts/10-blink-core.py" /home/manuel/.nvm/versions/node/v24.18.0/bin/node` with `ticket` pointing to GENODE-004. Inspect `build/blink-core-audit/out/obj/third_party/blink/renderer/core/core.ninja` and compare the counts with the saved output.

### Technical details

- The probe stops at `ninja -n` and the inventory. The output directory is independent of the application build. The only generated binaries it needs from the V8 work are host tools. The GN graph for the native demo still starts at `//v8:v8_monolith`.

## Step 8: Link the independent V8 archive and compare the two disks and sixteen frames

The standalone graph produced `libv8_monolith.a`. I linked the client using that library, rebuilt the two disks from the native manifest and repeated the short traces. The independent rebuild from a clean application directory was still compiling during these tests.

The separate [seL4 run](../sources/sel4-replay.txt) and [base-hw run](../sources/hw-replay.txt) each used eight captures. All sixteen PNG files were byte-for-byte identical to their counterparts from the first native implementation.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Genode `e0f1fc43202885fb2348217676490a0f2725f8fd`, following the GN definition in `ea373182347bc3dcaf054478f33d3a828de11032`. Research `aa38d68` records the separate Blink probe.

### What I did

- Ran `./tool/build-sculpt-source "$ticket/sources" native` from the Genode checkout. This bootstrapped GN from its sources, refreshed the existing target after moving the TLS flag out of C invocations, recompiled the client, verified the 95 binary dependency paths and checked the on-disk files.
- Ran `node "$ticket/scripts/02-page.mjs"` and `python3 "$ticket/scripts/06-audit-v8.py"`. Compared the object extracted with `ar p` to the platform object built by the Genode compiler, inspected the rule and its compiler dependencies, checked five feature values and required the map to show the platform member in the final link.
- Booted each guest in snapshot mode. Both opened with Beta focused. I selected Alpha with Meta+Tab on seL4 before the first recorded frame so both runs would start with the same focus orders as the corresponding older traces.

### Why

- The small guest, a working build and a tested independent rebuild are three different claims. Comparing all recorded PNGs makes it possible to distinguish changed appearance from a change to the executable that produces the same observer-visible behavior.

### What worked

- The initial engine build completed all 2,115 actions. The refreshed archive measured 53,281,518 bytes with 770 members. Its sole platform member and the separately produced target file had digest `6c66c28210cb49ad1b5e8be397e5744563edc821204a67ebdc8a06121e369455`, distinct from the Linux object. The linker map referenced this member. See [standalone audit](../sources/standalone-audit.txt).
- Both disks had the same [32 binary files](../sources/native-binaries.sha256) and passed the check on 28 ELF files plus all depot names. The [seL4 capture](../sources/screenshots/sel4-final-04-ret.png) shows 42 and 110. Beta reached 120 after Alpha closed. In the [base-hw capture](../sources/screenshots/hw-final-07-ret.png) Alpha reached 43 after Beta closed. Each supervisor confirmed both exit codes were zero.

### What didn't work

- The old RNG and Wasm warnings disappeared, but each client still reported an unimplemented `minherit`. The short seL4 run had 16 mapping-cache warnings across services, including six saying `depot_rom out of RAM`. I kept these in the [numbered events](../sources/sel4-events.txt). The desktop preparation shell also logged unknown descriptors for `fcntl` and exited with value zero. The guest logs are not warning-free.

### What I learned

- `repos/base-sel4/src/core/include/vm_space.h` emits the cache warning while flushing the page-table registry. In the failed insertion path `_map_frame` tries the insertion again. The clients subsequently loaded and ran. The string alone does not diagnose exhaustion of all 8 GiB of guest RAM. The earlier V8 exception and these warnings originate in different layers.

### What was tricky to build

- The fresh linker produced a 16,296,280 byte client, down from 29,410,776 bytes, yet each seL4 client was charged 37,896,192 bytes versus the earlier 37,310,464. Depot ROM fell from 53,747,712 to 40,550,400 bytes. Keep code size, service charge and per-component usage separate when comparing the two implementations.

### What warrants a second pair of eyes

- Inspect `scripts/06-audit-v8.py` for the names checked, the selected Genode compiler command and the platform object comparison. The audit is bounded to the named files and build tools. It does not track every host file open or prove isolation against untrusted pages.

### What should be done in the future

- Finish the 90-submission run and the edited-input trace on the independent build. Compare the fresh build's artifacts and preserve the result even if some digests differ.

### Code review instructions

- From the ticket's `sources` directory run `sha256sum -c frame-pairs.sha256`, then `(cd reused-v8 && sha256sum -c ../frame-pairs.sha256)`. From the ticket root run `python3 scripts/04-check-native.py sel4 sources/sel4-events.txt` and repeat with `hw`. The checks also ran against the complete serial logs before extraction.

### Technical details

- `scripts/01-boot-native.sh` runs q35 with KVM, one CPU on seL4 and two on base-hw. The first two nonzero Enter changes were 1,448 pixels in Alpha and 1,982 in Beta, in the order determined by initial focus. The focus-only transitions changed zero pixels inside the measured client rectangles. The host, engine, client, ICU and disk identities are in [the build audit](../sources/standalone-audit.txt) and [disk readbacks](../sources/disks.txt).

## Step 9: Repeat the edited form, pointer and four-digit tests with the independent client

I started two fresh guests from the new disks. The initial focus was Beta in both. One run checked the series of 90 amounts on seL4. The other checked the blank input, edit, mouse and sibling lifetime on base-hw. The full runs and the reduced records passed their respective checkers.

I also pushed the source revision to the private GitHub branch, verified the remote Git object name and checked it out in the clean submodule. I did not change the upstream Codeberg branch.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — `e0f1fc43202885fb2348217676490a0f2725f8fd` on `github/sculpt-source`. The parent research commit pins that exact tree.

### What I did

- Recorded all 93 actions on seL4. The [ninetieth addition](../sources/screenshots/native-series-90-ret.png) makes the fourth digit visible. On base-hw I sent Backspace twice, Enter, 7 and Enter. I moved the pointer inside Add and pressed and released the left button. I closed Alpha, submitted Beta again and closed Beta.
- Wrote `scripts/11-check-edits.py` and ran it on both builds. An ImageMagick RGB crop probe reproduced the same hash before and after the blank submission. Beta's submitted crop also matched its crop after the click on Alpha. The checker compares the complete event sequence and both client rectangles at the relevant times.

### Why

- A correct fixed increment is consistent with a hard-coded implementation. A user edit, validation of the empty value and repeated addition of the edited amount check the behavior of the page with new input. Reusing the same long sequence also exposes a change in resource usage while keeping the visible workload fixed.

### What worked

- All 90 values were present in order. Beta exited with zero, Alpha reached 42, then exited with zero. Across 22 manager samples per client, Alpha stayed at 37,896,192 bytes and 418 capabilities. Beta increased by 8,192 bytes and two capabilities, ending at 37,904,384 and 420. Frames 89, 90 and 92 matched the corresponding older PNGs byte for byte.
- The [edited trace](../sources/edited-events.txt) recorded an unchanged empty form and counts 107, 42 and 114 in the expected order. Both parent exit records were zero. See [after the pointer press](../sources/screenshots/click-alpha-01-frame.png) and [the surviving counter](../sources/screenshots/edited-close-02-ret.png).

### What didn't work

- The two edited runs did not have byte-identical click and survivor images. The pointer landed at a different position in Alpha. A pixel comparison found exactly 178 different pixels in each pair, confined to columns 394 through 432 and rows 403 through 422. That area falls entirely in Alpha's button rectangle before closing. The remaining client was unaffected.

### What I learned

- The small measured growth in the active component is different from the earlier 280 KiB increase. Sample counts and pre-existing heap capacity can differ. Neither sequence by itself identifies the allocations responsible or establishes a long-term growth rate.

### What was tricky to build

- QEMU relative mouse motion depends on the current pointer state. I captured its position after the motions and verified that it lay inside the measured button before pressing it. Testing the post-press pixels inside Beta avoids treating pointer placement as a change to the second document.

### What warrants a second pair of eyes

- Inspect the status checks when the amount is empty and the explicit ordering of close and surviving input. Review `sources/series-summary.txt` and its input file `sources/series-events.txt` before drawing any conclusion about memory reclamation.

### What should be done in the future

- Finish the fresh build comparison and write the independent build and guest results into the companion guide and full articles. Preserve the original reMarkable PDF when uploading the revised edition.

### Code review instructions

- Run `python3 scripts/11-check-edits.py sources/edited-events.txt` and `python3 scripts/08-check-series.py sources/series-events.txt` from the ticket directory. Repeat with the files under `sources/reused-v8`. Check `git -C genode rev-parse HEAD` from the research repository.

### Technical details

- The pointer sequence in this run used `mouse_move -10 4`, `mouse_move -96 23` and `mouse_move 16 -16`. The observed pointer tip was near (394,408). I compared the frames using `convert … -depth 8 rgb:-` and grouped differing triplets by their position in 1024-pixel rows. The three retained series frames and the five edited snapshots with earlier equivalents support comparisons without the full capture stream.

## Step 10: Locate the snapshot differences and boot the clean application independently

I completed the separate application build without the previous GN, Qt or WebEngine build products. Its executable had the same file length as the ordinary build but a different SHA-256. I compared the object files, generated startup data and debug-file checksums, then assembled a separate seL4 disk with the clean executable.

This experiment identifies a specific source of binary variation and tests the affected executable. The working images remain separate. I have not established a bit-reproducible build.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Genode `e0f1fc43202885fb2348217676490a0f2725f8fd`, pinned by project `d5ff759eb7f763a09931a0939fd3d02fd1378f3e`. Scripts 07, 12 and 13 and the new receipts follow in the project.

### What I did

- Used `scripts/07-clean-build.sh` to construct a directory containing the Genode tools and base repository, application sources, exactly ten cproc API directories, pinned external sources and layouter data. No host Qt SDK or cproc binary output was present. Compiled the Linux GN tool in 200 actions and the V8 archive in 2,115. The Genode application compiled and linked independently.
- Checked the original and clean programs with `scripts/13-compare-v8.py`. Compared both Ninja object sets, the GN and snapshot tools and the generated assembly. Decoded each `snapshot.cc` byte array and checked its complete value against that executable's `blob_data` section. Verified the GNU debuglink CRC against the associated debug file. Repeated the snapshot generator in a scratch directory.
- Probed the actual `cmd_arg_first` and `depot_dir` Tcl procedures. They returned the requested alternate path. I used `--depot-dir` in `scripts/12-clean-image.sh` to assemble a third disk with the clean lab packages, booted it from `build/native-clean-guest` and repeated the Alpha-first sequence.

### Why

- A new tree tests missing host prerequisites. A digest mismatch requires inspecting the two products before claiming reproducibility. Loading the independently linked application tests the altered startup data under Genode.

### What worked

- The [fresh audit](../sources/clean-audit.txt) passed. All 848 host objects matched, as did 769 of 770 target objects. Only `v8_snapshot_jumbo_1.o` differed. Each client's snapshot occupied 328,147 bytes at file offset 14,071,984. Exactly 11,014 positions differed in the two arrays. The remaining executable bytes matched except for the four verified debug checksum bytes at 16,294,156.
- The extracted [fresh disk](../sources/clean-disk.txt) changed only the client among 32 binary entries. Both clients ran, each used 37,896,192 bytes and 418 capabilities before closing, and both parent exit codes were zero. All eight [clean frames](../sources/clean/screenshots) matched the ordinary seL4 frame digests.

### What didn't work

- The clean-build setup originally copied `raw/index.html` directly into `html_window`. After linking, packaging stopped with `sed: can't read repos/gems/experiments/html_window/raw/index.html: No such file or directory`. I checked that the misplaced file matched the original, corrected the script and installed the two shared files at their correct relative paths. Rerunning in the same clean directory completed packaging and the checks. Both Ninja invocations reported no work to do on the retry.
- A repeat with the same snapshot generator and seed 314159265, writing to separate output files, produced a third distinct byte array of the same length. The generated assembly was identical. The [comparison](../sources/clean-comparison.txt) records the observation. I have not isolated a cause inside the serializer.

### What I learned

- The first V8 build gave a distinct archive digest even though the cross compiler produced an identical platform member. Comparing just GN versions or ELF lengths would have missed this. Execution and exact file identity must be reported individually.

### What was tricky to build

- The Genode image checker resolves paths relative to its own directory. The alternate staging area contains a copy of the same checker, a link to the prepared boot inputs and a depot selecting the clean local packages. Its publisher's writable index and image directories are private. The original clients, disks and compiler inputs remained available for a direct comparison.

### What warrants a second pair of eyes

- Review the positive checks in `scripts/13-compare-v8.py`. It verifies that the skipped data really is the binary's startup array and that each CRC matches its corresponding debug file. It zeroes only the two regions in memory for the comparison. It never edits an ELF file.

### What should be done in the future

- If exact repeatability becomes a goal, instrument the startup serializer before modifying its output. Review memory pressure separately from script correctness. Repeating the clean procedure from an empty operating system installation would test preparation of the compiler and source archives.

### Code review instructions

- Read `sources/standalone-build.txt`, run the clean event and frame checks through `scripts/04-check-native.py` and compare `sources/clean-binaries.sha256` with `sources/native-binaries.sha256`. See the ticket README for the full command sequence.

### Technical details

- The first client digest begins `272f222be267beed`. The clean client's digest begins `fdbc0cd9b629b4b9`. The new disk digest begins `9e4b24e8a8b72499`. The pointer to the private source repository was advanced only after `git ls-remote github refs/heads/sculpt-source` returned the expected full revision.

## Step 11: Publish the full reports, deliver the revised guide and replay an exported tree

The two research articles are now in both the ticket and go-go-parc, with ten embedded captures in the vault. The revised reMarkable bundle includes the amended intern guide followed by the implementation chapter. It has a distinct title so existing annotations on the first guide remain undisturbed.

I checked the archived research tree independently of the prepared lab. This is a repeatable evidence check for anyone who has the private repository and standard command-line tools.

### Prompt Context

See Step 1 for the original request.

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Research `0a2534d33961a44604c22af4a7dd210037db0fdb` contains the clean build experiment and offline replay. `47495a5e786cb56404c62ba0d86bdc5bdd30cd90` contains both complete articles. Vault [e5cd65b](https://github.com/go-go-golems/go-go-parc/commit/e5cd65bc59349c15c07d357d137c8ab9646e12ea) publishes them with the captures. The remote source revision remains `e0f1fc43202885fb2348217676490a0f2725f8fd`.

### What I did

- Wrote the two complete technical chapters and extended the intern materials with the actual procedure, the allocation fault, the corrected Headless survey, the clean build, the limits of the platform and tests. The primary evidence is the local code, four ordinary native short runs, an additional clean short run, two edited form runs and two long sequences. Consulted the V8 build, embedding and JIT-less documentation, the Blink project description, Qt WebEngine overview and Genode session references linked in the chapters.
- Checked YAML parsing and encoded filename round trips before validating the Markdown. Verified 168 linked project and source paths across the seven ticket documents at the first pass. Parsed the two flowcharts in the engine chapter and the sequence and flow diagrams in the application chapter using Mermaid.
- Staged only the two new Markdown files and ten new images in go-go-parc. Ran `git diff --cached --check` and checked the staged path set before committing. Confirmed the GitHub branch names and commit IDs with `git ls-remote` after the pushes.

### Why

- The article about the native desktop explains the visible behavior and the role of the host. The engine article addresses an independent question about using Chromium sources without a toolkit build. Keeping both complete avoids making a vault reader retrieve the ticket to follow either argument.

### What worked

- The vault copy of [the application study](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/17/ARTICLE%20-%20Running%20HTML%20applications%20on%20seL4%20with%20V8%20and%20litehtml.md) is 53,335 bytes with seven figures. [The engine study](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/17/ARTICLE%20-%20Building%20standalone%20V8%20for%20Genode%20without%20compiling%20Qt.md) is 80,349 bytes with three. After normalizing relative image and sibling names the article bodies matched their ticket originals exactly. All assets matched the corresponding guest files. The ticket has 60 PNGs across its experiments.
- The upload dry run selected only the intended guide and companion. The live command returned `OK: uploaded GENODE-004 Revised guide and standalone V8 results.pdf -> /ai/2026/12/17/GENODE-004`. This records cloud delivery. Physical synchronization was not observed.
- Ran `bash scripts/14-replay.sh` locally, then exported the GENODE-004 tree and GENODE-003 frame checker with `git archive 47495a5` into a new ignored directory. The replay there reproduced `sources/replay.txt` byte for byte. The doctor report for GENODE-004 passed.

### What didn't work

- Docmgr initially reported two GENODE-004 indexes while checking the last task. The exported Git tree beneath the ignored replay directory contained a second index. I verified it against the original commit and moved only that temporary copy outside the ticket tree. Docmgr then found the intended ticket, all seven tasks were checked, the ticket closed as complete and the doctor passed. For any new exported replay, extract outside the docmgr root.
- The first staged evidence check detected one extra blank line at the end of `scripts/11-check-edits.py`. I removed it and reran the check before committing. No earlier PDF or historical vault note was replaced. The two pre-existing untracked paths under the November vault directory were left alone.

### What I learned

- A clean replay distinguishes the evidence stored in Git from larger local logs and disks. It can check recorded outcomes and relationships between digests. It cannot substitute for a new live boot when changing the implementation or its dependencies.

### What was tricky to build

- The ticket and vault use different document metadata and relative filenames. I verified the two article bodies after inverting just the link changes and then compared all ten binary captures. I checked that each sibling article link resolved in the new location.

### What warrants a second pair of eyes

- Review the bounded scope of the V8 snapshot comparison and the independent Blink dry run. The first distinguishes two functional binaries with different data. The latter is a graph-level result only. Neither demonstrates a general browser port or the elimination of libc.

### What should be done in the future

- If retaining Blink becomes a requirement, establish a compiling core target and then a host capable of presenting a real Blink frame. Reuse the existing tests for script state and desktop behavior. A run on physical hardware and porting away from libc are separate projects.

### Code review instructions

- Read the [ticket lab](../README.md) and run the replay from that directory. Check `git ls-tree HEAD genode` against `e0f1fc4` and compare the published vault files under `Research/2026/12/17` with the linked ticket studies.

### Technical details

- The two reports contain 7,706 and 10,609 whitespace-delimited body words. Article metadata, relative link targets and image filenames differ across repositories. The measurements, full text and captured image bytes agree. The reports and their assets were pushed to `go-go-golems/go-go-parc` on `main`.
