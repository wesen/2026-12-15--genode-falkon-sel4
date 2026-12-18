---
Title: Implementation diary
Ticket: GENODE-011
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Implementation decisions and validation history."
LastUpdated: 2026-12-17T17:10:45.635052713-05:00
WhatFor: "Record the guest evidence and failure analysis."
WhenToUse: "When interpreting a test or reviewing a change."
---

# Implementation diary

## Step 1: Verify the separate Content path before adding a visible window

The [native Content experiment](../../GENODE-009--a-qt-free-chromium-browser-for-genode/sources/07-native-renderer.md) reached a result that warrants its own integration milestone. A browser and renderer in separate Genode protection domains committed a document. The renderer evaluated a layout query and the browser received the expected title. A second guest showed the return of pixels before and after an injected mouse event.

This ticket covers the work between that measurement and a visible desktop window. The early tests are diagnostic links using our earlier source-built Chromium objects with the toolkit ABI. They do not complete the independent GN build.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Make the browser and the site separate native programs and verify that the actual Content launch, renderer execution and Viz paint cross the boundary.

**Inferred user intent** — Allow a browser to coexist with trusted JavaScript services without giving a website their direct GUI, storage or service interfaces.

**Commit (code)** — Genode `32ae6e924ff85db3734bed60647d3bba430f3e9f`. Linked inputs, alternate experiments and intermediate failures are recorded with GENODE-009.

### What I did

- Reviewed the frozen worker, renderer command-line handoff, native transport and observer in `repos/gems/experiments/mojo_renderer`. Re-read the two raw traces, checked the source of the expected geometry and retained a compact serial record.

### Why

- An isolated V8 service or two copies of an HTML window would not prove that Chromium assigned a document to its own child or forwarded a mouse event there.

### What worked

- The first scripted test returned the title `Genode split 137` in 343,064 ms including software-emulated boot. The interactive run took 334,581 ms. It transferred a 274 × 274 ARGB frame, measured the red cell, forwarded mouse press and release, then observed a blue cell with an unchanged white control. [Trace](../sources/split-pixels.txt).

### What didn't work

- The first committing run disconnected on a file-descriptor attachment. The Fontconfig path now opens the read-only fonts mounted in each protection domain. The first attempt to stage the patches also failed Git whitespace checks on unified diff context. I regenerated all 16 with zero context and checked their applied bytes.

### What I learned

- Choosing a single renderer and two read-only font mounts gives a precise test of the transport. There is no general descriptor passing facility in this experiment.

### What was tricky to build

- The platform ABI must remain consistent with earlier objects. Four type size probes and private replacements of selected archive members kept the test scoped. Browser and renderer roles each need an entrypoint that remains available for Genode calls while Content runs.

### What warrants a second pair of eyes

- Inspect the broker's grant lifetime, validation of launch arguments, frame dimensions and capability staging. The source-specific font selection requires a full-image check.

### What should be done in the future

- Supply a GUI, system clock and network to the broker under a nested Sculpt runtime, then verify the primary page, same-origin navigation and the result of a different origin request.

### Code review instructions

- Use the [design](../design-doc/01-isolating-a-visible-chromium-renderer-on-sculpt.md) to follow the lifecycle. In the original browser ticket inspect `sources/renderer-19.log` and `sources/renderer-21.log` locally and compare the filtered records. Remove the repaint line in a temporary copy to check that the verifier rejects it.

### Technical details

- The target has two named PDs. Chromium's browser sees PID 1 and the launch protocol binds PID 2 to the registered renderer. The first body cell is 135 CSS pixels plus two borders. The second white cell prevents treating a uniformly cleared surface as a successful event. The test still explicitly disables Chromium's POSIX sandbox.

## Step 2. Put the browser window and renderer in separate Genode protection domains

I started from the passing [GENODE-009 split process](../../GENODE-009--a-qt-free-chromium-browser-for-genode/sources/07-native-renderer.md) in Genode commit `32ae6e924ff85db3734bed60647d3bba430f3e9f`. It received a Chromium mouse event and delivered the expected repaint through Viz. The next experiment gives the browser component a real Sculpt GUI session, an anonymous network connection, and a single initial public page. The renderer receives neither a GUI nor a NIC route.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation.** Keep the existing browser toolbar and frame subscription. Replace the single-process Content startup with the tested native launch and transport, then check a first page, a same-origin link, Back and an independent origin when Chromium can reuse the first renderer.

