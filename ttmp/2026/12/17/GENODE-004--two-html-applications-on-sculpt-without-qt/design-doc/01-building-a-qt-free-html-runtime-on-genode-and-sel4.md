---
Title: Building a Qt free HTML runtime on Genode and seL4
Ticket: GENODE-004
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/experiments/html_window/raw/index.html
      Note: Original form and JavaScript
    - Path: repo://ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/sources/qt-audit.txt
      Note: ELF and GN baseline
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/headless-inputs.txt
      Note: Corrected Headless inventory with quoted paths decoded
ExternalSources: []
Summary: Design and interfaces for two trusted HTML documents in separate native Sculpt components.
LastUpdated: 2026-12-17T10:17:14.829641598-05:00
WhatFor: Understand the page, Genode services, layout and V8 integration before building.
WhenToUse: Begin here, then use the implementation chapter for the final build.
---

# Building a Qt free HTML runtime on Genode and seL4

## The experiment you will inherit

The desktop contains two windows. Alpha displays 41 and an amount of 1. Beta displays 100 and an amount of 10. The first Enter in Alpha must display 42. After selecting Beta, Enter must display 110. Closing one window must leave the other able to submit its form. The program that launched each application must observe its exit. We will keep these behaviors while removing Qt from the running applications and their disk deployment.

This design was written before implementation. The inventory below was corrected after checking every path. The [implementation chapter](../reference/02-from-the-first-allocator-fault-to-a-standalone-genode-v8-build.md) explains the change from reusing existing objects to building V8 independently. The baseline is the Genode branch `sculpt-source` at `fbd6d925b86900954e22a923b847aeef0bde3afd`. GENODE-003 contains the original captures, measurements, and the failure cases that motivate the tests. The chronological implementation diary in GENODE-004 distinguishes measured results from this plan. Start by reading the original page at `repos/gems/experiments/html_window/raw/index.html`. It is short enough to follow every change to the document.

You will work at three different levels. The **page** contains markup, styles and the program that performs addition. The **host** supplies a document model, runs the page program and presents the result. The **desktop** chooses which application has focus, places the views and controls each component's lifetime. Each has an independent source of evidence. Read the output element, check the changed client pixels and look for a parent exit record.

### What this first runtime supports

The input domain is the pair of locally packaged UTF-8 documents produced from the existing counter template. Each page has a form with a numeric input, a submit button, one output element, a dimension label, an event label and a synchronous inline script. The initial client area is 464 by 480 pixels. The recorded display is 1024 by 768. The reference keyboard sequence uses the focused input, Enter, desktop switching and Ctrl+Q. An editable amount and activation of the visible Add button are useful additional controls to test.

The program supplies the page operations used by these documents. The host will execute the original inline JavaScript under Chromium's V8. The layout engine will be litehtml, a C++ HTML and CSS library with a host drawing interface. Some CSS syntax and default form control rendering differ from Blink. Record presentation adjustments separately from the arithmetic. Do not move the addition, starting values or increments into native code. A static screen of two counters would answer a different question.

These are trusted ROM documents. We do not supply arbitrary sites, downloads, browser extensions, general web storage or a script API for Genode capabilities. Keeping the component's service list small will help determine what it actually uses. The current scope says nothing about executing untrusted pages safely. We retain Genode libc for the C++ runtime and imported libraries. Qt removal and removal of the POSIX dependencies have separate implementations.

## The system from boot to the first form submission

QEMU presents an x86-64 PC with KVM acceleration on the host. The guest boots seL4 or the Genode base-hw kernel. Genode core and user-level services run above that kernel. Sculpt configures a desktop and a runtime supervisor. A component runs in its own protection domain, which holds its execution context, address space and capabilities. A capability gives access to an object through a defined interface. The component asks its parent for service sessions. The deployment configuration connects those requests to servers.

The master copy of the Genode implementation is the working checkout at `/home/manuel/code/others/sculpt-lab/source`. The research repository tracks a specific revision through its `genode` submodule. Commit source changes in the Genode repository and advance the research repository's submodule pointer after recording the implementation. Generated depot contents and QEMU disks live outside the commits. Keep the text needed to reproduce them, the checks and representative frames in the ticket.

The diagram shows the final deployment. Two instances of one binary have independent object graphs. An arrow represents the direction in which a client uses a service. The manager observes reports generated by the supervisor.

```text
QEMU PC
  seL4 or base-hw
    Genode core and device services
      Sculpt runtime init  ---- child state ----> manager
        |
        +-- html_alpha ---- GUI session ----+
        |      |                            |
        |      +-- private index.html       +--> wm
        |      +-- V8 and litehtml          |     |
        |                                   |     +--> desktop
        +-- html_beta ----- GUI session ----+     |
               |                                  +--> layouter
               +-- private index.html
               +-- V8 and litehtml
```

