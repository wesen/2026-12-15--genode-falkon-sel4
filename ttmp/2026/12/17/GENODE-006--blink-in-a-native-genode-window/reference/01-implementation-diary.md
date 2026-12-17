---
Title: Implementation diary
Ticket: GENODE-006
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Investigation, implementation and validation history."
LastUpdated: 2026-12-17T13:55:28.447435644-05:00
WhatFor: "Build the complete Blink controller closure without Qt and record its linked inputs"
WhenToUse: "When investigating a change or repeating an experiment."
---

# Implementation diary

Follow the [project request and initial evidence](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content) and [milestone design](../design-doc/01-from-blink-initialization-to-a-live-document.md). The ticket records implementation outcomes separately from the proposed design.

## Step 1: Generate and start the controller build

The existing standalone engine answered the question of whether V8 can run as a Genode component. I now need the document implementation and the code that initializes Blink. I established a build that uses the controller target, keeps the original V8 work reusable and leaves every file in the signed source archive untouched.

The new graph generated successfully and began compiling target objects. At this point the build had reached Skia. A library, a link and a guest test were all still pending.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Build real Blink and V8 into a graphical native program, with no Qt toolkit in the compilation or link.

**Inferred user intent** — Preserve the live JavaScript semantics of a graphical app while retaining the option to run truly headless services.

**Commit (code)** — `66f11f31d682a590be91497c0bf88e513630fe23` — Generate a Qt-free Blink controller build with the Genode cross toolchain.

### What I did

- Added `--prepare-only` to `native_html/build-v8.py` and guarded the extra Genode library headers in `gn/BUILD.gn`. Added `blink/configure.py`, `gn/args.gn`, `gn/engine.gn` and two exact GN patches. Started `python3 repos/gems/experiments/blink/configure.py` followed by `ninja -C build/blink/out -j6 -k30 third_party/blink/renderer/controller:controller icudtl.dat gen/third_party/blink/public/resources/blink_resources.pak gen/third_party/blink/public/strings/blink_strings_en-US.pak` in `tmux -L sculpt-lab` session `blink01`.

### Why

- The old controller archive is thin. A read-only intersection of the old link arguments and controller inputs found 2,678 objects and 945 archives, with two generated Qt factory references. More importantly, Qt conditionals alter virtual methods in Content. Rebuilding shares one consistent configuration with the later browser.

### What worked

- `patch --batch --fuzz=0 --dry-run` checked both changes. GN reported `Done. Made 19228 targets from 3115 files in 16186ms`. The controller rule had no TOOLKIT_QT definition. The first Ninja invocation planned 21,136 steps and compiled PartitionAlloc and Skia TUs.

### What didn't work

- The initial core-only audit did not give a usable embedding target. Inspecting `renderer/controller/BUILD.gn` showed explicit dependencies on modules, platform, core and V8. I changed the graph root before compiling. No compilation diagnostic in the initial sample.

### What I learned

- The local inspector overlay installs a synchronous document through `LocalFrame::ForceSynchronousDocumentInstall` on the initial empty frame. It can exercise Blink without depending on navigation or a URL loader.

### What was tricky to build

- An overlay contains symlinks to a shared distribution. The generator builds real parent directories down to every patched file, writes temporary outputs and replaces only changed paths. It also keeps host code generators separate from the 25.05 Genode cross toolchain.

### What warrants a second pair of eyes

- Review the paths of the source overlays, toolchain header ownership and compiler flags. Check the document lifetime against the frame client callbacks.

### What should be done in the future

- Build the complete static library with the embedding object, inspect link failures, bring up a Genode surface, then run the input and process-lifetime tests.

### Code review instructions

- Review the source diff starting with `configure.py`. Compare controller.ninja and toolchain.ninja in `build/blink/out`. The terminal command is `tmux -L sculpt-lab capture-pane -pt '=blink01:'`.

### Technical details

- Eight logical CPUs and 30 GiB of initial available memory informed the first trial of six workers, leaving two scheduling slots for the service experiment. Debug info is disabled at the end of the compiler command because the source preset still emits -g2. The first trial uses -O1 for consistency with the working host generator. Check elapsed time from Ninja's log.

## Step 2: Bring two real Blink documents to a seL4 framebuffer

I wanted early runtime evidence while the independent graph compiled. The previous source-built Chromium archive has a complete set of controller objects and the matching flags. I isolated this experiment in `build/blink-link` and labelled its artifacts diagnostic. The previous configuration defined `TOOLKIT_QT`, so even a clean disk audit of this image cannot establish that the new graph builds independently.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Test whether a document's own main world can retain ordinary JS and DOM references through a native callback and receive real Genode input.

**Inferred user intent** — Keep Chromium's renderer and V8 in the graphical process while letting each instance have an independent Genode lifetime.

**Commit (code)** — `fed7679692fe8114113c41c68043654fb1da3edb` supplies the native window and document. `702d361056151feaf0eca48ed1a15d4b6bace65d` supplies the package, two HTML programs, image audit and generator fixes.

### What I did