**Inferred user intent.** Separate untrusted web execution from the browser's own user interface and network access. Keep the work reproducible without disturbing the working integrated desktop or the independent Chromium source build.

### What I did

- Inspected the existing `web-browser-pc` profile, the WB04 browser source snapshot, `web_browser/pkg/runtime`, `web_browser/raw/web_browser.config` and `repos/gems/recipes/pkg/motif_wm/runtime`.
- Measured the existing web-browser profile's third partition using `sgdisk -i 3 ../web-trial.img`. It starts at sector 24,576. A read-only `debugfs -R 'ls -l /depot/lab' '../web-trial.img?offset=12582912'` successfully opened its ext2 filesystem without extracting a second depot.
- Selected `repos/gems/experiments/split_browser` for private patch inputs and `build/split-browser` for the compiled objects and one sparse disk copy. The prior process proof stays frozen.

### Why

The existing wb02 image already contains the PC drivers, system clock, Sculpt window manager, networking, certificate modules, fonts and Headless resources. It also includes the ordinary init executable. Changing only the browser package on a verified private disk preserves those inputs while avoiding a competing Sculpt build. The simpler one-component deployment cannot route a private transport session to a distinct renderer. A nested Genode init can supervise both application PDs under the existing outer deployment.

The initial address is `https://genode.org/`, previously reached by the single-process browser in `GENODE-009/sources/wb02.log`. Loading it directly avoids a `file:` to HTTPS transition that can require a second renderer. The experiment leaves Chromium's origin and process-suitability decisions intact. The initial domain is one browser tab with one pre-provisioned renderer. Chromium's POSIX sandbox is disabled by `--no-sandbox`. Native isolation here means separate seL4-backed Genode protection domains with explicit service routes. There is no claim of a production Chromium sandbox or readiness for account credentials.

### What worked

- Used the five files matching the WB04 snapshot `fd838476d3088d3f2521dd732dc6593144372bd5` as the GUI source baseline. Applied five private patches under `repos/gems/experiments/split_browser/patches` with zero fuzz. The browser maps its GUI framebuffer and owns the event stream. The window's close flag is atomic because the Genode entrypoint now dispatches window-change signals independently of Chromium's browser worker.
- Reused the frozen renderer experiment's `main.o`, native channel, memory mapper and filtered response file. Replaced its controlled page probe with the actual single-tab browser. `sources/local/split-01.log` records three successful object compilations, 5,559 inherited link inputs, and the subsequent make error.
- The new `pack.py` generated a two-start Genode init configuration and package runtime that both passed `tool/hid check` using the installed `init.hsd` and `pkg_runtime.hsd`. A separate small private ext2 fixture verified `debugfs` writing, replacement and byte-for-byte readback at the same partition offset. The 624-byte runtime matched after replacement.

### What didn't work

The first build used `$(GENODE_DIR)` inside the application's `target.mk`. The inner program makefile expanded this variable to an empty string. The resulting diagnostic was `No rule to make target '/build/mojo-renderer/obj/genode/main.o', needed by 'entry.o'`. The corrected makefile derives its sibling directory from `$(BUILD_BASE_DIR)`. I started `repos/gems/experiments/split_browser/build` again under the existing one-job limit, logging to `sources/local/split-02.log`.

### What I learned

The second link passed. The stripped program is 203,204,360 bytes and directly depends on `expat.lib.so`, `ld.lib.so`, `libc.lib.so`, `libm.lib.so`, `nss3.lib.so` and `stdcxx.lib.so`. This experiment reuses the locally built Chromium objects compiled under the old `TOOLKIT_QT` ABI. The application does not use Qt GUI or QtWebEngine APIs. The clean Chromium source rebuild is separate.

### What was tricky to build

The launcher must keep handling incoming capability requests while Chromium owns its event loop. `main.o` from the native experiment already creates the worker and the transport. The new `browser_view()` function constructs the window only in the browser role. The renderer receives its argv over the sealed grant. Routing only the required ROM labels also prevents the renderer from requesting lwIP through a general ROM fallback.

The package changes the private runtime's executable from `web_browser` to `init`. That supervisor receives 4,100 MiB and 136,442 caps. This includes the preexisting two 2 GiB grants and the standard init baseline of 4 MiB and 100 caps. The application grants use the formula from the local process test, which adds the number of 4 KiB pages of each role's ROMs to the original 10,000-cap browser allowance. For this build that gave 68,226 caps to the browser and 68,116 to the renderer.

