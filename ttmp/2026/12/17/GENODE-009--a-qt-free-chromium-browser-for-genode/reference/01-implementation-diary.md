---
Title: Implementation diary
Ticket: GENODE-009
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/web_browser/gn/BUILD.gn
      Note: Content and Headless static link target
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/web_browser/gn/browser.cc
      Note: Content main delegate, navigation, events and asynchronous surface readback
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/web_browser/gn/toolbar.cc
      Note: Trusted address controls and history navigation
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/web_browser/pkg/runtime
      Note: Required services and ROM modules
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/web_browser/prepare.py
      Note: Pinned source restoration and private overlay
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/web_browser/raw/web_browser.config
      Note: RAM profile, shared memory and network VFS
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/web_browser/src/app/web_browser/main.cc
      Note: Guest GUI session and framebuffer transfer
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/web_browser/stage
      Note: Validate the Genode loader and deploy the program and Headless packs
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/sculpt/deploy/web_browser
      Note: Standalone GUI, clock and NIC routes for the browser component
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/sculpt/web-browser-pc.sculpt
      Note: PC preset for the standalone browser
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/01-browser-syntax.py
      Note: GN target compiler probe
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/02-browser-start-host.py
      Note: Offline host-only start document test
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/03-browser-package.py
      Note: Runtime HID and dynamic dependency checks
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/04-headless-objects.py
      Note: Compare stock and custom Headless object closures
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/05-check-deploy.sh
      Note: Check the browser-to-Sculpt routing
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/06-diagnostic/run.sh
      Note: Reproduce a private browser from the captured ABI
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/07-check-browser.py
      Note: Check ordered Content navigations and frame generations
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/08-local-origin/README.txt
      Note: Guest and host test procedure
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/08-local-origin/check.py
      Note: Host Chrome checks with a fresh profile and network interruption
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/08-local-origin/fixture.py
      Note: Loopback-only public fixture for form POST, redirect and temporary state
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/browser-early.txt
      Note: Private diagnostic object and resource inventory
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/browser-graph.txt
      Note: First full GN inventory and effective flags
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/browser-object-comparison.txt
      Note: GN input comparison
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/deployment-checks.txt
      Note: Resolved network, clock and GUI path
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/fixture-host-checks.txt
      Note: Host fixture output and screenshot hashes
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/fixture-host.png
      Note: Host preview of the signed-out fixture
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/fixture-signed-in-host.png
      Note: Host preview of the synthetic signed-in fixture
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/start-host.png
      Note: Host layout at 960 by 580, no guest execution claim
ExternalSources: []
Summary: Investigation, implementation and validation history.
LastUpdated: 2026-12-17T13:55:33.619903621-05:00
WhatFor: Produce a complete Qt-free Content graph and source provenance
WhenToUse: When investigating a change or repeating an experiment.
---

# Implementation diary

Follow the [project request and initial evidence](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content) and [milestone design](../design-doc/01-content-embedding-and-browser-isolation.md). The ticket records implementation outcomes separately from the proposed design.

## Step 1: Determine which Chromium code can be shared

I compared the existing Sculpt browser build with the non-Qt GN graph. Chromium's Content API provides navigation, frames and the network service. Blink alone exposes the renderer. A browser needs both the renderer and the browser process implementation. I chose Headless because it supplies a concrete Content main delegate, browser context and window tree in the local source distribution.

### Prompt Context

**User prompt (verbatim)** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Additional user prompt (verbatim)** — “can we showcase something substantial in terms of web browsing, like say, amazon.com working well with login and all”

**Assistant interpretation** — Implement the independent Qt-free browser, establish which parts are isolated and retain evidence before considering the later account milestone.

**Inferred user intent** — Demonstrate a real browser alongside graphical JavaScript services without exposing privileged local bindings to arbitrary web pages.

**Commit (code)** — Source baseline `e0f1fc43202885fb2348217676490a0f2725f8fd`, roadmap and sub-ticket design `0583825`.

### What I did

