---
Title: Implementation diary
Ticket: GENODE-007
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/scripts/05-readback.py
      Note: Actual guest disk audit
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/scripts/06-check.py
      Note: Live and cold serial invariants
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/sources/screenshots/store-live.png
      Note: Store disk topology after restart
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/sources/serial-evidence.txt
      Note: Guest IPC, resource accounting, restarts and cold boot
ExternalSources: []
Summary: Investigation, implementation and validation history.
LastUpdated: 2026-12-17T13:55:30.353337641-05:00
WhatFor: Build one reusable standalone V8 host with role-specific routes
WhenToUse: When investigating a change or repeating an experiment.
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

## Step 3: Diagnose five parser failures after a successful disk audit

The second image assembled after selecting the bundled mtools and passed the initial on-disk checks. I started it on one virtual CPU with 8192 MiB of RAM in a fresh qcow2 overlay. Every service exited during startup. The error lines were exactly one line past the last source statement in each file.

### Prompt Context

**User prompt (verbatim)** — See [GENODE-005 Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Isolate the defect on the real guest, then validate the correction with the same application binary.

**Inferred user intent** — Enable later desktop clients to use source-backed JavaScript with predictable memory and file semantics.

**Commit (code)** — `81819bdc37d1ece4f38b05ecca9afe22182504ce` reserved complete service acknowledgments. Research commit `675a975` added the qualification harness.

### What I did

- Ran `"$ticket/scripts/01-build.sh"`, `"$ticket/scripts/02-boot.sh" first first` and `python3 "$ticket/scripts/05-readback.py" build/js-services/x86_64/var/run/sculpt_image.img`. The first boot here used the original 8192 MiB script.
- Compared the five reported lines with `nl -ba` on the actual packaged scripts. For each source I ran `vm.runInNewContext(text + "\0")` under Node and compared the exception location with the guest's V8 result.
- Set both `role` and `service.js` to `binary: no` in `raw/service.config`. Extended the disk checker to inspect those flags and compare the complete role script against its original inputs. Reassembled the disk and booted it as `second second`.
- Reduced the service-only guest to 2048 MiB, corresponding to the original q35 low-memory bank. The larger guest consumed about 5.7 GiB of resident host memory by 92 seconds in the first boot despite a total nominal service allocation of 320 MiB. The larger browser experiment has separate memory requirements.

### Why

- `repos/os/src/lib/vfs/rom_file_system.h:48–55,132` defaults to a binary file. Its extent is the full ROM dataspace. Only text mode stops the file at the first NUL. The old counter passed a C string to V8. The new explicit-length V8 call faithfully exposed padding as source bytes. Changing the two text ROMs at the VFS boundary also makes the role string exact.

### What worked

- The first disk digest was `fd5ac670cb1f69f9d6c2ff298eca81530579b410ba0baad73ccf9a31fc39c450`. Its readback matched 42 staged files and checked 14 ELF files. The corrected disk digest was `b7e80736b9e87ce7269df408ee2fcbd32ac373555cad0e96f58417044da119f6`. The service ELF stayed at `7f430de10b1a975dced348323b1f327969f2501f2067395a95f85034acd686cb`.
- The Node probe reported `Invalid or unexpected token` on lines 66, 57, 15, 9 and 90 in store, console, notices, monitor and probe respectively. All five locations matched the seL4 failure.

### What didn't work

- The failed boot's first relevant messages were `[init -> runtime -> js_store] Error: service.js line 66`, `Error: __cxa_guard_abort called`, `Error: service script` and `child "js_store" exited with exit value 1`. Every other role also exited with value 1. The [Sculpt graph captured after exit](../sources/screenshots/first-exited.png) still showed the names. A node in the graph does not establish successful script execution.

### What I learned

- Byte-correct disk contents and byte-correct application input are separate assertions. The VFS mapping sits between those observations.
- The session teardown warning contained `label="recall_fs -> /recall/js_store/recall/"`, giving us a concrete path to check after a successful save.

### What was tricky to build

- Each script ended with a newline, so even the smallest monitor script made V8 report an apparently nonexistent line. Adding exactly one zero byte reproduced it without modifying the compiler or runtime.

### What warrants a second pair of eyes

- Check all subsequent graphical packages for explicit text-mode ROM settings. Preserve binary mode for fonts, ICU and other resources that can contain embedded zeroes.

### What should be done in the future

- Follow the corrected boot through actual acknowledgments, observer replacement, store replacement and cold boot. Keep a structured guest log separate from the host model check.

### Code review instructions

- Read the two VFS configuration lines and the `NewFromUtf8` call. Run [05-readback.py](../scripts/05-readback.py) against the build image before a new deployment. The final checks require both text-mode flags.

### Technical details

The diagnostic experiment altered the host's evaluation input only. The old overlay and base remained separate from the corrected disk. The first guest's serial log also showed the platform's existing `minherit: minherit not implemented` warning, page-table cache flushes and the preparation shell's unknown descriptors. None explained the exact parser locations.

## Step 4: Verify IPC, replace three processes and cold boot the saved collection

With the corrected text ROMs, all five services started on the seL4 guest. The editor observed an empty collection, sent one save and a replay, read the saved title from a separate console, then requested a Unicode note change. Two complete files of 166 and 199 bytes reached the store. The observer published the second revision.

I used the actual Sculpt Components view to replace the observer, store and monitor. The original console and editor remained at version 0. A separate QEMU process subsequently read the 199-byte file without issuing another write. The pre-boot and post-boot SHA-256 digests matched.

### Prompt Context

**User prompt (verbatim)** — See [GENODE-005 Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Verify that each role is a separate process and its state follows the intended lifetime.

**Inferred user intent** — Make it possible to replace the visible app and supporting services while retaining the user's saved collection.

**Commit (code)** — `432e01ac10c730d394e329bfc1e25637b84b1f47` exposes V8 service scripts and role names as text ROMs. This is the tested source configuration.

### What I did

- Ran `"$ticket/scripts/01-build.sh"` as `svc-image3` and `python3 "$ticket/scripts/05-readback.py" build/js-services/x86_64/var/run/sculpt_image.img` as `svc-readback3`. All 42 staged file comparisons and 14 ELF audits passed. The binary remained the same as in the failed guest.
- Booted with `"$ticket/scripts/02-boot.sh" second second`, using a fresh qcow2 overlay, q35, one KVM CPU, 2048 MiB and a 1024 by 768 display. Boot identified Genode sculpt-26.10-2-gc0cc72e and GPT partition 3, `GENODE*`. Each role reported standalone V8 12.2.281.28.
- Used [03-monitor.py](../scripts/03-monitor.py) with the mouse motions in the [reproduction playbook](../playbook/01-reproduce-the-v8-service-demonstration-on-sel4.md). Captured the numbered stages of the replacement and the subsequent cold boot in `sources/screenshots/`.
- Stopped the running guest, read the closed overlay with `python3 "$ticket/scripts/05-readback.py" build/js-services/second.qcow2`, then ran `"$ticket/scripts/02-boot.sh" second cold`. Repeated the disk read after closing the second process. The checker extracts the record directly from the guest filesystem.
- Ran `python3 "$ticket/scripts/06-check.py" second cold` and retained [the normalized evidence](../sources/serial-evidence.txt). The script strips terminal colors, joins split resource messages and retains the relevant guest and service lines. Raw logs remain under the ticket's ignored `sources/*.log` paths.

### Why

- A reader may attach before any writer, and a Report may be delivered more than once. The test explicitly repeats the first command and leaves the last edit attached during store replacement. The restored acknowledgment allows the new store to answer that edit without committing again.
- The graphical manager has the authority to replace deployed children. Using its existing controls kept model-write capabilities out of application scripts.
- An offline file check establishes the storage path and exact bytes. A second boot establishes that the same service can parse and use those bytes independently of the original process.

### What worked

- The live fixture reported `PASS save replay console isolation edit exact Unicode notification revision=2`. The title contained Greek text, angle brackets and an ampersand. The note included a newline, curved quotation marks, apostrophes and a lambda. Both the editor and the offline file checker compared the complete values.
- The first evaluation assigned `globalThis.remember = items[0].title`. The next expression read that same global and found `typeof fetch` and `typeof require` both equal to `undefined`. The third used `edit(items[0].url, note)` to propose the change. The probe sent the resulting operation through its own Report session. This establishes the tested API surface and state retention.
- The [observer restart control](../sources/screenshots/observer-restart.png) led to `PASS observer initial revision=2 Collection restored`. The store transitioned from a [running process](../sources/screenshots/store-before.png) to a [new allocation](../sources/screenshots/store-replaced.png) and [restored service](../sources/screenshots/store-live.png). The new store reported `restore revision=2 items=1` then `replay revision=2 items=1`. The original editor verified both deliveries. Replacing the [monitor](../sources/screenshots/monitor-live.png) confirmed version 1 for store and notifier with editor and console still version 0.
- The second QEMU process emitted `PASS restored revision=2 title and note exact`. It made no save or edit submissions. [The console panel](../sources/screenshots/cold-console.png) shows the freshly deployed console. The [disk verification](../sources/readback.txt) records the exact file name, length and digest.

### What didn't work

- The first `python3 "$ticket/scripts/05-readback.py" build/js-services/second.qcow2` failed with `Failed to get shared "write" lock`. Sending `quit` and closing the monitor socket immediately was insufficient. I changed [03-monitor.py](../scripts/03-monitor.py) to drain the socket to EOF after sending `quit`. The next image check passed with locking enabled.
- The first offline extraction used `debugfs -R "rdump /recall …"`. It found the expected path and exact JSON but emitted `Operation not permitted while changing ownership` when preserving guest metadata. The final checker reads the confirmed path with `debugfs -R "cat /recall/js_store/recall/collection.json"` and verifies the resulting bytes. This avoids host ownership changes.
- The live serial trace contained 33 page-table mapping-cache flushes, eight `minherit` warnings and 17 unknown-file-descriptor diagnostics from the preparation shell. The cold trace had six, five and 17 respectively. Both preparation shell instances exited with value 0. No application exited during the positive tests. The existing single-CPU driver-affinity warnings also remain.
- A capture 1.2 seconds after switching the selected process caught a partially animated graph. I used a settled capture for that operation and checked the highlighted restart control before each press. The exact timing depends on the current host load.

### What I learned

- The unexpanded [failed graph](../sources/screenshots/first-exited.png), [working graph](../sources/screenshots/services-running.png) and [cold graph](../sources/screenshots/cold-graph.png) all hashed to `00f60aded8582af02ba782d5351a0c9e588197ccd8478f294daeb25599569d53`. Identical pixels can coexist with entirely different guest process outcomes. Keep the serial checks with the images.
- The parent reports point-in-time PD usage. `repos/gems/src/app/sculpt_manager/graph.cc` displays assigned resources minus available resources, including additional accounting costs. The store before replacement showed 33.670 MiB and 475 caps in the UI while the service monitor sampled 33.15625 MiB and 394 caps using the PD's `used` fields.

### What was tricky to build

- During startup, the monitor can see a replacement with version 1 and state `incomplete` before its V8 program runs. The probe records a sample when the set of names, versions or statuses changes. It does not save an exhaustive time series or a bound on transient memory use. The checks use explicit script-level confirmation as well as version changes.
- The editor receives both the restored report and the acknowledgment of the retained request. Those are two deliveries of revision 2. The log contains exactly two committed writes across the entire first boot, with none during replay or the cold boot.

### What warrants a second pair of eyes

- This trial demonstrates persistence for completed write, close, rename and readback operations followed by a later VM restart. It does not characterize a power loss during replacement. The current deduplication rule covers a single active editor and the most recent generation. A second editor needs its own request and acknowledgment slots.
- The expression context deliberately supports local evaluation. It has no native filesystem or networking callback. A computation that does not terminate can still stall that console process. Keep arbitrary web content outside the service broker.

### What should be done in the future

- Use the protocol table in the [playbook](../playbook/01-reproduce-the-v8-service-demonstration-on-sel4.md) to replace only the test editor with the trusted graphical child named `panel`. Capture its end-to-end frame changes independently. Publish the milestone analysis with the status and limitations above.

### Code review instructions

- Start at `repos/gems/sculpt/option/js_services` to verify all permitted label pairs. Compare `raw/probe.js`, `raw/store.js` and `raw/console.js` with the chronological [guest log extract](../sources/serial-evidence.txt). Follow `Main::receive` through file replacement and `Reporter::generate`. Repeat the checks in the playbook with an unused disk name.

### Technical details

Each role had 67,108,864 assigned bytes and 1024 assigned capabilities. The following values came from the service monitor's PD samples. The notifier and store rows use version 1 after their replacement. The monitor row uses version 0 while the store was being replaced. The editor and console stayed at version 0. The samples span several updates and should not be added to infer one simultaneous total.

| Process | Used bytes | Used MiB | Used capabilities |
| --- | ---: | ---: | ---: |
| js_console | 34,611,200 | 33.008 | 387 |
| js_store | 34,758,656 | 33.148 | 392 |
| js_notices | 34,594,816 | 32.992 | 382 |
| js_monitor | 34,603,008 | 33.000 | 384 |
| panel fixture | 34,611,200 | 33.008 | 389 |

The earlier native seL4 counter sample was 36.14 MiB and 418 capabilities. The present services omit the counter's GUI, font and layout code but have different IPC and storage behavior. The difference cannot be attributed to any one change.

After both QEMU processes had exited, I made only the two generated service-build image copies sparse. `fallocate --dig-holes` on a 16,384-byte zero-file probe reduced its reported block count from 32 to zero with the same SHA-256. The private image copies then reclaimed 1,915,895,808 bytes in total. Both passed `sha256sum -c` against their own earlier digests. The tested base, overlays, previous experiment images and V8 build directory were unchanged.

## Step 5: Verify the accounting and publish the service study

The live and cold runs answered different questions. I wrote the article around one command so the reader can follow the exact bytes through the store and the changing component versions. I also checked whether the screenshot alone would distinguish the successful guest from the broken one.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Publish an evidence-based technical chapter at the boundary where the standalone service tier can be used by a graphical client.

**Inferred user intent** — Make the procedure repeatable, with the actual deployment and original guest frames in the account.

**Commit (code)** — `432e01ac10c730d394e329bfc1e25637b84b1f47` fixes the textual ROM declarations. `071b0d215a1cbcb2e335b8cbefdede28ffccbc78` stores the verified evidence and analysis script. Vault `4cfbbd383a156b60dd754179cce541758fba191d` publishes the report and six figures.

### What I did

- Compared the reports with `Sandbox::Child::report_state`, the graph implementation, `Attached_rom_dataspace` and the VFS. Read the original manuals recorded in `sources/technical-references.md`. Added the complete second design document and rendered its body with vault-relative links in `Research/2026/12/17/ARTICLE - Running independent JavaScript services on seL4 with Genode and V8.md`.

### Why

- The availability of a role, a current publication, an earlier cached value and a read from the disk are distinct observations. Each requires evidence from its owner.

### What worked

- `python3 scripts/06-check.py second cold` reproduced the checked trace, and `python3 scripts/08-measure.py` reproduced the CSV exactly. The five running rows total 152.43359375 MiB and 1,539 capabilities in the first live observation. On cold boot the first running group totals 163.796875 MiB and 1,865 capabilities. Both Mermaid diagrams parsed. A script verified pinned Git objects, JSON examples, relative paths, equality of body and six PNGs, then checked the remote SHA after push.

### What didn't work

- Three unexpanded screenshots had the same digest despite a failed start, a working run and a cold restore. The data also rule out treating the graph's assigned-minus-available figure as the sampled used field.

### What I learned

- The transient replacement screenshot measures startup. It does not describe the steady cost of a store. The zero-submit check on cold startup is as important as the exact disk digest.

### What was tricky to build

- One trace splits long log lines across two Genode LOG messages. The checker rejoins the continuation before reading the five fields, and the analysis groups by sample before adding them.

### What warrants a second pair of eyes

- Inspect the time at which the monitor publishes a new group. It reports a lifecycle transition, so the table cannot establish a peak or a startup time. Check the no-change replay condition in `Main::receive`.

### What should be done in the future

- Use the same role-labelled sessions from the graphical application. Keep arbitrary web content outside the console evaluation route.

### Code review instructions

- Start at sections 6 to 9 of [the article](../design-doc/02-running-independent-javascript-services-on-sel4-with-genode-and-v8.md). Compare `sources/readback.txt`, `sources/serial-evidence.txt` and the image captions before looking at the reporting scripts.

### Technical details

- The cold overlay contains 199 bytes at `/recall/js_store/recall/collection.json`. Its digest begins `18cab90acd89cd37`. The byte-identical unexpanded screenshots have SHA-256 starting `00f60aded8582af0`. Publication used `git push origin main` from go-go-parc and a separate `git ls-remote origin refs/heads/main` check.