### What warrants a second pair of eyes

A separate Genode PD limits the renderer's service access. This browser still uses `--no-sandbox` for Chromium's POSIX mechanisms and `--disable-site-isolation-trials` for the single-renderer trial. It only supports public testing and has no persistence guarantee. The renderer receives the standard browser libraries, fonts, ICU and read-only resources. The outer Sculpt shell still sees one application group. Its inner renderer has no transport-independent path to the guest network, desktop reports or display.

### What should be done in the future

Measure the first anonymous navigation, a same-origin interaction and Back before a different origin. Track missing capabilities or extra process requests explicitly. Do not increase the Chromium connection timeout without a measured failure.

### Code review instructions

Inspect `split_browser/build.py` with `mojo_renderer/compile.py`. Trace the five private patches and verify that the local fixture's `content_main.o` has been removed from the link response. Read `split_browser/pack.py` and check the two generated service route lists. The original Sculpt image must stay untouched. Reproduction requires the prepared `mojo_renderer` build and the exact wb02 disk.

### Technical details

`python3 repos/gems/experiments/split_browser/pack.py ../web-trial.img split-01` verified the source SHA-256 `9cef447a268682366023efad18c204e397694964cb686f783175b2fe62997e02`. It changed four files in the private copy, checked the result with `sgdisk -v` and compared all 23 required on-disk file digests with the input files, including init, fonts, PAKs, ICU and all four NSS libraries. `ld.lib.so` is a boot-system ROM independent of that filesystem. The new executable digest was `ff10cbf017ab1377e57427cc5897439f5849943716607cf58d34efaaa291aa70`. The complete disk digest was `3e0bc0c30bd47908aa7f5ac6ff16e6bd780be2079a1ce2f6824bb2af34332daa`. The private build and one sparse disk occupied 525 MiB. See `sources/local/split-03.log`.

I used `bash GENODE-006.../scripts/03-boot.sh build/split-browser/split-01.img bdoc-web01` after checking that 22,014 MiB were available. The existing launcher gave the guest 8 GiB and an ephemeral disk overlay. QEMU's local monitor reported `VM status: running` and `kvm support: enabled`. See `sources/local/split-04.log` and `split-05.log`.

### Follow-up on the first Sculpt boot

The first runtime never reached either browser process. `sources/local/split-04.log` lines 369–370 record `browser: configured caps exceed available caps, proceed with 36895` followed by `recall_fs: configured caps exceed available caps, proceed with 0`. Further failures included an unavailable PD session for `window_layouter` and `illegal READ at address 0x0 by pager_object: pd='init -> runtime' thread='ep' ip=0x73dc0`. The local process test's page accounting was inappropriate for the nested application's cap quotas. The next package used each existing web_browser package's grant of 10,000 caps plus the standard init allowance of 100. The RAM request stayed at 4,100 MiB. I closed the failed guest through its local monitor and removed its private image after recording the digest.

The second package used exactly the same executable and passed the same readback checks. `sources/local/split-07.log` records disk SHA-256 `ee00d000448440b46bf96a0d5c710cda327b9121ad57cbc526468d8bce01202c`. At 22:26 UTC I started `bdoc-web02` with 21,132 MiB available on the host. The browser alone obtained the DHCP address `10.0.1.2`, gateway `10.0.1.1` and DNS server `10.0.2.3`. The process labels are `init -> runtime -> browser -> content_browser` and `init -> runtime -> browser -> content_renderer`. The two libc PIDs, 1 and 2, are assigned by those configurations. The Genode labels and renderer-side invitation trace distinguish the two execution contexts independently of the PID strings.

`sources/local/split-08.log` reports a renderer invitation with three pipes, HTTP status 200, `web_browser navigation origin=https://genode.org committed=1 net=0`, a title with 42 UTF-16 code units and `web_browser content frame 960x580 generation=1`. The renderer connection used Chromium's existing timeout. The pointer moved over the Documentation link and a real click issued a navigation. See `sources/screenshots/04-genode-home.png` and `07-documentation-link.png`. Several page image elements did not load. The next navigation returned `web_browser navigation origin=https://genode.org committed=0 net=-12`. Ctrl+L, typing `https://en.wikipedia.org/wiki/Microkernel` and Enter produced the same code for a second origin. See lines 530 and 532 and screenshots `08-documentation-loading.png` and `09-wikipedia-result.png`. The QEMU exit code only confirms orderly guest shutdown.