- Used `scripts/01-earlier-objects.py` with the compiler flags from the existing controller rule and a thin archive. Ran the Genode linker with an explicit list of Chromium inputs. Packaged the application via `02-pack-diagnostic.sh`, checked the partition and booted `../blink-early-sel4.img` with `03-boot.sh` in `tmux -L sculpt-lab`. Background sessions were `early01`, `early02`, `epack01` and `eblink01`. The paired investigation in [renderer notes](../sources/03-renderer-work.md) explains the controller and context callbacks.

### Why

- Testing the ABI and lifecycle before GN finishes can expose a guest-only problem early. The source-only qualification remains separate. I kept both sets of libraries, flags and generated headers separate.

### What worked

- After excluding the Qt factory tables and regenerating a headless platform list plus Chromium's headless native pixmap factory, the executable linked. `readelf -d` reports expat, loader, libc, libm, nss3 and stdcxx. The ext2 comparison matched 37 installed files and scanned 33 ELF files. The seL4 boot reached real Blink main-world installation twice. Each HTML form painted 86 operations and reported strict model and element identity.

### What didn't work

- The first link lacked `ui::PlatformObject<gfx::ClientNativePixmapFactory>::Create()` and `ui::kPlatformNames`. Supplying the Qt platform table would bring its Qt factories with it. The first dependency resolution lacked `lab/bin/x86_64/blink_window/local` because I had only compiled the GUI translation unit. Re-resolving after linking added expat and nss3 and replaced the native_html leaf in GENODE-004's closure.

### What I learned

- The empty document path used by the inspector overlay is sufficient to run the HTML and the process-side callback against the same live context. The guest's initial RAM pressure was unexpectedly high. Both processes reported `AllocPagesWithAlignOffset` expanding 536,870,912 bytes to 1,073,737,728 bytes.

### What was tricky to build

- Individually submitted HMP mouse deltas are accelerated. The first two clicks missed the intended target. A Tab operation selected the button and Enter submitted. A further correction reached the button. QEMU accepted the click before the updated framebuffer appeared. The serial and screenshot times have to be checked separately.

### What warrants a second pair of eyes

- Verify the input flag order, lifecycle calls and that all retained handles are cleared when a document goes away. Inspect `genode.identity`, the client-side WeakSet and the callback inside `blink_state`. Neither equality of the title nor successful JSON roundtripping establishes object identity.

### What should be done in the future

- Confirm the same run with the independent Qt-free GN graph. Trace the large allocation in the actual target before setting a final display quota. The document is trusted local HTML. It must never load a website with its native interface installed.

### Code review instructions

- Compare `sources/diagnostic-disk.txt` to `scripts/02-pack-diagnostic.sh`. Run `python3 scripts/05-check.py sources/eblink01.log` and compare to `sources/diagnostic-guest.txt`. The private raw log remains ignored. The public evidence contains the ordered operations and resource samples.

### Technical details

- QEMU used q35/KVM, 1 CPU, 8,192 MiB RAM, e1000 and 1024×768. Sending F12 from the Components graph revealed [the initial frame](../sources/screenshots/diagnostic-initial.png). Alpha went 41 → 42 → 43. Shift-Tab, Ctrl-A, 7 and Enter gave 50. Beta's Enter gave [110 alongside 50](../sources/screenshots/diagnostic-both.png). Ctrl-Q closed only Beta. The first frame after sending quit still showed the old pixels. Waiting for `html_beta exited=0` and two more Alpha submissions produced [64](../sources/screenshots/diagnostic-surviving.png). The highest observed samples were 1,181,450,240 bytes / 619 capabilities for Alpha and 1,181,077,504 / 590 for Beta. The log records 123 mapping cache flushes.

## Step 3: Repair Chromium's WebUI generators and add the browser to the graph

The first independent build accumulated 21 failed actions. Three underlying problems were visible. The source-root checks resolved a symlink into the unmodified depot, the depot omitted HTML Minifier and the GL target tried to stage a host-style shared object while static ANGLE was selected.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Restore the stock generators and complete the cross toolchain graph without depending on earlier WebEngine objects.

**Inferred user intent** — Use one reproducible Chromium revision and one private cross-build for the local document and the separate browser.

**Commit (code)** — `702d361056151feaf0eca48ed1a15d4b6bace65d` in `repos/gems/experiments/blink`.

### What I did

- Stopped our first Ninja after 8,003 reported actions. Compared the failed Lit root, Node lookup and GLES link commands with `tools/typescript/validate_tsconfig.py`, `tools/polymer/html_minifier.js`, `third_party/node/update_npm_deps`, `ui/gl/BUILD.gn` and `ui/gl/init/BUILD.gn`. Mirrored tool scripts in the private overlay, used Chromium's npm lock and patches, and selected only the static GL dependencies for this target.

### Why

- The shared Chromium sources are a read-only input. A Python import computes its source root from the path of the imported file. Node resolves the requiring file before a relative require. Both must see the same private tree as GN.

### What worked

- `npm ci --ignore-scripts --no-bin-links --no-audit --no-fund` installed 233 packages. The four applicable upstream patches applied with zero fuzz. The probe printed `<p>ok</p> 5.3.3`. `configure.py --browser` verified the six omitted source groups, added 2,358 files and generated 19,231 GN targets from 3,117 files. All three incremental probes then passed, including `gen/headless/lib/browser/protocol/protocol.h`, Lit TypeScript and the application-management CSS wrapper.