The two roles retain the deployment labels `html_alpha` and `html_beta`. The layouter package used by `repos/gems/sculpt/option/duo_wm` assigns the left label to (24, 140) and the right label to (536, 140). Both rectangles cover 222,720 pixels. The layouter is the correct place for this decision. Earlier calls to Qt's `setGeometry` produced overlapping windows despite the requested origins. A native client can allocate a drawing surface and tell the window manager its size. The window manager has the information needed to position it relative to other clients.

### Why the host has to change

The previous host creates a `QApplication`, reads `/index.html` and passes it to `QWebEngineView::setHtml`. Qt integrates Chromium's work queue with its event loop and connects Qt windows to Genode GUI sessions. The WebEngine library itself requests ten Qt shared libraries in its ELF dynamic section. Removing the widget from the C++ file while linking the same library would preserve those dependencies. GN's `use_qt=false` was already set in the old build, alongside `is_qtwebengine=true` and `ozone_platform="qt"`.

Chromium Headless would preserve Blink. We checked the retained build before selecting a layout engine. The old graph names 39 C++ source inputs in the Headless subtree, all present. Its dry run nevertheless fails on `components/policy/resources/policy_templates.py`. A broader inventory in this ticket compared 29,193 unique paths beneath the Chromium source root, as listed by `ninja -t inputs headless_shell`, with regular files in the extracted archive. The corrected difference is 257 paths. Of these, 233 were under `components/sync`, 22 under `components/invalidation`, one under `components/omnibox` and one under `components/policy`. The first survey counted six quoted paths containing @ as missing. Repeating it with `shlex.split` confirmed those six files exist. See [the corrected inventory](../sources/headless-inputs.txt). This is a measurement of that graph. Regenerating GN with other features can change it. Headers discovered by a compiler are outside this count.

Building the complete browser would involve recovering its source closure, configuring a Qt-free Ozone platform and porting browser startup and process services. Our application needs only layout, script execution, a form and pixel presentation. We can directly reuse the source-built V8 objects from the existing target build and give litehtml the platform functions it needs. This preserves a real JavaScript engine with the same provenance as the previous demo. It changes the browser implementation and omits Blink, Chromium Content and Ozone. The result must be described as a native HTML application with V8. A fresh port of a different JavaScript engine would discard the existing V8 build and remove an important point of comparison.

The following diagram follows a single action through this design. The arrows cross the boundary between the native code and script twice.

```text
Genode input signal
  -> drain events for the focused GUI session
  -> Enter on a focused numeric field
  -> dispatch submit in this page's V8 context
     -> event.preventDefault()
     -> read output.value and input.valueAsNumber
     -> compute and assign the new output.value
     -> set the footer text
  -> update the corresponding litehtml elements
  -> lay out the document at the client width
  -> paint into the mapped GUI framebuffer
  -> refresh the visible rectangle
```

## Read the original page before writing C++

The original form has an input with a `value` attribute. The current result lives in the text of `output#count`. They have different initialization rules. The script uses `document.querySelector` for `#size`, `#count`, `#events`, `input` and `form`. It writes the dimensions, registers a resize callback, defines a submit callback, focuses the numeric input and marks the document Ready. The following code is the application's computation.

```javascript
document.querySelector('form').onsubmit = event => {
  event.preventDefault();
  count.value = String(Number(count.value) + input.valueAsNumber);
  statusLabel.textContent = 'Input received';
};
```

A DOM is the program's representation of a document. An element selected twice must refer to the same state. If the host made a new, disconnected form on the second query, the submit handler installed by the script would be lost. Use one page-owned set of objects. Connect the initial values to parsed markup. Implement the subset of form semantics the page exercises. Keep the host's entry points separate from page code so we can compare the actual script bytes with the baseline.

| Page operation | Required effect |
|---|---|
| `document.querySelector` | Resolve the template's element selectors consistently |
| `output.value` | Read and write the visible output text |
| `input.valueAsNumber` | Convert the current numeric field to a number |
| `input.focus()` | Mark the field as the destination for editing and Enter |
| `window.addEventListener` | Retain the page's resize callback |
| `innerWidth` and `innerHeight` | Report the actual layout viewport |
| `form.onsubmit` | Keep the callable assigned by the page and invoke it for submission |
| `textContent` | Replace visible text without interpreting it as markup |

