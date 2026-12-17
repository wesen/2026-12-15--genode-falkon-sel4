---
Title: Building a Qt-free Chromium desktop for Genode
Ticket: GENODE-005
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/native_html/build-v8.py
      Note: Standalone engine baseline
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/sculpt/deploy/native_duo
      Note: Existing deployment
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/scripts/10-blink-core.py
      Note: Original GN audit
ExternalSources: []
Summary: A source-level guide to the engine, the component model, the desktop and the browser experiments.
LastUpdated: 2026-12-17T13:46:49.88055676-05:00
WhatFor: Train a new contributor and define evidence for five milestones.
WhenToUse: Before porting, testing or reviewing the desktop.
---

# Building a Qt-free Chromium desktop for Genode

## 1. What the demonstration must establish

The demonstration follows one user task. You open the browser, search a public catalog, inspect a product, and choose Save. A local collection updates. You switch to the JavaScript console, inspect that collection and change a note. The monitor shows the resources assigned to the browser and to each service. Restarting the browser leaves the console, the collection and the desktop running. After a cold boot the collection still contains that product. A site that requests sign-in can use its ordinary web account flow, subject to a separate qualification test.

This is a research plan and an implementation guide. The existing guest can perform only parts of that sequence. The purpose of each experiment below is to distinguish what works from what merely compiled. In particular, a photograph of a sign-in form would establish almost nothing about session persistence, process isolation or authentication.

Two programming models coexist. A headless service starts a V8 isolate and evaluates a local script. A graphical component starts Chromium's Blink renderer. The JavaScript that owns its application state runs in the same document context as the JavaScript that observes DOM events. A function can close over a live object and update its element directly. Consumers in other components receive explicit messages. Each component can exit without requiring another process to unwind its JavaScript stack.

One policy decision determines whether this design can safely admit websites. A trusted package gets only the Genode operations that its deployment routes to it. Internet documents get none of those operations. The browser is another application with an independent lifetime and a much more complicated internal process tree.

### Domain and terminology

The initial target is the existing x86-64 PC Sculpt image under QEMU/KVM, with seL4 as the acceptance kernel. The reference run uses one virtual CPU, 8192 MiB of guest RAM, a 1024 by 768 VGA display, an e1000 interface on QEMU user networking, a keyboard and a mouse. These are the settings in GENODE-004, `scripts/01-boot-native.sh`. A run on Genode's base-hw kernel is useful for localizing a fault. Record it as such when comparing it to seL4.

The trusted applications are versioned local bundles under our control. They use HTML, CSS, JavaScript and local fonts. The first graphical test has one top-level document, inline resources, editable text, a button, key events and ordinary synchronous JavaScript. The desktop extends that domain to the views and control flows below. The browser accepts user-driven HTTPS navigation including redirects, page subresources, scripting, scrolling, form input, links, cookies and history. Network data and messages received from a web renderer are untrusted even when the site uses HTTPS.

The words in the following list have precise meanings throughout this guide.

- **Component** means a Genode program instance with a protection domain, resource account and sessions obtained from its parent. A binary can supply several components.
- **Capability** is a reference conferring the ability to invoke an object. A human-readable label participates in the parent's routing policy. It does not by itself confer that authority.
- **Isolate** denotes a V8 engine instance with its own managed heap. A **context** supplies a global environment. Two contexts can exist inside one isolate, so a count of isolates cannot establish object identity.
- **Blink** implements the browser document model, style, layout, events and much of the web platform. **Skia** executes drawing operations. **V8** executes JavaScript. Chromium's **Content** module supplies browser and renderer coordination, navigation and related web services. See the [Blink project](https://www.chromium.org/blink/), [V8 embedding guide](https://v8.dev/docs/embed) and [Content overview](https://chromium.googlesource.com/chromium/src/+/main/content/README.md).
- **Qt-free** describes the running component stack and the build dependency graph we ship. Our initial source archive was distributed for Qt WebEngine. The name of that distribution says little about the libraries in a given target. We will record build flags, input provenance, link maps, ELF dependencies and the image contents.
- **Native** means that the application runs as a Genode component on the chosen kernel. Existing components use Genode's libc, VFS, C++ runtime and selected POSIX interfaces. This work removes Qt and the need for a Linux guest. Eliminating every POSIX call is separate research.

### Starting evidence