### What didn't work

- The original published `chromium-nodejs` object named in `node_modules.tar.gz.sha1` returned HTTP 404. The product lock and source-controlled patch set remained available. The previous dynamic GLES link failed with `cannot find -lm` in the freestanding toolchain.

### What I learned

- Static ANGLE already gets its library inputs through `ui/gl/init`. The failing step was an additional pair of dynamic data dependencies. The patch only suppresses them under `use_static_angle` in the private overlay.

### What was tricky to build

- The new root needs both private real directories and linked input subtrees. Adding a deeper patch may turn a previous link into a private directory. Every file write must stay below the private root.

### What warrants a second pair of eyes

- Inspect the four npm patch paths and the use of the lockfile as a stamp. Check the ABI of the document and the browser in the two GN environments. A generated header alone cannot prove successful compilation.

### What should be done in the future

- Continue `blink02` in tmux. It has 13,153 remaining actions in its first invocation after the three probes. The following Ninja call requests the separate Headless browser and its data packs. Keep GENODE-006 open until the new image itself has run.

### Code review instructions

- Check `scripts/01-earlier-objects.py` for the diagnostic-only build. Contrast it with the production commands in `repos/gems/experiments/blink/build`. The target scripts never consume the earlier diagnostic archive.

### Technical details

- Local logs are `sources/blink01.log`, `sources/blinkjs01.log`, `sources/blinkjs02.log` and `sources/blink02.log`. The overlay applies exact zero-context patches to immutable inputs and rejects `-DTOOLKIT_QT` or `QtWebEngineCore` in the generated controller rule.

## Step 4: Align the core pools and repeat the complete counter test

The location of the RAM increase mattered. Releasing an initial reservation and then allocating an almost 1 GiB dataspace for a 512 MiB pool pair was expensive enough to restrict how many graphical processes the guest could run. I tested a targeted mapping change in a separate link and kept the old binary as the control.

In the changed image each window used about 608 MiB at the largest observed sample. I reproduced the final pair of frames pixel for pixel and saw Alpha respond after closing Beta. The instrumented trace and the earlier-object provenance both matter for interpreting this result.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Keep graphical services independent and make their resource use practical on the shared guest.

**Inferred user intent** — Fit a real web client alongside the local graphical and non-graphical services without sacrificing the test of live JavaScript objects.

**Commit (code)** — `2459c928bc5c10c58f527d6b1e7465a46af65cd9` in genode-sculpt.

### What I did

- Read the control's RAM transitions and Chromium's core-pool path with the platform investigation. Probed `MAP_ALIGNED` and `std::countr_zero` with both actual toolchains. Added one private Chromium source patch. Kept the capacity, allocator checks and fallback. Built two replacement objects with their respective graph flags and selected the earlier one for a one-object diagnostic relink.

### Why

- The native libc already supports aligned mappings. A component-wide alignment policy would have reduced address-space choices for unrelated small allocations. Side-by-side runs using the same deployment let us isolate the practical effect of the targeted change.

### What worked

- Both compile probes passed. Disassembly of both objects and of the unstripped guest binary showed `0x1d001002`. The guest emitted no pool fallback warning. Each counter reached its expected total and sent the same identity checks. The two application frames at totals 50 and 110, then 64 after exit, matched the corresponding control captures exactly.

### What didn't work

- An initial check for a named symbol in the stripped output could not locate the function. I used the unstripped target at `local.build/app/blink_window/blink_window` and updated the relink script. Each process still reports an independent unmap warning. The initial screenshots differ, so the comparison is specific to stable application states.

### What I learned

- The change explains almost 512 MiB of a measured drop of about 518 MiB per child. The residual cannot be attributed to alignment from sampling alone. Sampled maximum charged RAM and in-use JS heap have different meanings.

### What was tricky to build

- Keeping GN's private source tree and the prepared port untouched required an explicit include path. The earlier archive would have supplied the old function again if the new object had appeared too late on the link line. The executable disassembly checks that choice.

### What warrants a second pair of eyes

- Review the Genode-only conditional, the scope of the anonymous inaccessible allocation and the memory figures in [the investigation](../sources/06-allocation-analysis.md). The clean and early compiler configurations have different defines.

### What should be done in the future

- Reconfigure the full GN build with this patch, audit the inputs and boot it independently. Keep the separate unmap issue open until the address and requested length can be attributed.

### Code review instructions

- Run `scripts/06-allocator.py --probe` and then without `--probe`. Follow the relink, disk preparation and boot commands from the diagnostic in a separate output. Use `scripts/08-replay.py` with a new capture prefix. Check the serial log with `scripts/05-check.py`.

### Technical details

- The guest was seL4 with one virtual processor, 8 GiB assigned, 1024 × 768 display and two 464 × 480 documents. The aligned executable was `890b9c3d4e036319e8be3a823e4c105a77985e4689d67b7d28b4f9572a079576`. [ELF and image checks](../sources/aligned-disk.txt) cover 33 ELF files. [Serial evidence](../sources/aligned-guest.txt) includes eight ordered input and exit records.

