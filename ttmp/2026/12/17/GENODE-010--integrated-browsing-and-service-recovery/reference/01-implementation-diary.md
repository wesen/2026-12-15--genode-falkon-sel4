---
Title: Implementation diary
Ticket: GENODE-010
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Investigation, implementation and validation history."
LastUpdated: 2026-12-17T13:55:35.019119339-05:00
WhatFor: "Save a real public page through trusted browser controls and verify the collection"
WhenToUse: "When investigating a change or repeating an experiment."
---

# Implementation diary

Follow the [project request and initial evidence](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content) and [milestone design](../design-doc/01-website-trials-and-recovery-experiments.md). The ticket records implementation outcomes separately from the proposed design.

## Step 1: Measure a wider guest and specify the browser offer

I needed to show a live page, a note and two independent clients at once. I tested a larger VGA mode before assigning coordinates or introducing another layout. Then I tested the pinned Chromium interfaces required to obtain one page's metadata.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Present real browsing and a surviving trusted local service together in the integrated run.

**Inferred user intent** — Compare the page with the saved entry and keep the local console useful while browsing.

**Commit (code)** — Design and guest probes only. The earlier aligned image used `2459c928bc5c10c58f527d6b1e7465a46af65cd9`.

### What I did

- Started `wide01` under KVM with `-device VGA,xres=1920,yres=1080`, read the boot log and inspected the output dimensions. Used the existing browser syntax probe to compile the exact title, GURL and JSON calls. Specified the two-step review operation.

### Why

- A full-size page and a simultaneous local collection need more horizontal area than the 1024-pixel reference guest. A single new producer must not become a second store writer.

### What worked

- The loader and the running framebuffer driver both selected 1920 × 1080, pitch 7680. QEMU's full capture had identical dimensions. The Chromium syntax probe passed using its independent compiler flags plus generated headers for syntax only.

### What didn't work

- The standalone GUI policy would leave no focus path for another independent client. An attempt to express site data inside a concatenated JSON record would let malformed external data interfere with interpreting the trusted session label.

### What I learned

- The existing window manager, native Report service and graphical editor each already implement a required part. The remaining code is the trusted action, the path between clients and the review UI.

### What was tricky to build

- The two GN builds have different compile definitions. An early executable cannot establish the final closure. The full-screen standalone application has different available width from the two-window image.

### What warrants a second pair of eyes

- Review the [design](../design-doc/01-website-trials-and-recovery-experiments.md) with attention to explicit action, driver measurements, authority and how incoming proposals interact with unsaved drafts.

### What should be done in the future

- Implement the toolbar and bounded report, adjust the layout at the measured width and test that external data never submits an operation on its own.

### Code review instructions

- Inspect [the probe output](../sources/display-and-api.txt) and rerun the C++ syntax check with `GENODE-009/scripts/01-browser-syntax.py`. Confirm that the aggregate layout width equals the boot pitch divided by the pixel size.

### Technical details

- The discovery process requested 16 MiB for the boot framebuffer. Its own estimate was 9,124 KiB for this mode. This is a separate measurement from a window's PD RAM sample.

## Step 2: Review browser offers in Folio and keep the editor responsive

I added a review action to the existing Folio library. A browser offer becomes a candidate. The operator can inspect the canonical site and path, correct the title, add a note and confirm the save. Only the existing editor sends a store request. The independent V8 console keeps its current expression throughout.

I tested the production document with host Chrome and the actual store, console and notice scripts in separate Node contexts. This step establishes the behavior of the document and the shape of its inputs. The native routes, disk writes and seL4 process lifetimes require a guest run.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Integrate trusted page review into the existing library, give the two-window deployment a finished interface and exercise input and state changes independently.

**Inferred user intent** — Save a useful public page alongside a live browser, keep working through a component interruption and make it easy to tell what actually reached the collection.

**Commit (code)** — Genode `bf417dc49e237326f973a1c9fb160ee6f905f5a8`. Host checks ran on the workspace edits over `98beac9cbc377ec15dd0071020ff947dff474e76`.

### What I did

- Inspected the ticket design, the existing React and Redux Toolkit editor, the service scripts and the earlier 1024 × 768 guest capture. In `repos/gems/experiments/workspace/services.ts`, changed the callback to `genode.onstate(topic, rawJSONtext)`. Only the native label selects a handler. The browser's `offer` value must be a JSON object with exactly two string fields, `url` and `title`, inside the Report byte budget.
- Used the existing URL parser and one shared address policy for local entry and browser review. A small Node probe showed that `new URL("https:example.org")` repairs the missing slashes and that `https://@bad.tld` loses the empty user field. Check for an explicit HTTP or HTTPS authority, credentials, backslashes and control characters before canonicalizing. Keep the origin and pathname. Remove format controls from titles and collapse whitespace. Render as React text and input values.
- In `library.tsx`, made Review take the displayed proposal into the current add form. The address stays fixed. A new report replaces only the next candidate. Cancel closes this form without a mutation. In `main.tsx`, marked the Library tab when a page arrives in another view. System displays the Browser row only when supplied by the monitor.
- Used the taller paired window for horizontal navigation in `workspace.css`. The [standalone library](../sources/screenshots/host-library.png) keeps its sidebar. The [800 × 992 library](../sources/screenshots/host-paired-library.png) preserves the title, service state, all navigation labels, page list and full note editor.
- Extended `test.mjs` to drive the two-argument bridge, delay acknowledgments, deliver malformed messages, replace a pending proposal, interrupt the mock runtime sample and check both viewport sizes. All host runs used locally installed packages.

### Why