| Prior ticket | What ran or was measured | What remains open |
|---|---|---|
| GENODE-001 and 002 | Boot, QEMU network, a packaged browser followed by a source build of the Sculpt and Falkon stack | Qt-free Chromium, local bindings and safe account use |
| GENODE-003 | Two independent local HTML counters using Qt WebEngine | Removing Qt while retaining Chromium rendering |
| GENODE-004 | Standalone V8 with Gumbo and litehtml in two separate windows, input and survival after closing one client | Real Blink DOM, web platform and Content |
| GENODE-004 graph audit | GN produced a Qt-free core build plan. The dry run listed 20,051 actions and all 19,704 named source inputs were present | Executing the generators, compiling, linking, booting and painting |

The source baseline is `wesen/genode-sculpt` at `e0f1fc43202885fb2348217676490a0f2725f8fd`. The research repository pins it at `genode/`. In source paths below the current directory is that Genode tree. The working build on the original host lives at `/home/manuel/code/others/sculpt-lab/source`. That checkout carries ignored build products. A fresh submodule checkout needs the depot and tools prepared as in GENODE-002 and GENODE-004.

## 2. From the kernel to a document

A kernel allocates and separates resources. Genode layers component creation and service routing above it. Sculpt is a configured Genode system with drivers, deployment management, storage and a graphical session. In the existing experiment the user sees the system manager first. The F12 action switches between the manager and the desktop. The deployed components continue to run while the manager is visible.

```text
Host Linux                         Guest PC
QEMU + KVM               +-----------------------------+
virtual CPU, RAM, disk ->| seL4                        |
VGA, e1000, PS/2        |   core and init              |
                         |     Sculpt runtime           |
                         |       GUI, input, drivers    |
                         |       runtime state reports  |
                         |       component routes       |
                         +--------+-----------+---------+
                                  |           |
                         local components    browser
                         +--------------+   +-----------+
                         | Blink shell  |   | controls  |
                         | V8 console   |   | Content   |
                         | V8 store     |   | renderer  |
                         | V8 notices   |   | network   |
                         | V8 monitor   |   | profile   |
                         +--------------+   +-----------+
```

This is a responsibility diagram. A vertical connection represents a set of routed sessions, not a shared address space. The browser portion is the target architecture. Its browser process must mediate page access to storage, network and the user's interface. Rendering an unprivileged web page in a process separate from the local desktop is a prerequisite. Isolating that renderer from the browser's own trusted operations requires additional work.

### Read the existing guest in boot order

1. Open `tool/build-sculpt-source`. Identify the source closure, the selected profile, the boot modules and the disk image step. The depot splits packages into a runtime description, binary archives and raw resources. For example, `lab/pkg/native_alpha/local` and `lab/pkg/native_beta/local` can select separate data while sharing a binary.
2. Open `repos/gems/sculpt/native-pc.sculpt` and follow `deploy: native_duo` to `repos/gems/sculpt/deploy/native_duo`. Each `child` names a program instance. The child must receive the sessions declared by its package. A user changing the page's JavaScript cannot amend this deployment policy.
3. Follow `option/duo_wm` in the same directory. The window manager exports Gui, the layouter reads a window list and produces placement decisions, the decorator supplies decorations and margins. A view has position, extent and a place in the stacking order. A framebuffer is the memory from which the view displays pixels. The two lifetimes can differ.
4. Inspect `repos/gems/experiments/native_html/pkg/runtime` and `raw/native.config`. Read the ROM file list, the VFS mounts, the libc configuration and the session requirements separately. Shipping a data file in an archive does not automatically make the path visible to libc.
5. Follow `Libc::Component::construct`, the persistent main object and the input signal in `repos/gems/experiments/native_html/src/app/native_html/main.cc`. The object holding the mapping must outlive every callback that uses the pixels. Calls into imported libc code from entrypoint callbacks belong inside `Libc::with_libc`.

A good first exercise is to trace Enter in the second counter. Identify the instance that owns the GUI session, the handler that updates the amount, the context that executes the script and the call that refreshes the screen. In the new host Blink will perform hit testing, DOM event dispatch and style calculation. The session and protected-memory boundaries remain.

## 3. The engine build

### Establish the graph before fixing compiler errors