## Step 5: Repair the missing protocol dependencies and compare simultaneous resource samples

I traced two failures in the independent GN graph from generated files to their declarative inputs. Both failing targets now compile and the main job continued into the network stack. The figures for Alpha and Beta still belong to the earlier diagnostic executable.

For the requested comparison I took the last complete state report before the first counter closed. The maximum RAM charge and capability count for different components can occur at different times. The new table avoids combining unrelated samples.

### Prompt Context

**User prompt (verbatim)** — “what's our current memory stats, like, like this: [Image #1] (also explain what the columns are)”

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Carry the full-source compilation forward and compare the direct costs of two visible clients with the earlier screenshot.

**Inferred user intent** — Separate actual memory and capability consumption from quotas and shared executable costs.

**Commit (code)** — Genode `dfd8e7ec0f65a637cf18f6d8daf651fbc61b44de`, `0b6466ea0daedfc06b45503507bb279816b173b3` and `adf2393d259ea5ea171d60a5f922105197addd91`.

### What I did

- Restored the mobile field conditions in `cc/mojom/render_frame_metadata.mojom` and made generation of the sync messages a public prerequisite of desktop FIDO. Reconfigured the source overlay with `--browser`. Compiled the failing objects in isolation and resumed `third_party/blink/genode:document`.

### Why

- Generated serializers and desktop C++ accessors must use the same platform guards. A transitively included protobuf also needs a generation edge before compilation.

### What worked

- `blink03.log` includes `[20/20] CXX obj/cc/mojom/mojom/mojom_jumbo_1.o` and the matching traits. `blink04.log` built `enrollment_handler.o` and `enclave_authenticator.o`. [Two-window readings](../sources/duo-memory.txt) identify whole reports in the original logs.

### What didn't work

- `blink02.log` failed on `bottom_controls_height` and associated fields absent from desktop traits. `blink03.log` then reported `components/sync/protocol/webauthn_credential_specifics.pb.h: No such file or directory`. Editing generated output would not survive regeneration.

### What I learned

- After alignment both windows used 1,216.96 MiB together. Adding the 147.24 MiB ROM server gave 1,364.20 MiB for the three children. The previous sum was 2,399.72 MiB. Neither is the OS total.

### What was tricky to build

- Disk free space fell below 3 GiB. I tested a byte-verified Zstandard archive of the generated Qt debug file but kept the original for existing debugger symlinks. A reflink probe failed. Two generated, unstripped build and install copies compared equal with `cmp`, so the two names now hard-link the same 4,985,275,576-byte inode. I removed only the temporary compression probe. Free space returned to 9.0 GiB.

### What warrants a second pair of eyes

- An in-place change to either hard-linked generated library will affect both names. Split them before making independent in-place changes. They are build products under `qt6_webengine/2026-10-27-a.build/qt6/webengine/spec/x86_64/{lib,install/qt/lib}/libQt6WebEngineCore.lib.so`. The stripped library and the sources did not change.

### What should be done in the future

- Verify both full archives, resources and object provenance before replacing the diagnostic results. Repeat the native input sequence.

### Code review instructions

- Run `python3 scripts/09-memory.py duo sources/pa03.log --through 'blink closing'` and repeat with `eblink01.log`. Compare the lines with the [allocator investigation](../sources/06-allocation-analysis.md).

### Technical details

- Both windows use 464 × 480 pixels on seL4. Each MiB is 1,048,576 bytes. `depot_rom` appears once per report. The unstripped library SHA-256 is `336ac1ac807d2ad04c990daa993379077648fb1f8b329920a86c97aafc3902d8`.


## Step 6: Remove an unused Linux GPU dependency from the Genode browser graph

The native document and the networked browser share the same Chromium build directory. I measured the work remaining after the first successful desktop navigation. The browser listed hundreds of Dawn and SPIRV-Tools objects even though `use_dawn`, `skia_use_dawn` and `enable_vulkan` were false. The cause was a dependency of the on-device model service included by Chromium Content.

I tested a change to a single GN condition in a private overlay. Regenerating that graph removed 726 browser object inputs and kept all 10,376 local-document inputs. None of the 726 objects had been built when I measured them. The comparison establishes a reduction in scheduled work. The amount of CPU time and final executable space saved depends on the later compile and link.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Check the build bottlenecks of the independent Chromium source graph without disrupting the cross-compilers already running.

**Inferred user intent** — Reproduce the graphical services and networked Chromium browser from the selected sources with no Qt runtime or host browser.

**Commit (code)** — `da0f654b859db1683d61bfbdf5250099bb3b089e` narrows the dependency. `d383ea60da83fc141143a51d89a20f599423c684` restores the phone API header and orders Content flags. See `repos/gems/experiments/blink/patches/services/on_device_model/BUILD.gn.patch` in genode-sculpt and [the GN comparison](../../GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/11-gn-audit/compare_dawn.py).

### What I did

