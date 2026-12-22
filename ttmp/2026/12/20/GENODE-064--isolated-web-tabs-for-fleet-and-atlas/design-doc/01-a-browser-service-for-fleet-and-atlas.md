---
Title: A browser service for Fleet and Atlas
Ticket: GENODE-064
Status: complete
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/experiments/split_browser/generate.py
      Note: Native GN source overlay
    - Path: repo://genode/repos/gems/experiments/web_browser/gn/browser.cc
      Note: Content observer
    - Path: repo://genode/repos/gems/experiments/workspace/studio/fleet/policy.js
      Note: Fleet admission and routes
    - Path: repo://ttmp/2026/12/20/GENODE-064--isolated-web-tabs-for-fleet-and-atlas/scripts/01-engine.sh
      Note: Compiler verification and source build
ExternalSources: []
Summary: Architecture, implementation sequence and guest acceptance trials for isolated browser tabs.
LastUpdated: 2026-12-20T22:37:56.045692061-05:00
WhatFor: Teach the Fleet and Chromium integration
WhenToUse: Read before changing tab lifecycle, network access, policy or web storage.
---

# A browser service for Fleet and Atlas

## 1. What we are building

Imagine sitting down at the current Sculpt desktop. Open a web tab with the same controls that open a local application. Enter an HTTPS address. The window should display a live page, accept clicks and follow links. The address and navigation buttons belong to the local desktop. Opening another tab should start another independently managed client. Closing one must leave work in the other intact. The three public workloads for this project are Amazon, YouTube and The New York Times.

The first question to ask about any implementation is which process owns the pixels, which owns the address the user sees and which has access to a network interface. In a browser these choices determine how much authority a web document receives. In Genode we can read much of the answer from the component graph. We must also inspect Chromium's runtime policy. The graph cannot describe the difference between two documents executing inside the same renderer.

### Supported domain

The implementation target is the x86-64 PC Fleet image on Sculpt base-hw under QEMU/KVM. This guide assumes the prepared Genode checkout, the pinned cproc Chromium sources and the current local Fleet packages. The user is testing public HTTP and HTTPS pages and a controlled local test origin with synthetic data. The desktop and package manager are trusted. All website data, including titles and redirects, is untrusted.

The first isolation experiment uses two simultaneous tab slots. Two are the minimum needed to demonstrate noninterference between live tabs. Exercise the third site by reusing a closed slot. Increase concurrency only after measuring charges and reassessing the resource graph. The initial browser model uses private sessions. A persistent profile requires separate verification of the file provider, database operations, shutdown and cold boot. Do not enter personal credentials in this trial.

The deliverable includes a desktop integration, repeatable guest tests and a compatibility record. A site that denies an automated visit, requires a subscription or cannot play video still produces a useful result if we identify the exact observable boundary. There is no acceptance criterion based on a guessed response time or a single successful HTTP status.

### What to read first

All paths starting at `repos/` and `tool/` are relative to the Genode repository. The research repository pins it at `genode`. In the lab the active checkout is `/home/manuel/code/others/sculpt-lab/source`. Short paths like `web_browser/gn/browser.cc` in this guide start at `repos/gems/experiments/`. The control revision is `f74d0f7`. The ticket contains the design, diary, scripts and evidence. Large rebuildable files belong in its ignored `sources/local` directory.

- Read GENODE-009 and GENODE-010 for the browser without Qt, its input handling and the initial website trials.
- Read GENODE-011, particularly `sources/split-public.txt` and the last part of its implementation diary. There is an actual two-domain guest trace even though several project tasks were still open.
- Read GENODE-019 for view association, GENODE-060 for Tiles, and GENODE-063 sections 10–12 for the working Fleet image, the separate ROM budget and methods of reading guest measurements.

## 2. Three related programs

**Blink** owns the document model, style, layout and many web APIs. **V8** executes JavaScript and manages an isolate's JavaScript heap. **Chromium Content** coordinates web navigation and documents, frame lifetimes, storage and browser-side decisions. The browser's chrome is the visible UI around a page. We can implement that UI in our local desktop while continuing to use Content.