The pinned port supplies Chromium 122.0.6261.171 with V8 12.2.281.28 under `depot/cproc/src/qt6_webengine/2026-10-27-a/src/lib/qt6_webengine/src/3rdparty/chromium`. In this chapter `C/` denotes that directory, or its private source overlay. Do not edit a source file through a symlink in an overlay. Create a private path for each change, apply a checked patch and keep all siblings pointed at the immutable inputs.

The host must run the build tools. Chromium's GN generates Ninja rules. On Linux, compilers build tools such as Torque and the V8 snapshot generator. Genode's cross compiler then consumes their outputs alongside target source. A generated host executable can run successfully even if its generated data is incompatible with the target runtime. Keep the V8 options used by the host snapshot tool and the target consistent.

```text
pinned source + local patches
            |
            GN --------> Ninja files, compile flags
            |                  |
   host toolchain       target toolchain
   Torque, generators   x86-64 Genode C/C++
            |                  |
            +--> generated ----+
                 code + data    |
                          Blink + V8 + Skia
                          application entry
                                 |
                       Genode component ELF
                                 |
                     pkg + bin + raw archives
                                 |
                       Sculpt image readback
```

The Genode toolchain in `repos/gems/experiments/native_html/gn/BUILD.gn` uses the FreeBSD configuration for libc declarations, the Genode headers, `__GENODE__`, PIC and the large x86-64 code model. The cross compiler and linked ABI are decisive. Keep host Linux headers out of target compilation. In `build-v8.py` inspect the private copies and `v8-genode.patch`. The earlier V8 port dealt with aligned virtual memory and partial unmapping. Blink has additional allocators and threads. Measure their demand and fault paths independently.

### Select the first linkable unit

The smallest existing solution uses the earlier litehtml client. It has no Blink event model. Linking the old Qt host would restore that model at the cost of the dependency we agreed to remove. The proposed first unit is `//third_party/blink/renderer/controller:controller` plus a small embedding translation unit built with Blink's own include paths and flags. The controller brings in platform, core, modules and initialization. Building `core` alone omits that initialization. The source target's GN visibility belongs under `//third_party/blink/*`. Put the private embedding target there and use `//third_party/blink/renderer:inside_blink` as required by this revision.

Start with the argument set in GENODE-004 `scripts/10-blink-core.py`. Generate a private graph with Qt and Gtk disabled, headless Ozone, software rendering and the Genode host and target toolchains. Check the resolved arguments and generated rules for the actual target. Ozone's headless implementation removes desktop-platform dependencies. It does not provide Genode GUI output. The local component will supply that output.

```sh
# Existing audit tree, after GENODE-004 preparation
out=build/blink-core-audit/out
ninja -C "$out" -n third_party/blink/renderer/core:core
ninja -C "$out" -t inputs headless_lib | wc -l
```

An input count checks the declared graph. It cannot expose every file a script opens dynamically. The preliminary headless audit lists 30,449 named source paths and 301 missing paths in this distribution. Most belong to sync, translate, invalidation and phone-number components. Follow the edge from the consumer through `C/headless/BUILD.gn` before pruning anything. Disable unused product features with the branch's existing arguments, or supply required source at the matching revision. An absent site-isolation, TLS or cookie implementation cannot be replaced with a successful return value.

Use the actual GN closure for the link. Chromium emits object files directly as well as static archives. A thin archive refers back to individual object paths. Copying only the archive can make a subsequent link fail. Link the application with the Genode build system to retain its startup code, dynamic linker and libc conventions. Use a map file to determine why a library was pulled in. Check `readelf -d` on every shipped ELF and the image archive manifest. An ELF can contain statically linked code absent from `DT_NEEDED`, which is why both checks matter.

### Reproducible evidence

The build log should name the source revision, patch set, toolchain path, target and actual command. Save generated arguments and an inventory of linked inputs. Track the size of the binary, its mapped data and live RAM separately. For the earlier two-window run the measured seL4 client use was about 36.14 MiB and 418 capabilities each even though the package declared a 2 GiB budget. Use the measured peak when deciding how many Blink and service instances fit. Never multiply the file size by the client count to estimate live resource use.

## 4. One live JavaScript realm for a graphical app

### Why the initialization order matters