### Investigating the second-navigation failure

Chromium's `services/network/url_loader.cc` maps a failed `mojo::CreateDataPipe` to `ERR_INSUFFICIENT_RESOURCES`. A second cause could also produce that code. The controlled document version retained every shared region until shutdown. Chromium's `content/app/initialize_mojo_core.cc` overrides the generic limit to 128 MiB. Charging all data pipes and video frames to a cumulative allocation counter could consume that limit even when a frame has already been delivered. I kept the limit fixed to test that hypothesis.

The private changes under `split_browser/driver` count a grant's browser and renderer references separately. The browser broker chooses which side an operation can modify. A cloned handle takes a reference, a closing handle releases one, and an active mapping holds its own handle until the region is detached. A staged capability keeps a reference through delivery. On transfer from the browser, `Broker::take` moves the staged reference to the renderer. On transfer from the renderer, `Broker::offer` takes a browser reference before the sending handles may close. The broker returns the dataspace to Genode when both counts reach zero. This covers normal delivery and release. Process failure and abandoned transfers still require separate teardown work before supporting renderer restart.

The four private patches affect `mojo_renderer/main.cc`, `channel_genode.cc`, `include/transport/ipcz.h` and the previously generated `platform/base/memory/platform_shared_memory_genode.cc`. The generated sources live only under `build/split-browser/driver`. `sources/local/split-17.log` records the six-object rebuild. The private link now replaces the original broker, channel and mapper as well as the controlled page fixture. A new diagnostic prints total bytes granted, currently live bytes, peak live bytes and the configured limit at cumulative crossings. This lets us check actual recycling without inflating the quota.

### Boot separation and quota measurements

The updated grant implementation linked and its package passed all 23 readbacks. Disk SHA-256 was `b53feb0393eac24d3e6dc0f800abec8ee43d59e379a2076b2e3f9f20975c44de`. I booted `bdoc-web03` at 22:41 UTC with 28,343 MiB available on the host. HMP reported KVM enabled. Sculpt was responsive, but the serial log stopped before either `Content native endpoint` marker. The filesystem had emitted `attempt to handle the same signal context twice (nested)`. This timing alone cannot establish a cause. I compared HMP `info blockstats` in `split-20c.log`, `split-20e.log`, `split-20f.log` and `split-20h.log`. For approximately 153 seconds the disk's read counter stayed fixed at 207,164,416 bytes and 6,547 operations. Flushes increased from 54 to 69. I quit this guest. Its log is `split-19.log`. A separate boot attempt recorded in `split-21.log` stopped before QEMU because available host memory fell to 18,112 MiB. After coordinating the 8 GiB guest and six concurrent compiler slots, I retried the identical disk in `bdoc-web03b` with 19,775 MiB available. This used a fresh temporary overlay. See `split-23.log`.

The existing desktop has less memory than its QEMU command line suggests. In the 8 GiB guest, `init` receives 5,872 MiB. The 4,100 MiB split pair plus Folio's 2,048 MiB, the four 64 MiB V8 services, the 4 MiB report bus and 12 MiB layouter already require 6,420 MiB. Drivers and the depot add further charges. Raising QEMU RAM alone encounters warnings about the untyped CNode limit above physical address 8 GiB. I kept the VM unchanged. The prior desktop's `GENODE-010/sources/screenshots/paired-browser-card.png` shows 693.205 MiB of RAM and 1,152 caps in the single-process web browser. Both `tool/hid get 'runtime | : ram'` and its `caps` counterpart confirmed the existing browser package's grants of 2 GiB and 10,000 caps. The next package divides those grants equally, then adds the init supervisor's 4 MiB and 100 caps. The new totals are 2,052 MiB and 10,100 caps. The first goal is to test the existing desktop budget as-is.

The entrypoint samples `env.pd().stats()` once per second, matching the default init heartbeat in `init.hsd`. It logs increases in sampled RAM and cap peaks, with the PD's current limits. The two peaks need not occur at the same instant and a sub-second transient can be missed. The standalone compilation probe initially failed with `size_t does not name a type` using only the Genode headers. `Genode::size_t` fixed this. See `split-20d.log` and `split-20g.log`. `repos/base/lib/symbols/ld` already exports `Timer::Connection`. The build in `split-22.log` recompiles only `entry.o` and links the five remaining private objects with 5,557 inherited inputs.