- Immediate submission on receipt would let an Internet-facing producer initiate writes. A second writer would also compete for the same latest-value Report slot. The existing mutation path already checks the serialized request size, matches an acknowledgment and reports duplicates.
- An automatically opened form could intercept input intended for a note or console. The Review control fits in the existing header and leaves the focused element alone. On Review the dialog takes a snapshot so the form cannot silently change its target.

### What worked

- `pnpm run build && pnpm run test /home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/17/GENODE-010--integrated-browsing-and-service-recovery/sources/screenshots` passed under Node 24.18.0, pnpm 10.15.1 and installed host Chrome 138.0.7204.168. The 355,584-byte document had SHA-256 `fcb5e9f0112fb55a085b063145f2c38ea51342f446608c0ef844ea2ffe97e4b8`. The pre-change baseline and final local transcripts are `sources/host-base.log` and `sources/host-03.log`.
- Eight existing store mutations and four console expressions passed. Two explicit browser saves advanced revision 8 to 10. The test delivered an older state during the ninth operation. The dialog remained pending until its matching acknowledgment. A title containing markup appeared literally with zero image nodes and zero HTTP requests.
- The [pending offer](../sources/screenshots/host-paired-offer.png), [review](../sources/screenshots/host-paired-review.png) and [acknowledged save](../sources/screenshots/host-paired-saved.png) show an unsaved note on a different page and a later candidate surviving the review. The [process list](../sources/screenshots/host-paired-system.png) uses synthetic runtime samples. The [console](../sources/screenshots/host-paired-console.png) uses the real console script in a host context.

### What didn't work

- `pnpm --offline run test` reported `Unknown option: 'offline'`. The existing local installation needed no install step. Direct `pnpm run test` inside the command sandbox hit `setsockopt: Operation not permitted (1)` in Chrome Crashpad. The approved host run under `tmux -L sculpt-lab` passed.
- The build and test command above initially reported `actual: [ [ 'action-row', 32, 32, 408, 402 ] ]` in `host-01.log`. The dialog close icon used a negative six-pixel margin. Removing it restored the row width.
- The next run in `host-02.log` reported `getByRole('button', { name: 'Saving…', exact: true }) resolved to 2 elements`. The underlying note button mirrored the modal's mutation state. Restricting its saving label to note submissions fixed the visible ambiguity.

### What I learned

- A 4,095-byte offer is valid at the native boundary but can exceed the request limit after adding an action, sequence and generation. Count the UTF-8 bytes of both records independently. The host replay checked the valid maximum, an extra byte and multi-byte title input.

### What was tricky to build

- The latest ROM value and the displayed dialog have independent lifetimes. The reducer consumes the displayed object only if it still matches the current proposal. A later candidate remains available after the operator finishes or cancels. The URL stays in the snapshot while title and notes remain editable.

### What warrants a second pair of eyes

- Inspect the authority check, the separate native label argument, the explicit save operation and the flow during a delayed acknowledgment. A stateful console has an independent result path. An offer must never select it.

### What should be done in the future

- Repeat in the two-window guest using the native browser toolbar and the actual Report and ROM routes. Verify persistence after browser replacement and a cold boot of the same writable disk.

### Code review instructions

- Start at `decode` in `services.ts`, then inspect `prompt`, `OfferedAddress` and `confirm` in `library.tsx`. Run the build and test command above from `repos/gems/experiments/workspace`. Compare [standalone review](../sources/screenshots/host-review.png) with the paired capture.

### Technical details

- Press R in Library outside an editor to open a pending review. The first field is Title. Tab moves to Notes, then Cancel and Save page. Enter in Title moves to Notes. Escape cancels an unsent review. The full origin stays visible and a long path can receive keyboard focus for scrolling. The 4,096-byte native buffer reserves one byte for the final NUL.

## Step 3: Keep a note through browser replacement and recover it from disk

I put a native Chromium browser and the trusted Folio application side by side in Sculpt. A browser action sends one bounded offer. Folio reviews it and the storage process acknowledges a separate request. The public document never receives a local service handle.

The guest experiment changed both volatile state and persistent state. The editor held an unsaved sentence during a browser restart. After saving it I compared the actual filesystem bytes with the expected record and booted another guest from a copy of the closed overlay.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Complete a user action across separately restartable components and check its outcome with an independent reader.

**Inferred user intent** — Establish that the browser can contribute public data to a local application without owning its state.

**Commit (code)** — Genode `63d478def15f4e82d0850ca5b61bd3e540b5981f`, `dd3492e0bd61e78abdb1bf5d562e0e1414d74b8e`, `adf2393d259ea5ea171d60a5f922105197addd91` and `bf417dc49e237326f973a1c9fb160ee6f905f5a8`. Chromium client `cb4f7ebface7c4f0b2e1bd5e1a8c2cf27f27db4a`.

### What I did

- Added the paired profile and routed one Report session for `offer` to the bus. Folio subscribes to that ROM. Kept `request`, `evaluate` and other topics independent. Booted with one vCPU, 8 GiB, KVM, QEMU user networking and a 1920 × 1080 VGA framebuffer. Selected [the real page](../sources/screenshots/paired-genode.png) and pressed Ctrl+D. In Folio I invoked [review](../sources/screenshots/paired-review.png), edited the note, and [confirmed](../sources/screenshots/paired-confirm.png).

### Why

- The toolbar reads the current committed public URL, strips query and fragment, and marshals the title. The receiving service still treats the record as untrusted. No offer can authorize a write. This permits an edit to survive loss of the process which supplied its address.

### What worked