The standalone V8 host already knows how to execute a local script. Blink also manages an isolate, a main-world context for each document, DOM wrappers and garbage-collected native objects. Installing a second V8 context and forwarding each click to it would break object identity and duplicate part of the DOM. Let Blink create the graphical context. Install the component's small set of native functions in that context before the application runs. The service version keeps its existing standalone initialization.

The useful reference is `C/third_party/blink/renderer/core/testing/dummy_page_holder.cc`. Read its construction order, then implement only the required pieces in the port. A testing helper that installs a mock URL loader is unsuitable for a network browser. Its page initialization is still an effective way to isolate the first local paint experiment.

| Phase | Source in the pinned Chromium tree | Responsibility |
|---|---|---|
| Process | `base/command_line.h`, `base/task/single_thread_task_executor.h`, `base/i18n/icu_util.h` | Process options, task runner, ICU data and loop |
| Engine | `third_party/blink/renderer/controller/blink_initializer.cc`, `third_party/blink/public/platform/platform.h` | Platform callbacks, Blink modules and main-thread isolate |
| Resource data | `ui/base/resource/resource_bundle.h`, `third_party/blink/renderer/core/css/css_default_style_sheets.cc` | Default style sheets, required packaged resources and fonts |
| Frame | `third_party/blink/renderer/core/loader/empty_clients.h`, `core/frame/local_frame.h` under the renderer | Page, frame client, local frame, view and focus |
| Binding | `third_party/blink/renderer/bindings/core/v8/local_window_proxy.cc` | Context creation, main world and release callback |
| Paint | `third_party/blink/renderer/core/frame/local_frame_view.cc`, `cc/paint/paint_record.h` | Recalculate layout and replay recorded painting into Skia |

The following is pseudocode for the local experiment. The exact platform startup calls depend on the selected scheduler. In this branch the simple main-thread scheduler returns a null agent group from `CreateAgentGroupScheduler`. Supply the appropriate scheduler explicitly. The public dummy scheduler in `renderer/platform/scheduler/public/dummy_schedulers.h` can isolate an initial synchronous paint. Timers, selection and asynchronous tasks require a running task pump.

```text
start component on its owning entrypoint
    open the packaged data files and GUI session
    initialize base, ICU, task runner and Mojo support
    initialize the Blink platform and main-thread isolate
    create an agent group, Page and LocalFrame
    install the frame client before committing the app document
    set viewport size and allow script
    commit the trusted local HTML and give the frame focus
    process ready tasks and paint

on main world creation for this packaged document
    bind the fixed operations allowed for this component
    remember the context only for its lifetime

on input or service notification
    enter libc and the owning thread
    dispatch the event into the same live document
    service the scheduled tasks and microtasks
    update lifecycle phases and replay the paint record
    publish the resulting pixels through Gui

on document release
    cancel callbacks into that generation of the document
    release persistent handles before disposing their owner
```

For the initial commit examine `WebNavigationParams::CreateWithHTMLStringForTesting` and `FrameLoader::CommitNavigation` in the checkout. The empty frame client cannot perform general URL loads. Keep the initial document self-contained. Supply the platform resource methods for the default HTML style sheets and ensure the font manager can find a real font through the component's VFS. An all-white frame can indicate an empty source, empty paint record, clipped canvas, missing data or an unpublished buffer. Log each boundary separately.

### Make the semantics observable

In the first app, initialize a model in the program and give its click handler a closure over that model. A callback from the host must see the original object and DOM node. This example illustrates the proposed API. It belongs only to trusted local documents.

```js
const node = document.querySelector("output")
const model = { count: 41, node }
const objects = new WeakSet([model, node])
function update() {
  model.count += 1
  model.node.textContent = String(model.count)
  if (objects.has(model) && objects.has(model.node) &&
      document.querySelector("output") === model.node) {
    system.publish(String(model.count))
  }
}
document.querySelector("button").addEventListener("click", update)
```

The positive test requires the DOM mutation, the expected Report value and the visible new number after a real input event. A separate native invocation of a retained function should check the same identities again. Run another instance with its own count and verify it remains unchanged. A renderer that only prints a predetermined string cannot satisfy those results.

### Take an input event all the way to memory

Genode provides coordinates and key changes through a GUI connection. Convert screen coordinates to view-local CSS pixels once. Translate focus, button state, modifiers, key identity and generated text into Blink input events. Deliver the press and release in order. A key that edits a field and a key that activates a shortcut have different observable effects. Test selection, deletion, Tab, Enter, Escape and ordinary pointer activation. A key sequence should produce one action per activation.

