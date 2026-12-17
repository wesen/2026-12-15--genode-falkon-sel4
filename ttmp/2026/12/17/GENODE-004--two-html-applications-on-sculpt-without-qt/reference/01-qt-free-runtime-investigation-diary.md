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
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/first-sel4-failure.txt
      Note: Original fault and binary identities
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