One can use litehtml's `document::root`, `element::select_one`, `get_attr` and `get_text` to obtain initial state. The library also offers `document::append_children_from_string` with a replacement argument. That operation parses HTML. Escape literal text on this path. A host assigning text such as a less-than sign should keep it text. If the current render tree cannot reflect a replacement correctly, rebuild the document from the original template and committed field state. Avoid running the initialization script again on each paint. That would restore the old counter and lose the callback.

The bundled Gumbo parser already understands script elements. In litehtml v0.10, `src/el_script.cpp` collects the script text in a private field and contains a TODO for passing it to the host. The `document_container::create_element` hook runs before built-in element selection. It allows a script element to collect the actual text via `appendChild`. Another simple choice for these packaged inputs is to extract the one inline program during packaging and supply its exact bytes as a ROM. Both choices preserve the division of work. Select one implementation and check that it runs the supplied bytes.

## Building the guest executable

**Reading the proposal after implementation.** The response-file method below brought up the first working pair. The final [native build](https://github.com/wesen/genode-sculpt/tree/e0f1fc43202885fb2348217676490a0f2725f8fd/repos/gems/experiments/native_html) compiles its own GN and V8 from the source archive. Follow the second chapter for the current commands. Keeping the earlier approach here explains how the team separated application development from cross compilation.

The existing output directory is large. Work in a separate application build directory. The Chromium source beneath the Qt WebEngine archive is version 122.0.6261.171. The relative paths below refer to the prepared Genode root. The output path wraps onto multiple lines in this diagram. Concatenate the components separated by slashes.

```text
Source
  depot/cproc/src/qt6_webengine/2026-10-27-a
    src/lib/qt6_webengine/src/3rdparty/chromium
      v8/include
      v8/src

Target output
  depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build
    qt6/webengine/spec/x86_64/src/core
      RelWithDebInfo/x86_64
        args.gn
        QtWebEngineCore_objects.rsp
        QtWebEngineCore_archives.rsp
        obj/v8
        icudtl.dat
```

The response files list the inputs used when the local engine was linked. They are an inventory. Linking both entire lists would reintroduce Qt. Select the V8 target objects, the snapshot, the platform and base libraries and the required ICU, compression and utility dependencies. The retained response file names 163 direct objects under `obj/v8`, including generated code. Confirm the selection against the actual file. The two platform libraries are thin archives. Their members refer to object files on disk. Keep the underlying directory available at link time.

V8's public headers expose types whose layout depends on compile definitions. Inspect `obj/v8/v8_base_without_compiler.ninja` and use the matching V8 public build features when compiling the embedder. Do not copy the Qt include paths, its product defines or an entire desktop link command. The build uses embedded startup data and separate ICU data. Match the new package to these choices. On this machine `icudtl.dat` is 10,717,680 bytes. A process can start and still fail to initialize ICU if the file exists on the build host alone.

Pin litehtml to `9bc84b8b8d15a4e50f18b327aa30955048b441c2`, the inspected v0.10 source. Its `CMakeLists.txt` describes the C++ library and `src/gumbo/CMakeLists.txt` describes the bundled C parser. Compile both for the Genode target. A system-installed Linux binary would have a different C runtime. Use the Genode build's cross compiler and target headers. Reuse the TrueType reader shipped with Genode's `vfs_ttf` source and the existing Bitstream Vera font archive. The build should keep downloaded code, generated objects and the engine snapshot out of Git.

For orientation, the original experiment invokes `tool/depot/mk/build_bin_archive` with `USER=lab` and `SPEC=x86_64`. The application declares interfaces in `used_apis`. The normal Genode program rule in `repos/base/mk/prg.mk` combines program objects, libraries and `EXT_OBJECTS` inside a linker group. Read the surrounding whole-archive options when adding static libraries. They affect whether the linker includes unused members. Verify the result with `readelf -d` and the generated link inputs. A missing symbol is evidence about the omitted dependency. Add the owning library or platform implementation after identifying that symbol. Avoid adding back WebEngineCore just to satisfy the link.

## Component initialization and rendering

Use the Genode libc entry convention. The old `entry.cc` provides a small example of `Libc::Component::construct` and `Libc::with_libc`. The old entry also initializes Qt through `qpa_init`. Omit that call. A new native client needs a persistent owner for the GUI session, mapped framebuffer, keyboard state, V8 isolate, context, font data, parsed document and input handler. A local object destroyed when the constructor returns cannot receive later input.

A V8 isolate owns a JavaScript heap. A context inside the isolate supplies the global object and the page's JavaScript environment. The isolates in the two protection domains are independent. A `HandleScope` establishes the lifetime of transient references to JavaScript values. A context retained across separate key events needs a persistent handle such as `v8::Global<v8::Context>`. Enter the isolate and context on the owning execution thread for each dispatch. Keep native handles alive for the period in which V8 can call back into them.

The relevant V8 headers are `v8-initialization.h`, `v8-isolate.h`, `v8-context.h`, `v8-script.h` and `libplatform/libplatform.h`. Use the library's platform initialization routines, then construct the allocator and isolate using matching flags. The single-threaded default platform is worth testing for these synchronous scripts. Preserve exceptions with `v8::TryCatch` and record the message when a script cannot compile or run. A guest that draws a static initial number after an exception has failed.

```text
initialize component:
    establish the GUI session and map its pixel buffer
    read the trusted page, font and script bytes
    start the V8 platform and isolate
    parse the document and locate the required controls
    create the page context with the initial field state
    execute the supplied script once
    lay out and paint the resulting document
    register for input and report the displayed state

on GUI input:
    drain the input session
    track changes in modifiers and focus
    for an application close request:
        stop accepting new submissions
        finish the dispatch and notify the parent
    for a valid activation of the form:
        invoke the installed handler in the existing context
        obtain the new visible strings
        update layout, repaint and record the result
```

### Making CSS visible

The host implements litehtml's `document_container`. A container supplies font measurement, text drawing, solid fills, clipping and media dimensions. The two templates require text, flat backgrounds, a button, a numeric input and a footer rule. They use no image downloads. A numeric field is a form control whose displayed value has to come from its current state. Make sure the input box and the visible text share the same position. A script update and an edit must reach the next frame.

| Operation | Where to look |
|---|---|
| Parse the document with its styles | `include/litehtml/document.h`, `createFromString` |
| Inspect element state | `include/litehtml/element.h`, `select_one` and `get_text` |
| Measure and paint | `include/litehtml/document_container.h`, `create_font`, `text_width` and `draw_text` |
| Position boxes and draw | `document::render` followed by `document::draw` |
| Set up the view | `repos/os/include/gui_session/connection.h`, `Gui::Connection` and `Gui::Top_level_view` |
| Map and refresh pixels | `repos/os/src/app/status_bar/main.cc`, `framebuffer.dataspace` and `framebuffer.refresh` |
| Drain keyboard events | `repos/gems/src/app/screenshot_trigger/main.cc`, `input.sigh` and `input.for_each_event` |

Use consistent font metrics at layout and draw time. A renderer that counts bytes will mismeasure the multiplication sign and the middle dot in this page. Decode UTF-8, advance by each glyph's horizontal metrics and use its baseline for vertical positioning. Keep the underlying font bytes alive for the font reader. Clip every write to both the active drawing region and the mapped buffer. A glyph can start before its logical origin, even in a valid document.

The frame contains 464 times 480 positions. At four bytes per pixel a single packed image occupies 890,880 bytes. This is small enough to repaint fully after one key in this experiment. Use a client-local rectangle from (0, 0) when refreshing it. The earlier coordinates (24, 140) and (536, 140) are screen positions used when comparing screenshots. Adding those offsets during painting would address the wrong memory.

Handle both press and release for modifiers and use the relevant activation only once. The original trace included one monitor command that produced two additions. Use the measured 20 ms monitor holds for reproducible testing and log the values before and after each activation. The installed desktop input configuration uses a 230 ms repeat delay. Do not consume the window switch command inside either page.

### Termination and accounting

A title bar can disappear before the process has exited. In a previous run Beta printed zero, vanished, then faulted during teardown. The manager still reported 1,268,994,048 bytes in that child. The revised test needs the return reported by the child and an exit observed separately by the parent.

The existing supervisor observer in `repos/gems/src/app/sculpt_manager/main.cc` reads the two labels and `depot_rom` from runtime state. The sandbox child policy in `repos/os/src/lib/sandbox/child.h` records the exit value and initiates session closure. Its report writer in `child.cc` exposes the result. A native event-driven component can request `env.parent().exit(status)` once it has finished processing the last event. Dispose of the page handles before destroying the isolate. Do not terminate inside a V8 callback which still owns active handles.

Record the latest RAM and capability usage preceding each close. A configured resource quota is a budget. A manager sample describes the charge to a protection domain. The desktop's shared depot charge describes a service used by many programs. Keep all three quantities separate from the executable's file size. The old seL4 observations were 1,198.46 MiB and 1,198.60 MiB for the two clients. That comparison concerns two different software stacks. It cannot assign the entire change to Qt.

## Deployment work and lab procedure

Keep the old `duo` profile runnable. Add a native profile to the existing source-image builder and give the new deployment its own packages. Reuse the private placement rules and the old role labels. Generate the documents from the same source values and compare the script against the original. The deployment needs routes for the GUI and the platform services actually used by the new application. Do not silently retain a dependency by running the old Qt package installer as part of the new profile.

The image checker currently starts by requiring `libQt6WebEngineCore.lib.so`. Give it an explicit native profile that checks the new executable, each document, script and configuration, the layouter rules and runtime data. Keep its ext2 extraction and hash comparisons. Inspect the extracted filenames as well as `DT_NEEDED` entries for all selected shared objects. Check the link inputs for statically imported Qt code. This also detects an accidental deployment of a plugin whose library is absent from the application's direct dependency list.

The proposed source layout is as follows. Actual build and launch commands should be recorded in the ticket after the first successful run.

```text
repos/gems/experiments/
  html_window/          original template and role generation
  native_html/          new component, build and package metadata
repos/gems/sculpt/
  option/duo_wm         shared layout for the two labels
  deploy/               native child definitions and routing
  native-pc.sculpt      PC configuration
tool/
  build-sculpt-source   profile selection and image generation
  check-sculpt-image    inspection of the assembled filesystem
```

Run builds and QEMU inside tmux. The old launcher in GENODE-003 uses `q35`, `-cpu host`, KVM, snapshot disks and a monitor socket. The first control uses base-hw with two virtual CPUs at 8192 MiB. The seL4 comparison uses one virtual CPU at 8192 MiB because the earlier two-CPU runs stalled at a mapping failure. Start from these settings for comparability. A later experiment can vary them independently.

### Acceptance trace

Use F12 to leave the Components view when the desktop is ready. Record the initial values and title-bar focus. The first focus may differ between boots. This table assumes Alpha is selected first. When Beta starts, exchange the roles and apply the correct increment to each one.

| Frame | QEMU monitor command | Alpha | Beta |
|---|---|---:|---:|
| 01 | Capture settled desktop | 41 | 100 |
| 02 | `sendkey ret 20` | 42 | 100 |
| 03 | `sendkey meta_l-tab 20` | 42 | 100 |
| 04 | `sendkey ret 20` | 42 | 110 |
| 05 | `sendkey meta_l-tab 20` | 42 | 110 |
| 06 | `sendkey ctrl-q 20` | closed | 110 |
| 07 | `sendkey ret 20` | closed | 120 |
| 08 | `sendkey ctrl-q 20` | closed | closed |

A single check cannot establish every property in this table. Use the following independent observations.

- Read the visible numerals and event label in the frames. Change the numeric amount and submit again in a separate check to distinguish a real field from a hard-coded step.
- Check region differences with the previous ticket's `04-check-frames.py`. A focus change may alter decorations outside the two document rectangles. A submission should change the selected area and leave the other unchanged.
- Check the two role loads, parent exit records, surviving client's addition and absence of illegal reads or writes in the complete serial recording. Adapt the child-side event wording to the new host. Keep the supervisor's report as the independent lifetime check.
- Retain the exact kernel, resource settings, disk hashes, program dependency report and screenshots. A successful build by itself cannot establish that the renderer or its script ran.

### Later

- Chromium Headless and Blink need a separately repaired GN source closure and browser platform work for full browser semantics.
- General navigation needs origin, storage and permission policy before accepting untrusted content.
- A full form implementation needs selection, accessibility, focus traversal and international input beyond these two documents.
- Animation and video require timing and presentation measurements that a discrete submission cannot supply.
- Native hardware and removing libc require separate driver and runtime experiments.

## Reading order and sources

Begin with the template, the two-window result note in GENODE-003 and the two scripts that evaluate frames and exits. Next read the GUI session header and the small client examples listed above. Only then inspect the port's link inputs. This order makes it possible to identify which part of the visible behavior a particular library implements.

- The [Genode GUI session description](https://genode.org/documentation/genode-foundations/26.05/api/OS-level_session_interfaces.html) explains the storage, views and input stream.
- The [pinned litehtml source](https://github.com/litehtml/litehtml/tree/9bc84b8b8d15a4e50f18b327aa30955048b441c2) is the reference for the container interface, the Gumbo integration and the element tree.
- The local V8 headers and the generated GN target files under the two paths in the build chapter define the precise API and ABI in this experiment.
- The project evidence in `GENODE-003/sources/qt-audit.txt`, `GENODE-003/sources/sel4-events.txt` and `GENODE-004/sources/headless-inputs.txt` establishes the original dependency and resource observations.