For a CPU paint, update the view through `LocalFrameView::UpdateAllLifecyclePhases`. Replay `GetPaintRecord()` on an SkCanvas backed by a compatible pixel buffer. Check the width, height, stride, allocation bounds and actual channel order before writing. The framebuffer session defines the format. Start with one complete repaint per change because the previous display is small enough to test it directly. At 1024 by 768 and four bytes per pixel a full surface holds 3,145,728 bytes. Measure CPU time and copied bytes before introducing dirty rectangles. Paint a colored patch and text together so a channel-order failure and a font-loading failure are distinguishable.

## 5. Services and the state they own

### Keep authority narrow

The simplest desktop can store the entire shopping list in one document. Reloading the document would then discard the list and crash recovery would require duplicating persistence logic in every app. Instead make one headless V8 instance the owner of the collection. Instantiate the same executable with different script ROMs and routes for notifications and resource monitoring. Run the interactive console in its own component. Give each executable a role-specific local program. Sharing a binary never grants a session.

| Component | Authority | Publishes |
|---|---|---|
| Collection | Dedicated writable storage and its own request input | Committed collection, revision and acknowledgment |
| Notifications | Read-only collection changes | Bounded latest notice and originating revision |
| Monitor | Read-only runtime state | Per-child resource readings and lifecycle |
| Desktop | Gui, selected state and action routes | Explicit local user actions |
| Console | Its own context and permitted queries | Evaluated output and requested edits |
| Browser | Browser-only network and profile, its GUI | User-confirmed public item metadata via trusted controls |

This is the desired end state. Keep the initial set of routes minimal and record each extension in the deployed profile. Avoid an unrestricted file API in every JS context. A storage service can provide the list operations the desktop needs. A small console evaluates user input only inside its own designated component. Use ordinary text for page titles, log messages and console results. Never interpolate an untrusted string into executable source, HTML or a deployment document.

### A Report carries state

A Genode Report writer submits a byte sequence. A ROM reader attaches a dataspace and can request a signal when it changes. The `report_rom` component connects these interfaces using explicit label policies. Look at `repos/gems/recipes/pkg/file_vault/runtime` for an actual pairing, and `repos/os/src/test/report_rom/main.cc` for the C++ calls. The example below is a routing sketch with the labels a private broker should see. Confirm them against the generated init configuration.

```text
panel       Report request  ----> private report_rom
store       ROM request     <---- policy uses panel -> request
store       Report state    ----> private report_rom
panel       ROM state       <---- policy uses store -> state
notices     ROM collection  <---- policy uses store -> state
```

Use one writer for each label. A signal says the snapshot may have changed. A second write can replace the first before a reader runs. A reader might also retain an attachment from an earlier writer. Do not count signals as operations or use an old attachment as evidence of liveness. For one editing client the cheapest reliable protocol is one outstanding user command at a time and an explicit acknowledgment in the state snapshot. Additional writers need separate slots and acknowledgment fields. The store's entrypoint serializes accepted operations.

```text
panel                         store                      notices
  | save item, request r        |                           |
  |---------------------------->|                           |
  |                             | validate, deduplicate     |
  |                             | update private file       |
  |                             | publish revision v        |
  |<----------------------------+-------------------------->|
  | state(v), ack(r)            |             notice for v  |
  | draw committed collection   |                           |
```

A concrete record might contain `{client:"panel", request:7, action:"save", title:"Field guide", url:"https://example.org/"}`. The client's identity comes from the route, not a claim in that record. Use a generation as well as a sequence when the writer can restart. The store can return `{revision:12, ack:7, items:[...]}` to that client. The revision identifies a material change to the collection. The acknowledgment identifies receipt of a particular request. Saving an already present item need not create a duplicate notice.

Inside each component, attach `Genode::Attached_rom_dataspace`, install `sigh` and read the initial snapshot. On a signal, call `update` and re-read the attached bytes before invoking JS. Copy data retained across an update. Use `Genode::Expanding_reporter::generate` for bounded XML records. Set the actual size budget from the largest supported record and the configured session resources. Apply limits before parsing untrusted input. Use the existing XML encoding and the JS runtime's serialization functions. Keep the native surface specific to the role.

### Storage, time and process state

