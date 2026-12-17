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