The current Fleet app path in `blink/renderer/document.cc` creates a nonordinary Blink page. It uses an empty URL, creates a local frame and installs the supplied HTML synchronously. `AppFrameClient::DidCreateScriptContext` installs `genode` in the main world. A trusted script can request a local operation or publish a layout update. Rendering arbitrary Internet HTML in that context would assign it a local app's authority. Keep remote content out of this document.

The original web browser in `web_browser/gn/browser.cc` uses `HeadlessBrowser` to create a browser context and web contents. It observes the underlying `content::WebContents`, uses the Chromium input and compositor paths and hands pixels to Genode. Its browser entry point explicitly selects `--single-process` and `--no-sandbox`. In the working lab depot I found a 194 MiB executable whose digest begins `93c35af1`. That same digest appears in `desk-hw.img.sha256`. Selecting it by filename would make a split-process test invalid.

The separate experiment in `split_browser/` reuses browser source but supplies another program entry point and a native transport. A private GN source overlay applies the platform, Mojo and renderer-launch changes. Each end has a Genode protection domain. A protection domain has an address space and accounts for RAM and capabilities. A capability authorizes access to a particular object. An executable on disk can be identical for the two roles while the objects reachable from each role differ.

```text
Local desktop                    Public website
-----------------                ---------------------
HTML and JS in Atlas             HTML and JS from HTTPS
     |                                  |
trusted local Blink              Blink in renderer PD
     |                                  |
desktop request                  Chromium Mojo messages
     |                                  |
Fleet manager <--- tab status --- browser PD
     |                                  |
nested init configuration         network, Gui, clock
     |
start or remove both members
```

The rendering client has to be a complete browser embedder. The simplest alternative is a JavaScript HTTP client that fetches a string and passes it to the existing local document. That would leave URL resolution, frame navigation, subresource requests, cookie selection and cross-origin decisions outside their normal infrastructure. The engineering cost of a correct replacement is much higher than keeping Content.

## 3. Select the isolation boundary

### What a tab means here

A tab is a logical desktop item with a stable local identity and one generation of running components. Its browser process owns one top-level WebContents. Its renderer executes remote code. Give each live tab a separate browser and renderer. The browser is heavier than a shared browser process, but the existing Genode transport connects one browser to one renderer. Two independent copies preserve the tested relationship without adding a second launch protocol or sharing process-global state.

```text
Fleet manager (trusted)
    |  generates runtime graph
    v
Fleet init
    |
    +-- A browser -- Transport A -- A renderer
    |      | Gui, Nic, Report
    |
    +-- B browser -- Transport B -- B renderer
    |      | Gui, Nic, Report
    |
    +-- existing workers and local views
```

The native launch code assigns logical process numbers 1 and 2 to the endpoints. These are meaningful inside a pair. They repeat across pairs. Identify a process by its Genode child path and lifetime as well as by its logical number. Four log records containing the same number do not establish four independent address spaces.

### What this protects and where it stops