The existing deployment includes `recall_fs`. A store can request `+ fs recall | + child recall_fs` with a writable File_system requirement. Mount it at `/data` using `+ dir data | + fs | label: recall -> / | writeable: yes` in the component VFS. The final path element selects the root. Inspect `repos/os/recipes/pkg/recall_fs/runtime` and `repos/os/src/lib/vfs/fs_file_system.h`. Verify the backing storage is the intended disk. A RAM-backed default filesystem cannot demonstrate cold persistence.

Write a complete record to a private temporary file, close it, replace the current file with the supported filesystem operation, then publish. Probe the backend's rename and sync behavior before describing a write as durable. Test in stages. Kill the reader, restart the writer, then stop QEMU and boot again against the same writable overlay. The historical `snapshot=on` option deliberately discards guest writes on exit. A persistent qcow2 overlay over an immutable base permits a second boot without altering the baseline.

For resource telemetry follow `repos/gems/sculpt/option/sculpt` and `repos/gems/run/sculpt.run`. The existing `runtime_state` ROM can receive the parent’s `state`. It includes child RAM and capability accounting with a configured report delay of 2,000 ms. Display the reported used and assigned quantities with their units. Mark stale readings when a service disappears. CPU usage requires TRACE data. Do not infer it from the delay or draw an invented graph.

Sculpt already restarts deployed components through a child version change. Inspect `repos/gems/src/app/sculpt_manager/main.cc`, especially `_handle_runtime_state` and `restart_deployed_component`. Use the manager for the first restart and check version or instance identity before claiming a replacement. If a desktop action is needed, authorize just the designated child through its supervisor. A general-purpose write route to the entire system configuration would let a local UI change all other compartments.

## 6. A desktop designed for the guest display

The visual goal is a clean, elegant workspace. The primary task is comparing a page and a local collection. It needs a large reading surface, a clear selection and a short route back to the services. At the reference resolution the browser and collection should dominate. The console and monitor can occupy the same secondary area at different times. Independent processes can stay alive while their views are hidden.

```text
+--------------------------------------------------------+
| Workspace     Browse    Saved    Console    System   o |
+----------------------------------+---------------------+
| <  >   address             Save  | Saved               |
|----------------------------------|                     |
|                                  | Field guide         |
|                                  | example.org         |
|        current page              |                     |
|                                  | Edit note           |
|                                  |                     |
|                                  | Last update         |
+----------------------------------+---------------------+
```

This is a hierarchy sketch, not an instruction to draw a browser-shaped rectangle while a page is unavailable. If no browser is running, show the real collection and service status. Give every visible affordance an action, a keyboard path where applicable and an unambiguous result. Do not draw fake operating-system buttons, decorative metrics, fictional notifications or connectivity badges inferred from a configured network route.

Use one readable, locally packaged type family with distinct weights, a monospace face for code and measured numbers, neutral surfaces, dark text and one controlled accent. Distinguish focus from selection by geometry as well as color. Use consistent icon strokes with text for uncommon actions. Give the page and editor the space saved by removing redundant headings, nested cards and repeated borders. Show a short explanation in a truly empty collection. Make an offline page, a pending save and a completed save visibly different. Long titles and URLs wrap or truncate without moving the primary actions off screen.

Design in the target coordinate system. Begin with the actual available area after the window manager applies its margins. Use a small number of stable view rectangles. A single full-screen canvas with every application inside it is simpler to position but would hide whether two clients can survive independently. Use separate GUI sessions for independent graphical clients, and use the existing layouter and view stacking to control their presentation. Where navigation selects a panel inside one app, use normal DOM focus and form semantics. The browser's human-controlled area must remain distinguishable from page content.

Build a visual test set consisting of a first boot, populated collection, edited note, keyboard focus, active console, monitor sample, browser load and browser loss. Capture the entire guest framebuffer from the QEMU monitor. Compare it at native resolution to check baseline alignment, hierarchy, clipping, contrast, icon size and focus. Prove each interaction with both a changed frame and the corresponding state. A host rendering of the same HTML is useful for iteration but cannot qualify a guest milestone.

## 7. The web browser is a separate embedder

### The work that a local document omits