### Real interactions and grant-lifetime evidence

The retry read 205,018,112, 280,531,968 and 321,143,808 bytes at successive HMP checks while loading the same binary, then started both processes. `sources/local/split-24.log` contains the block measurements. `split-23.log` has the guest transcript. This establishes that the earlier stop occurred before the new browser entrypoint and that the same disk can complete the boot. The serial messages about the POSIX DNS file watcher and NSS module loading remained visible. The browser resolved and loaded both public HTTPS origins through the guest network.

- Lines 432–453 show PID 1 dispatching a 13-argument, 260-byte command to PID 2. The renderer's `ChildThreadImpl` accepted a three-pipe invitation. No connection-timeout override was needed.
- Lines 466–484 record HTTP 200 for `https://genode.org/`, `committed=1 net=0` and frame generation 1. At line 516, total grants had reached 135,254,016 bytes. The current and peak values were 30,867,456 bytes against the original limit of 134,217,728 bytes. This demonstrates reuse past the previous cumulative ceiling. It also agrees with the earlier explanation of missing subresources and failed navigations.
- The QEMU monitor sent relative pointer movements `mouse_move -125 -65`, `mouse_move 25 25` and `mouse_move -11 -10`. The highlighted Documentation item in `12-doc-link.png` responded to `mouse_button 1`, a 180 ms hold and `mouse_button 0`. The address changed to `https://genode.org/documentation/index`. Lines 538–542 record a new 200 response, frame generation 2 and a 49-unit title. The fully styled page is visible in `13-genode-docs.png`.
- `sendkey pgdn` moved the page to the footer in `14b-genode-pgdn.png`. `sendkey alt-left` restored the homepage in `15-genode-back.png` and frame generation 3. A wheel movement `mouse_move 0 0 -1` scrolled it down by 120 pixels in `15b-genode-wheel.png`. The earlier positive tick at the top had no visible effect.
- `sendkey ctrl-l`, typing `https://en.wikipedia.org/wiki/Microkernel` through the existing QEMU monitor script and `sendkey ret` produced HTTP 200, `net=0`, a 23-unit title and frame generation 4 at lines 574–593. The initial capture after eight seconds still displayed the loading view in `16-wiki-result.png`. The completed article in `17-wikipedia-microkernel.png` includes text, hyperlinks, styling and its diagram. A missing glyph is visible for the Greek mu in the article's abbreviated name.
- `18-wikipedia-scroll.png` shows the 120-pixel change from the next negative wheel tick. `19-wikipedia-pgdn.png` shows the History heading after Page Down. `20-wikipedia-wheel-up.png` shows the reverse 120-pixel movement after `mouse_move 0 0 1`. The page's donation banner stayed fixed. The earlier `17b-wikipedia-wheel.png` was taken before the scrolling frame had arrived. Navigation and rapid viewport updates are asynchronous.
- At line 577, cumulative grants were 268,713,984 bytes, live grants were 15,929,344 bytes and peak grants were 44,498,944 bytes. The log has one renderer dispatch, four committed responses, four new content generations and no unknown-grant, missing-mapping or grant-refusal messages. One renderer was reused across the two public origins in this diagnostic configuration. Site isolation and renderer replacement remain separate work.
- The monitor commands and capture inventory are recorded in `split-25.log` through `split-29.log` and `split-31.log`. `split-32.log` records the orderly QEMU exit. These experiments used no credentials.

### Repeating the public test within the desktop budget

`split-30.log` records image `split-04.img`, SHA-256 `440a3736cba8afbb717131bb93319c3f71f8da51797822210a1bacca225fffbf`, and executable `ea0ef0b56491da988559f5376d7330cce6d4b6d6759071e3e50d675178182b5a`. The package requests 2,052 MiB and 10,100 caps including init. `bdoc-web04` and `bdoc-web04b` both stopped reading their temporary-disk overlays at exactly 207,164,416 bytes and 6,547 operations while Sculpt still accepted monitor input. Delaying F12 and an in-place `system_reset` left the issue unresolved. The read counter on the reset VM reached 414,316,544 bytes. These failures preceded either application's entrypoint. See `split-33.log` through `split-37.log` and `split-40.log` through `split-44.log`. Several boots reported a nested signal in `ahci-0.3.fs`. One subsequent successful boot did too, so that warning alone does not identify the cause.