- Read `build/blink/out/build.ninja`, the two toolchain manifests and their GN-generated submanifests. Traversed dependencies from `obj/genode_browser/libbrowser.a`, `headless_lib_strings.pak` and `headless_lib_data.pak`. Counted distinct required objects, collected the generated output paths and checked the existence of source inputs.
- Copied the earlier build's `.ninja_deps` to a temporary directory. A minimal `ninja -t deps obj/mojo/public/cpp/base/base/big_buffer.o` check there recovered 95 inputs including generated build flags. I used the same tool on previous objects whose names occur in the pending graph. The dependency reader never ran in an active build directory.
- Traced the unexpected modules from `content/utility/BUILD.gn` to `services/on_device_model/BUILD.gn`. Compared its platform test with `services/on_device_model/pre_sandbox_init.cc` and `build/build_config.h`. A file identity check confirmed that a private override had its own inode while the surrounding source paths could use read-only inputs.
- Generated the alternative graph using the current `args.gn`, `repos/gems/experiments/blink/gn/engine.gn`, the existing GN executable and the project Python interpreter. Compared the explicit objects on both archive edges. Checked the compiler options for the model service and its main consumers. Tested the candidate with `patch --batch --fuzz=0` against the pinned file.

### Why

The most direct alternative was to build every dependency selected by the existing GN rules. This would compile Dawn Native, Tint and SPIRV-Tools for a Linux-specific driver initialization path. The pinned Genode compiler identifies the target as FreeBSD with `__GENODE__`, so the source does not select this Linux code. The patch uses GN's existing `is_bsd` variable to give the rule the same scope as the C++ implementation. The model service itself, Content, Viz, Skia, Mojo, the DevTools protocol and native surface capture remain in the graph.

### What worked

- The initial snapshot on 2026-12-17 at 17:04:53 EST found 13,646 distinct target objects in the transitive closure of the three targets, including 5,819 absent files. The archive's direct object list contained 13,642 entries. The other four objects are build dependencies outside that explicit archive input list.
- The earlier compiler reported 14,087 distinct generated header paths for 3,542 pending object names. The new graph declared every path. Of those headers, 1,205 had yet to be written. No source input named on an edge was missing.
- Of the 5,819 pending object names, 3,662 had an earlier duration. The summed worker times for matched names were 45,152 seconds for 1,261 Blink objects, 9,213 seconds for 112 V8 base, compiler and Turboshaft objects, 3,032 seconds for 457 `net/net` objects and 2,583 seconds for 160 `services/network` objects. These sums come from a different configuration and include overlapping work. They cannot be read as the remaining wall-clock time.
- The private GN run made 19,231 targets from 3,117 files in 54.329 seconds. The browser archive went from 13,642 to 12,916 direct members. The difference consisted of 410 Tint objects, 186 SPIRV-Tools objects and 130 Dawn objects. The local document archive contained precisely the same 10,376 objects on both sides. The browser gained no new object inputs.

### What didn't work

- Counting the objects shared with the earlier build underestimated the cost of `content/browser`. The previous configuration had `jumbo_build_excluded=["browser"]`. Its 1,064 individual browser objects had a combined 27,790.9 recorded worker seconds. The current target instead declares 135 generated jumbo files for the grouped sources. Their names cannot be paired directly with those earlier object names.
- A GN platform name by itself did not tell me which branch the C++ compiler would select. The feature switches for Dawn and Vulkan already said false. Neither controlled this dependency.

### What I learned

`build/config/BUILDCONFIG.gn:322–326` sets `is_linux` for Linux, FreeBSD and OpenBSD and separately defines `is_bsd`. The guest compiler command contains `-D__FreeBSD__=12 -D__GENODE__`. The definitions in `build/build_config.h:78–98` select the FreeBSD and Genode branch for this cross toolchain. All of the Dawn imports and driver operations in `services/on_device_model/pre_sandbox_init.cc:17–22,77–98` require the C++ Linux or ChromeOS branch. The GN rule previously imported the same dependencies whenever `is_linux || is_chromeos` was true. The more precise test is `(is_linux && !is_bsd) || is_chromeos`.

This change removes a dependency specific to the model service. Other components continue to use Dawn interfaces. The test saw 15 already compiled Dawn objects before the change and none appeared in the removal set.

The direct source check read 23,052 implementation files and matching headers. Its 86 unresolved quoted include paths and 44 references to generators outside the active closure include disabled platform branches and headers whose real source copies will be found later on the include path. I checked likely candidates individually. The two actionable findings came from different data.

1. `content/common/zygote/zygote_communication_linux.cc:21` includes `content/public/browser/child_process_host.h`. Line 17 of that public header unconditionally includes `content/common/buildflags.h`. The archived compiler dependency identified this header. The current build declared its producer elsewhere, but `sandbox_support_linux.inputdeps.stamp` had no path to it. Adding `":buildflags"` to this target's private dependencies orders the build correctly. Pre-generating a header manually would only affect one build directory.
2. `components/autofill/core/browser/data_model/autofill_profile_comparator.cc:23` includes `third_party/libphonenumber/phonenumber_api.h`. Chromium ships this wrapper outside the external dependency's `dist` checkout. The private overlay now restores that single 453-byte file from the Chromium `122.0.6261.171` source archive, using the same sorted filename and byte-digest scheme as the other additions. Its own SHA-256 is `21400fc32a3c26da5b739669cca45fb7cfcd295681f4d7efc096fa640b6b11ab`. The archive's `BUILD.gn` matches the port's file byte for byte. Copying a different upstream phone number implementation would have missed the Chromium wrapper.