A local document can be supplied as known bytes. A browser must schedule loads, validate certificates, resolve URLs, follow redirects, enforce origin policies, coordinate subframes, maintain history and manage cookie state. It must do this while the page runs code that the system operator did not write. Downloading an HTML string and assigning it to the trusted desktop would run that code with the desktop's privileges. Even an apparently harmless remote image can introduce networking into the trusted renderer. Keep those dependencies out of its deployment.

The initial browser candidate is Chromium Content with a small Genode host. The pinned `C/content/README.md` distinguishes Content's platform implementation from Chrome's product features. The alternative is the packaged Headless shell. Its build graph includes product dependencies missing from this source archive. A separate inventory of `content:content` found 44 missing source paths out of 28,870, versus 301 out of 30,449 for `headless_lib`. These counts justify starting with Content. They do not establish that a browser can yet run. A normal navigation needs many more runtime services than a graph traversal can measure.

Read these interfaces in the local checkout before applying a recipe from a different Chromium release.

- `C/content/public/app/content_main.h` and `content_main_delegate.h` give the process startup interface and delegation points.
- `C/content/public/browser/content_browser_client.h` identifies the browser-side policy boundary. `browser_context.h` owns the profile context. `storage_partition.h` describes access to origin storage and the network context.
- `C/content/public/browser/web_contents.h` owns a navigable content surface. Follow `GetController()` to `navigation_controller.h`. Use `WebContentsObserver` to distinguish commits, failures, title changes and renderer termination.
- `C/content/public/browser/render_widget_host_view.h` is a starting point for surface size, focus and frame capture. The port needs software output and input dispatch. The local page's direct Skia playback does not replace Content's frame submission.
- `C/content/shell/` and `C/headless/` are examples of embedder responsibilities. Check which files the port actually includes. `C/build/args/headless.gn` documents the optional preferences, policy and command features.

### Process launch and transport are implementation tasks

Genode creates child components through a parent and routed sessions. Chromium's desktop process launcher and IPC transport expect host-specific primitives. Trace the selected port's code for child startup, inherited handles, shared buffers, readiness and termination. Test the first transport with two harmless components before depending on it for the browser. Use Genode's shared dataspaces for bounded shared buffers and explicit session capabilities for communication. Validate sizes and rights on both sides, and preserve Chromium's own message validation. A port that cannot start the renderer or enforce these boundaries must label its test configuration accordingly.

```text
trusted local app       user-controlled browser UI
    |                        | navigation command
    |                        v
    |                 browser process ---- browser profile
    |                    |       |
    |            IPC and frames  +-------- network service
    |                    |                      |
    |             web renderer(s)              TLS
    |             Blink + page V8               |
    |                    |                  public site
    |  confirmed item    |
    +<--- trusted UI ----+
```

The arrow to the collection originates in a trusted action. The website cannot request a privileged save. Use the browser's last committed top-level URL, a display title and optional user-entered notes. Strip credentials and sensitive query material before saving. Parse the URL with Chromium's own URL library. Treat the title as untrusted text and constrain record size to the receiving buffer. Do not let a page choose a filesystem path, executable, component name or service endpoint. Never pass cookies or account identifiers to the collection.

The original Falkon experiment ran with a single process and an inactive Chromium sandbox. It establishes useful facts about Genode networking, fonts and the VFS. That configuration falls short of account qualification. The new work must test renderer isolation and check the support status of the actual engine before any personal use. Chromium's [renderer security guidance](https://chromium.googlesource.com/chromium/src/+/main/docs/security/compromised-renderers.md) explains why privileged code must treat renderer messages as untrusted. The age of the 122 source pin is an additional limitation. A functioning lab result does not establish that this engine is appropriate for a real account.

### Test the network one observable at a time

Use the prior system's clock and QEMU network configuration. Verify that the guest obtained a usable network route and a correct clock. Load a stable public HTTPS page with recognizable text. Verify the committed origin, page content and certificate result. Navigate away, use Back, resize or scroll and activate a link. Repeat after disconnecting the browser's network route. A cached page alone cannot prove that network access remains available. Use a fresh controlled resource and a server-side observation to distinguish a new fetch from a cached hit.

Use a self-controlled web origin with disposable demonstration data to exercise an ordinary sign-in, navigation, refresh and sign-out. The test should assert the visible signed-in or signed-out state from the application. It should also check a second clean profile and a restart if persistent sign-in was requested. Use the browser's ordinary cookie machinery. Never copy session material, record sensitive form input or disable certificate verification. Preserve only sanitized public diagnostics. An external service chooses its own supported browsers and authentication requirements.