I next supplied a named qcow2 overlay using the third argument of the existing launcher. `bash GENODE-006.../scripts/03-boot.sh build/split-browser/split-04.img bdoc-web04c build/split-browser/bdoc-web04c.qcow2` created the overlay on the same read-only backing image. Host available memory before launch was 21,096 MiB. `split-46.log` shows the read counter at 343,647,232 bytes. This boot reached both entrypoints. The available evidence does not distinguish the effects of disk format, disk timing and concurrent host load.

- `split-45.log` lines 431–465 show the initial samples and acceptance of the three-pipe Content invitation. The renderer jumped from 27,725,824 to 564,797,440 bytes in two adjacent samples, consistent with the aligned 512 MiB PartitionAlloc pool. The browser remained near 53 MiB at that stage. The per-process values come from native `Pd_session::stats()`, separately from the browser broker's grants.
- Four HTTP 200 responses committed successfully in one process pair, with `net=0` and frame generations 1 through 4 at lines 486–524, 598–602, 623–626 and 634–671. The sequence was Genode home, Documentation by pointer, home via Alt+Left, then the typed English Wikipedia Microkernel address.
- The pair preserved page scrolling, visible in `25-smaller-docs.png`, `26-smaller-pgdn.png`, `27-smaller-back.png` and `27b-smaller-wheel.png`. The best second-origin sequence is `29-smaller-wiki.png`, `30-smaller-wiki-wheel.png` and `31-smaller-wiki-pgdn.png`. It records the article heading and diagram, an isolated wheel tick, and the History section after Page Down.
- Browser sampled maxima were 115,646,464 bytes and 1,056 caps. Renderer sampled maxima were 689,901,568 bytes and 1,204 caps. The remaining effective limits change with service donations. These samples do not guarantee enough room for another page or for another renderer.
- Line 675 reports cumulative grants of 269,230,080 bytes, 16,441,344 live bytes and a peak of 35,799,040 bytes. At lines 668 and 768, seL4 reported `mapping cache full - PD: init -> runtime -> browser -> content_renderer out of selector`. The page still displayed and scrolled afterward. The per-PD cap samples were below their assigned 5,000 caps, so simply raising init's configured application caps would not address the selector pressure itself.
- `split-50.log` records QEMU shutdown. I removed the superseded `split-02.img` and `split-03.img` only after preserving their digests, screenshots and logs. The private small-budget image and overlay remain available.

### Desktop package inputs

The private main window now obtains the role's config ROM and reads `desktop` when constructing the window in `browser_view()`. This retains the standard 960×640 standalone window. The desktop variant uses the already tested 1,024×992 application layout and native Save proposal control. `python3 repos/gems/experiments/split_browser/pack.py --desktop` generates `build/split-browser/desktop/{desk_browser.config,runtime,archives}`. The outer package still uses `lab/pkg/desk_browser/local`. Its nested init permits `Report` only from `content_browser` with the exact label `offer`, preserving `browser -> offer` for the existing bus policy. `content_renderer` has no direct desktop, GUI, or network route.

The desktop manifest passed both schemas and service-route assertions in `split-39.log`. `split-38.log` records the desktop-aware executable's successful link. SHA-256 is `5b1355880058bd242918aa78974fd4cc30ce8a7fcc2bc010e2c7b0dc47dfc3f4`. The four staging paths at the end of `split-39.log` include the shared browser binary and three package inputs. The actual desktop boot is a separate verification. The successful standalone boot used the preceding sampler executable. Its browser and renderer grants are identical.

### Running the supervisor on the paired desktop

These follow-up steps assume a prepared Genode tree, a private copy of the working 1,920×1,080 GENODE-010 desktop disk, the staged desktop-aware browser executable, and a new private qcow2 overlay. Keep the single-process diagnostic and the shared depot unchanged.