Sections B and D of [the GN evidence](../../GENODE-009--a-qt-free-chromium-browser-for-genode/sources/11-gn-audit.txt) distinguish header discovery, generator ordering and compilation. This pass checks declared inputs and direct includes without invoking a C++ compiler. Missing headers included transitively through unrelated headers and declarations hidden by conditional compilation still require the full compiler run.

### What was tricky to build

A private test of a new file below `tree/services` must first give that directory real private parents. The source overlay normally points this entire subtree at the prepared Chromium sources. I created a temporary sibling overlay and linked the unchanged children of the root, `services` and `services/on_device_model` into it. Only the selected build file was written there. I used GN's normal root and toolchain files and left every earlier Ninja output intact.

### What warrants a second pair of eyes

- The guard in `services/on_device_model/BUILD.gn` must match the implementation in `pre_sandbox_init.cc`. Check both on an update to Chromium. Removing an entire service would also have affected Mojo-facing APIs.
- The comparison checks the declared archive members and compiler options. It does not check the final link or guest boot. Only `obj/services/on_device_model/on_device_model_service.ninja` changed compiler options among the five sampled rules. `content/utility`, `content/browser`, `headless/headless_non_renderer` and `genode_browser` retained theirs.
- Some generated files in a Ninja output directory can survive an earlier configuration. A test that asks only whether the file currently exists can overlook missing dependencies. Check generated inputs against the reachable producers in the current manifests.

### What should be done in the future

- Regenerate the shared source graph at the next build restart and verify the model service, both archives and the two resource packs. Keep the earlier diagnostic guest separate from the source-complete result.
- Repeat the valid and expired certificate cases, graphical input, scrolling and local service exchange with the newly linked browser before drawing runtime conclusions.

### Code review instructions

1. Read the platform guards above. Review the small overlay in `repos/gems/experiments/blink/patches/services/on_device_model/BUILD.gn.patch`. The existing `configure.py --browser` applies it to a private copy.
2. From the Genode source root with a prepared browser graph, run the comparison below in tmux. The script generates whichever case is missing from the current graph. The private output is removed at exit. It does not compile Chromium.
3. Compare the baseline graph inventory in section A and both GN runs in section C of [the measurement record](../../GENODE-009--a-qt-free-chromium-browser-for-genode/sources/11-gn-audit.txt). Read [the include check](../../GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/11-gn-audit/audit_direct.py) before interpreting a warning from its unpreprocessed source scan.

### Technical details

```sh
cd /home/manuel/code/others/sculpt-lab/source
ticket=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode
legacy=depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build/qt6/webengine/spec/x86_64/src/core/RelWithDebInfo/x86_64
export PYTHONDONTWRITEBYTECODE=1
build/venv/bin/python3 -uB "$ticket/scripts/11-gn-audit/compare_dawn.py"
build/venv/bin/python3 -uB "$ticket/scripts/11-gn-audit/audit_direct.py" \
    build/blink/out "$legacy" build/headless-lab
build/venv/bin/python3 -uB "$ticket/scripts/11-gn-audit/verify_dependencies.py"
```

The second command needs the historical dependency file and Ninja timing log. The old graph supplies observations only. Its compiler flags, object files and libraries are absent from the new browser edge. The pending counts depend on the time of observation.

## Step 7: Trace physical RAM dataspaces in an opt-in seL4 core

Sculpt's periodic memory reports measure a protection domain's quota account. Chromium's allocator reports describe pools and reservations. To test whether a 512 MiB pool leads to an actual physical allocation, I added a private diagnostic at the Genode RAM dataspace factory. It records the byte size at successful allocation and release, with a fixed process name and per-session sequence number.

A small seL4 guest exercised the measurement independently of Chromium. An allocation of exactly 536,870,912 bytes raised the observed balance by exactly that amount, even though the test never attached the large dataspace. Releasing it returned the process to its startup balance. This establishes the behavior of the observer. Assigning any such allocation in the desktop to a particular allocator still requires an independent application marker.

### Prompt Context

**User prompt (verbatim)** — “do you know what is taking so much heap for the browser processes? is that something we can sample at the OS level?”

**Assistant interpretation** — Measure how much RAM is physically backed for each graphical process and separate that accounting from allocator reservations and application heap totals.

**Inferred user intent** — Explain the cost of independent graphical services using observed operating-system allocations and give the next investigator a way to repeat the measurement.

### What I did

- Read `Pd_session_component::alloc_ram`, `free_ram` and `stats`, the RAM dataspace factory and the path from the PD account to Sculpt's `duo` lines. Located the existing ownership check, factory mutex and teardown loop.
- Created `scripts/10-ram-dataspaces/`. The opt-in `trace.patch` passes the PD label at factory construction, selects a fixed subject based on its last element and emits events only for the selected names. `browser`, `panel`, `content_browser`, `content_renderer`, the two standalone Blink windows, the JS components and `depot_rom` are distinct subjects.
- Built the kernel and core privately in `sources/local/ram-dataspaces`, with the tagged source inputs checked by `base.sha256`. The build used Genode's repository search order, two Make jobs and a single compiler for the nested Ninja step. The checkout, shared build trees and depot archives were unchanged.
- Reused GENODE-009's selector run-tool include from `ram-core.inc`. It replaced the run-directory archive for the boot link only. The diagnostic kept the x86-64 selector change from `21e2d61a17123c51fd3fe224bd46c10d595826ff`.
- Ran the control in a private QEMU/KVM guest. Wrote `ram_trace.py`, four automated parser tests and `check_guest.py`. Generated the compact, reparsable proof in `sources/10-ram-probe.txt`.

