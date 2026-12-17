---
Title: Implementation diary
Ticket: GENODE-007
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Investigation, implementation and validation history."
LastUpdated: 2026-12-17T13:55:30.353337641-05:00
WhatFor: "Build one reusable standalone V8 host with role-specific routes"
WhenToUse: "When investigating a change or repeating an experiment."
---

# Implementation diary

Follow the [project request and initial evidence](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content) and [milestone design](../design-doc/01-process-boundaries-and-state-delivery.md). The ticket records implementation outcomes separately from the proposed design.

## Step 1: Build a standalone V8 service executable

The previous native HTML components already ran a patched, single-threaded V8 on Genode. I removed the presentation dependencies from the new target, gave each role its own ROM and brought up a private build directory. The resulting executable linked. At this point its behavior on seL4 still required validation.

### Prompt Context

**User prompt (verbatim)** — See [GENODE-005 Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Qualify independent JavaScript services before the graphical application consumes their state.

**Inferred user intent** — A displayed page, a saved collection and a console should have separate lifetimes and distinct privileges.

### What I did

- Read `native_html/src/app/native_html/main.cc`, the two-way example in `repos/gems/recipes/pkg/file_vault/runtime`, the test in `repos/os/src/test/report_rom/main.cc` and the state production in `repos/os/src/lib/sandbox/child.cc`.
- Added `repos/gems/experiments/js_services` and a private `js_bus` in `repos/gems/sculpt/option/js_services`. The service fixture supplies `panel` from a fifth package and exercises the same connections as the graphical client.
- Ran `make -j2 -f tool/depot/mk/build_bin_archive js_service/local USER=lab SPEC=x86_64 DEPOT_DIR="$PWD/build/js-services/depot" KEEP_BUILD_DIR=1 SERVICE_ROOT="$PWD" CROSS_DEV_PREFIX="$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-` after staging the API and source links. The reproducible wrapper is [01-build.sh](../scripts/01-build.sh).
- Probed the available QEMU 8.2.2 tooling with a one-sector test disk, a qcow2 overlay and `qemu-img compare`. It printed `Images are identical.` Node returned 3 from `vm.runInNewContext("1 + 2")`. Its indirect evaluation preserved a global value between expressions, returning 40 then 42. This qualifies the host test tool only.

### Why

- The role scripts run inside one retained V8 context per child. Each connection is opened in C++ from the role table. No generic native function can read arbitrary files or create sessions from the console.
- The Report API already supports `Const_byte_range_ptr`. UTF-8 JSON goes directly into the report and ends with a NUL. A second XML or HID document would duplicate encoding and require a corresponding unescape step. The new monitor still consumes the parent's native HID report.

### What worked

- The cross-link created `lab/bin/x86_64/js_service/local`. The four NEEDED names reported by `readelf -d` were `ld.lib.so`, `libc.lib.so`, `libm.lib.so` and `stdcxx.lib.so`. The build reads the source-built GENODE-004 monolith and ICU data in `build/native-v8/out`. No prebuilt Qt browser or alternate system V8 was linked.

### What didn't work

- The first sandboxed `ls /dev/kvm` returned `ls: cannot access '/dev/kvm': No such file or directory`. The host-side device probe showed a KVM character device and QEMU listed the kvm accelerator. The guest runs in a dedicated host tmux session.
- The link succeeded despite the existing V8 header warning `template-id not allowed for constructor in C++20 [-Wtemplate-id-cdtor]` in `v8-local-handle.h:400`.

### What I learned

- The report registry clears its backing module when its writer leaves. A reader can retain the old attached bytes until the next update. A matching request identifier confirms a specific operation. The parent's state report establishes process replacement.

### What was tricky to build

- Each ROM user first registers its signal handler and schedules an initial local signal. Every callback updates its attachment before copying data. V8 entry happens inside `Libc::with_libc` on the owning component entrypoint.
- The Genode depot builder normally regenerates its output tree. I kept the new service build and image under `build/js-services`, with private run and package outputs, to let Chromium use its own directories.

### What warrants a second pair of eyes

- Inspect the distinction between the console's local evaluate route and the store's request route. The test editor accepts the console proposal and supplies the next request identity. A direct write route from the console would bypass the editor.
- Verify acknowledgment size near capacity. The existing Report buffer supplies 4096 bytes including the terminator. The collection reserves room for the next acknowledgment. This prototype supports one trusted local editor with one outstanding command.

### What should be done in the future

- Boot a private image, compare actual service PD statistics with the earlier 36.14 MiB and 418 capabilities per seL4 counter, replace both writer and observer, then boot a new QEMU process on the same overlay.

### Code review instructions

- Read `src/app/js_service/main.cc` from `Main::Input::update` through `Main::receive`. Compare `raw/store.js` with `raw/console.js` and `repos/gems/sculpt/option/js_services`. Run [04-model-check.cjs](../scripts/04-model-check.cjs) with Node from the Genode checkout for a host-only script check.

### Technical details

The initial private image uses 64 MiB and 1024 capabilities per role. These are the next powers of two above the previous measured client RAM and twice the observed seL4 capability count. This accommodates a second set of short-lived handles and requires guest verification. The broker uses the 4 MiB and 100 capability defaults from the report_rom runtime recipe. Each role has a separate publisher, script and resource account. The fixed output names are `state`, `notice`, `metrics`, `result`, `request` and `evaluate`.

## Step 2: Exercise the script roles and assemble a private disk

The first host-only tests exercised each JavaScript role directly. An acknowledgment can be larger than the previous client's request identifier, so I tightened the store's capacity check. The private Sculpt build compiled the manager, then failed during boot volume construction because the system tool search path omitted a project dependency.

### Prompt Context

**User prompt (verbatim)** — See [GENODE-005 Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Validate the shared protocol before relying on guest screenshots or the final desktop.

**Inferred user intent** — Make the demonstration reproducible and distinguish guest behavior from a host-side script check.

**Commit (code)** — `756b29208f9cd2a20f90db94ed311a1e7119d941` introduced the executable and private deployment. The following bounds changes come afterward.

### What I did

- Ran `node "$ticket/scripts/04-model-check.cjs"` from the source tree. The fixture loads the actual role scripts and isolates them in separate Node VM contexts. It checks the first save, replay, stale sequence, read-before-evaluate ordering, a retained global, Unicode edit, restore, oversized note, removal and subsequent console error recovery.
- Bound the editor generation to 32 ASCII identifier characters, sufficient for a hexadecimal 128-bit identifier. Reserved its full encoded width together with the longest supported diagnostic and maximum safe integer sequence and revision. Added full-width and oversized generation checks.
- Started `"$ticket/scripts/01-build.sh"` in `svc-image1`, then resumed as `svc-image2` with an explicit build-tool search path.

### Why

- A short first identifier could otherwise let the collection fill the remaining bytes. A later editor could have a longer identifier requiring more bytes even to acknowledge a failed save.
- The console has a separate report slot. Its `atRevision` value delays evaluation until that version or a newer one is visible. Assigning `globalThis.n` survives the next expression, while each evaluation sees a fresh copy of `items`.

### What worked

- The initial and expanded Node checks both printed `PASS save replay observe console early request stateful edit Unicode restore stale request full remove`. The string of 2048 lambda characters occupies 4096 UTF-8 bytes before JSON metadata, enough to cross a single Report page.
- `qemu-img convert -f qcow2 -O raw build/js-services/qcow-probe.qcow2 build/js-services/qcow-probe-flat.raw` followed by `cmp` reproduced the original one-sector test file. `hashlib.file_digest` and `sha256sum` agreed on `VERSION`.

### What didn't work

- The first `"$ticket/scripts/01-build.sh"` finished `LINK sculpt_manager` and `genode build completed` then ended with `Error: 'mcopy' command could be not found. Please make sure to install the` and `make: *** [Makefile:446: run/sculpt_image] Error 1`. The checkout's `build/utils/usr/bin/mcopy -V` reported `mcopy (GNU mtools) 4.0.43`. I selected that directory and the fixed system tool directories explicitly in the build script.

### What I learned

- The initial test fit an error message using the current request identifier. Testing the next generation required reserving the later response format as well.
- A successful compilation of `sculpt_manager` alone says nothing about boot-media preparation.

### What was tricky to build

- Three byte counts differ. JavaScript string length counts UTF-16 units, the Report carries UTF-8, and one byte is reserved for termination. The JS checks serialize the complete response and compute UTF-8 length. Native code separately checks the V8 string's actual UTF-8 size before submission and uses the ROM attachment's extent when searching for a terminator.

### What warrants a second pair of eyes

- The console executes local expressions in a dedicated process. Its `edit` helper requests a narrowly defined operation. The editor still owns the only request session. Inputs that block their own isolate can prevent the console from replying. No timeout or full browser security property is claimed.

### What should be done in the future

- Inspect the resulting image with [05-readback.py](../scripts/05-readback.py), then use the existing Sculpt graph for controlled restarts. Compare disk bytes directly after the VM exits.

### Code review instructions

- Read the paths in [the design](../design-doc/01-process-boundaries-and-state-delivery.md), then compare `raw/protocol.js`, `raw/store.js` and `raw/console.js`. Repeat the Node fixture before running the full image build.

### Technical details

The store keeps the most recent generation and sequence in the same file as the items and revision. Only the current editor has a live request slot. This automates retransmission of the last saved command after writer replacement. The design does not keep a historical deduplication table. The broker hands the consumer a complete current snapshot, and a matching acknowledgment allows exactly one next user command.