1. From the Genode source directory run `python3 repos/gems/experiments/split_browser/pack.py --desktop`. This checks both HID schemas, asserts the service lists and generates the manifest. It prints four source and destination pairs. The executable remains under `build/split-browser/x86_64/app/web_browser/web_browser`. The runtime and archives go to `/depot/lab/pkg/desk_browser/local/` in the private disk. Place `desk_browser.config` under `/depot/lab/raw/desk_browser/local/` and the executable at `/depot/lab/bin/x86_64/web_browser/local/web_browser`. Check that `/depot/genodelabs/bin/x86_64/init/2026-10-26/init` is present. Compare the four on-disk digests before boot.
2. In a named tmux session use `bash GENODE-010.../scripts/03-boot.sh PRIVATE.img GUEST NEW.qcow2`. This enables the wide display used by `duo_layouter`. The browser should appear at x=32, y=54. Use `GENODE-006.../scripts/04-monitor.py --frames FRAMES GUEST` for local HMP commands and captures. Toggle F12 once if Sculpt's control overlay is visible.
3. Wait for `web_browser content frame 1024x932 generation=1` and verify the first page visually. The desktop toolbar adds Save. Its local x range is [786,866), so a click at screen (858,84) targets the button with the default placement. With the browser focused, Ctrl+D is the keyboard equivalent. The page candidate contains the committed main-frame title and URL with query and fragment removed. Select Review, inspect the candidate in Folio and click Save page. Capture the state before proposal, during review, and after Folio records the new entry.
4. Run `python3 repos/gems/experiments/split_browser/proof.py --desktop RAW_SERIAL_LOG`. It expects one pair at startup, a successful Genode navigation, the wide frame, four standalone services, a browser offer, a store commit and a subsequent collection revision. It cannot check the pixels or the card contents. Preserve those screenshots. The ordinary desktop monitor sees the outer `browser` supervisor as a single runtime child. Use the labelled `Web PD sampled peaks` records to distinguish its children.

### Clean Chromium graph and proof boundaries

The private generation command is `PYTHONDONTWRITEBYTECODE=1 build/venv/bin/python3 repos/gems/experiments/split_browser/generate.py`. It expects the existing `build/blink/tree` source overlay and its `build/blink/out/args.gn` configuration, then creates `build/split-browser/gn/{tree,out}`. It applies the transport patches first, the frozen process-launch patches second and the private UI and grant changes last. The native source sets acquire Genode SDK headers, exceptions and visibility. The GUI and entrypoint retain RTTI. The two ordinary POSIX shared-region implementations are excluded for the Genode target toolchain. `--sparse-pool` is reserved for a source tree containing the matching PartitionAlloc hook. The tested graph used the current aligned mapping.

A minimal GN probe showed that `gn desc` requires a previously generated output directory. A subsequent one-target `gn gen --threads=1` and `gn desc --format=json` passed. Generating the browser-rooted graph produced 19,232 targets from 3,116 files in 55.248 seconds. The private source overlay occupied 7 MiB. The build metadata occupied 610 MiB before dry runs. `python3 repos/gems/experiments/split_browser/proof.py --graph` checked the native compiler settings and five browser archive members, with `obj/genode_browser/entry/entry.o` separate for the Genode final link.

`ninja -C build/split-browser/gn/out -j1 -n` reported 4,797 scheduled tasks for the entry object, 4,797 for the window, 4,798 for the native channel and 13,159 for the Chromium browser translation unit. Generating `gen/content/public/common/extra_mojo_js_features.mojom.h` alone schedules 577 actions in the fresh tree. These counts overlap. They cannot be summed to estimate total rebuild work. No clean-GN translation unit or link was executed in this step. A future clean link must use the direct entry object and `obj/genode_browser/libbrowser.a` in its original output tree. The passing guest still used the earlier Chromium object ABI. See `split-51.log`, `split-52.log` and the compact `split-gn.txt`.

`proof.py` accepted the raw public traces `split-23.log` and `split-45.log`. It rejected `split-08.log` after the first successful navigation, `split-33.log` for missing endpoints, and the standalone `split-45.log` when requested as a desktop trace. `split-53.log` records these positive and negative checks. The saved `split-public.txt` excerpt includes raw line numbers, the service routes, the two process samples, the 128 MiB grant limit and the remaining startup and selector warnings. The preliminary `--desktop` mode still needs a successful paired-run check.

I tested the desktop parser's positive branch in memory, using a labelled fixture assembled from the split startup and the earlier GENODE-010 service events. Removing the Folio revision from that fixture caused the expected missing-revision diagnosis. This checks parsing only. I saved the complete graph proof and the compact text excerpts, then removed the 619 MiB private dry-run output. The private work area returned to 534 MiB, including the checked ELF, desktop manifest, small-budget disk, qcow2 overlay and 7 MiB of private source. Re-run `generate.py` before `proof.py --graph` when inspecting a fresh graph.