### Why

A counter at the PD request boundary would include denials. A counter limited to explicit public free requests would omit the factory destructor. I chose the successful allocation path after export, clearing, RPC management and commitment of the physical range. The free event follows physical release inside the factory's ownership check. The same code sees allocations from the PD's internal metadata allocator, so its totals describe backing held by that factory.

The diagnostic patch is confined to a private copy of the base repository. It introduces no permanent logging branch in the ordinary build. Fixed names and sizes are sufficient for accounting. Printing arbitrary labels, addresses, capabilities or page contents would introduce irrelevant data.

### What worked

- The diagnostic guest reported `Physical memory per PD at most: 256M`. The private kernel digest matched the installed kernel. The complete private build and guest image occupied 76 MiB.
- Raw `sources/ram-probe02.log` lines 138–156 show 10 startup allocations totaling 667,648 bytes, followed by the controlled requests. A denied zero-byte request generated no event. A request for 4,097 bytes generated an 8,192-byte allocation and matching release. The 512 MiB test raised the total to 537,538,560 bytes. The final balance returned to 667,648 bytes.
- Four parser tests passed, including split process names, multiple identical sizes, restart generations, a prefixed child message, missing or overlapping opens, sequence gaps, invalid sizes, unmatched frees and inconsistent close events.
- Selecting the line immediately after the large allocation or stopping before the guest's large-size marker returned identical balances. Parsing an earlier non-diagnostic guest log reported `No core RDS events in this trace interval`.

### What didn't work

- The first private build failed in `sources/ram-build01.log` with `‘class Core::Ram_dataspace_factory’ has pointer data members [-Werror=effc++]`. A pointer to a static name triggered Genode's copy-policy check. I used `Genode::String` sized for the longest fixed subject including the terminator. The original warning policy remains enabled.
- The first test executable build failed in `sources/ram-probe01.log` with `no match for call to` followed by a reference-binding diagnostic ending in `discards qualifiers`. The success callback to `Attempt::convert` took a mutable RAM dataspace capability reference. Changing the callback parameter to `Ram_dataspace_capability const &` allowed the test to link and boot.
- The first successful private core lacked the nested browser and renderer names. I added both and repeated the build. Only the resulting archive was used for the passing private probe.

### What I learned

A dataspace can own physical backing larger than the number of frame selectors available to the process. A successful 512 MiB allocation does not mean that a process with a 256 MiB nominal mapping budget simultaneously mapped every page. The test calls `ram_size` on the capability and never attaches it. It provides a direct control for interpreting large allocation events.

### What was tricky to build

The PD factory is constructed before the platform PD. Supplying the subject in the initializer captures early allocations. During destruction, the factory releases any remaining dataspace directly. Its sequence ends only after that loop. Sequence checks detect a missing record when a subsequent record arrives. A still-active trace has no proof that its tail is complete. The control stops at the pass marker, so the parser's teardown checks were exercised with test records.

QEMU emitted carriage returns before some line feeds. The parser counts physical LF-delimited lines, so `--at-line` agrees with `grep -n`. It replays the full prefix up to the requested marker. Slicing a serial log at the beginning of navigation would discard earlier allocations.

### What warrants a second pair of eyes

- A matching final label must identify only one active PD at a time. The parser separates restart generations and detects overlapping lifetimes of the same subject. A log observer perturbs execution, especially during rapid release and recreation of mapping metadata.
- The manager samples quota use asynchronously. Its signed difference from the trace at the time its line arrived includes latency and accounting outside the factory. Shared ROMs are charged to their owners. Combining process peaks measured at different times would overstate a concurrent total.
- A 512 MiB event establishes the owner PD and backing size. Compare independent allocator markers before assigning it to a particular pool or JavaScript engine.

### What should be done in the future

- Run the same diagnostic core in the complete desktop, align its serial markers with Chromium and V8 output, and report live size distributions alongside the existing PD-account samples.
- Check full process teardown and replacement in a diagnostic boot. Rebuild with matching debug symbols before using the modified core in a release image.

### Code review instructions

1. Read `scripts/10-ram-dataspaces/README.md`, `trace.patch` and `ram-core.inc`. Compare the measured sites with the original `repos/base/src/core/ram_dataspace_factory.cc` and `include/pd_session_component.h`.
2. Run `python3 -B scripts/10-ram-dataspaces/test_ram_trace.py -v` from the ticket. Replay `python3 -B scripts/10-ram-dataspaces/ram_trace.py sources/10-ram-probe.txt --through 'RAM probe live requested=536870912' --summary`.
3. Repeat the isolated build and test in the documented `tmux -L sculpt-lab` session. Run `check_guest.py` against the complete serial log. Check the staged digest against the private output and preserve it with the image.