- At revision 1 the store wrote 211 bytes. With [an unsaved edit](../sources/screenshots/paired-draft.png), I invoked the [browser restart action](../sources/screenshots/paired-restart.png) in Sculpt. The browser fell to zero charged bytes and one capability. A new process opened the local start page. The monitor reported [the replacement](../sources/screenshots/paired-replacement.png). After confirming the edit, the store committed 242 bytes. [The console](../sources/screenshots/paired-readback.png) displayed the complete saved note. No local component reported a second startup.

### What didn't work

- The first desktop boot showed [only Folio](../sources/screenshots/timeout-folio.png) after `ChildThreadImpl::EnsureConnected()` and three illegal read reports. The log contained 463 cap-related mapping flushes in the control compositor. It had 200 caps. I matched the manager's existing 400-cap control budget. Rebooting the same browser ELF produced zero compositor flushes and a live browser without modifying the watchdog. A single pair does not isolate all timing effects.

### What I learned

- A browser restart tests application lifetimes. An offline filesystem read plus a fresh boot tests persistent state. The [cold boot](../sources/screenshots/paired-cold-start.png) restored the saved title, public URL and complete note without a new save.

### What was tricky to build

- The visible browser and the page still share a PD. Measuring a separate process in another image cannot establish renderer isolation here. The Chromium objects used for this run were compiled in the earlier source-built Qt WebEngine graph. The disk readback checked 41 deployed files and scanned 37 ELF files. The permitted file named `vfs_qtwebengine_shm.lib.so` has no Qt dependency.

### What warrants a second pair of eyes

- Verify the [event order](../sources/desktop-events.txt), the [exact record](../sources/disk-expected.json) and the [raw readback](../sources/disk-pair.txt) together. The note's SHA-256 entry in that readback covers the entire JSON file. The test uses QEMU disk persistence with a clean close. It does not model a sudden power loss.

### What should be done in the future

- Repeat the save with a searchable catalog, then with the independent object graph and a separate renderer in the same guest.

### Code review instructions