- Examined `content/public/browser/web_contents.h`, `browser_context.h`, `content/browser/storage_partition_impl.h`, `gen/ui/ozone/constructor_list.cc` and the old QtWebEngine link lists. Checked the shared memory VFS implementation against its dynamic dependencies.
- Counted named inputs in `build/blink-core-audit/out`. Ran `ninja -t inputs headless_lib` and traversed the existing Ninja files in memory to compare the closure of `content:content` and Blink core. The two methods agreed on the 30,449 Headless source paths. No compile was performed during this inventory.
- Checked the actual Chromium revision in `CHROMIUM_VERSION` and its `DEPS` pin for libphonenumber against the [published Chromium 122 manifest](https://chromium.googlesource.com/chromium/src/+/refs/tags/122.0.6261.171/DEPS).

### Why

- Removing the 163 Qt entry objects would retain incompatible object layouts. In particular, two color chooser virtual methods are inserted by `TOOLKIT_QT` and the browser context adds a dictionary method. Headless and Content must compile against the same headers with both Qt-specific conditionals disabled. The prior Genode port remains useful for its platform changes, compiler setup and VFS components.
- Writing a complete Content client would avoid part of the dependency graph. It would duplicate the available Headless implementation of browser contexts, network requests, page creation and the Aura platform.

### What worked

| Existing non-Qt target | Named tree inputs | Absent files |
| --- | ---: | ---: |
| Blink core | 19,704 | 0 |
| Content | 28,870 | 44 |
| Headless library | 30,449 | 301 |

- The 301 missing inputs included 233 sync, 23 translation, 22 invalidation, 21 libphonenumber, one omnibox and one policy generator source.
- `readelf -d depot/cproc/bin/x86_64/vfs_qtwebengine_shm/*/vfs_qtwebengine_shm.lib.so` showed no Qt dependency. The implementation uses Genode RAM dataspaces and VFS handles. Its sharing scope is threads in one process.

### What didn't work

- `curl -q -fsSI --max-time 10 'https://raw.githubusercontent.com/chromium/chromium/122.0.6261.171/components/policy/resources/policy_templates.py'` reported `curl: (6) Could not resolve host: raw.githubusercontent.com` in the workspace sandbox. The approved network probe returned HTTP 200 for the raw source and Gitiles archives.
- `tmux list-sessions` reported `error connecting to /tmp/tmux-1000/default (Operation not permitted)`. An approved invocation reached tmux. Subsequent build work uses the project socket `tmux -L sculpt-lab`.

### What I learned

- The Chromium build logic treats FreeBSD as Linux for several GN dependency choices. The C++ configuration also defines BSD and Genode flags. Checking the generated build flags established `USE_NSS_CERTS=true` and `CHROME_ROOT_STORE_ONLY=true`.
- Genode libc defaults the resolver path to the socket directory plus `/nameserver`. The existing lwIP VFS supplies that file. Chromium's patched resolver falls back to the system task when no internal DNS configuration can be obtained.
- `--single-process` selects both the in-process network service and the in-process renderer. The legacy browser deployment supplies no evidence of renderer isolation.

### What was tricky to build

- The target already has a `headless_use_policy` flag, but `headless/BUILD.gn` also depends unconditionally on policy code. Several more paths transitively require policy and invalidation. Removing individual edges would risk leaving unresolved public APIs. I selected restoration of the matching source files.

### What warrants a second pair of eyes

- Check the boundary between the independent Genode browser component and Chromium's own renderer. A component boundary around the whole browser does not separate the renderer from the browser's network and profile authority.

### What should be done in the future

- Restore omitted files, measure the resulting graph, then qualify browser startup, rendering, input and isolation separately. Account experiments belong in GENODE-010 after qualification.

### Code review instructions

- Read `headless/app/headless_shell.cc` around `HeadlessBrowserMain` and `OnBrowserStart`. Follow `content/browser/browser_main_loop.cc` and `content/browser/network/network_service_util_internal.cc` for the single-process decisions.

### Technical details

- `headless/lib/browser/headless_browser_context_impl.cc` uses `DIR_EXE` when no user data path is provided, even in an ephemeral context. Supply a dedicated RAM directory and specify the assets location explicitly. The guest has no normal FreeBSD executable path sysctl.


## Step 2: Reconstruct the missing source closure without changing the shared depot

I added a source preparation script and a small GN target. The same source files support a private dependency probe and the shared Chromium graph. Existing port files retain precedence. The dry run now reaches the final archive with no missing named input. This is a dependency result. Compilation and guest execution remain separate tests.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the linked project request.

**Assistant interpretation** — Complete the Qt-free browser graph without compiling the controller twice or changing the source archive used by the prior browser.

**Inferred user intent** — Obtain one reproducible Chromium port suitable for both kinds of graphical process.

**Commit (code)** — `05a616337fe4047b52d2cadd2e1876a3623eb1fe`, browser sources and entry point.

### What I did

- Fetched the five missing Chromium components from `https://chromium.googlesource.com/chromium/src/+archive/refs/tags/122.0.6261.171/components/<path>.tar.gz` and libphonenumber from revision `140dfeb81b753388e8a672900fb7a971e9a0d362`. For libphonenumber I selected its C++ sources, two protocol files and license.
- Implemented `browser_links(source, work)` in `repos/gems/experiments/web_browser/prepare.py`. It verifies a sorted hash over member names and file contents, never extracts through tar path traversal, checks the uncompressed input count in bytes, and adds links only for omitted files. It exposes the embedder at `//genode_browser`.
- Defined a GN `complete_static_lib` linked from the Genode target. The archive depends on `//headless:headless_shell_lib`, which also supplies the non-component build's utility client. The browser program supplies its own startup callback. It does not start a remote debugging service.
- Captured reproducible settings in [browser-graph.txt](../sources/browser-graph.txt). The raw streams in `sources/web-pins.log` and `sources/web-graph.log` are local and ignored by the ticket.

### Why

- The simple option of pinning the compressed tarball failed the repeatability test. Gitiles sets dates on entries when it produces each response. Two copies of the same invalidation archive had different gzip SHA-256 digests beginning `7b8718f1` and `e3d2fc1c`. Both contained 68 regular files with the same verified digest `4beca51a48be3581753edcb4f055cb1da758c861a42633170de172baded3cc98`.
- A single shared GN graph lets both clients use compatible V8 snapshots, generated types and C++ object layouts. The temporary overlay exists to permit inspection while the controller build runs.

### What worked

- Verified 2,388 files and supplied 2,358 omitted files. The inventory includes headers and generator inputs, so it exceeds the number of absent paths named by Ninja.
- GN produced 19,229 targets from 3,116 build files. `ninja -t inputs genode_browser:browser` listed 98,247 paths, including 30,418 paths under the tree. All 30,418 existed. The dry run ended at `[29935/29935] AR obj/genode_browser/libbrowser.a`.
- The Qt toolkit define and QtWebEngineCore reference were absent from the generated host, Content browser, Headless non-renderer and Blink core rules. GN selected the headless Ozone backend. The current archive is thin, so the underlying object files remain necessary through final linking.
- The wrong archive test raised `Source mismatch for components/policy/resources`. The attempt to prepare a linked destination raised `Refusing to write through /home/manuel/code/others/sculpt-lab/source/build/headless-lab/tree/headless`.

### What didn't work

- `curl -q -fsSL --retry 2 "https://chromium.googlesource.com/chromium/src/+archive/refs/tags/122.0.6261.171/components/$path.tar.gz" -o "${path//\//-}.tar.gz"` reported `curl: (22) The requested URL returned error: 503` for `sync` and `omnibox/common`. The retries completed.
- A first archive inspection with `tarfile.open(f)` while the download was still in progress raised `EOFError: Compressed file ended before the end-of-stream marker was reached`. The final script downloads into a temporary directory, validates first and promotes the archive only on success.

### What I learned

- The generator needs the YAML definitions in addition to `policy_templates.py`. Restoring just the previously reported 301 files would have left their implicit inputs unresolved.

### What was tricky to build

- The overlay uses private directories at every ancestor of a new path. Direct writes beneath a linked `components` directory would change a second build's source. The script refuses a linked destination and places newly verified member bytes in the work directory. Both the probe and the common graph consume links to those bytes.

### What warrants a second pair of eyes

- Confirm the actual link and package closure separately. A dry run validates named inputs. It cannot prove implicit include completeness, availability of generated code or successful program startup.

### What should be done in the future

- Compile the interactive entry point, verify page readback and keyboard delivery, then isolate child processes and test network recovery.

### Code review instructions

From the Genode source root after the shared GN graph exists, use the following commands in the project tmux server.

```sh
w=repos/gems/experiments/web_browser
p=build/venv/bin/python3
lab=build/headless-lab
"$p" "$w/prepare.py" --source build/blink/tree --work "$lab"
build/native-v8/gn/gn gen "$lab/out" --root="$PWD/$lab/tree" \
  --dotfile="$PWD/$w/gn/browser.gn" --script-executable="$PWD/$p" \
  --args="$(cat build/blink/out/args.gn)"
ninja -C "$lab/out" -n genode_browser:browser icudtl.dat
```

### Technical details

- The digest is `SHA256(concat(sorted filename UTF-8 bytes, NUL, SHA256(member bytes)))`, with the inner digest represented in binary. Size bounds come from the precise byte count in the pinned file selection. The compressed archive hash identifies an individual transfer only.
- The diagnostic profile uses the guest RAM filesystem and one process. It does not establish any account or renderer-isolation result.


## Step 3: Connect Chromium Content to a Genode GUI session

I replaced the GN startup probe with an interactive, single-tab Content embedder. Chromium constructs the browsing context and owns the compositor, navigation history and page. A Genode client owns the framebuffer and the input queue. The toolbar occupies the top 60 pixels of the private window. The web page owns a separate 960 × 580 viewport below it. Page pixels never overwrite the address field.

I checked the browser sources using the target compiler and compiled the real Genode window object. The final program still needs the shared Chromium archive. This step provides evidence about the interfaces and native object, with no claim yet about a guest frame, public connection or renderer isolation.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the linked project request.

**Assistant interpretation** — Build an independently interactive Qt-free network browser, alongside the local V8 processes.

**Inferred user intent** — A person using Sculpt can type into a regular web page, follow links, read its current address, and recover from a load failure.

### What I did

- Implemented `browser_main` in `repos/gems/experiments/web_browser/gn/browser.cc`. It constructs `HeadlessBrowserImpl`, supplies a startup callback to `HeadlessContentMainDelegate` and enters `content::ContentMain`. The callback creates an off-the-record browser context with popups blocked and one tab at `file:///assets/start.html`. The command line exposes no remote debugging endpoint.
- Added `gn/toolbar.{h,cc}`. The toolbar shows the committed URL after removing username and password fields. The address field invokes Chromium's `url_formatter::SegmentURL` for typed text. Bare domains use HTTPS, ordinary words or phrases go to Wikipedia via an escaped query, and explicit destinations must be valid HTTP or HTTPS without user information.
- Added pointer controls for Back, Forward, Reload, Home and editing. Ctrl+L selects the address, Ctrl+A selects the current input, Shift+arrows extends the selection, Enter submits and Escape leaves the field. Ctrl+R and F5 reload, Alt+Left and Alt+Right traverse history, Alt+Home opens the start page and Ctrl+Q exits.
- Implemented a frame callback and an event callback in `gn/browser_api.h`. The Genode wrapper in `src/app/web_browser/main.cc` owns `Gui::Connection`, `Gui::Top_level_view` and the attached framebuffer. The toolbar and content pass separate regions to `Window::present`. The fixed 960 × 640 guest window leaves 32 pixels on each side and 64 pixels above and below when centered in a 1024 × 768 desktop. The toolbar's 40-pixel targets have 10 pixels of vertical margin.
- Added `used_apis` and `src/app/web_browser/target.mk`. The native client uses the Genode C++ runtime and links against the GN archive outside the whole-archive group. Browser code uses Chromium's own flags, ABI and generated headers.

### Why

- The stock Headless shell already constructs a working Content delegate but its command mode has no Genode GUI. Its startup callback was the smallest extension point that kept real navigation and page JavaScript. I reused the existing Headless Aura compositor and `RenderWidgetHostView::CopyFromSurface`. A new Ozone backend would have required a second window, event and buffer implementation before the first frame could be inspected.
- The toolbar is drawn by Skia outside the web viewport. Reusing a second web page for the controls would have required another renderer context and a privileged navigation API. The existing Skia libraries already supply text and geometric drawing.
- The software diagnostic uses `--single-process` and `--no-sandbox` because the Genode child process launcher and Mojo transfer path remain open work. The browser context, network service and renderer share the program's address space. The diagnostic is limited to non-sensitive public tests.

### What worked

- A final GN run generated 19,229 targets from 3,116 files. Ninja listed 98,249 inputs, including 30,419 source-tree paths, with zero absent. The dry run ended at `[29843/29843] AR obj/genode_browser/libbrowser.a`. The number of remaining actions fell after generating private buildflag and protocol headers. See `sources/web-graph-controls.log`.
- Browser and toolbar passed `-fsyntax-only` with the Genode cross compiler. I also probed `headless_content_main_delegate.cc`, `headless_browser_main_parts_posix.cc`, `headless_browser_impl_aura.cc`, `headless_browser_impl.cc`, `headless_browser_main_parts.cc` and `headless_web_contents_impl.cc`. All six parsed. The compiler reported the existing V8 C++20 template warning. These probes used newly generated build flags plus older generated interfaces from the depot as a syntax-only fallback. No old browser object was linked. The full build must repeat the checks using only its own generated interfaces.
- The Genode depot build compiled `main.o`. `file` identified it as `ELF 64-bit LSB relocatable, x86-64, version 1 (SYSV), with debug_info, not stripped`. Its build directory is `build/headless-lab/depot/lab/bin/x86_64/web_browser/local.build/app/web_browser`.

### What didn't work

- The first syntax check of `../tree/headless/lib/browser/headless_web_contents_impl.cc` reported `../tree/headless/lib/browser/protocol/domain_handler.h:8:10: fatal error: headless/lib/browser/protocol/protocol.h: No such file or directory`. Running `ninja -C build/headless-lab/out -j1 gen/headless/lib/browser/protocol/protocol.h` generated that interface in five actions without a library build. The repeated check passed. The exact streams are in `sources/web-posix.log` and `sources/web-protocol.log`.
- The private depot build reached `make[3]: *** No rule to make target '/home/manuel/code/others/sculpt-lab/source/build/headless-lab/out/obj/genode_browser/libbrowser.a', needed by 'web_browser'.  Stop.` This was the expected boundary of the native wrapper check. The private GN graph was never asked to compile a second copy of Chromium. The final link will use the shared output and all its thin archive members.
- The normal Ninja path to the browser translation unit includes 13,200 commands, of which 1,581 invoke host `c++` and 1,480 invoke `genode-x86-g++`. This is why the isolated syntax check cannot be described as a complete build.

### What I learned

- The port chooses the XKB mapping in `ui/events/keycodes/dom/keycode_converter.cc`. Genode key numbers match Linux evdev codes and XKB starts eight positions later. The wrapper sends physical keys plus Unicode code points from the guest keyboard layout. The browser translates the physical key for shortcuts and the supplied text for printable characters.
- The Headless Aura backend already implements `PlatformGetCompositor` and resizes its host to cover the complete visible area. `headless/lib/browser/headless_web_contents_impl.cc` uses the same copy operation when handling begin-frame screenshots.

### What was tricky to build

- Copy completion can outlive the source page. `Browser::Pump` permits one copy in flight. `base::BindPostTask` transfers completion to the UI sequence and a weak pointer prevents use after destruction. A navigation number prevents results from an earlier document replacing the current view. `WebContentsDestroyed` removes the compositor observer and schedules shutdown outside the destruction notification if the browser remains alive.
- A shortcut such as Enter can move focus from the address field back to the document between key presses. The browser tracks physical keys actually delivered to the page so the page does not receive an unmatched release for a toolbar action.

### What warrants a second pair of eyes

- Observe the real CPU cost of `CopyFromSurface` and the cadence of compositor notifications. A complete viewport is 960 × 580 × 4 = 2,227,200 bytes. A single in-flight request limits outstanding memory. The copy rate and guest repaint latency remain unmeasured.
- Inspect load failures, certificate errors and cancellation on the guest. An origin log, a staged package or a host preview cannot establish normal certificate verification.

### What should be done in the future

- Complete the shared browser archive, final link and guest launch. Record the first `web_browser content frame` message, a visible page and a real guest keyboard interaction. Keep task `3hnc` open until then.
- Verify the native launch and transport support before claiming any browser/renderer separation.

### Code review instructions

Begin in `gn/browser.cc` at `Start`, `DidFinishNavigation`, `Pump` and `Frame`. Compare `Input` with `Window::drain_input` and `Window::present`. For the isolated probe, set `ticket` to this ticket's absolute directory, work from the Genode source root, and run Step 2's GN command first.

```sh
lab=build/headless-lab
p=build/venv/bin/python3
ninja -C "$lab/out" -t commands obj/genode_browser/browser/browser.o > "$lab/browser.commands"
ninja -C "$lab/out" -j1 gen/headless/lib/browser/protocol/protocol.h
generated=depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build/qt6/webengine/spec/x86_64/src/core/RelWithDebInfo/x86_64/gen
"$p" -B "$ticket/scripts/01-browser-syntax.py" --generated "$generated" \
  ../tree/genode_browser/browser.cc ../tree/genode_browser/toolbar.cc
```

The syntax-only script takes the final compiler command from Ninja, checks that `__GENODE__` is set and `TOOLKIT_QT` is absent, and puts fallback include directories last. The native wrapper test used the following command after linking `lab/api` to the existing Genode API directory and `lab/src/web_browser/local` to the source experiment under the private depot.

```sh
make -j1 -f tool/depot/mk/build_bin_archive web_browser/local USER=lab SPEC=x86_64 \
  DEPOT_DIR="$PWD/build/headless-lab/depot" KEEP_BUILD_DIR=1 \
  BROWSER_OUT="$PWD/build/headless-lab/out" \
  CROSS_DEV_PREFIX="$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
```

### Technical details

- The browser UI sequence drains the native input buffer at `viz::BeginFrameArgs::DefaultInterval()`. Readbacks only begin when the compositor or navigation observer marks the surface dirty. The host validates the dimensions and converts an alternate pixel layout through Skia. The wrapper checks stride, top offset, row count, multiplication bounds and dataspace extent before copying. The upper 60 rows are reserved for the toolbar.
- Navigation logging records only the serialized origin, Chromium's committed state and the numeric network error. Browser-originated loading and failure messages are distinct from the `web_browser content frame` log, which is emitted on a successfully submitted Chromium surface.


## Step 4: Assemble the RAM profile and test the start document offline

I added a ROM-backed start document with an original inline SVG illustration, a search form, public links and a collapsed JavaScript test. The page is available before a NIC receives a DHCP lease. The browser address bar remains available when the document cannot load. The start page warns that this single-process diagnostic is for public browsing only and asks users to avoid signing in or entering personal information.

I rendered the document in a temporary host Chrome profile with all external page requests intercepted. The resulting preview tests the layout and ordinary web controls. The host uses a different Chromium build and font fallback from the guest. This screenshot contains no guest toolbar and is not guest execution evidence.

![Host Chrome offline preview of the 960 × 580 start document](../sources/start-host.png)

### Prompt Context

**User prompt (verbatim)** — “also, make shit look gooood.”

**Assistant interpretation** — Make the real web entry point legible and visually coherent, including the diagnostic state and useful controls.

**Inferred user intent** — Demonstrate the difference between a browser document and a privileged local application through interaction and visible state.

**Commit (code)** — `689210c7f4dc7502e8790b88d9e5998bad063e25`, “Embed Headless Content in a Genode GUI with address controls and a RAM-only profile”. This commit covers Steps 3 and 4.

### What I did

- Added `raw/start.html` and `raw/start.js`. The search form targets Wikipedia, and the three public links target a microkernel article, the Amazon public landing page and Genode. There is no automatic navigation to a remote origin. The local test reports the actual result of `typeof globalThis.genode`, counts typed characters and adds enough content to exercise scrolling.
- Defined `raw/web_browser.config`, `pkg/runtime` and `pkg/archives`. The package requests GUI, NIC, RTC and RM. It has no application filesystem route, collection service, state report or clipboard session. The component-local RAM mount at `/tmp` contains the temporary browser directory. `/assets` holds the two Headless resource packs, ICU data, the page and its script.
- Reused the local Blink experiment's `raw/fonts.conf` and the Bitstream Vera package. The runtime supplies `/fonts/Vera.ttf`, `/fonts/VeraMono.ttf` and `/etc/fonts/fonts.conf`. The existing `vfs_qtwebengine_shm` plugin supplies the shared dataspaces in `/shm`. Each of `/dev/random` and `/dev/urandom` maps directly to the Genode jitterentropy VFS, following `repos/pc/run/pc_wifi.run`. lwIP requests DHCP under `/socket`.
- Added `web_browser/build` to consume a completed GN output, link via the Genode depot frontend and stage the binary, raw assets and package manifests under `build/headless-lab/depot/lab`. The front end runs only on first use or an API change. Repeated links use the private generated Makefile.
- Wrote [the host preview test](../scripts/02-browser-start-host.py) and [the package checker](../scripts/03-browser-package.py). Both are in this ticket because they record evidence for this milestone.

### Why

- Static HTML, a small page script and inline vector graphics keep first display independent of DNS, TLS, third-party font loading and web services. A live site as the initial document would make it difficult to distinguish a failed frame from a failed request.
- The earlier Qt package used additional GPU, clipboard and filesystem routes. The software viewport and the temporary profile only need the four listed services. Start with the working 2 GiB and 10,000-capability allocation from `html_window/pkg/runtime`. These are inherited limits. They do not measure browser demand.

### What worked

- `tool/hid check` accepted both the runtime and VFS configuration. The package checker counted 23 ROM entries and five browser assets. It inspected the 13 declared ELF libraries with `readelf -d`. Every dependency resolves to another listed library or `ld.lib.so`. No Qt library appeared in that set. The historical shared-memory plugin has no `DT_NEEDED` entry.
- The page fitted exactly 960 × 580 in host Chrome 138.0.7204.168. Tab reached the search field, opening the local test displayed `undefined`, a wheel event scrolled the document, and typing `Sculpt` produced `6 characters`. Submitting `Test query` produced the expected encoded Wikipedia request and the test intercepted it locally. No external page request left the host test.
- `fc-query` on the actual package font showed that Vera omits U+2197. I replaced the outbound arrow glyph with a CSS stroke and diagonal so the guest does not depend on a second font for that mark.

### What didn't work

- `playwright --version` returned `pyenv: playwright: command not found` in the default Python selection. The available Python 3.11.4 installation imported `playwright.sync_api` successfully.
- The first DOM test used `page.wait_for_function("window.scrollY > 0")`. Chromium refused it with `Page.wait_for_function: EvalError: Refused to evaluate a string as JavaScript because 'unsafe-eval' is not an allowed source of script in the following Content Security Policy directive: "script-src 'self'".` I changed the test to wait for the test input to enter the viewport and then check the scroll position. The document's script policy remains unchanged.
- `repos/gems/experiments/web_browser/build build/headless-lab/out` stopped at `Missing browser build input /home/manuel/code/others/sculpt-lab/source/build/headless-lab/out/obj/genode_browser/libbrowser.a`. This deliberately tests the preflight guard. The private graph provides no final binary.

### What I learned

- The two packs used by `headless/lib/headless_content_main_delegate.cc` are `headless_lib_strings.pak` and `headless_lib_data.pak`, resolved via `base::DIR_ASSETS`. `base/i18n/icu_util.cc` uses the same directory for `icudtl.dat`. The GN build has embedded Headless resources disabled.
- The name of a VFS plugin does not establish its library dependencies. `vfs_qtwebengine_shm` implements Genode VFS and dataspace operations. Replacing it with a plain RAM directory would change mapping semantics.

### What was tricky to build

- The host preview must be useful without implying a guest result. The script permits only two local file URLs, blocks the outgoing form submission and checks the generated request. It creates a temporary browser with the host browser sandbox enabled. The screenshot is explicitly named `start-host.png`. Its API result describes the host context only.

### What warrants a second pair of eyes

- Confirm that the actual guest ROM routes match the manifests, the staged ELF has no Qt dependency, and the first document reports the same result for `typeof globalThis.genode`. This last check examines JavaScript exposure only. It cannot establish process isolation.
- Check guest clock, entropy availability, DNS, certificate verification, interruption recovery and RAM profile lifetime before exercising any public destination. No sign-in, personal information or credential test belongs in this process model.

### What should be done in the future

- Capture a separate guest image including the native controls and diagnostic label. Record a non-sensitive public HTTPS navigation, Back, Reload, form interaction and a controlled network interruption in the guest. Qualify the launch and transport boundary separately.

### Code review instructions

Use these commands from the Genode source root, with `ticket` set to this ticket directory. The browser preview requires a Python installation providing Playwright and a host Chrome binary. It starts in headless mode.

```sh
w=repos/gems/experiments/web_browser
python3 "$ticket/scripts/03-browser-package.py"
/home/manuel/.pyenv/versions/3.11.4/bin/python -B "$ticket/scripts/02-browser-start-host.py" \
  "$w/raw/start.html" "$ticket/sources/start-host.png"
```

After the shared GN build supplies all three resource files and the browser archive, run the final link and staged-package checks.

```sh
"$w/build" build/blink/out
python3 "$ticket/scripts/03-browser-package.py" --depot build/headless-lab/depot
```

### Technical details

- `sources/web-start-controls.log` and `sources/web-runtime.log` contain the local raw results. The repeatable tests above provide the durable evidence. The provider of `vfs_qtwebengine_shm.lib.so` is `cproc/src/vfs_qtwebengine_shm/2026-10-22`. The ROM files originate from `genodelabs/raw/ttf-bitstream-vera-minimal/2019-02-25` and the checked-in browser sources, plus the shared GN build output.

## Step 5: Compare the stock link, deploy the browser and verify network routes

I compared the actual GN inputs of the proposed browser with Chromium's stock Headless executable. I then gave the browser its own Sculpt PC preset. This combination permits two independent reviews before the first guest run. An engineer can identify which renderer and network objects the browser includes and trace every requested service into the operating system.

The standalone PC preset is `SCULPT=web-browser`. Its deploy file is `repos/gems/sculpt/deploy/web_browser`. The runtime child is named `browser`, which matches the existing native monitoring policy. The package remains `lab/pkg/web_browser/local` and the binary remains `web_browser`. The distinction matters for both serial log filters and the contents of a packaged image.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the linked project request.

**Assistant interpretation** — Provide an independently bootable web browser with a route to public sites and a reproducible check of its Genode service connections.

**Inferred user intent** — Inspect the browser separately from the local document and state service, then show them together in a later deployment.

**Commit (code)** — `5032d6a8b12b7039c3c93334fa765eb196947d7b`, “Route an independent browser through Sculpt networking and send complete wheel phases”.

### What I did

- Added [04-headless-objects.py](../scripts/04-headless-objects.py) to expand the stock link's static archives from their generated GN rules. It checks that the only stock-only file is `headless_shell_main.o` and that the two browser-only files are `browser.o` and `toolbar.o`.
- Added `repos/gems/sculpt/web-browser-pc.sculpt` and the corresponding deploy preset. It reuses the PC board, Sculpt infrastructure, managed components, recall filesystem, window manager, standard backdrop and PC clock options.
- Added [05-check-deploy.sh](../scripts/05-check-deploy.sh) and [roots](../sources/roots). The check invokes the same HID schemas as `repos/gems/run/sculpt.run`, follows the selected option names, verifies the browser routes and asks `tool/depot/dependencies` to resolve the stock PC packages.
- Fixed the wheel path in `gn/browser.cc`. `content/common/input/mouse_wheel_event_queue.cc` requires a scroll phase or a momentum phase. Direct injection skips Aura's native phase handler. Each discrete mouse-wheel movement now carries a beginning followed by a zero-delta, nonblocking end, matching Chromium's direct-input sequence in `content/browser/devtools/protocol/input_handler.cc`.

### Why

- Looking for Qt libraries in the end product alone would miss accidental omissions of the browser engine. Comparing object paths in a single GN configuration tests the planned engine selection. The independent ELF check verifies dynamic library requirements after linking.
- A new network service was unnecessary. The existing Sculpt `network` child provides a NIC session and accepts uplinks from `pc_nic`. The same path previously connected Falkon to the QEMU network. Its configuration can be checked before browser launch.
- A local application needs no network route merely because the standalone browser has one. The browser's preset names exactly four services. The desktop's recall filesystem serves window placement outside the browser component.

### What worked

- [The object comparison](../sources/browser-object-comparison.txt) expanded 4,298 direct objects and 1,227 static archives to 13,641 distinct stock inputs. The new browser had 13,642. They shared all 13,640 engine objects. The stock external flags are `-lnss3 -lexpat`, matching the two extra libraries in `target.mk`. These counts describe the private graph at this checkpoint. Static linkers may omit unreferenced archive members.
- [The deployment check](../sources/deployment-checks.txt) accepted all seven option schemas, the deployment schema and `pkg_runtime.hsd`. Every stock PC package root resolved. The source-package resolver accepted the browser package in a private metadata tree.
- The corrected wheel event and updated browser source passed the isolated syntax check. Actual wheel direction, focus, selection and scroll completion still require a guest test.

### What didn't work

- `tool/depot/dependencies DEPOT_DIR="$meta" lab/pkg/x86_64/web_browser/local` on the metadata-only tree reported `Error: incomplete or missing archives:` followed by `lab/bin/x86_64/web_browser/local`. That is the single unresolved binary package at this checkpoint. The full binary closure must be generated after linking. The unbuilt package is not represented by an empty directory.
- Requesting both Headless resource packs and ICU data from the isolated graph would have taken 3,652 actions, including 209 C++ compiles, 52 C compiles and two links. I stopped at the dry run because the active common graph performs that work.

### What I learned

The complete network route has three distinct address scopes. QEMU supplies user networking to the emulated E1000. The board starts `pc_nic` with an uplink labeled `nic`. The Sculpt NIC router assigns the uplink to its upstream domain and the browser's ordinary NIC to the default domain. The default domain uses gateway `10.0.1.1/24`, advertises leases from `10.0.1.2` through `10.0.1.200` and imports DNS from the uplink. The browser's lwIP VFS obtains its own lease and publishes resolver information under `/socket`. These values describe the checked-in configuration. The actual DHCP lease remains to be measured for this guest.

### What was tricky to build

- The component name and executable name play different roles. The former affects routing, monitoring and serial output. The latter determines which ROM module is loaded. I updated the route test when the component acquired the shorter name `browser`, leaving file and package paths unchanged.
- Direct input can bypass platform-specific preprocessing. The browser's event handler must preserve the phase convention before handing wheel events to `RenderWidgetHost::ForwardWheelEvent`. A default-initialized wheel event carries no phase.

### What warrants a second pair of eyes

- Confirm that the eventual image contains exactly the expected browser raw files and executable. A depot directory check cannot ensure that every individual ROM is present in the boot image. Check the runtime labels and requested rights of the actual child after the guest starts.
- Compare the current single-process deployment to [the isolation analysis](../sources/04-isolation-analysis.md). An individual Genode component around Chromium does not provide site or renderer isolation.

### What should be done in the future

1. Stage the linked browser, resolve `sources/roots` including `lab/pkg/x86_64/web_browser/local`, and run the image builder with `SCULPT=web-browser`.
2. Launch the image under QEMU with user networking and the E1000 model. Confirm the PC NIC, the router's uplink and the application's DHCP lease in sequence. Record the actual nameserver and clock behavior.
3. Verify the local test panel with pointer, Tab, ordinary input and wheel events. Navigate to a controlled page, then a public HTTPS origin. Check the committed URL, visible body and a successful Back action.
4. Interrupt and restore the guest uplink, then use an uncached request to establish recovery. Keep public browsing free of sign-ins and personal information.

### Code review instructions

```sh
python3 "$ticket/scripts/04-headless-objects.py" build/headless-lab/out
"$ticket/scripts/05-check-deploy.sh"
tool/hid subnodes 'deploy | + child browser | + connect' repos/gems/sculpt/deploy/web_browser
```

### Technical details

| Browser requirement | Destination | Runtime responsibility |
| --- | --- | --- |
| `gui` | `wm` | Decorated top-level GUI view and input queue |
| `nic` | `network` | NIC session provided by the Sculpt NIC router |
| `rtc` | `system_clock` | Wall-clock source used by libc, including certificate validity checks |
| `rm` | parent | Region management for the component's address space |

The routing definitions are in `repos/gems/sculpt/option/board-pc`, `option/sculpt`, `option/window_manager` and `network/default`. The source-only and architecture-specific package results are in `sources/web-metadata.log`.


## Step 6: Measure a short path to a diagnostic Content executable

The first complete Qt-free graph was already building. I examined whether we could test the Genode side of the browser earlier using the object files from the previous Chromium build. This is a separate experiment with a different C++ ABI. Its results can inform the guest deployment, VFS, display and input work. They cannot establish that the clean build compiles or works without the toolkit define.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the linked project request.

**Assistant interpretation** — Obtain evidence about the new Content host while the common GN graph is still running. Keep both experiments reproducible.

**Inferred user intent** — Test a substantial browser workload alongside the local JavaScript applications and distinguish which parts of Chromium actually need Qt.

**Commit (code)** — `734ea30aadafd7b0a44e48c2f84f2a1cd091a137`, “Validate and package Headless binaries and resource packs together”. The diagnostic scripts and evidence are kept with this ticket.

### What I did

- Compared the old `headless_shell.ninja` link with the published response files `QtWebEngineCore_objects.rsp` and `QtWebEngineCore_archives.rsp`. Expanded GNU thin archives using the corresponding Ninja rules, deduplicated the objects and read recorded compilation durations from `.ninja_log`.
- Captured the old `headless_browser_impl.o` compiler invocation using `ninja -t commands -s`. Removed the dependency-output arguments and the three unused Headless switches for preferences, policy and command-line automation. Kept the ABI-related flags of the recorded objects, including `TOOLKIT_QT`. The additional objects are built one at a time at niceness 19 under `build/headless-lab/early`.
- Generated Ozone constructors using the two existing platform generators with just `headless` as a platform. Generated the browser protocol dispatchers in the private GN tree. Used the recorded host `protoc` and Chromium's `tools/protoc_wrapper/protoc_wrapper.py` to produce the one missing origin-trial interface in the private directory.
- Repacked the two Headless resource packs using the exact input lists from `toolchain.ninja` and Chromium's `tools/grit/pak_util.py repack`. The staged package uses the matching ICU database.
- Split the package installation step into `publisher` and `stage` under `repos/gems/experiments/web_browser`. Both the standard build and the diagnostic can now validate the native executable and copy the corresponding resources into distinct private depots.

### Why

A complete earlier Headless build would require 984 additional objects. That list includes 188 sync objects, 122 password manager objects and 30 policy objects. Neither sync nor password management is a goal of this public-browsing experiment. A direct response file permits a smaller set of additions, guided by the actual unresolved symbols. It also avoids copying almost 15 GB of existing object files. Running a second GN build on top of the previous object directory would invalidate its recorded inputs.

A second alternative was to combine the new objects from the clean GN graph with the old archives. Although 11,345 names matched, that would combine incompatible virtual method layouts. The diagnostic never combines those objects.

### What worked

| Measurement | Result |
| --- | ---: |
| Recorded Headless direct link inputs | 5,786 |
| Recorded Headless distinct objects after expansion | 13,706 |
| Objects that also occur in the older browser | 12,722 |
| Bytes of matching objects | 14,959,654,360 |
| Initial direct response file inputs from the old build | 4,348 .o files and 1,104 .a files |
| Initial private source list | 47 translation units |
| Identified dependency additions before the first link | 22 translation units |
| Recorded component compile durations | 828 observations, median 5.16 seconds |

- The compiler accepted both application translation units and the generated Ozone constructors. Their early success does not prove the final link.
- Each pack used seven resources. The data pack was 1,233,757 bytes, the strings pack was 9,865,950 bytes and the matching ICU database was 10,717,680 bytes.
- The installer rejected a host executable with `Expected the Genode loader in web_browser` and the preceding Qt application with `Unexpected Qt dependency in web_browser`.
- Reading the recorded commands left the captured `.ninja_log` unchanged at 8,766,314 bytes, with modification time `2026-12-17 00:59:42.406035512 -0500`.

### What didn't work

- The first syntax probe using only generated headers from the new graph reached `content/public/browser/render_frame_host.h:23:10: fatal error: content/public/common/extra_mojo_js_features.mojom.h: No such file or directory`. I generated the missing Mojo interfaces in the private GN output. An initial follow-up probe ran from `build/headless-lab/out` and looked for `build/headless-lab/out/build/headless-lab/browser.commands`. That probe needs the Genode source root as its current directory.
- The first diagnostic pass reached `content/public/browser/web_contents_user_data.h:61:28: error: invalid new-expression of abstract class type ‘headless::HeadlessPrintManager’`. The recorded build enables print preview. Its `components/printing/common/print.mojom` adds a pure virtual `MetafileReadyForPrinting` method. I added that method to a private copy of the existing Headless manager. It follows the neighboring unsupported preview calls and reports `kUnexpectedPrintManagerCall` through Mojo. The clean graph disables both printing and preview.

### What I learned

The same Chromium source resolves ICU data through two different path keys. `base/i18n/icu_util.cc` selects `DIR_QT_LIBRARY_DATA` in the recorded configuration. The new configuration uses `DIR_ASSETS`. The diagnostic adds the first key to its private copy of the browser entry point. The public program uses `/assets` for both Headless resource packs and ICU.

### What was tricky to build

The old graph has 112 missing Headless objects. Most of the generated objects implement interfaces or features that are unnecessary when preferences, policy and command-line automation are disabled. I selected actual source files using the recorded graph and compared their undefined symbols with the present object set. For the generated Ozone platform table I deliberately excluded the prior constructors and platform list. Reusing them would select a different UI backend before a page could be created.

### What warrants a second pair of eyes

- Verify the actual link and its dynamic dependencies. An executable with no Qt shared library can still use code compiled for the Qt ABI. Report the two properties separately.
- Inspect the recorded and clean `gen/net/net_buildflags.h`. Both select `CHROME_ROOT_STORE_ONLY=1`. A compiled-in trust store alone does not establish the guest's clock, DNS or HTTPS behavior.

### What should be done in the future

Complete the diagnostic link and resolve the guest package. Record first paint, typed text, pointer input, scrolling and a public HTTPS load separately. Repeat the successful cases against the clean graph.

### Code review instructions

From the Genode source root, first prepare the private graph as shown in Step 2. Review [the diagnostic runner](../scripts/06-diagnostic/run.sh) and the files it calls. This runner requires the specific earlier build identified by the path in `compile.py`. Run the following in a dedicated tmux session and retain the terminal output under `sources/`.

```sh
diagnostic="$ticket/scripts/06-diagnostic"
"$diagnostic/run.sh" > "$ticket/sources/web-early-repeat.log" 2>&1
```

### Technical details

- The recorded objects stay in place. The response file is passed to GNU ld inside the Genode program linker's existing group. The linker can resolve references into thin archives without copying their members.
- The first matrix and resource logs are `sources/web-matrix.log`, `sources/web-early-flags.log`, `sources/web-early-plan.log` and `sources/web-early-paks.log`. The first compiler output is in `sources/web-early-build.log`. These logs are local and ignored by Git.


## Step 7: Resolve the platform implementations required by Chromium Content

The corrected preview method compiled, along with all 22 dependency additions. A complete link of this first object selection reported 30 undefined references to 24 distinct symbols. The failures identify the code that an embedder must supply when an earlier Chromium build expected its UI toolkit to implement parts of Content and Viz.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the linked project request.

**Assistant interpretation** — Identify which of Chromium's own implementations can provide the window tree, rendering devices, input, accessibility and resources without the previous application's UI.

**Inferred user intent** — Test the actual independent browser on seL4 as soon as a meaningful build is available.

**Commit (code)** — The diagnostic is pinned to `734ea30aadafd7b0a44e48c2f84f2a1cd091a137`. The ongoing integration work can change the live application without affecting this link.

### What I did

1. Captured our own Genode program, package metadata, GN entry files and font configuration with `git archive` at the recorded commit. The private tree occupies 180 KiB. It does not contain Chromium or the existing compiled objects.
2. Used the successful `GENODE-006` aligned allocator object, compiled with the recorded flags. Verified that `SystemAllocPagesInternal` contains the x86-64 immediate `0x1d001002` for the aligned Genode mapping. The response file puts this object before `liballocator_core.a`. See [the allocator analysis](../../GENODE-006--blink-in-a-native-genode-window/sources/06-allocation-analysis.md).
3. Compiled the actual additional Aura window and render widget implementations, plus the native keyboard event, desktop clipboard, font and pointer sources in the clean graph. Compared the generated aggregate source lists with the distinct object list. Selected only missing dependencies that take part in this browser's execution.
4. Captured five additional GN compile recipes with `ninja -t commands -s`. Two direct Content objects must be replaced explicitly. Three other objects are previous thin archive members. Placing the new definitions before the older archives lets GNU ld satisfy their references without selecting the older members.
5. Used Chromium's own `build/config/merge_for_jumbo.py` to regenerate the two affected aggregate translation units with their original source lists. Each has exactly one changed include. The other three replacement translation units are ordinary single-source compilations.

### Why

The simpler alternative was to clear `TOOLKIT_QT` for the five files. That would change the layout and virtual functions of public C++ classes used by the rest of the program. I instead selected the native implementation bodies in private source copies while retaining the previous definitions of the public classes. The clean GN build selects these bodies using its own build settings.

### What worked

- The first batch compiled 46 of 47 translation units in 1,382.41 seconds. A second pass completed 26 additional or changed units in 325.19 seconds. This included the updated incognito browser entry point and the manager that rejects unsupported preview IPCs.
- The first linker invocation used a 1,192,191-byte response file. It reached the platform references with no Qt host object in that file. This intermediate file was not a runnable program.
- The unchanged host screenshot matched the earlier preview byte for byte. In the offline host test, the six Tab stops reached the search field, its button, Wikipedia, Amazon, Genode and the local test in that order. The [measurement log](../sources/browser-early.txt) includes content coordinates. Add the window's page origin, including the 60-pixel native toolbar, before using these as guest pointer locations.
- The serial event checker accepted a synthetic ordered navigation, network failure and recovery. It rejected a stale surface, an omitted final frame and reversed event order. This checks the test code only.

### What didn't work

- The first link in `sources/web-early-extras.log` reported `undefined reference to content::CreateWebContentsView(...)`, `ui::ResourceBundle::GetNativeImageNamed(int)` and two Qt-specific output-device factories, among others. [The grouped references](../sources/browser-early.txt) identify each affected subsystem.
- The initial font list compile reported `content/common/font_list_fontconfig.cc:5:10: fatal error: fontconfig/fontconfig.h: No such file or directory`. The GN rule includes `third_party/fontconfig/src`. Adding that exact path resolved the header and the compile succeeded.
- I initially resolved paths in the recorded generated aggregate file relative to its directory. The script raised `FileNotFoundError` for a path ending in `depot/cproc/bin/genode-26.10`. Resolving the include strings relative to the original compiler working directory restored all seven Content and eight Viz includes.

### What I learned

The software display route is selected in `components/viz/service/display_embedder/output_surface_provider_impl.cc`. In the Qt branch, a browser-specific function supplies the surface. Chromium's own branch constructs `SoftwareOutputSurface` with the output device chosen for the platform. The Headless case returns a memory-backed `SoftwareOutputDevice`. The application reads Chromium's resulting surface with `CopyFromSurface`, so it can use the native branch.

### What was tricky to build

The accessibility macro in the recorded `ui/base/buildflags.h` selected a platform accessibility implementation that the old browser supplied. Chromium also has its own Blink tree implementation. Selecting the Blink definitions in `ax_inspect_factory.cc` and `browser_accessibility_manager.cc` leaves the other generated interfaces intact. Similarly, Viz has two references to the earlier application's output device factory and one additional method that belongs to the earlier ABI. The diagnostic retains the method and changes just the two factory call sites.

### What warrants a second pair of eyes

Review `native_sources.py`, `compile.py` and `link.py` together. The ABI settings, exclusions of direct objects and order of archive extraction have to agree. The checked-in browser has no dependency on this diagnostic mechanism. Its GN build still needs its own qualification.

### What should be done in the future

Use the current linker output to determine any additional direct dependencies. Stage the frozen application separately from the live package. Once the browser commits a navigation, verify its origin and a matching frame generation. Inspect the screenshot for the actual document and for the result of any input.

### Code review instructions

The [runner](../scripts/06-diagnostic/run.sh) requires `build/blink-link/allocation/earlier.o` from `GENODE-006/scripts/06-allocator.py` in addition to the inputs from Step 6. It captures compiler commands, stages the private application and calls the same package checker used by the ordinary program. From the Genode source root the package and trace checks can be repeated separately.

```sh
early=build/headless-lab/early
python3 "$ticket/scripts/03-browser-package.py" \
  --app "$early/snapshot/repos/gems/experiments/web_browser" \
  --depot "$early/browser-depot"
python3 "$ticket/scripts/07-check-browser.py" "$guest_serial" file://
```

### Technical details

The trace checker counts primary-frame navigation records. A successful origin must have a committed navigation and a 960 × 580 surface bearing that generation number. A generation-zero surface can precede the first navigation. It does not establish a successful document load. For a deliberate network interruption, an argument of the form `error:ORIGIN` requires a nonzero network result for that origin. The checker never inspects form contents.

## Step 8: Test a fixed sign-in flow without a real account

I added a controlled HTTP origin in [scripts/08-local-origin](../scripts/08-local-origin/README.txt). A browser can submit an empty form, follow a redirect, retain a transient cookie across reload, sign out and request a fresh network response. The test uses one public label, Demo visitor. There is no real identity, account access, password field or private session data.

### Prompt Context

**User prompt (verbatim)** — “can we showcase something substantial in terms of web browsing, like say, amazon.com working well with login and all”

**Assistant interpretation** — Establish how a browser handles form submission, redirects, temporary profile state and recovery in a controlled experiment. Keep public-site qualification separate.

**Inferred user intent** — Show what a user could actually do in a graphical Chromium component alongside the other JavaScript services.

**Commit (code)** — The previous diagnostic and platform investigation are recorded in `368ed75`. The new test origin is under this ticket's `scripts/08-local-origin`.

### What I did

- Implemented a loopback-only `ThreadingHTTPServer`. The OS chooses a port unless one is specified. The server prints the loopback URL and the QEMU user-network URL using the `10.0.2.2` host alias.
- Added a synthetic sign-in card, a separately activated network request and a JavaScript check for the presence of the Genode binding. The page loads its script and stylesheet from the same origin. It uses a content security policy and sends `Cache-Control: no-store`.
- Used a native HTML form with no named fields. The two supported POSTs have empty bodies. The server accepts them only from the same origin and returns a 303 redirect to `/`. A fixed, public, HTTP-only session marker changes the rendered label. The sign-out operation clears it. It grants no privileges.
- Ran the host browser test twice. Captured both states and checked the resulting image files byte for byte. Preserved the [host test output and SHA-256 values](../sources/fixture-host-checks.txt).

### Why

A local DOM counter exercises JavaScript and event delivery. It cannot exercise the form POST, HTTP redirect, Set-Cookie processing, navigation and subsequent HTTP request as a connected sequence. A public sign-in would add a real identity and depend on external service behavior. The controlled loopback origin provides a repeatable sequence without personal information. A distinct public HTTPS test is still required.

### What worked

- A fresh sandboxed Chrome 138.0.7204.168 context rendered the signed-out page at 960 × 580. Tab and Enter activated the sign-in button, and the response redirected to the signed-in document. Reload retained the temporary marker.
- The host browser's offline mode produced a visible failed request. Restoring connectivity produced a larger server response number. Sign-out survived a reload. After another sign-in, a new temporary browser context started signed out.
- The checker observed three empty form submissions, all returning 303 with `Location: /`. It verified the absence of input, select and textarea elements. It rejected a form request with no Origin header and a form containing a body during the HTTP checks.
- The two host-only images are [signed out](../sources/fixture-host.png) and [signed in](../sources/fixture-signed-in-host.png). They show the page without the guest toolbar or Sculpt desktop.

### What didn't work

The first minimal socket probe reported `PermissionError: [Errno 1] Operation not permitted` in the workspace sandbox. The approved loopback-only probe bound and immediately closed an OS-selected port. The actual browser tests ran in the project tmux server.

### What I learned

The reply number provides an observable result independent of the document title and the browser's loading indicator. A higher number after reconnect means the origin received a fresh GET. The server keeps only that counter. It does not log request contents, addresses or cookies.

### What was tricky to build

A generated page can visually claim that sign-in succeeded even if no HTTP request occurred. Here the server alone renders the sign-in status. JavaScript only reports the binding status and drives the separate `/ping` request. The host test observes the actual POST status, follows the redirect, checks the body after reload and then opens a fresh browser context.

### What warrants a second pair of eyes

A controlled HTTP origin checks browser behavior. It makes no statement about HTTPS trust, access to any account or process isolation. The host browser's offline mode does not exercise the guest NIC. Record the real network path and guest interruption separately.

### What should be done in the future

Run the fixture from the Genode guest with its own temporary profile. Capture the sequence after boot, after sign-in, after reload, during a failed request, after recovery and after logout. Confirm the behavior of a fresh guest profile.

### Code review instructions

Follow [the run instructions](../scripts/08-local-origin/README.txt) in a project tmux session. The guest fixture needs Python's standard library. The host check also needs Playwright and a sandboxed Chrome installation.

### Technical details

The guest page submits only to `/sign-in` and `/logout`. The GET routes are `/`, `/style.css`, `/check.js` and `/ping`. There is no file-server route. QEMU's host alias is accepted only on the exact bound port. The host checker confines its page requests to the loopback fixture and uses a temporary profile.

## Step 9: Close the Aura and Viz dependencies in the recorded browser ABI

The third link produced a 203,081,648-byte x86-64 Genode executable. Its SHA-256 is `139c400ec4a1bf0474ebc71fa8d62fe6544bb370ede9ba613af4bea552fe385a`. This binary uses the recorded Chromium ABI and the new application program. It does not link a Qt library.

The second link reduced the original 24 missing symbols to six. The failures now involved a per-node accessibility factory, three touch-selection operations, a window position observer and one crash-reporter constant. The definitions exist in Chromium. They were absent from the earlier browser's selected source set or guarded by a platform build flag.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the project request in GENODE-005.

**Assistant interpretation** — Resolve actual platform dependencies, preserve the distinction between the diagnostic and the clean GN build, and hand the correct package to the guest image builder.

**Inferred user intent** — Run Chromium's own Content and rendering code in a Genode browser and determine what the port requires.

**Commit (code)** — The experiment uses the application and native wrapper from `734ea30`. The first selection is recorded in `368ed75`. The updated recipes are in [scripts/06-diagnostic](../scripts/06-diagnostic/run.sh).

### What I did

- Compiled the additional `WebContentsViewAura`, `RenderWidgetHostViewAura`, keyboard, pointer and resource sources. Confirmed that the unmodified `os_exchange_data_provider_factory.cc` compiled, then discovered with `nm -C` that its conditional excluded `CreateProvider`. Selected the existing Ozone implementation in that translation unit.
- Added `ui/aura_extra/window_position_in_root_monitor.cc`, `ui/touch_selection/touch_handle_drawable_aura.cc`, `touch_selection_magnifier_aura.cc` and `components/crash/core/app/url_constants.cc`. Selected the generic node factory from `content/browser/accessibility/browser_accessibility.cc` using the same condition as the generic tree manager.
- Ran `ninja -C build/headless-lab/out -n gen/ui/touch_selection/vector_icons/vector_icons.cc`. The private dry run reported 2,494 actions, including a full `libbase.a` build. The recorded icon command invokes `components/vector_icons/aggregate_vector_icons.py`. I passed it the three original center, left and right handle definitions and the existing templates. Its generated header declared all three icons. The actual C++ definitions compiled in the diagnostic.
- Recorded the second and third object inventories in [browser-early.txt](../sources/browser-early.txt).

### Why

Recompiling a complete parallel GN graph would delay the active clean build and duplicate the common libraries. The native-source script only reselects the original implementations. The generated touch icons use the same tool as GN. The diagnostic has no substitute event, accessibility, compositing or input implementation.

### What worked

- The Aura additions compiled at one job and niceness 19. Individual timings varied considerably under load. The render-widget event handler took 129 seconds and the gesture-navigation source took 226.59 seconds. The recorded median component duration from Step 6 was unsuitable as a wall-clock estimate for these files.
- The third link selected 4,345 recorded direct objects and 1,104 recorded archives, 97 privately compiled translation units and the separately qualified allocator object. The response file listed 5,547 paths in 1,195,172 bytes.
- `readelf -d` reported exactly `expat.lib.so`, `ld.lib.so`, `libc.lib.so`, `libm.lib.so`, `nss3.lib.so` and `stdcxx.lib.so`. The package's seven raw files totaled 21,826,414 bytes. HID accepted all 23 ROM entries. The program disassembly contained the 512 MiB alignment request selected in GENODE-006. The original Ninja log retained its size and modification time.
- I also returned to the clean GN syntax probe with no headers from the older browser. A single Mojo generator supplied the remaining six missing bucket interfaces. Both live application files then passed syntax checking with 1,810 browser and 194 toolbar dependencies. This probe covers the integration sources in `sources/web-clean-syntax.log`. The guest package remains pinned to the earlier application commit.
- The crash URL definition satisfies a link dependency. The browser command line supplies no `--enable-crash-reporter`. `headless/lib/headless_content_main_delegate.cc` returns from `InitCrashReporter` before initializing any reporter in this configuration.

### What didn't work

- `sources/web-early-native.log` reported nine references to six missing symbols. The linker rejected `content::BrowserAccessibility::Create(content::BrowserAccessibilityManager*, ui::AXNode*)` after the generic manager was selected. It also reported `ui::TouchHandleDrawableAura::TouchHandleDrawableAura`, `ui::TouchSelectionMagnifierAura::ShowFocusBound` and the magnifier constructor.
- Running the full icon target would have rebuilt the base library. I stopped at the dry run and verified the exact icon declarations produced by the recorded Python action.

### What I learned

A compiler can emit a valid object while a feature guard excludes the only definition the caller needs. The drag-and-drop provider and the accessibility factory illustrated two different forms of this problem. The first used `TOOLKIT_QT` directly. The second used `HAS_PLATFORM_ACCESSIBILITY_SUPPORT` from the earlier generated UI flags.

### What was tricky to build

Some native implementations live inside aggregate translation units. Selecting a corrected standalone source next to the earlier aggregate could produce duplicate symbols for the other functions in that source. The diagnostic keeps the aggregate's original include order and replaces exactly the one relevant source in each of its two affected aggregates.

### What warrants a second pair of eyes

- Review the first object and the directly excluded object list in `link.py`. The initial link and the final link do not have the same direct object count.
- Check the final ELF dependency list and the package ROMs independently. The VFS plugin named `vfs_qtwebengine_shm` is a Genode shared-memory implementation. The names of the plugin and compiler flags do not determine dynamic Qt linkage.

### What should be done in the future

Boot the staged package on seL4, match the deployed executable against its SHA-256 and inspect startup before interacting with the local page. Treat the result separately from the clean build, which must be tested with its own GN compiler settings and resource packs.

### Code review instructions

```sh
early=build/headless-lab/early
bin="$early/browser-depot/lab/bin/x86_64/web_browser/local/web_browser"
sha256sum "$bin"
readelf -d "$bin" | grep NEEDED
python3 "$ticket/scripts/03-browser-package.py" \
  --app "$early/snapshot/repos/gems/experiments/web_browser" \
  --depot "$early/browser-depot"
```

The linker logs are `sources/web-early-aura.log`, `sources/web-early-aura-rest.log`, `sources/web-early-native.log` and `sources/web-early-third.log`. The retained summary is [browser-early.txt](../sources/browser-early.txt). The two clean-graph dependency checks are `sources/web-clean-headers.log` and `sources/web-clean-buckets.log`.

### Technical details

`SystemAllocPagesInternal` contains `mov $0x1d001002,%ecx` at `0x100f871` in the linked diagnostic. This is the mapping flag combination from the aligned allocator probe. The unstripped application under `local.build/app/web_browser/` has 273,692,576 bytes and preserves symbols for investigation. The stripped file under `local/` is the one deployed to the guest.

## Step 10: Boot the first complete browser image and separate packaging from startup

The disk audit passed on the stripped executable. A networked guest then exited before producing a page. I recorded both results because the binary, the network link and the renderer have independent tests.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Establish a real browser process in the same family of Sculpt images as the local HTML and V8 applications.

**Inferred user intent** — Show a working page with a reproducible account of which libraries the demonstration needs.

**Commit (code)** — `003579b416011775a4725d421fb87eb00f0f06de`, `tool/check-sculpt-image` in the Genode source tree.

### What I did

- Staged the Step 9 package, enumerated its archive closure, read back partition 3 and compared every binary to its local build. Booted `wb01` on QEMU q35 with seL4, a single vCPU, KVM, the same e1000 link and a transient disk snapshot.

### Why

- The contained ELF dependency list alone misses dynamic VFS modules. Scan the whole depot and compare the on-disk bytes to the identified source build.

### What worked

- The disk held 36 binary archive files and 33 ELF files. The browser SHA-256 matched at staging and readback. Its lwIP client obtained `10.0.1.2` with gateway `10.0.1.1` and DNS server `10.0.2.3`.

### What didn't work

- Startup ended with `web_browser stopped, result=1`. There was no Content initialization or output frame. The executable contains weak imports, which led to loader warnings. Their presence alone does not explain the return value.

### What I learned

- The native shared-memory module `vfs_qtwebengine_shm.lib.so` implements Genode VFS operations. Its source imports Genode APIs and its ELF has zero NEEDED entries. The path scanner originally rejected the module's name.

### What was tricky to build

- The audit allows only that one path, its two named parent directories and the pinned version, only for the browser. It verifies an ELF with no dependencies, retains the remaining checks and compares the file against the local depot. A sparse temporary volume saves host space.

### What warrants a second pair of eyes

- Check the module's source and local provenance separately from direct ELF dependencies. The diagnostic still reuses earlier source-built Chromium objects with toolkit conditionals. The clean GN build is an independent requirement.

### What should be done in the future

- Instrument the earliest returns, including resource lookup in the read-only VFS. Record the first actual frame before advancing the launch task.

### Code review instructions

- See [the closure](../sources/early-browser-closure.txt), [the readback](../sources/first-boot.txt) and `tool/check-sculpt-image`. Reproduce with `tool/pack-sculpt-image web-browser sel4 ../web-first.img` followed by the GENODE-006 boot script.

### Technical details

- Step 9 used the first browser snapshot. The subsequent toolbar and link-offer probe compiled separately. No credentials were supplied to this test.

## Step 11: Measure startup across the application, Content and Headless

The first guest returned 1 before the application reported a tab. Three separate code paths could have produced that result. I instrumented the entry point, the Content delegate and the tab builder, then linked a second executable that kept the rest of the browser fixed.

The diagnostic still uses the captured Chromium ABI. The source selection and link sequence are distinct from the clean GN target. The changes are confined to a private directory and to the reproduction scripts in this ticket.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the project request in GENODE-005.

**Assistant interpretation** — Explain why the packaged guest exited and locate the earliest point at which real browser startup diverges.

**Inferred user intent** — Show working browser windows with enough evidence that another engineer can reconstruct the failure and the fix.

**Commit (code)** — The application snapshot is `734ea30aadafd7b0a44e48c2f84f2a1cd091a137`. The first boot is recorded in `8772db0`. The diagnostic changes are in [startup.py](../scripts/06-diagnostic/startup.py), [startup.sh](../scripts/06-diagnostic/startup.sh) and [link.py](../scripts/06-diagnostic/link.py).

### What I did

- Checked the guest log from the first run against `nm -D --undefined-only`. The unresolved imports reported by the loader are weak. They cannot by themselves establish which code later returned status 1.
- Read `base/path_service.cc`, `base/files/file_util_posix.cc`, `content/app/content_main_runner_impl.cc`, `headless/lib/headless_content_main_delegate.cc` and `headless/lib/browser/command_line_handler.cc` at the pinned Chromium revision. Traced the application callback through `HeadlessWebContentsImpl::Create` and `OpenURL`.
- Added `access`, `stat` and `realpath` checks for the fixed directory `/assets`. Registered the known absolute path using `PathService::OverrideAndCreateIfNeeded` with `is_absolute=true` and `create=false`. The two Headless packs and ICU data are read-only ROM modules. Their directory already exists in the component's VFS configuration.
- Emitted phase markers to the guest's standard error stream. Enabled Headless logging to the same stream for this controlled startup experiment. The checkpoints cover entry, registration, host construction, Content initialization, resource loading, switch parsing, browser context creation and tab attachment.
- Linked the two changed objects in `build/headless-lab/early/wb02-depot`. Compared both response files by path. Only input lines 2 and 23 changed. Kept the original files available to the independent renderer experiment.
- Extended [07-check-browser.py](../scripts/07-check-browser.py) for the integrated desktop. The desktop uses a 1024 by 992 buffer and the standalone browser uses 960 by 640. Subtracting the toolbar's 60 pixels gives content viewports of 1024 by 932 and 960 by 580. Separate maxima now report peak bytes and peak capabilities even if they occur on different samples.

### Why

A simple retry of the first binary would have repeated the same ambiguous result. The cheapest useful change was an entry marker followed by individual markers at the failure boundaries. Chromium's default path override also asks for directory creation and canonicalization. Supplying its existing API with the known properties of this path allows later startup stages to run even if one of those two operations fails.

### What worked

- Both translation units compiled with the recorded flags. The verified browser grew from 203,081,648 bytes to 203,089,840 bytes. The modified binary has SHA-256 `e773c5394a98f1e1f70cf6aa69b1ec6ce2b056abe24029c2b7f24840adb4c035`.
- The HID package audit still accepted 23 ROM entries and five browser assets. The executable needs six shared libraries. The allocator still emits the aligned mapping flags `0x1d001002`.
- Tested two synthetic serial transcripts using both viewport dimensions and two ordered navigations. The checker rejected a desktop transcript in standalone mode and rejected the actual failed `wb01` transcript at `web_browser stopped, result=1`.
- The second guest measured `access=-1 errno=2 directory=1 realpath=1 errno=0`. The process then reached the resource-pack, browser-context and tab checkpoints. The real transcript passed `07-check-browser.py` for a `file://` navigation with a 960 by 580 generation-one frame. The [guest capture](../sources/screenshots/web-start.png) shows the navigation controls, the start page artwork, three launch links and the single-process notice.

### What didn't work

- The first browser got no further than the path registration condition, even on a second run of that binary. `PathExists` calls `access(F_OK)`. The guest returned `ENOENT` for `/assets`. The following directory-creation attempt in `CreateDirectoryAndGetError` cannot make a new directory at that fixed VFS mount.
- The first timing assumption was wrong. Giving GNU ld the lowest CPU priority took more than ten minutes under concurrent GN load. Keep the link at one job and normal scheduling priority for later iterations.
- After startup, the FreeBSD executable-path query reported `base_paths_posix.cc(58)`. Directory and hosts-file watches for Chromium's asynchronous resolver were unavailable. A later HTTPS request also produced an NSS warning. These records require independent interpretation.

### What I learned

`access`, `stat` and `realpath` gave different answers in the same guest process. The Genode libc implementation of `Fs::access` asks the VFS whether a directory entry exists. `Fs::stat` asks for metadata instead. This distinction matters at a mount boundary even though common Unix filesystems ordinarily agree for this input. The direct measurement refuted the earlier suspicion about canonicalization. Both the directory metadata and the canonical path were available.

### What was tricky to build

One application needs two path keys in a clean build. The captured build also uses `DIR_QT_LIBRARY_DATA` because the pinned `base/i18n/icu_util.cc` was built under the earlier toolkit flag. All three keys point to the same read-only asset directory in this diagnostic. The code that sets the extra key is confined to the old-ABI reproduction.

### What warrants a second pair of eyes

- Check the logs against the full screenshot. A successful navigation plus a surface readback establishes a matching generation, while the image establishes the contents actually displayed.
- Preserve the application-level call with an absolute path and creation disabled. A global change to `PathExists` would affect unrelated paths. Further VFS tests can establish whether Genode's lookup and metadata behavior should be reconciled at the underlying layer.
- The startup logger is for controlled public diagnostics. It can emit details from Chromium components. Do not supply personal information or account credentials to this build.

### What should be done in the future

- Apply the asset registration change to the clean GN entry point. Retain the single-process label while the renderer experiment remains separate.
- Trace the trust stores used on this build and verify HTTPS behavior with a valid and an intentionally invalid public test origin. The browser operator owns network and UI interaction.

### Code review instructions

1. Review the [probe measurements](../sources/browser-startup.txt). The unstripped wb02 entry is at `0x10148b8`. The compiler intentionally omitted source line tables, so `genode-x86-addr2line` resolves symbol names only.
2. Rebuild the baseline with [run.sh](../scripts/06-diagnostic/run.sh) from the Genode source root. Run [startup.sh](../scripts/06-diagnostic/startup.sh) against the resulting build. The latter leaves the baseline response file in place.
3. Compare `build/headless-lab/early/browser.rsp` and `browser-wb02.rsp`. Check the deployed file against the digest above. After boot, run `07-check-browser.py sources/wb02.log file://` from the ticket with the script path under `scripts/`. Add `--desktop` only for the desktop configuration.

### Technical details

The native wrapper still runs in a single browser protection domain with a temporary profile. The browser command line delegates process setup to Chromium Content and invokes the callback in `HeadlessBrowserImpl::PreMainMessageLoopRun`. The callback builds one tab. The first committed navigation increased the application generation to one. The compositor callback reported that generation after copying a visible surface. Local logs are `sources/web-startup-compile.log`, `sources/web-startup-link.log` and `sources/wb02.log`.

## Step 12: Trace the NSS module warning and verify the browser's compiled root set

The second browser produced useful pages from two HTTPS origins and rejected two certificate chains. Nevertheless, `crypto/nss_util.cc` reported `After loading Root Certs, loaded==false: NSS error code: -8018`. The message describes an attempt to load a PKCS #11 module. Chromium also has a compiled public root store. I traced both paths and measured how they interact in this guest.

The third browser couples that investigation to the snapshot for the integrated desktop. It has the new desktop geometry, native offer callback and toolbar. It preserves the recorded Chromium ABI for the diagnostic. The only change to a Chromium library for this measurement is a private copy of `crypto/nss_util.cc`.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the project request in GENODE-005.

**Assistant interpretation** — Check that the deployed browser uses the intended trust configuration, explain the NSS warning and build a desktop package that can resolve it visibly.

**Inferred user intent** — Demonstrate ordinary public HTTPS browsing and a modular desktop without losing the ability to distinguish a successful page from a certificate error.

**Commit (code)** — `cb4f7ebface7c4f0b2e1bd5e1a8c2cf27f27db4a` supplies the desktop browser and native wrapper. See [desktop.sh](../scripts/06-diagnostic/desktop.sh), [desktop.py](../scripts/06-diagnostic/desktop.py) and [root_store.py](../scripts/06-diagnostic/root_store.py).

### What I did

- Checked the generated configuration in both the captured graph and the clean GN output. `CHROME_ROOT_STORE_ONLY` and `USE_NSS_CERTS` were both enabled. Read `net/cert/cert_verifier.cc`, `net/cert/cert_verify_proc.cc`, `net/cert/internal/system_trust_store.cc`, `trust_store_chrome.cc` and `trust_store_nss.cc` to distinguish the sources of trust.
- Tested a read-only mapping of the wb02 ELF with the first complete 1,471-byte public root. The exact bytes occurred at file offset 193,696,512. I then extracted every certificate referenced by the generated table and checked the complete DER byte strings in both stripped diagnostic executables.
- Traced initialization inside the pinned `cproc/src/nss3/2026-10-27` sources. Inspected the Genode-specific library name, the NSS database initialization branch, NSPR's lookup by basename, the module initialization return values and the conversion to NSS errors.
- Confirmed the exports of `SECMOD_FindModule`, `SECMOD_HasRootCerts` and `SECMOD_DestroyModule` in the guest's `nss3.lib.so` and its ABI list. Compiled a minimal syntax-only check before compiling the measured call site. The probe records the presence of roots, the named module's loaded state, a match on the expected library basename, the slot count and whether the explicit load was used. It stores no certificate contents, origin history, database paths or user-provided values.
- Linked the diagnostic object ahead of `obj/crypto/libcrcrypto.a`. Verified the two new messages in the stripped program. Kept wb02 and the original link inputs intact. Checked a separate, logging-free candidate against `patch --fuzz=0` and the clean graph's exact `obj/crypto/crypto/nss_util.o` compiler options with `-fsyntax-only`.

### Why

`-8018` is `SEC_ERROR_BASE + 174`, or `SEC_ERROR_UNKNOWN_PKCS11_ERROR`. It does not identify a particular certificate or determine which trust anchor a request used. The successful HTTPS pages alone cannot explain the warning. Removing the NSS library would also remove the configured source of local trust settings. Measuring its state around the existing load is a smaller and more discriminating experiment.

### What worked

- Both generated tables had SHA-256 `17c995af7a264114d129588761cce5917a05c4f0263f7188ca7f56f087dbd69e`. This checkout's Chrome Root Store is version 15. The binary check found all 136 distinct public DER encodings in each guest executable. It makes no claim that these issuers are current or that a particular network request used a given root.
- The wb02 guest committed `https://genode.org` and `https://en.wikipedia.org` with network result zero and produced generations two and three. The operator's first invalid-domain input reached `pired.badssl.com`, whose fallback certificate lacked a matching issuer, yielding `-202`. The corrected `expired.badssl.com` recorded `Time is after notAfter` and `-201`. No validation override was used.
- The desktop ELF is 203,102,128 bytes with SHA-256 `c48b7e7dc9ceee4d11613bb19a672e186c78e7eb9ed47294b2c56efd371c8c31`. The aligned allocator and six required shared libraries were preserved. The HID audit passed. The legacy Ninja log still had the original size and modification time.
- On the integrated seL4 desktop, GENODE-010 `desk02.log` lines 1495–1497 show `roots_before=1 named_loaded=1 builtins=1 slots=1 explicit_load=0`, then `roots_after=1`, then the Genode.org navigation with `net=0`. Line 1564 records generation two on the 1024 by 932 surface. There were zero `-8018` warnings. The test establishes that the expected module was already loaded and the explicit second load was unnecessary for this run.

### What didn't work

- The wb02 browser made an explicit request for `nssckbi.lib.so`. The request returned a module with `loaded == false`. Chromium printed `-8018`. Neither that number nor the presence of a root module file alone establishes which operation failed.
- Checking `DT_NEEDED` cannot tell us whether the module was already initialized. NSS discovers `nssckbi.lib.so` at run time. The package must supply this ROM even while Chromium's separate trust table is compiled into the browser.
- The generic `SECMOD_HasRootCerts` predicate reports any recognized root slot. The diagnostic checks the named module and expected basename as well before deciding whether to reuse it.

### What I learned

`DefaultCertVerifyProcFactory::CreateCertVerifyProc` picks `CertVerifyProc::CreateBuiltinWithChromeRootStore` for these build flags. The default `TrustStoreChrome` constructor calls `CompiledChromeRootStoreVersion` and loads the generated root table. `CreateSslSystemTrustStoreChromeRoot` builds a collection with `TrustStoreNSS::UseTrustFromAllUserSlots`. The latter can supply local trust settings. `TrustStoreNSS::GetTrust` explicitly skips NSS slots that supply Mozilla CA policy for the certificate. This separation explains why a module warning and normal HTTPS verification can occur in a single process.

The guest found a loaded module before Chromium's explicit load. The pinned NSS initialization sequence explains how the module could be present. With the writable per-process RAM filesystem, Chromium can initialize NSS with `NSS_InitReadWrite`. The cproc build's `lib/nss/nssinit.c` calls `nss_FindExternalRoot` when it has a database and cannot find root slots. That routine asks for the library at a database-relative path ending in `nssckbi.lib.so`. The Genode loader opens a shared object by its last path component. NSPR's `pr_UnlockedFindLibrary` in `src/lib/nspr/pr/src/linking/prlink.c` also compares only the last component of each name.

Chromium then requests the same module by basename. If NSS calls `C_Initialize` on a module already owning its instance, `lib/ckfw/wrap.c` can return `CKR_CRYPTOKI_ALREADY_INITIALIZED`. The default in `lib/pk11wrap/pk11load.c` enforces that error. Its map in `pk11err.c` has no dedicated entry for the value. The generic result is `SEC_ERROR_UNKNOWN_PKCS11_ERROR`. This source trace explains a possible low-level cause. The diagnostic measures the presence of the initial module and the branch taken, without intercepting the underlying PKCS #11 call.

### What was tricky to build

The C++ host and the native Genode wrapper have to agree about the callback table. An earlier `Browser_view` ended at the pixel callback. The desktop adds an offer callback. I created `wb03-snapshot` from a single frozen commit and replaced the earlier application include path for both translation units. The unchanged browser objects retain their original ABI. The NSS object was compiled with its own GN rule from the recorded graph, which has the include paths for the platform headers.

### What warrants a second pair of eyes

- Check the guard against the guest's measured module state and the name in the pinned ROM. `SECMOD_FindModule` returns a reference and may also find a module on the unload list. Check `loaded` explicitly and release the reference with `SECMOD_DestroyModule`.
- Observe the first HTTPS navigation. Local HTML and plain HTTP do not require certificate verification. An absent log in those cases cannot establish module state.
- The browser remains a single-process diagnostic with an old pinned Chromium revision. The HTTPS tests cover these requests and these builds. They do not establish up-to-date trust data or account safety.

### What should be done in the future

- Keep the explicit load when NSS has no database or no matching loaded root module. The clean build should apply any accepted fix through the existing private overlay mechanism and retest these HTTPS outcomes.
- Keep renderer isolation and trust-data maintenance visible as independent tasks. Neither follows from page rendering or the compiled certificate count.

### Code review instructions

1. Read [the trust evidence](../sources/nss-root-store.txt) and the deployed component's `raw/web_browser.config`. The configured `/tmp` filesystem is RAM backed.
2. From the source root, after the baseline diagnostic, invoke [desktop.sh](../scripts/06-diagnostic/desktop.sh) under tmux. Use [root_store.py](../scripts/06-diagnostic/root_store.py) with the paths to the two stripped executables to compare the tables and the published DER encodings.
3. Check the post-link logs for the two NSS markers. Follow the call sites at `crypto/nss_util.cc` and `net/cert/internal/system_trust_store.cc`. Match the first valid HTTPS navigation to a subsequent visible frame and inspect the negative certificate tests independently.

### Technical details

The stable Chrome table SHA-256 here covers the generated C++ file. The two executable digests cover the stripped Genode files. The test reads each executable through a read-only mapping. It checks distinct table entries by their full byte sequences. It does not select an alternate root store or alter validation flags. Logs are `sources/web-desktop-compile.log`, `web-desktop-nss-link.log`, `web-nss-proof.log` and `web-nss-clean.log`.

## Step 13: Double x86-64 mapping capacity and test both selector layouts on seL4

The browser's `out of selector` warning names a different resource from the filesystem's earlier `out of CAP`. I changed the Genode code that provisions mapping slots for an address space, then booted small private guests to distinguish mapping-cache eviction from an allocation or content failure.

The first design failed before init because the earliest core mapping could not resolve its selector. I kept each group of leaf CNodes at its original size and doubled the number of groups instead. Two paired runs completed the same page checks. Each installed-core boot issued six selector flushes. Each candidate boot issued zero mapping-cache warnings.

### Prompt Context

**User prompt (verbatim)** — See the project request in GENODE-005 Step 1, linked at the beginning of this diary.

**Assistant interpretation** — Determine whether a small, source-level change can reduce mapping churn in the Qt-free browser on Genode's x86-64 seL4 target and demonstrate its effect in a controlled guest.

**Inferred user intent** — Support a substantial web workload alongside independent V8 applications. Keep the browser, service and operating-system changes independently measurable.

**Commit (code)** — Genode `21e2d61a17123c51fd3fe224bd46c10d595826ff`.

### What I did

- Inspected `sources/wb02.log` and documented the selector allocation, registry and quota boundaries in `sources/08-selectors.md`. The working implementation supersedes the initial leaf-count recommendation.
- Changed only `repos/base-sel4/src/core/include/vm_space.h` in the Genode checkout for this experiment. The resulting x86-64 layout uses 16 third-level CNodes, 32 leaf CNodes per branch and 128 slots per leaf. Added a compile-time check that each branch can address all its leaves.
- Created `scripts/09-selector-test/build.sh` and a private Ninja job limit. Ran Genode's `tool/create_builddir` and `make -j2 kernel/sel4 core/sel4` for x86-64 PC in `sources/local/selectors`. The private kernel and core came from source. The two guests reused the same installed source-built loader and init.
- Wrote `src/test/selector_pages/main.cc` and `run/selector_pages.run` under the experiment directory. Each guest wrote a unique pattern to every page of a 192 MiB dataspace, verified it, detached and freed the dataspace, then repeated with a different pattern.
- Ran the direct comparison in `sources/selector-probe02.log`. Repeated it through `selector-core.inc` in `sources/selector-probe03.log`. The include acts just before the final link and logs the staged archive's hash. This experiment did not invoke the shared image packer or update depot archives.

### Why

- The earlier selector budget was 32,768 slots and paging structures draw from the same allocator. Increasing a component's RAM or cap donation leaves the allocator's bitmap unchanged.
- A 192 MiB allocation lies midway between the 128 MiB and 256 MiB nominal limits. A volatile write and read on every page exercises mappings without requiring Chromium or an external server. Releasing the first allocation tests reuse in the same address space.
- Doubling the leaf count was the simplest initial experiment. After its failure, keeping the original branch shape preserved the constructor's publication order. It cost 32 KiB more per address space than the failed layout. Changing the kernel configuration or reordering construction would have enlarged the scope.

### What worked

- The private x86-64 kernel SHA-256 matched the installed kernel byte for byte. The test ELF also matched between the two boots. The private build and test products occupied 77 MiB after the pair.
- The installed guest logged `Physical memory per PD at most: 128M`. The candidate logged `Physical memory per PD at most: 256M`. Both verified 49,152 pages on each of two passes. The candidate did not replace selector flushes with RAM or cap flushes.
- `python3 scripts/09-selector-test/check.py sources/selector-probe03.log` reported `original: 128 MiB, two verified passes, 6 selector flushes` and `candidate: 256 MiB, two verified passes, 0 selector flushes`.
- The original depot archive retained its SHA-256 after both runs. A small Expect probe confirmed that the Tcl execution trace fired before the target command. The repeated guest boot then verified the run-tool hook itself.

### What didn't work

- The first private build passed the cross prefix through the generated configuration alone. `sources/selector-build01.log` recorded `/usr/bin/bash: line 1: /usr/local/genode/tool/25.05/bin/genode-x86-ar: No such file or directory`. I isolated the failed kernel cache and passed the checkout's Genode 25.05 prefix on the Make command line. The build then completed.
- The first layout used eight branches of 64 leaves. After compiling successfully it logged `Attempted to invoke a null cap #2097152.`, `Error: seL4_*_Page_Map 0x122000->0x3b32000 returned 2`, `Error: local map in core failed` and `Error: Cnode construction failed`. The run ended with `Error: Test execution timed out`. See `sources/selector-probe01.log` lines 255–265. The alternate 16 × 32 layout booted with the same nominal number of slots.

### What I learned

The first selector belonging to core is `1 << 21`, or 2,097,152. A CNode can have a valid local capability while its branch is still unreachable through the top-level CSpace. The compile-time radix check ensures that a branch fits. It cannot establish whether the first mapping path exists when the allocator needs it.

### What was tricky to build

`Vm_space` fills the third-level CNode before installing it in the VM padding node. CNode construction allocates physical backing. Additional allocator metadata can require a local mapping before the platform constructor has returned. The null first selector, the timing of the failed local mapping and the successful 32-leaf runs support this explanation. The experiment did not instrument the precise allocator call stack.

The run tool can build an optional debug image and a bootable image. The private include skips `debug/core-sel4.a` and acts on the run-directory archive for the final link only. The original package manifest and optional debug link therefore do not identify the replacement archive. Keep the SHA-256 values with any diagnostic image that uses this hook.

### What warrants a second pair of eyes

- Every x86-64 VM space now allocates 264 additional CNodes up front. That costs 1,056 KiB of physical backing and 264 core selectors per address space, plus a 4 KiB larger bitmap and additional CNode metadata. Check total capacity with the full desktop.
- The guest tests exercise dataspace teardown. Browser process replacement and complete protection-domain teardown remain distinct tests.
- A reduction in cache flushes on this synthetic access pattern does not establish a browser speedup. Compare the same browser executable and navigation actions, including possible changes in other warning classes.

### What should be done in the future

- Try the candidate archive in a separate Sculpt image using the tested run-tool include. Preserve the baseline and compare matched browser frames, navigation and warning counts.
- If the complete browser workload benefits, rebuild the normal base package and update its provenance before treating any image as reproducible.

### Code review instructions

1. Read `sources/09-selector-results.md` for the commands, archive digests and the failed proposal. Compare the constructor, `_leaf_cnode`, `_idx_to_sel` and `_revert_cnodes_l3` in `repos/base-sel4/src/core/include/vm_space.h`.
2. Review `scripts/09-selector-test/selector-core.inc` with `tool/run/run` at `build_core_image` and `build_core`. Confirm that the non-debug archive comes from the private build and the target belongs to the run directory.
3. Rebuild and run the pair in a dedicated `tmux -L sculpt-lab` session as documented, then check the log with `check.py`. Verify both runs reach the second pass. The first layout's boot failure demonstrates why a link alone is insufficient.

### Technical details

- The generated kernel configuration kept `CONFIG_WORD_SIZE = 64` and `CONFIG_ROOT_CNODE_SIZE_BITS = 19`. The one-page leaf radix remains seven.
- I enumerated all 65,536 indices using the selector arithmetic. For VM 1 the resulting selectors were distinct and ranged from `0x200000` to `0x23cfff` across 16 branches. Decoding the fields recovered every branch, leaf and entry.
- QEMU used 800 MiB and one virtual CPU. The original core assigned 475 MiB and 523,288 caps to init. The candidate assigned 474 MiB and 523,288 caps. The rounded init banner is a startup observation, separate from the calculated per-VM costs.
- The tested core's SHA-256 is `9fe8a5c299ad5ecb163815a4399d213867e09364cbf8e1316782a0c03a9129d7`. Kernel and test digests, the failed archive and source banner differences are recorded in `sources/09-selector-results.md`.

## Step 14: Reach two public sites and check certificate rejection

I started the single-process browser from the seL4 disk image. The standalone view uses a 960 × 580 content area. Browser input goes through the Genode GUI session and a native toolbar. These tests used the earlier-object Chromium diagnostic and the network supplied by QEMU.

The first page with a visible error in the certificate experiment did not test the condition I intended. Comparing the typed address to the logged origin resolved the discrepancy. The second run established Chromium's handling of an expired chain.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Test real navigation in the complete Sculpt composition and keep the observations distinct from the separate renderer experiment.

**Inferred user intent** — Determine how much of the browsing demonstration works from a guest without Qt and gather reproducible evidence of the remaining failures.

**Commit (code)** — Genode `2ee0252b44e424f60f4c6bfbbc9f2f61748c208d`, `cb4f7ebface7c4f0b2e1bd5e1a8c2cf27f27db4a` and `3912e4c81acb068273fd12bfcb1f8614cbd2c279`.

### What I did

- Compared the original startup with `wb01cap` after increasing the capability allocation of the filesystem serving the selected volume from 400 to 800. Ran the asset-path fix in `wb02`. Captured [the toolbar](../sources/screenshots/web-start.png), [Genode](../sources/screenshots/web-genode-settled.png) and [Wikipedia](../sources/screenshots/web-wiki-later.png). Checked the navigation records against the generation of the first returned frame.

### Why

- A warning identified the selected volume as the process running out of capability slots. I wanted to separate that source of eviction from the startup failure in Chromium. A working local document only exercises the file route.

### What worked

- The selected filesystem went from 224 flushes to zero. Total flushes over those two startup logs fell from 239 to 15. The second guest still stopped with result 1. With the path fix the browser returned generations 1, 2 and 3 for the local page and the two HTTPS origins. The [ordered trace](../sources/browser-guest.txt) preserves the actual request order.

### What didn't work

- Early keystrokes were lost while replacing a URL. The first run visited `pired.badssl.com` and reported -202. I waited after selecting the field, paced the key presses and [verified the corrected address](../sources/screenshots/tls-date-address.png) before sending Return. The resulting [certificate page](../sources/screenshots/tls-date-blocked.png) showed `ERR_CERT_DATE_INVALID` and the serial code was -201. No certificate override was used.

### What I learned

- A successful top-level commit can accompany an error document. The net value, surface generation and visible content each answer a different question.

### What was tricky to build

- The browser and the displayed page share a protection domain in this image. The GUI route gives the browser a real input stream. I used only public destinations and a separate test origin with no account data.

### What warrants a second pair of eyes

- The memory mapping warnings differ by PD and resource. In the completed standalone run, 12 warnings named the browser's selectors. The volume cap adjustment addresses another class of warning.

### What should be done in the future

- Test the new core on the same workload, then recheck public navigation in a build using only the independent GN graph.

### Code review instructions

- Run `python3 scripts/07-check-browser.py sources/wb02.log file:// https://genode.org https://en.wikipedia.org error:https://expired.badssl.com http://10.0.2.2:35041`. Inspect the earlier -202 result before the requested -201. Review `repos/gems/src/app/sculpt_manager/model/partition.h` and `storage.cc` for the selected-volume budget.

### Technical details

- The browser uses `base::PathService::OverrideAndCreateIfNeeded` for an absolute read-only mount with directory creation disabled. [Startup](../sources/browser-startup.txt) and [NSS diagnostics](../sources/nss-root-store.txt) record separate probes. The successful Chromium TLS test used the pinned browser's trust data.

## Step 15: Display changes after navigation by subscribing to the active Viz frame sink

The first public page could display text and images, while the small test origin exposed a presentation bug. An asynchronous fetch updated the DOM without a user action to request a fresh copy of the frame. On screen, the server reply could remain pending after the request had finished.

I changed the way the Genode browser obtains rendered pixels and repeated the same sequence. The new capture path showed two successive replies in the same document, then a failure and a successful retry after a link interruption.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Observe real dynamic content and distinguish a stale browser surface from a network failure.

**Inferred user intent** — Make the graphical browser useful for applications that rely on asynchronous JavaScript updates.

**Commit (code)** — Genode `fd838476d3088d3f2521dd732dc6593144372bd5`. The executable for this test is the diagnostic `wb04`.

### What I did

- Recorded the [initial page](../sources/screenshots/origin-guest.png), [reload](../sources/screenshots/origin-reloaded.png) and [delayed state](../sources/screenshots/origin-delayed.png). I used the existing Chromium `DevToolsVideoConsumer` class to subscribe to the active view's frame sink. Bound the callback to the navigation generation and the browser's weak pointer. Configured ARGB and a fixed viewport size. Cross-compiled the [API probe](../scripts/10-frame-probe.cc).

### Why

- A snapshot requested in response to a key or load event can precede an asynchronous paint. The frame sink already accounts for damage. Polling the entire content area would introduce copies even when the page stayed still.

### What worked

- A [link comparison](../sources/frame-link.txt) differs by exactly the selected browser object. In the integrated guest, [reply 9](../../GENODE-010--integrated-browsing-and-service-recovery/sources/screenshots/stream-ping-one.png) and [reply 10](../../GENODE-010--integrated-browsing-and-service-recovery/sources/screenshots/stream-ping-two.png) both appeared without a navigation. The public article later acquired a diagram without a second navigation.

### What didn't work

- Before the change, the server accepted requests while the visible reply sometimes remained pending. Additional waiting alone did not cause the displayed text to reflect the response.

### What I learned

- The consumer is a local C++ capture client for Viz. No remote debugging port or JavaScript API was added. Captures flow to the browser's own Genode GUI buffer.

### What was tricky to build

- A previous generation can deliver a late frame. The observer must clear the prior consumer on navigation. The checked size, pixel format and frame stride determine how much data can be copied.

### What warrants a second pair of eyes

- This test does not show whether the graphics pipeline remains responsive under sustained animation. It also cannot prove process isolation. The split browser has a separate test.

### What should be done in the future

- Repeat the interaction and resource tests after linking the independently compiled browser. Review behavior when the renderer exits during a frame.

### Code review instructions

- Read `StartFrames`, `Frame` and the navigation handler in `repos/gems/experiments/web_browser/gn/browser.cc`. Compare the two response files in [the link record](../sources/frame-link.txt). Run `bash scripts/06-diagnostic/desktop.sh --frames` from the prepared source tree using the absolute path to this ticket's script.

### Technical details

- The stripped 203,098,032-byte browser has SHA-256 `7d49924cc2c70e5c58c4eed9d5d0825097be446eafca1b9015d45f88ac70a442`. The viewport is 1024 × 932 pixels. Each complete 32-bit frame has 3,817,472 bytes of pixel data before any row padding.

## Step 16: Publish the source-built browser through the normal Sculpt depot

The browser build now consumes the shared Chromium directory and prepares `lab/pkg/web_browser/local` in the source tree. This is the package that standalone Sculpt uses and that `workspace/stage-desktop` extends with the page offer route. The same binary selects its view geometry and optional Genode reporter from the runtime configuration.

I exercised the link and package path with a small test archive while the full source build continued. The test uses the actual Genode application, SDK and three Chromium data files. A single test function replaces the Chromium entry point for this test. The resulting ELF verifies build integration only. It never goes into a guest image.

### Prompt Context

**User prompt (verbatim)** — See Step 1 and the project request in GENODE-005.

**Assistant interpretation** — Make the source build produce the browser package for the standalone and integrated desktop profiles.

**Inferred user intent** — Reproduce the browsing demo from source and keep its JavaScript services and remote web client separately packaged.

**Commit (code)** — `3d10fccc115cf68177287f0c671327955de3565d` in genode-sculpt. The changes are confined to `repos/gems/experiments/web_browser/build` and `src/app/web_browser/target.mk` below that directory.

### What I did

- Compared `blink/build`, `workspace/stage-desktop` and `tool/depot/mk/build_bin_archive`. Verified the target alias in the GN manifest and checked that the archive uses `ar -T`. The SDK's minimal archive probe wrote the magic `!<thin>` and exported `browser_main`.
- Added the browser's four Ninja targets to the existing build command. Used the same six concurrent actions as the shared Blink build and one final Genode link. Kept `publisher` and `stage` unchanged so previous diagnostic packages can still be inspected privately.
- Selected the GNU linker options exercised by the desktop diagnostic. `--no-whole-archive` allows archive extraction by referenced symbols. `--gc-sections` removes unreachable sections, `--no-keep-memory` releases cached input information and `-S` omits debug sections.
- Built the real native wrapper against a disposable test archive and verified package contents, dynamic dependencies, resource bytes, publisher replacement and removal of intermediate files.

### Why

The old command consumed an existing archive and published only below `build/headless-lab/depot`. That required a separate copy before the main source depot could resolve its packages. The new path asks Ninja for the archive and packs together and lets Genode's stock archive rule install the stripped binary.

Keeping the intermediate build directory would avoid some subsequent links. The wb03 diagnostic with this option used 777,240,576 bytes. The related wb04 run with a separate symbol file used 295,682,048 bytes. Their executables differed by 4,096 bytes. The recorded difference in depot space was 481,558,528 bytes. The normal source build keeps only its stripped binary and package inputs. Repeating the command performs the final link again. The large GN object graph remains incremental.

### What worked

- The scratch test resolved `genode_browser:browser`, `headless_lib_data.pak`, `headless_lib_strings.pak` and `icudtl.dat`. Genode compiled the native `main.cc`, linked the thin archive and replaced the previous file in the disposable publisher.
- The archive hash file existed. The temporary Genode build directory and a separate debug archive were absent. The package check accepted all 23 ROM entries and five browser assets. The three data files matched their inputs byte for byte.

### What didn't work

- The previous default required a GN directory argument and left the browser in a private publisher. The integrated profile reads a different depot.
- Negative probes with an absent browser rule and a rule defining `TOOLKIT_QT` each stopped before publisher creation. A shared directory previously configured only for local Blink needs a browser-enabled GN configuration first.

### What I learned

The Ninja product is a thin archive whose members refer to the GN object directory. The Genode archive builder can consume that file in place. The movable deployment inputs are the linked ELF, resource data and package metadata. The shared Chromium object directory must remain available through the link.

### What was tricky to build

With the standard archive cleanup enabled, `local.build/bin/web_browser` disappears before staging. The surviving executable resides in `depot/lab/bin/x86_64/web_browser/local/web_browser`. The existing stage script already knows how to avoid copying a file onto itself.

### What warrants a second pair of eyes

The small archive cannot reveal missing symbols elsewhere in Chromium or prove that a real page renders. Inspect the complete link and boot the resulting image before crediting the new package with the earlier diagnostic browser's network results.

### What should be done in the future

Run the full browser from both deployment profiles. Repeat HTTPS, invalid certificate rejection and frame delivery. The integrated profile also needs a page offer and an explicit confirmation from Folio.

### Code review instructions

1. Compare [the private package test](../scripts/12-browser-build/check.py) with [the measured results](../sources/12-browser-build.txt) and [the prior link sizes](../sources/frame-link.txt).
2. Run the package test in tmux from the Genode root with the three matching data files in one directory. The recorded test used `build/headless-lab/early`.
3. Review the source invocation separately. Standalone builds first call `blink/configure.py --browser`. The integrated desktop first calls `blink/build --browser`, which configures the same graph. Both then invoke `repos/gems/experiments/web_browser/build` without arguments.

### Technical details

```sh
cd /home/manuel/code/others/sculpt-lab/source
ticket=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode
build/venv/bin/python3 -uB "$ticket/scripts/12-browser-build/check.py" build/headless-lab/early
```

The test copies the application under a temporary project root and directs both Ninja and the Genode archive builder there. The real Chromium manifest and published packages stay untouched.
