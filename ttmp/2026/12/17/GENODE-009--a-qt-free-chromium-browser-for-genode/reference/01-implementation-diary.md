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
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/01-browser-syntax.py
      Note: GN target compiler probe
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/02-browser-start-host.py
      Note: Offline host-only start document test
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/03-browser-package.py
      Note: Runtime HID and dynamic dependency checks
    - Path: repo://ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode/sources/browser-graph.txt
      Note: First full GN inventory and effective flags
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