- Use [03-boot.sh](../scripts/03-boot.sh) for the wide framebuffer and a named qcow2 overlay. With QEMU stopped, run [GENODE-008's reader](../../GENODE-008--the-javascript-desktop-on-sculpt/scripts/03-readback.py) with `--fixture sources/disk-expected.json`. Use [02-events.py](../scripts/02-events.py) on all three serial logs and compare its observed events with the screenshots.

### Technical details

- The disk SHA-256 for `desk-cap.img` is `0d00ca9b3e6ea25b2f5789d1a0d1c89cd1ff97a568f89fd44784a7e538217da1`. The closed overlay was copied before boot. The full JSON file digest is `84b99e23551986e3c0c1cf88015b3dcd75efe60eb15a8820ce30bc3d1e8afc4e`. See [startup](../sources/ram-start.txt), [the Genode page](../sources/ram-genode.txt) and [after restart](../sources/ram-restarted.txt) for the respective simultaneous RAM and capability samples.

## Step 4: Exercise the controlled account, network recovery and Amazon search

I used three QEMU runs to separate application behavior from public-site variability. The first verified a local test account. The second reached the Amazon home page and stalled after typing. The third rendered a results page and a product page in the Qt-free Web component and sent a proposal to Folio.

All three are seL4 runs of the single-process browser built from our earlier Chromium objects. They carry the Qt-configured compilation ABI and run without Qt libraries. The trusted panel and four V8 services are separate Genode components. These measurements do not qualify the independent GN graph or the separate renderer.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Show what happens to application state during a public browsing session, a local sign-in and a link outage.

**Inferred user intent** — Prove each integration point and preserve the stage reached without any credential data.

**Commit (code)** — Source 3d10fcc with the diagnostic heap probes and the 70c179b PS/2 change for desk05. The replay was introduced in 8328bb3.

### What I did

- Used the GENODE-009 test origin and QEMU monitor to exercise the form, reload and fetch under desk03. Used `set_link e1000.0 off`, saved a local Folio note, then restored the link. Tested the public Amazon and Wikipedia entries and an expired certificate independently.

### Why

- An HTTP response, a new document, a visible frame, input and a saved record are separate observations.

### What worked

- [Reply 8](../sources/screenshots/stream-live.png) advanced to [9](../sources/screenshots/stream-ping-one.png) and [10](../sources/screenshots/stream-ping-two.png). The [visitor](../sources/screenshots/stream-login.png) remained active [after reload](../sources/screenshots/stream-reload.png). The [network request failed](../sources/screenshots/stream-down.png) while the [local write succeeded](../sources/screenshots/stream-offline-saved.png). [Connectivity returned](../sources/screenshots/stream-recovered.png) and the [cleared state survived reload](../sources/screenshots/stream-clear-reload.png). The browser [refused the expired certificate](../sources/screenshots/badcert-refused.png).

### What didn't work

- The first Amazon visit returned [Continue shopping](../sources/screenshots/amazon-settled.png). The 128 MiB mapping-cache run still showed a [spinner after search](../sources/screenshots/catalog-postsearch.png). The 256 MiB test needed a browser restart after the connection watchdog expired. The latter run also changed scheduling and timing. No single-variable causal claim follows.

### What I learned

- The 256 MiB run showed [a populated landing page](../sources/screenshots/heap-ps2-storefront.png), [suggestions](../sources/screenshots/heap-results-committed.png), [results 1–16](../sources/screenshots/heap-search-first-link.png) and [product content](../sources/screenshots/heap-product-2.png). The [later frame](../sources/screenshots/desk-resume.png) contains the missing thumbnails. An incomplete frame can precede the correct display by minutes.

### What was tricky to build

- A committed address appeared before the old results pixels were replaced. I waited for the product photograph and text before pressing Ctrl+D. Web reported `web_browser offered page bytes=336`. The [review dialog](../sources/screenshots/folio-reviewed.png) shows the host and path. Rapid keystrokes subsequently produced repeated characters, so I cancelled that draft.

### What warrants a second pair of eyes

- Do not equate an offer with an acknowledged write. Confirm the service revision. The earlier Genode page has its own disk and cold boot proof. No personal sign-in or checkout occurred.

### What should be done in the future

- Retest interaction latency and repeated offers under resource pressure with loading diagnostics. Keep Amazon login unverified.

### Code review instructions

- Run `python3 scripts/02-events.py sources/desk02.log sources/desk02cold.log sources/desk03.log` from this ticket. Compare [the recorded checkpoints](../sources/desktop-events.txt) with the screenshots. The public Wikipedia [article](../sources/screenshots/microkernel-settled.png) also [scrolled](../sources/screenshots/microkernel-wheel2.png).

### Technical details

- The controlled endpoint is http://10.0.2.2:35041/ in the guest. The host binds to loopback. Its form sets a disposable indicator, accepts no credentials and cannot authenticate an Amazon account. The ordered serial replay checks the network transition and a 197-byte local write.

## Step 5: Compare public pages and controlled layouts at matched viewport sizes

I ran the host at the two guest content sizes. On the controlled page the horizontal edges agree exactly. Public pages diverged substantially between requests. I preserved the screenshots and observations together so a later review can distinguish geometry, returned content and time spent waiting.

### Prompt Context

**User prompt (verbatim)**

> can you compare to a host chromium playwright screenshot or so to figure out what might be missing with JS / rendering / CSS / layout wise

> is it a lot of effort for you to run the qtwebengine version as a 3rd comparison browser? or would that require a lot of compiling?

**Assistant interpretation** — Measure the two guest configurations against Chromium on Linux.

**Inferred user intent** — Identify what to instrument next.

**Commit (code)** — This checkpoint contains scripts 04 and 05, observations and comparison plates.

### What I did

- Ran Playwright at 1024×932 and 1476×768. Booted the existing source-built Falkon image after verifying its manifest. Captured the controlled fixture, Amazon and reference pages.

### Why

- Matching the CSS viewport eliminates one cause of layout changes. Reusing the previous Qt build avoided compilation.

### What worked

- Controlled button widths were 394 and 407 pixels at the respective sizes on both sides. Falkon advanced the test counter. The smaller host run returned 16 search results.

### What didn't work

- The wider host hit Continue Shopping. Falkon timed out initially, then loaded promotional images. The final frame still showed promotions after search submission. A screenshot cannot establish which scripts ran.

### What I learned

- Heading ink spans 426 pixels on Linux and 434 or 435 on Genode. Check fonts before changing layout code.

### What was tricky to build

- Measured guest origins at (32,114) and (150,192). Both relative and portable HTML passed the 12-image Playwright check.

### What warrants a second pair of eyes

- The Qt guest took about 26 minutes to start and reported capability pressure. The requests and response bodies varied.

### What should be done in the future

- Correlate resource completions with renderer measurements and visible frames.

### Code review instructions

- Open sources/browser-comparison.html, compare sources/fixture-pixels.txt and check qt-final.png against qt-submit.png.

### Technical details

- The product RAM sample measures component charges. V8 used 32,301,768 bytes at the recorded load event. Separate the pool reservation from this live heap metric.

## Step 6: Measure Chromium's loading milestones and resource outcomes in the guest

The host comparison records response status and console categories. A screenshot of the guest can show that an element is missing, but it cannot distinguish a document that is still loading from one that finished with failed resources. I added a second `WebContentsObserver` in a private copy of the browser. It reports a small automatic navigation summary. Pressing F8 captures the current state, including the results for each resource category, then requests the optional isolated-world layout measurements.

I linked the browser and isolated-world layout probe in desk-observed.img. The image SHA-256 is 0fb0858127026b4d2ae219571bf28764b896320f5138619d898626a4ad9b87da. The link succeeded. Guest execution remains to be tested.

### Prompt Context

**User prompt (verbatim)**

> is there tooling that could help you better debug browser issues in genode?

**Assistant interpretation** — Collect comparable guest evidence for public website trials without printing page text, secrets or request identifiers.

**Inferred user intent** — Determine how much of the page actually worked and identify where further investigation belongs.

**Commit (code)** — This checkpoint includes scripts 06 and 07 and build evidence.

### What I did

- Traced `ResourceLoadInfoNotifierWrapper::NotifyResourceLoadCompleted` through `RenderFrameImpl::NotifyResourceLoadCompleted` and `WebContentsImpl::ResourceLoadComplete`. Checked the independent renderer cancellation path and the timing of console notifications.
- Added `scripts/06-browser-probe/probe.inc`, `prepare.py` and a field reference in `README.md`. The generator checks each anchor and omits the original origin print. The second observer attaches after the browser's existing `Observe(page->web_contents())` call.
- Consumed both F8 key edges before normal page delivery. The down event calls `LoadProbe::Snapshot()` followed by `SnapshotLayout(web_contents())` when generated with `--layout scripts/07-layout/layout.inc`.
- Ran the GENODE-009 private driver twice in one tmux session. First I used `syntax gen/frames/wb04_probe.cc`, then `compile gen/frames/wb04_probe.cc`. I inspected the object and the earlier link inputs with `nm -C`.

### Why

- The existing Content observer already sees resource results and console severity on the browser UI thread. It requires no remote debugging connection or renderer changes. An individual serial print per resource would add work precisely when the tab is busy, so each callback updates an aggregate. Full detail is emitted only on F8.
- The earlier browser's compile configuration and the independent source build have different ABI settings. Source instrumentation works with either host. The object from this experiment belongs to wb04.

### What worked

- The source generator passed four combinations of wb04 and clean browser inputs, each with and without the layout include. I checked exactly one attach and F8 trigger, conditional layout invocation, absence of the origin print and reproducibility of the combined wb04 source.
- The combined wb04 syntax check completed in 39.18 seconds and compilation in 37.20 seconds. `build/headless-lab/early/obj/gen/frames/wb04_probe.cc.o` was 136,336 bytes. Its SHA-256 was `75ae1742f81970cbe48beb06df87c3d0419554eb3e75718cdd822a1daa85acbc`.
- `nm -C` found global `browser_main`, local `ReportLayout` and the observer callbacks. All additional `base::Value` references were present in the existing `libbase.a`. The network archives defined `RequestDestinationToStringForHistogram`. The original wb04 ELF already imported the same three red-black tree functions from the C++ runtime.

### What didn't work

- There is no paired start and cancellation stream on this observer. `RenderFrameImpl::NotifyResourceLoadCanceled` calls `DidCancelResponse` with a renderer-side request ID. The observer does not receive a corresponding completion. I omitted pending counts per category. The tab's current loading flag, waiting flag, progress and numeric load state remain useful during a delayed navigation.
- Neither compile command failed. The included V8 header emitted the existing `v8-local-handle.h:400:30: warning: template-id not allowed for constructor in C++20 [-Wtemplate-id-cdtor]`.

### What I learned

- `SetAlwaysSendSubresourceNotifications()` affects a different response-started IPC. The renderer forwards completions independently. I left renderer preferences unchanged.
- `DidFinishNavigation` can precede DOMContentLoaded, first nonempty paint, the end of primary onload handlers and the tab loading stop. The probe records these individually. A later sample can contain more resource results after the initial stop.

### What was tricky to build

- The initial tab can navigate before `Observe` attaches. Navigation ordinal zero covers that interval. Each subsequent primary cross-document start resets the measurement window. The current navigation ID gates ready-to-commit, redirect and finish events. Same-document changes keep the current sample.
- The driver selects the desktop snapshot by the `gen/frames/` source prefix and tracks only the generated source timestamp. The generator writes a new private copy on each invocation so edits to either included probe trigger recompilation.

### What warrants a second pair of eyes

- Resource and console counts cover all tab frames during the window. Older navigations can still complete work during the next window. A nonzero network result is separate from an HTTP error response. A Fetch destination of `empty` may cover several request classes. Review these distinctions before comparing guest counts with Playwright events.
- The probe ignores console text, stack traces, URLs and state parameters. Review unrelated guest output separately before publication.

### What should be done in the future

- Compare F8 snapshots at the same visible intervention points on a controlled page and each public site. Keep the host screenshot and the corresponding guest screenshot with the relevant sample numbers.

### Code review instructions

- Read `scripts/06-browser-probe/README.md`, then inspect the callback signatures in `probe.inc` and the private transformations in `prepare.py`. Reproduce the two driver commands using the README. Compare the defined symbols with `sources/web-browser-probe.log`.

### Technical details

- `content/public/browser/web_contents_observer.h` defines the navigation, document, resource and console callbacks. `content/browser/web_contents/web_contents_impl.cc` forwards resource and console events. `net/base/load_states_list.h` defines the printed integer states.
- `third_party/blink/renderer/platform/exported/resource_load_info_notifier_wrapper.cc` obtains HTTP status from response headers and the network result from completion status. The observer records one count per tuple of Fetch destination, network result and HTTP status, plus the subset where `was_cached` was set. The separate memory cache event stays separate.
- Milliseconds are measured against Chromium's monotonic `NavigationStart()`. An unavailable milestone is -1. Status zero records absence of a reported HTTP response code. The optional layout callback runs asynchronously and uses its own sequence counter.

## Step 7: Move target compilation to uu.local over SSH

The local build reached 130 of 2,227 actions in the document phase. I stopped that Ninja invocation and resumed with a separate graph that retains the commands for the completed objects. The new invocation began with 2,097 actions. I observed compiler processes on the desktop and fresh V8 objects in the local Ninja log.

### Prompt Context

**User prompt (verbatim)**

> can you use distcc or remote compilation on uu.local? it's my desktop machine.

> or the tailscale address if there's mdns issues

> i can install them for you

> commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill) btw in case you forgot