For the public Amazon trial, separate landing page, search, result navigation, item rendering, ordinary sign-in UI and an authenticated account result. Record date, location in the UI, outcome and the precise last confirmed transition. A challenge, unsupported browser or access screen is a result to report. Do not attempt to work around it. A controlled sign-in proves compatibility with the controlled application only. A personal account test requires suitable isolation, a maintained engine, the user's direct participation and a separate decision to proceed. Leave purchases, payment entry and account changes out of the experiment.

## 8. Implementation sequence and acceptance evidence

Each milestone has a separate ticket, its own design, a chronological diary and a matching report when its result is demonstrated. The engine and service work share source preparation but can proceed independently. The desktop depends on both. Network qualification depends on the browser implementation. Do not block a service test on missing browser code.

| Ticket | Significant result | Evidence required |
|---|---|---|
| GENODE-006 | Qt-free Blink in a graphical Genode component | Cross-build log and link inventory, seL4 boot, real DOM input and repaint, object identity and screenshot |
| GENODE-007 | Independent V8 services | Distinct instances, routed changes, measured accounting, persisted state and restart evidence |
| GENODE-008 | Polished local desktop | Working collection, console and monitor, focus and notification behavior, live VM captures, surviving clients |
| GENODE-009 | Independent Chromium browser | Qt-free Content host, visible HTTPS, input and history, process and storage boundaries, network interruption and recovery |
| GENODE-010 | Integrated browsing and local services | Save a real public page by explicit action, restart the browser, verify local state, exercise sign-in in a controlled profile and report site results separately |

### Suggested laboratory procedure

Keep build and VM sessions in the named tmux server. Run commands from the Genode source root. Save outputs in the relevant ticket's `sources/` directory and small reproducible scripts in `scripts/`. The following commands inspect the historical baseline. The milestone tickets will carry the actual build and boot command lines for new profiles.

```sh
git rev-parse HEAD
git status --short
git remote -v
df -h .
tmux -L sculpt-lab list-sessions
head -40 tool/build-sculpt-source
head -60 tool/check-sculpt-image
```

For each new image, read back the archives from the final disk. Compare their hashes to the source-built output. Boot that exact file and identify its kernel in the serial log. Wait for the application readiness message before sending user input. Capture a framebuffer before and after each decisive action. Save a short record of the input sequence, observed revisions and guest resource measurements. The historical GENODE-004 `scripts/03-capture.py` illustrates Unix monitor access. Keep private interaction out of serial logs and screenshots.

When a change fails, localize it before widening the patch. The first failing tool is especially informative in a cross build.

| Observation | Next investigation |
|---|---|
| Generator missing an input | Inspect the target edge, actual source revision, host interpreter and working directory |
| Host tool will not execute | Inspect its ELF machine and interpreter and which toolchain built it |
| Undefined symbol at final link | Follow references through direct objects and thin archives, then inspect the owning platform implementation |
| Guest faults during initialization | Correlate the fault with the unstripped ELF, the last phase marker, stack budget and memory maps |
| Script ran but no pixels changed | Compare DOM state, layout dimensions, record bounds, canvas bytes and the GUI refresh rectangle |
| Save appears then disappears | Check the store acknowledgment, reader snapshot, storage root and the disk overlay used on the next boot |
| Service numbers look frozen | Compare the runtime report generation, child identity and configured report delay |
| Website does not finish loading | Separate navigation failure, TLS, renderer termination, subresource errors and site policy |

### How to review the final demonstration

Ask three independent questions. First, which process ran this JavaScript, and did it operate on the same DOM wrapper that received the event? Second, which component held the authority to perform the action, and how did another process learn its outcome? Third, what evidence survived a process restart or a second boot? The answers should refer to code, a route and a measured observation. A single screenshot cannot answer all three.

### Later

- Direct hardware validation needs a chosen board, drivers and separate boot evidence.
- Removing libc and every POSIX dependency changes the engine portability layer and exceeds this Qt-removal experiment.
- Hardware-accelerated composition requires a separate graphics and synchronization investigation after software output works.
- A maintained Chromium update process is required before considering the result for everyday personal browsing.
- Extensions, account synchronization and purchase flows add product behavior beyond this demonstration.