### Technical details

- The final private kernel SHA-256 was `e754b11fd176f388e7b5d53f67b04e9bb2c749ce0f9cfdd7787f093d291d7015`. The staged diagnostic core was `1cfeb6c6f33f7d797741e49b3e5ad03d0ebe6b23c930556254f93f9a1548c79c`. The private core banner was `Genode sculpt-26.10-50-g3d10fcc`. It describes the source checkout, so the patch and archive digest must accompany it.
- The control used 1,536 MiB of guest RAM. Init received 1,210 MiB. The test received 576 MiB. The 64 MiB margin above the large request avoids conflating the control with the loader's startup needs.
- Each event carries `RDS <subject> <sequence> <open|alloc|free|close> <bytes>`. The observer has no object identifiers. The exact per-size balance is the number of successful allocations less verified frees, multiplied by the page-rounded size.

## Step 8: Correlate the live pool and V8 counters with the two 512 MiB dataspaces

I compiled private probes for the main browser document and the Folio state receiver. Their samples were taken inside the same boot as the physical allocation trace. The later public-page experiment exercised the keyboard and mouse after the PS/2 quota fix. Both are runtime Qt-free diagnostics linked against locally compiled Chromium objects from the earlier Qt-configured graph.

### Prompt Context

**User prompt (verbatim)**

> oh so we don't fully know if they're actually used, it's just reserved by chromium up front.

> yeah the slow execution is because of all the C++ processes, maybe scope to -j5 or so? to have a few cores to do stuff

**Assistant interpretation** — Measure assigned superpages and actual heap counters as well as the cost to the PD. Keep compiler jobs below the number of available host CPUs.

**Inferred user intent** — Separate a concrete optimization opportunity from speculation about the JavaScript working set. Keep the host usable while this large build runs.

**Commit (code)** — `9fb33f2` sets five Ninja jobs. `70c179b` changes the PC PS/2 component quota. `34684a5` adds a native pool for a separate experiment.

### What I did

- Compiled [the observer and document](../scripts/11-heap/build.py), substituted them in private links and packed the seL4 desktop with the allocation-tracing core. Compared `desk-heap.img` and `desk-heap-ps2.img` using the SHA-256 lists from disk readback. Captured a local page and an Amazon landing page.

### Why

- The manager and V8 count different resources. We need the same program, kernel and milestones to interpret the readings.

### What worked

- At local load the browser reported 8 MiB regular pool occupancy, zero BRP, 1,687,552 bytes committed to Blink and 1,502,640 bytes in its main isolate's heap. Folio's first state reported 18 MiB regular occupancy and 4,324,264 bytes of V8 heap in use. A later browser on Amazon reported 42 MiB regular occupancy, 18,886,656 bytes committed to Blink and 17,215,736 bytes in use on its main V8 heap. See [the landing page](../../GENODE-010--integrated-browsing-and-service-recovery/sources/screenshots/heap-ps2-storefront.png).

### What didn't work

- The first instrumented boot requested another 6 KiB for PS/2 and the UI did not accept input. The second boot hit `ChildThreadImpl::EnsureConnected()` and subsequent illegal reads. Restarting only the browser in the Sculpt component graph restored the page. The start and landing measurements belong to different boots and the latter follows that restart.

### What I learned

- The 512 MiB pool is physically backed up front. Only a fraction of its superpages were assigned at either observation. The browser PD at the [last complete report before the fourth frame](../../GENODE-010--integrated-browsing-and-service-recovery/sources/ram-heap-store.txt) used 859.05 MiB. These figures overlap.

### What was tricky to build

- I changed the 1 MiB PS/2 donation to the next whole MiB used in the PC option for small services. The new boot accepted function keys, a pointer click and the search text. The two manifests compared equal across all 41 files. The quota setting is in the boot configuration.

### What warrants a second pair of eyes

- Verify the renderer callback runs on the owning main thread. The browser sample is taken on main-frame load. The panel uses the paint and state callbacks. Neither call forces a garbage collection or measures other isolates.

### What should be done in the future

- Use the same settings to test the [native memory implementation](../../GENODE-012--sparse-backing-for-chromium-memory-pools-on-genode/index.md). Record loading errors separately from changed memory use.

### Code review instructions

- Read [sample.h](../scripts/11-heap/sample.h), [the raw resource replay](../sources/10-desktop.txt), [the start report](../../GENODE-010--integrated-browsing-and-service-recovery/sources/ram-heap-start.txt) and [the corresponding frame](../../GENODE-010--integrated-browsing-and-service-recovery/sources/screenshots/heap-idle.png). Inspect the private leader object in the link response before interpreting any result.

### Technical details

- The corrected boot image SHA-256 is `433664e41f190e91ed2b89d10f41b36b52d10bf2757dd8e82ce21e97cc663aa2`. On a host exposing eight logical CPUs, I interrupted `blink05` after step 2,271/3,903. I regenerated the graph with the allocator changes and started `blink06` with `nice -n 10 ninja -j5`. I checked the five compiler processes and their priorities. The graph regenerated some V8 outputs. Its remaining count was 2,227 rather than the prior estimate of 1,632.