**Assistant interpretation** — Move the expensive target C++ work while keeping the local five-job limit.

**Inferred user intent** — Keep the workstation responsive during Chromium builds and make the experiment repeatable.

**Commit (code)** — This checkpoint includes scripts/09-distcc and sources/uu-sample.txt.

### What I did

- Verified SSH to uu.local and extracted Ubuntu distcc packages locally and remotely. Copied the SDK compiler, assembler and private runtime. Ran the server per SSH invocation. Compared two small objects and a V8 jumbo object. Switched the active build in tmux.

### Why

- The desktop has 32 logical CPUs. Plain SSH already worked. Avoiding a system installation kept the setup private to this build. A global GN cc_wrapper change would change existing compile commands. The alternate Ninja graph keeps the old commands for 9,426 paths.

### What worked

- The existing jumbo 5 object took 109.172 seconds in the loaded local build. A remote compile including local preprocessing took 24.780 seconds. Both SHA-256 values matched. The full probe including extracting the Ninja command took 45.316 seconds. The first five new jobs finished in 28–39 seconds apiece.

### What didn't work

- The desktop libc was too old. A patched compiler crashed. Running unchanged SDK programs via the copied loader worked. Jammy distccd then exited 110 because its system masquerade directory was absent. See the SSH-only constraint in the runbook.

### What I learned