- The browser gets a network session and a GUI session. It forwards input to Content and presents page pixels. The renderer gets a private transport connection and the named assets and platform services it requires. It receives no direct NIC, desktop control, record database or window management route.
- Give each renderer an explicit connection to its own browser's transport provider. Use a closed set of ROM labels for the browser binaries and data files. The generic Fleet parent ROM route would expose files unrelated to a web renderer.
- A renderer needs no `window.genode` object. Local JavaScript sees only a narrow control interface and display metadata. Do not transport HTML, credentials, cookie values or a JavaScript evaluation facility to the shell.
- A separate Genode PD is useful process separation. The existing port disables Chromium's conventional process sandbox and limits the renderer topology. Its patches specify one renderer and disable Site Isolation trials. Browser-enforced origin checks and process isolation are different protections. The experiment cannot claim desktop Chrome security or site-per-process isolation inside a tab.
- A site can embed frames from several other sites. A full port must support more than one live RenderProcessHost, process swaps during navigation and out-of-process iframes. Replacing a switch does not implement those features. Review the [Chromium process model](https://chromium.googlesource.com/chromium/src/+/main/docs/process_model_and_site_isolation.md) before extending the transport.

The simplest cheaper option would be multiple WebContents in the old single process. A renderer crash there can remove the browser and all tabs. The earlier dedicated process-pair proof is the better starting point for this question.

### Resource accounting

Start from the measured small-pair recipe in `split_browser/pack.py` and GENODE-011. Its two children request 1,024 MiB and 5,000 capabilities each. Its nested init cost an additional 4 MiB and 100 capabilities. These are budgets. A report's `used` field is the amount charged at an observation point. The guest's QEMU allocation and the browser's virtual address reservations answer different questions.

A Fleet parent sized for six local windows already has a 5 GiB and 22,528-capability policy. Adding two pairs costs another 4 GiB and 20,000 capabilities in assigned budgets before any supervisor overhead. Count the Web pair on the same path that rejects an oversized graph. If the parent budget changes, update both the package and admission policy. The shared ROM cache is a separate child of Sculpt. GENODE-063 found that its initial configuration was restored during storage selection. Size its initial assignment using the actual additional shared program and PAK sizes or observed requests, and check the serial warnings. Never multiply one shared executable by the number of tabs when reporting RAM.

## 4. Follow a navigation

An address entered by a user is a requested destination. It can be malformed, may be redirected and can fail certificate validation. The committed location belongs to the current primary main frame. Treat these values as different fields.

```text
1  Atlas         -> manager       open a private tab
2  manager       -> init          start browser and renderer
3  renderer      -> browser       accept Content invitation
4  Atlas         -> manager       navigate to URL
5  browser       -> Content       request navigation
6  Content       -> network       resolve, connect, TLS, HTTP
7  browser       -> renderer      commit document
8  renderer      -> compositor    layout and paint
9  browser       -> Gui           present changed pixels
10 browser       -> Atlas         update committed location
```

The final two observations can arrive in either order. A page can commit well before a frame is visible. Retain independent evidence for both.

### API boundaries

The current browser launches from `Browser::Start`, receives input through `Browser_view::drain_input` and produces rows through `Browser_view::present`. `Browser::DidFinishNavigation` already rejects non-primary events for the address display. Follow `GetController()` for history and reload actions. Keep URL validation in the browser using Chromium's `GURL`. Limit user-entered destinations to HTTP and HTTPS with a host and no embedded credentials. Preserve path and query during navigation. Exclude queries, fragments and user information from diagnostics.

Use a browser-specific subset of the existing Fleet control channel. Atlas already requests `op: desktop` from the manager. The upstream identity of that session is assigned by the graph. An app-supplied field claiming to be the shell cannot substitute for the session label. Only the trusted shell or the existing lab operator may start and stop browser pairs. The browser's own connection may report state and collect commands for that pair. The renderer has no connection to this interface.

The following is a logical interface. The implementation can carry the messages in Fleet's existing JSON and Report transport. The names below denote responsibilities.

```text
open(slot, requestedURL) -> generation
navigate(slot, generation, requestedURL)
back(slot, generation)
forward(slot, generation)
reload(slot, generation)
close(slot, generation)

state(slot, generation) ->
  committedOrigin, displayURL, loading, canBack,
  canForward, error, visibleFrame
```

Make the connection determine the sending slot. Validate the generation at both ends before applying queued actions. Reserve component names so a downloaded package cannot impersonate a browser. Keep a pending edit in the local HTML input until the browser acknowledges it or navigation changes. The browser must be the source for the committed origin. Display the actual scheme and host separately from any untrusted page title. A title is text. It must never be concatenated into HTML, a configuration node or a routing label.

```text
on trusted open(slot, requested):
    validate requested destination
    make candidate graph with both endpoints
    check routes and combined budget
    publish candidate configuration
    remember requested destination for the new generation

on browser status(session, generation, update):
    derive slot from the authenticated session label
    discard an obsolete generation
    store only display fields from the update
    deliver the next pending action for this slot

on top level commit:
    read final location and error from Content
    refresh address and history controls
    reset the frame observation for this document

on close(slot):
    remove both children from the graph
    retire the session and clear pending UI state
```

The native bridge should have bounded messages. `services/include/channel.h` already implements a 64 KiB session dataspace with one outstanding request and a signal for the response. Use it or a narrower route rather than introducing an unbounded event log. Queue operations deliberately so a delayed status cannot navigate a replacement tab or turn a back operation into a reload.

## 5. Keep website pixels separate from desktop controls

The shell uses a trusted HTML document containing the application selector and window decorations. `blink/src/app/blink_window/atlas.cc` receives the window list. `application` recognizes trusted labels. `Desktop::mount` associates the view with a GUI identifier, and the scene code applies geometry, stacking and focus. No DOM node from the remote document has access to the shell's tree.

The straightforward visual design is a compact local browser strip with buttons for back, forward and reload, an editable address, a visible state, and a close action for the selected tab. Preserve the shell's switch between Atlas and Tiles. The local document should only allocate space for the controls. The remaining rectangle holds a real GUI view. If the browser has a fixed native viewport, avoid stretching its pixels or sending input with an incorrect offset. Test the right and bottom edges and the first clickable row.

The old browser paints a native toolbar above the content. `web_browser/gn/toolbar.h` reserves 60 pixels and the input code offsets mouse coordinates. Moving that toolbar to HTML requires updating four paths together.

1. The headless WebContents bounds determine the browser layout viewport.
2. The GUI dataspace and presentation path must position the first content row correctly.
3. Event conversion must use the same origin and device scale.
4. The shell must keep the trusted controls visible when focus moves to the page.

A useful intermediate build keeps the existing native address bar while validating the two process roles, then moves controls into the shell. Keep one final path for a given control. Never infer an authenticated origin from the page's pixels. The user must be able to tell a page-drawn address from the real browser control.

The TypeScript entry points are `desktop_shell/ui/main.tsx` and `desktop_shell/ui/tiles/main.tsx`. Their common switch is `desktop_shell/ui/switch/switch.js`. The shell and its browser commands can follow the existing port and snapshot mechanism. A native surface remains valid only while its corresponding registry entry is live. Atlas must discard it on removal and use the next registry serial after replacement.

### How the Fleet build resizes a live tab

In the source build, `web-controls.tsx` owns the address input. The browser receives an epoch in its config. A nonzero epoch selects the shell control connection and sets the native toolbar height to zero. The upper and lower toolbars in the archived baseline are an intermediate state. The older executable understands only the lower one.

The page must be able to relayout. Cropping the original buffer hides content, while scaling a bitmap leaves CSS media queries at the original width. Use the existing window-manager request and resize the live WebContents. Each measurement below refers to a page body after subtracting the trusted header.

```text
Tiles.fit or Atlas grip → resize_request → Gui::Connection::window
                                                │
                               entrypoint stores requested area
                                                │
                                  browser UI thread drains input
                                                │
                    ┌───────────────────────────┴───────────────────┐
                    ↓                                               ↓
            remap framebuffer                         SetBounds on WebContents
            set GUI view area                        resize widget and repaint
                    ↑                                               │
                    └────────── full content rectangle ← Viz ───────┘
```

The WM signal arrives on the Genode entrypoint. It stores a size, and the Chromium UI thread consumes it on the next input poll. This keeps buffer replacement and presentation on the same thread. In the private `split_browser/patches` overrides, `Browser::Input` advances the capture generation, drops the previous consumer and calls `HeadlessWebContentsImpl::SetBounds`. In this Chromium checkout, `headless_browser_impl_aura.cc` updates both the native view and `RenderWidgetHostView::SetSize`. A new consumer subscribes to the live page. No navigation occurs.

A size check must use the right rectangle. The first capture after a shrink had a coded size of 632 × 1023, but the visible content was only 632 × 679. `DevToolsVideoConsumer::OnFrameCaptured` sets the visible rectangle from the content rectangle. The two rectangles differ while the previous page layout is fitted into the requested size. Treating the first short rectangle as a permanent error lost the subsequent valid frame. The fix ignores it while waiting for the first full rectangle. The mapping, format, stride and bounds checks still apply before copying pixels.

Run `41-viewport.py` after `28-accept.py` in the same guest. It compares the requested dimensions, a presented frame and a page callback containing `innerWidth`, `innerHeight` and the computed number of CSS grid columns. The first tab stayed in components 9 and 10 through 952 × 1023, 632 × 1023, 952 × 1023, 1918 × 1031 and 960 × 640. The fixture recorded exactly one request for the initial document. See [measured transitions](../sources/second-source.txt) and [the paired one-column result](../sources/screens/narrow.png).

## 6. Cookies, web storage and cross-origin requests

### Where state lives

A BrowserContext is the boundary for a browsing profile. A StoragePartition supplies browser-side services such as cookies, DOM storage and IndexedDB. A storage key may reflect both the origin and the top-level site. Chromium already carries the frame and request context needed to make these decisions. See the [StoragePartition API](https://chromium.googlesource.com/chromium/src/+/main/content/public/browser/storage_partition.h).

There are three distinct product behaviors to consider.

- A private session should remember a test value across a reload within the same running tab. After closing the whole pair it should start clean. The original embedder calls `SetIncognitoMode(true)` and sets the data directory to `/tmp/browser`. Its VFS uses a RAM filesystem.
- An isolated persistent profile needs a private writable subtree in the browser PD, an ordinary context, stable storage for the Chromium backend, correct locking and synchronization, and a clean close. Persistence must be demonstrated by opening the same profile after the entire guest has stopped. A different run on an empty disposable disk cannot demonstrate persistence.
- Ordinary tabs of a shared profile should use one browser owner with multiple WebContents and storage partitions managed by that owner. This is different from the isolated-pair model. Do not point two independent Chromium processes at the same writable user-data directory. A shared profile needs a launch service that can connect multiple renderers to a common browser.

Begin with explicit private sessions for public compatibility trials. Test the second mode with a dedicated file route if the port supports it. Use the existing Sculpt file service and a confined provider for each named profile. Do not route the desktop's entire writable volume. On the Genode side examine the operations that the actual storage backend performs on the mounted filesystem. If the backend cannot establish the database it needs, record the failing operation and leave persistence unqualified. Saving selected strings in the desktop's SQLite database does not reproduce cookie semantics. Keep the current desktop store for local application data.

### What a controlled test must prove

Serve a small page on two distinct lab origins reachable through QEMU user networking. A different port produces a different origin even on the same host. Cookies may be shared across ports on a given host, so that difference is useful for CORS but insufficient for a cookie-isolation test. Use the same origin in each fresh tab when checking independent profiles. Use disposable test values and restrict the fixture to synthetic state. Evaluate results inside the guest. Log pass and fail indicators only.

1. In A, set a non-sensitive test cookie, a localStorage entry and a sessionStorage entry. Read them after a full reload. Try an IndexedDB write and a subsequent read as a separate operation.
2. In B, open that same origin before it writes any state. Verify that A's test values are absent. Exercise both tabs while they are live.
3. Ask A to read a response from a second origin. One resource explicitly permits the requesting origin. A second resource sends no CORS opt-in. The first read should expose its test value and the second should be rejected by the browser. A successful network transaction is compatible with a rejected JavaScript read.
4. Follow a redirect and compare the final browser origin and the visible content. A failed navigation must not relabel old content as newly authenticated.
5. Close and recreate one private tab. Check the new generation, empty private state and the continuity of the other tab. If a persistent profile is available, repeat the reload and cold-boot tests separately for that profile.
6. Check the absence of the local desktop bridge in remote documents. Inspect the exact nested init routes and record browser versus renderer startup. A JavaScript property test cannot prove capability confinement by itself.

The normal Content network stack should retain CORS, same-origin checks, TLS certificate validation and cookie policy. The test harness must not add an insecure certificate exception, inject site scripts, disable web security or rewrite responses from the three public sites. Popups, media capture, file downloads and permission grants require explicit desktop handling. Retain the current restriction on unsolicited WebContents while those decisions are absent. A blocked popup may also break a legitimate login flow and belongs in the compatibility record.

## 7. Build the integrated system

### Prepare an independent checkout

Keep the known-good GENODE-063 disk unchanged. Record its digest and create a worktree from the pinned revision. Provide the Genode 25.05 x86 SDK, host virtual environment, matching source archives, generated WebUI prerequisites and local Chromium source supplements. Use a private application depot. The existing Blink and service binaries in the main build tree may predate the measured desktop. Either rebuild them with `tool/stage-fleet` or recover the exact verified package contents from the retained disk and compare hashes. Record the choice for each program.

The lab has a second build machine called uu. The GENODE-063 scripts verify a host object and a Genode target object before distributing compiler calls. Retain those checks. A successful local probe cannot establish that a remote compiler selected the same ABI. Use a single Ninja writer per output tree and keep local preprocessing within the five-core target used for the previous desktop.

### Generate, compile and link the browser

Read these files in order.

- `blink/configure.py` prepares the source overlay, toolchain and base GN arguments. Enabling the browser supplies the Content source dependencies. The `--desktop` policy contains memory experiments for the local renderer. The public browser is a separate build.
- `web_browser/prepare.py` contributes the browser ports and `web_browser/gn/BUILD.gn` lists Content and headless dependencies.
- `split_browser/generate.py` applies the Genode transport patch series to the private tree and generates a browser-rooted GN graph. `split_browser/gn/native.gn` separates native entry, transport and window objects. Check the root, compiler flags and object membership before trusting a link.
- `mojo_transport/` supplies the channel and shared-region mechanisms. `mojo_renderer/` supplies the launch path. Inspect `split_browser/driver/` for the changes to capability transfer and lifetimes that the larger workload needs.
- `split_browser/src/app/web_browser/target.mk` describes the earlier final link. The older `build.py` assumes earlier component objects. A fresh link needs the new GN archive and the direct entry object from the same build directory. A thin archive contains references to object files. Cleaning those files before the final link destroys that input.

From a prepared checkout, the existing graph preparation starts with these commands.

```bash
x=repos/gems/experiments
build/venv/bin/python3 "$x/blink/configure.py" --browser
build/venv/bin/python3 "$x/split_browser/generate.py" --sparse-pool
python3 -B "$x/split_browser/proof.py" --graph
```

These commands generate and inspect the graph. A successful graph alone says nothing about a runnable binary. Build the browser target, entry object, both headless resource packs and the matching ICU file. Validate the final dynamic dependency list with `readelf -Wd`. The split path uses Genode shared-region code. Check for the absence of a Qt runtime dependency and of a stale single-process program. Hash the actual on-disk program and assets at the end.

### Integrate a pair into the desktop

The old `split_browser/pack.py` code is useful for its service list and role-specific VFS. Its private disk replacement procedure belongs to the earlier experiment. A normal lab image should come from the package and image tools. Use the standard application depot, generate the needed runtime ROM declarations and let `tool/pack-sculpt-image` assemble and read back the result.

Extend the existing Fleet management code at the smallest point where a new graph can be admitted. `workspace/studio/fleet/policy.js` constructs the child and service routes. `manager.js` owns the catalog and trusts `shell -> desktop` on the administrative path. `stage.py` packages the generated code, ROM files and runtime budgets. Existing applications must retain their routes. A browser tab is a native role selected by this trusted code. Arbitrary app manifests cannot select a binary or request browser capabilities.

Give the browser a GUI label that the shell can identify exactly. Give the renderer an explicit Transport route with its partner as destination. Restrict named ROM requests to actual dependencies. Use the platform libc for the Chromium browser where its port requires it. Fleet's specialized local-view libc assumes a fixed immutable font tree and non-forking local app behavior. Do not redirect a browser to it on the basis of a similar binary name.

```text
Graph check for each live slot
    browser binary is the split executable
    renderer binary is the same executable
    role configurations differ
    only browser has network and presentation
    only this renderer reaches this browser transport
    no generic access to unrelated parent ROMs
    names and budgets come from trusted policy
    removing the slot removes both endpoints
```

Update the profile-aware checks in `tool/check-sculpt-image`. A browser may need NSS while the local Blink window must still reject the stale NSS-dependent link found during GENODE-063. Preserve both checks. The desktop renderer and browser may use identically named files of different revisions. Compare the data digests and use per-client ROM labels where they differ.

## 8. Test the public websites

### Define success before running a guest

For each visit record the requested public URL, the committed main-frame origin, the HTTP response if available, the first visible screen, an interaction and the most advanced successful state. A page can return a successful status and still display an unsupported-browser message. A dynamic site may paint a skeleton before script execution populates it. Capture the intermediate frame as evidence only when it clarifies the failure.

**Amazon.** Open `https://www.amazon.com/`. Inspect the header, search control and populated product images. Search for a simple public term such as books. Attempt to open a product detail page and verify a changed main document or URL and its visible text. Stop at a challenge or sign-in requirement. Do not add items or initiate a transaction.

**YouTube.** Open `https://www.youtube.com/`. Distinguish successful shell load, thumbnail and script population, public search, watch-page navigation, and playback. For a public video, look for advancing media time and visibly changing video frames. Check audio independently. Compositor updates, a static poster or a loading animation do not establish playback. Document the built media capabilities, audio route and any explicit browser or codec message before assigning a cause.

**The New York Times.** Open `https://www.nytimes.com/`. Check the front page for visible headlines, images, scrolling and a working article link. Record what is visibly readable on the destination. Consent, subscription, login and rate-limit decisions are website outcomes. Leave access restrictions in place. Distinguish them from renderer exit, blank layout or network failure.

### Run in stages

1. Boot one pair in a disposable guest. Confirm two labelled endpoints, a network lease, a successful navigation and a visibly responsive frame. Keep serial data in the ticket's ignored area.
2. Repeat the controlled storage and CORS tests with two pairs. Observe each child's RAM and capabilities from the actual child report. Show the independent application set before and after closing a tab.
3. Exercise all three public sites. Use typed input or the same trusted navigation API as the desktop, with QEMU monitor screenshots. Preserve the tested revision and display geometry. Keep a record of any retry and any site-specific interstitial.
4. Check the concurrent local desktop, including Tasks, and switch the shell presentation while the browser is open. Repeat a page interaction after the switch. Record any clipping or input-offset issue.
5. Close guests, verify the retained launcher and image chain, remove scratch disks and compiler products and report the recovered space. Keep the source, compact evidence, scripts and diary under version control.

The public test method is deliberately observational. A host Chromium comparison can help explain page variation. It cannot substitute for a successful guest visit. Compare the same action and viewport, and expect advertisements, consent decisions and article ordering to vary.

### Reading failures

- No visible client despite running children suggests checking the window label, registration and mount before changing Chromium.
- A browser endpoint without an accepted renderer invitation suggests checking the explicit Transport service, startup order, logical process identities and the generated build.
- A document commit without pixels suggests checking compositor frame delivery and data grants. A repaint without input response suggests checking focus and coordinate conversion.
- A TLS failure requires a guest clock, resolver, trust store and certificate investigation. Keep certificate checks enabled.
- If a public page goes blank, compare component exits, RAM, capability usage, outstanding grants and the last navigation record. Avoid attributing a crash to a site's JavaScript without evidence.

## 9. Review and follow-up

The implementation diary should let a second developer reproduce the result from the repository, recognize exactly which programs were built or reused, locate the failed runs and distinguish process isolation from ordinary browser policy. Use `scripts/` for the commands, `sources/` for selected evidence and `sources/local/` for large intermediate files. Keep observations and measured limitations in the ticket even when a particular experiment fails.

### Later

- A shared-profile browser needs a trusted many-renderer launch and lifetime service. Reuse the current transport only after making its endpoint ownership explicit for every renderer.
- Full Chromium Site Isolation requires process swaps and isolated frames within tabs. Revisit the [Site Isolation design](https://www.chromium.org/Home/chromium-security/site-isolation/) when that machinery exists.
- DRM, protected media and subscriber-only page content are outside this public compatibility test.
- A production security review needs a current supported upstream engine, review of exposed services and platform policies, and an independent qualification effort.