- The 14,097,433-byte preprocessed source compressed to 3,019,241 bytes. This test includes transfer cost. The host load and job mix varied, so the ratio is specific to this sample.

### What was tricky to build

- The original build advanced during the two dry runs. The first count was 2,101 and the second 2,097. Refreezing the baseline once after the interrupt reconciled the four additional completions.

### What warrants a second pair of eyes

- Check that the SSH wrapper never starts a network listener. Keep the SDK drivers private. Check command changes on the next GN regeneration. The worker must be trusted with source and returned objects.

### What should be done in the future

- Measure the full phase and inspect the new browser link. The diagnostic image boot running alongside it uses the earlier build.

### Code review instructions

- Inspect scripts/09-distcc/README.md, stage.sh and the two command rules in graph.py. Compare the hashes and first five completion rows in sources/uu-sample.txt.

### Technical details

- The client is 3.4 and the server is 3.3.5. The tmux session uu-build01 runs Ninja with -j5 at nice 10. Local retries are disabled so an unavailable worker is visible. The restart scripts consolidate individually exercised commands. I syntax-checked the scripts and compared graph.py and dispatch byte for byte with the live versions.

## Step 8: Correlate the Amazon loading frames with Chromium resource and layout data

I booted the instrumented desk-observed.img under seL4 with the five-job build continuing separately. This image uses the previous browser build. The diagnostic path now has evidence from a running renderer.

### Prompt Context

**User prompt** — See Step 6 for the guest debugging request and Step 5 for the host comparison.

**Assistant interpretation** — Confirm the renderer can return aggregate page state on demand.

**Inferred user intent** — Distinguish changes in page content over time from persistent layout differences.

**Commit (code)** — The diagnostic code is in 8d47dfe. This checkpoint records its first execution.

### What I did

- Booted using scripts/03-boot.sh, dismissed the graph with F12, focused the browser and used F8. Navigated with Ctrl-L to the public Amazon homepage and repeated F8 during loading.

### Why

- The start page exercises resource accounting. The layout code runs only on a committed HTTP(S) page.

### What worked

- The local document and script both returned HTTP 200. Amazon first returned 202. The following navigation committed HTTP 200 in 598 ms. At 10.114 s the renderer counted seven of ten visible images loaded. At 26.794 s it counted ten of ten.

### What didn't work

- At 40.933 s the page was still loading. The font requests included CACHE_MISS (-400 in net/base/net_error_list.h) and HTTP 200. The counts do not identify whether these refer to the same font.

### What I learned

- At 1024×932 the guest and host navigation bars were both 1024×60. The guest search input measured 223×38 against 250.27×38 on the host. The guest still had 16 images and 116 script elements at layout 4. The completed host sample had 60 and 150. These are distinct responses at different loading stages.

### What was tricky to build

- The first isolated-world callback measured a document while the next navigation was pending. Compare layouts 2–4 with navigation 2. Framebuffer capture and renderer callbacks are asynchronous.

### What warrants a second pair of eyes

- Image naturalWidth and visibility do not confirm that pixels reached the screen. A zero console error count cannot establish that all scripts executed.

### What should be done in the future

- Capture another sample after onload and compare the stable document height and search controls.

### Code review instructions

- Read sources/observed-samples.txt next to observed-home.png, observed-later.png and observed-progress.png. Compare with the first entry of chrome01-observations.json.

### Technical details

- Row zero contains viewport and document state. Row one records all and visible image counts. Row five measures the search input. Only aggregate measurements and public screenshots were retained here.

## Step 9: Measure the document again after Chromium stops loading

I retained the final observer window and frame to compare the initial loading state with the later document. I also separated the split-process diagnostic from the integrated desktop before writing the article.

### Prompt Context

**User prompt (verbatim)**

> write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Write and publish the integrated browsing milestone as a technical article.

**Inferred user intent** — Make the architecture, measurements and limits independently reviewable.

**Commit (code)** — This evidence checkpoint precedes the article.

### What I did

- Read the first stop event, sent F8 again and captured observed-settled.png. Extracted only measurement records. Preserved the split public trace from GENODE-011 separately.

### Why

- The reader needs a comparison at a later document state and clear attribution of each image.

### What worked

- The first stop occurred at 177,380 ms. At 235,892 ms navigation 2 had 130 completion callbacks including 19 network errors. Layout 5 recorded 17 of 17 visible images loaded and 2,658 CSS pixels of document height.

### What didn't work

- The first stop was insufficient to conclude that resource accounting had ceased. The later callback still reported loading.

### What I learned

- The browser and document states can disagree while both observations are valid. Script counts are DOM element counts.

### What was tricky to build

- The diagnostic reports asynchronous layout rows. A concurrent screenshot does not identify the exact frame for a callback.

### What warrants a second pair of eyes

- Compare the -400 and -15 categories with the local Chromium net_error_list.h. Keep the split-process evidence outside the single-process proof.

### What should be done in the future

- Publish the full article alongside its source ticket and verify both remotes.

### Code review instructions

- Inspect observed-late.txt alongside the first record in chrome01-observations.json.

### Technical details

- The split trace names the two routes and shows the distinct browser and renderer roles. Its code remains experimental.

## Step 10: Publish the integrated desktop study in go-go-parc

The [published article](https://github.com/go-go-golems/go-go-parc/blob/4ad8703b4aa843897d3832e0385d426de86848e6/Research/2026/12/17/ARTICLE%20-%20Tracing%20a%20Chromium%20page%20from%20navigation%20to%20persistent%20storage%20on%20seL4.md) and the ticket report have the same body, with the image paths adjusted to the two repositories. The article separates the successful cold boot of the genode.org note, the cancelled Amazon draft, the diagnostic renderer trial and the independent build.

### Prompt Context

**User prompt** — See Step 9 for the request to write, commit and push the report.

**Assistant interpretation** — Publish a self-contained, evidence-based account for readers of the existing series.

**Inferred user intent** — Give readers the sources to reproduce the observations and a precise description of the remaining work.

**Commit (code)** — go-go-parc 4ad8703b4aa843897d3832e0385d426de86848e6. This checkpoint contains the corresponding ticket report.

### What I did

- Wrote the full article and copied 13 existing screenshots to the dated _assets directory. Linked the report from the ticket and checked the publication task.

### Why

- The public workload changes between visits. Archiving frames with the observer counters and document geometry preserves what actually happened.

### What worked

- Verified both YAML headers, image readability and article body equivalence. Checked all 32 links against the pinned Git objects with git cat-file. Ran the article's Python example and verified 130 callbacks including 19 network errors. Compared the pushed branch with git ls-remote.

### What didn't work

- docmgr doctor initially rejected missing frontmatter on the script READMEs. Added metadata. Three numeric prefix warnings remain for conventional README.md filenames. Rewrote a truncated local index link after printf interpreted URL escaping.

### What I learned

- The 15 pixel change in the guest search field tracks the change in client width within one document. A separate host run has additional differences.

### What was tricky to build

- The study combines different guest runs. Neither a separate split renderer nor the isolated sparse pool test measures the final paired browser.

### What warrants a second pair of eyes

- Check the resource counts against observed-late.txt and compare disk-pair.txt with the normalized projection in the article.

### What should be done in the future

- Repeat this sequence when the independent build, split renderer and sparse allocator are in the same desktop image.

### Code review instructions

- Start at design-doc/02-tracing-a-chromium-page-from-navigation-to-persistent-storage-on-sel4.md and read the renderer, persistence and allocator measurements alongside their linked sources.

### Technical details

- Vault revision 4ad8703 contains one article and 13 PNG files. The unrelated November files were left alone.

## Step 11: Stop the diagnostic guest and provide an interactive CPU comparison

Stopped observed01 through the QEMU monitor. The host process list was empty after shutdown and after the launcher test. No new guest was started.

### Prompt Context

**User prompt (verbatim)**

> stop qemu. how can I test this by myself, also, will this do multiprocessor , to maybe speed things up?

**Assistant interpretation** — Give the user a graphical launcher and distinguish configured CPUs from measured application parallelism.

**Inferred user intent** — Make it easy to repeat the existing experiment without the agent running a guest.

**Commit (code)** — This checkpoint extends scripts/03-boot.sh.

### What I did

- Added the shortcut ~/code/others/sculpt-lab/try-web as a local symlink to scripts/03-boot.sh. The default uses the existing desk-observed.img with a disposable overlay. Pass 2 for a two-CPU trial. Both open GTK from a dedicated tmux server.

### Why

- The original two-argument launcher disables the display. Keeping its monitor interface lets existing automated tests continue.

### What worked

- Verified the host GTK backend, KVM device and the packaged libc default all-cpus placement. A stand-in recorded -smp 1 and -smp 2 in separate tmux sessions. The headless command still selected -display none.

### What didn't work

- No new boot or timing measurement was made. The overnight independent engine build stopped at chrome_crashpad_handler with missing crt0.o and is separate from this disk.

### What I learned

- The PC kernel build selects SMP and a maximum of 16 nodes. An earlier dual-window configuration had mapping failures with two CPUs.

### What was tricky to build

- The actual CPU affinity space available to a component may constrain pthread placement. A single main-thread task is still serial.

### What warrants a second pair of eyes

- Verify the ACPI CPU count and input behavior before comparing timings.

### What should be done in the future

- Measure the same fixed-page input and F8 samples for both CPU counts after the user starts the guest.

### Code review instructions

- Inspect the launch arguments in scripts/03-boot.sh, kernel-sel4-pc.mk and libc/pthread_create.cc.

### Technical details

- Run tmux -L sculpt-web attach -t web for the serial console. Closing the GTK window exits the snapshot. The symlink is local to this workstation.

## Step 12: Make two vCPUs the default and identify the original failures

The interactive and automated launcher now start with two vCPUs by default. A separately started interactive guest was already running with one CPU when checked. I left that session untouched.

### Prompt Context

**User prompt (verbatim)**

> make 2 cpus the default, we ened to handle SMP properly.
>
> when was that issue? long ago? • QEMU is stopped. The seL4 build supports SMP, and Genode’s libc can distribute threads across CPUs. An
>   earlier two-vCPU guest hit mapping errors, so I’ll keep one CPU as the default and make two easy to try.
>   I’ll check the launcher without booting another guest.

**Assistant interpretation** — Exercise SMP by default and check the history of the original mapping errors.

**Inferred user intent** — Keep multiprocessor problems visible during normal testing.

**Commit (code)** — This checkpoint changes scripts/03-boot.sh.

### What I did

- Changed the shared default and made the interactive override inherit it. Checked GENODE-003 step 6 and the two original serial logs.

### Why

- The failure concerned an older pair of QtWebEngine windows. It warrants a test on the current desktop.

### What worked

- Bash syntax passed. A stand-in executable recorded two CPUs for the default GTK and headless launches and one and four for explicit GTK overrides.

### What didn't work

- The December 17 two-CPU 8 GiB logs ended around 08:11 and 08:15 EST with mapping failures. The 6 GiB run reported illegal reads in Alpha.

### What I learned

- Both mapping errors immediately followed mapping-cache and capability exhaustion warnings for ahci-0.3.fs. CPU count alone is not a proven cause.

### What was tricky to build

- The launcher changes future invocations only. The running VM reported ACPI: 1 CPU(s) detected.

### What warrants a second pair of eyes

- Compare mapping pressure and service availability on a fresh two-CPU run before making any performance claim.

### What should be done in the future

- Repeat the controlled page and Folio restart test with identical memory and input under both CPU counts.

### Code review instructions

- Compare GENODE-003 sources/startup-and-exit.txt lines 12–16 with the launcher diff.

### Technical details

- The original trial summary was committed as ce98840 on December 17 at 08:25 EST. No guest was started or stopped during this change.

## Step 13: Time a complete SMP startup and package a control core

The console stops for tens of seconds before the application processes exist. I took a partial sample of the existing session, then launched a separate headless two-vCPU snapshot to time the full sequence.

### Prompt Context

**User prompts (verbatim)**

> so explain why all of these RDS browser alloc 4096 happen, and why this is so slow to start the browser. like this is not a usable system, and it shuld run faster. even just booting genode, tbh. There's huge pauses at the begnning on the console, etc...

> maybe we can hhave a better cnsole mechanism so that we can import all the timing and logging data easily into sqlite for example, stuff like that?

> yeah i'm not sure it's all like, v8 or chromium, certainly i would expect such a minimal system to boot in seconds not minutes.

> save all your scripts and such in the scripts/ folder of the ticket, and commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Measure the whole startup and isolate serial overhead before changing Chromium.

**Inferred user intent** — Reduce the wait for a usable desktop and make regressions measurable.

**Commit (code)** — This checkpoint includes the first capture and control packaging scripts.

### What I did

- Used tmux pipe-pane with tap.py for a partial capture. Used measure.sh from the source checkout for trace01 and a separately packaged quiet01 with identical 41-file manifests.

### Why

- Only a host clock covers the loader, kernel, core, init and application stages together. The partial sample starts at attachment and cannot provide absolute boot times.

### What worked

- The first complete traced run reported init at 51.165 s, the browser startup marker at 131.020 s and both first frames by 146.949 s.

### What didn't work

- Earlier unclocked transcripts give counts but no gap durations. trace01 overlapped the background control image build and is unsuitable as an uncontended speed comparison.

### What I learned

- A 43.613 s gap separates two range warnings from initial_untyped_pool.h. The resource probe logs successful page-rounded dataspace events in core.

### What was tricky to build

- The measurement stops on two frame markers. A 300 s watchdog permits approximately twice the observed startup, with an extra 10 s for shutdown.

### What warrants a second pair of eyes

- Review the selector-core hook and compare depot manifests before interpreting changes. Host timestamps measure line reception.

### What should be done in the future

- Repeat without concurrent packaging and import observations into SQLite.

### Code review instructions

- See scripts/10-serial/measure.sh and pack-quiet.sh, plus GENODE-006 scripts/10-ram-dataspaces/trace.patch.

### Technical details

- The quiet image SHA-256 is 1e27236b0fb53ab5163dce9ad496abf7a3891a96d191e3c7a356980933bbf862. The raw captures remain in sources/local/serial.

## Step 14: Record a common host, KVM and guest timeline in SQLite

The quiet desktop retained all 41 deployment entries. Its first frame appeared at 133.942 seconds. A separate traced boot reached it at 133.703 seconds. Coarse timestamps rule out per-allocation logging as the sole cause.

### Prompt Context

**User prompts (verbatim)**

> this is a playgroun prototype, btw. you can modify anything, hack aything, instrument anything, etc...

> are you taking enough of a holistic approach? this is i think a combination of qemu + kernel + genode + services + communication / allocation ovrehead, etc...

> yes, i also  don't know if qemu and such offer features to help with profiling OS code

**Assistant interpretation** — Join QEMU and Linux measurements with the guest's event stream.

**Inferred user intent** — Separate expensive host work from kernel or application work.

**Commit (code)** — This checkpoint adds the SQLite recorder and interactive launch integration.

### What I did

- Read /proc/PID/stat, task scheduling delay, /proc/vmstat and QMP query-stats. Tested two paused CPUs with no disk before collecting live per-vCPU counters. Imported plain and host-stamped logs.

### Why

- Concurrent observations let a long serial gap retain independent evidence.

### What worked

- SQLite 3.45.1 handled window queries. Three automated cases checked a timestamped gap, unclocked records, invalid attribution and live recording. A two-CPU memfd trial reached init at 12.462 s and Web at 86.177 s.

### What didn't work

- The first preallocation sample blocked the sampler until the QMP greeting arrived. The revised code polls for readable data. A one-CPU trial and the preallocation trial both encountered mapping errors. A shell wrapper being edited during execution emitted a parse error after both trace02 markers. The timestamps and first frames preceded this error.

### What I learned

- The 43.6-second early pause also occurred with the trace disabled. Initial Linux system time and KVM page-fault counters warranted a VM memory backend experiment.

### What was tricky to build

- Use the same monotonic epoch for serial and host. Kernel guest times are already included in aggregate user ticks. Summed runqueue delay is across threads and can fall when threads exit.

### What warrants a second pair of eyes

- Check host-wide compaction activity against per-process counters. Preallocation can shift delay to before the first line.

### What should be done in the future

- Continue design and interactive inspection under GENODE-013. Repeat the backend comparison.

### Code review instructions

- Run python3 -B test_serial.py and sqlite3 -readonly DATABASE < inspect.sql in scripts/10-serial. The interactive launcher keeps the display and runs profile.py under tmux.

### Technical details

- New SQLite databases live in sources/local/serial. The GUI launch publishes latest.db. The original trace image is selected with --trace.
