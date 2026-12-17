---
Title: Two HTML applications on Sculpt from source to input and memory
Ticket: GENODE-003
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/experiments/html_window/src/app/html_window/main.cpp
      Note: Qt entry point
    - Path: repo://genode/repos/gems/src/app/sculpt_manager/main.cc
      Note: Runtime state receiver
    - Path: repo://genode/repos/os/src/lib/sandbox/child.cc
      Note: Protection domain measurements
    - Path: repo://genode/tool/build-sculpt-source
      Note: Image builder
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-17T07:47:03.429322701-05:00
WhatFor: ""
WhenToUse: ""
---

# Two HTML applications on Sculpt from source to input and memory

## The experiment you will run

Imagine the following test at the keyboard. The display contains two counters. The teal window starts at 41 and adds one. The amber window starts at 100 and adds ten. Press Enter in teal, change focus and press Enter again. You should see 42 and 110. Close amber. Teal should still accept another Enter and display 43. By the end of this guide you should be able to explain where each integer lives, which code delivers the keystroke and which measurements tell us what it costs to keep both applications alive.

GENODE-002 established that one HTML document runs in a native Sculpt window using our source build of QtWebEngine. GENODE-003 studies what happens when we instantiate that program twice. Two tabs or two views in one application would take less configuration. They would share the enclosing application's failure and accounting boundary. We want to observe two independent component lifetimes, so each window will belong to a different child of the same Genode supervisor.

The design below was delivered before implementation. The next section records the changes made during testing. Read the [investigation diary](../reference/01-two-window-investigation-diary.md) for measured results and changes discovered while testing. The starting revision in the Genode repository is `5ed3453`. All paths below are relative to that repository unless marked otherwise.

### Read this first when using the implemented version

Use the [lab results](../reference/02-lab-results-and-corrections-to-the-two-window-design.md) for the recorded runs. In particular, use one vCPU and 8192 MiB for seL4 and two vCPUs for base-hw. The original proposal used two for both.

The implementation at `fbd6d92` changes three details of the initial plan. Keep this list beside the API reference below. The original experiments and their failures are recorded in diary steps 3 through 5.

- The display positions come from the `duo_wm` option and the generated `lab/pkg/duo_layouter/local` package. The Qt host requests only the view size. The installer inserts two matching rules before the generic assignment. See `repos/gems/experiments/html_window/build`.
- A widget shortcut failed with the number input focused. `CounterKeys::eventFilter` in `main.cpp` handles the Ctrl+Q key press and calls `QTimer::singleShot` with the window as context. The close runs after the current event dispatch.
- A zero return from the event loop was followed by a teardown fault. `src/app/html_window/entry.cc` in the experiment now provides `Libc::Component::construct` for this executable. It uses the port's argument and QPA initialization helpers and passes the parent reference to `run_window`. After the counter event loop returns, `finish_counter` calls `Parent::exit` and waits for destruction. This deliberately skips application destructors for these disposable counters. Do not use this path for programs that depend on exit-time writes.

The Build API switch `QT6_COMPONENT_LIB_SO :=` in `target.mk` suppresses the default Qt main wrapper. The host uses the base API and links the loader ABI for the Genode symbols in its entry point. CMake tests its compiler by compiling a static library because a trivial executable lacks the required component entry. The actual application must still link and boot.

The implementation extends the monitor sequence below. Send Meta+Tab again after the second addition to return to the first client. Close it, press Enter in the survivor and close the survivor too. See the [run instructions](../README.md) for the exact commands and how to check the evidence.

### Scope and success criteria

The input domain is the PC build of Sculpt 26.10 in an x86_64 QEMU guest, using KVM, an emulated VGA display at 1024 by 768, the existing disk depot, and either base-hw or seL4. Use the two local HTML documents we build, their default numeric inputs and the existing keyboard and window controls. Keep the network service for the existing Qt configuration. No external server is required to render the counters.

A successful run supplies several independent observations.

- The disk contains the intended documents, host program and locally compiled WebEngine. Check the bytes before starting QEMU.
- The runtime report identifies two children, each with its own RAM and capability statistics. Count the children even if one window covers the other.
- The displayed changes follow focus in both directions. Record both values after each input. A single successful addition cannot establish which other windows received the key.
- Closing one application leaves the other responsive with its earlier value. Distinguish a hidden window from a component exit by consulting the report.
- Record an unsuccessful boot even if a retry works. The earlier seL4 experiment included a storage stall.

## From hardware to a JavaScript variable

### Which operating system is running?

The Linux host compiles programs and runs QEMU. QEMU presents virtual hardware to the guest. KVM allows the host processor to execute guest instructions. Guest code still uses the guest kernel and guest devices. The BIOS boot path loads GRUB, Bender and the Genode boot modules. Genode's core provides low-level resource management over the selected kernel. The base-hw variant integrates Genode's own kernel. The seL4 variant uses seL4 as the microkernel. Both run Sculpt, a system assembled from Genode components.

```text
Linux host
  QEMU / KVM
    virtual PC
      GRUB -> Bender -> boot modules
      base-hw or seL4 with Genode core
        init
          Sculpt manager -> runtime configuration
          runtime init
            filesystem -> depot_rom
            window manager and layouter
            html_alpha         html_beta
              Qt + Chromium      Qt + Chromium
              DOM + V8           DOM + V8
```

The diagram shows responsibility and containment. The manager writes a configuration that runtime init consumes. It does not execute the JavaScript. A Genode component receives access to services through sessions. A capability is a kernel-supported reference that lets its holder use an object. The parent decides which service receives a session request. The program opens a path such as `/index.html` through its C library. A virtual filesystem inside that program resolves the path using the service routes supplied by its parent.

Three names recur in different parts of the system. Keep them separate while reading the code.

- A **child name** such as `html_alpha` identifies a running component to runtime init. It appears in report nodes, session labels and log prefixes.
- A **package path** such as `lab/pkg/html_alpha/local` selects installation metadata. It determines the executable, configuration, required services and read-only content.
- A **binary name** such as `html_window` identifies code to load. Both children can execute the same bytes while maintaining separate writable memory.

The important distinction is between sharing immutable bytes and sharing mutable state. Both programs may obtain the same library dataspace from the depot service. Each has its own running Qt application and document. Incrementing the output element modifies the state of one document. It writes nothing into the installed HTML file.

### How Chromium enters the system

Read `repos/gems/experiments/html_window/src/app/html_window/main.cpp` first. The original program constructs a `QApplication`, reads a `QFile`, passes a Unicode string to `QWebEngineView::setHtml` and enters `QApplication::exec`. The view supplies the application-facing interface to QtWebEngine. Chromium provides browser infrastructure, Blink implements the document and layout, and V8 executes JavaScript. A Qt platform plugin translates between Qt and Genode's graphical services. No Falkon executable is required in this profile.

The Genode port's startup code lives under `depot/cproc/src/qt6_component/<version>/src/lib/qt6_component/qt_component.cc` in the prepared workspace. `Libc::Component::construct` initializes the platform plugin, reads the configured arguments and invokes main. This is why a conventional C++ main function works here. The browser continues to use libc, a VFS and POSIX interfaces supplied by Genode. Removing the visible browser toolbar has no effect on those dependencies.

The experiment inherits `--single-process`, `--no-sandbox` and software compositing from the lab configuration. Only use the supplied local documents for these tests. Separate Genode protection domains allow us to observe independent lifetimes. They do not establish that the document is isolated from its own native host. Both clients can also reach common services such as the clipboard and network. The keyboard test establishes input behavior for these actions alone.

## Reading the build and deployment files

Start at `tool/build-sculpt-source`. It computes the selected binary dependencies, checks them against `build/closure` and assembles both disk images. That closure is the recorded Falkon build inventory used to validate the shared source depot. The lab application is additional work with a separate dependency check. GENODE-002 stores the inventory under its `sources` directory. Do not describe the inventory alone as evidence that an HTML package was installed.

### The files that determine what runs

Use `repos/gems/experiments/html_window` as the base for the first four entries.

- `src/app/html_window/target.mk` selects the Genode libraries and Qt build integration. `CMakeLists.txt` creates the executable and links WebEngine Widgets. No new library is necessary for a second instance.
- `build` places the local source, raw data, binary and package under the lab publisher. Follow its working-directory change before interpreting the relative paths.
- `pkg/archives` identifies versioned inputs. `pkg/runtime` declares the executable, its initial 2 GiB RAM budget and 10,000 capabilities, the required services and the named ROM content. A ROM here is a read-only object supplied through a session.
- `raw/html_window.config` mounts the document, fonts, Qt resource archives, temporary memory, sockets and shared memory. It also specifies the argument vector. `raw/index.html` is the existing complete counter.
- `repos/gems/sculpt/html-pc.sculpt` names the deployment and the components built from the checkout. The line selecting `app/sculpt_manager` matters when adding measurements. Reusing a packaged manager would omit our changes.
- `repos/gems/sculpt/deploy/html_window` wires the original client to the window manager, network, clock, software graphics and other services. `repos/gems/sculpt/option/window_manager` defines the cooperating window system children.
- `tool/check-sculpt-image` extracts partition three using the GPT sector extent, reads the ext2 depot and compares its contents with local products. Extend the profile-specific document checks as well as the build steps.

### Make one source program serve two documents

Use an additional profile named `duo` so the old `html` experiment remains reproducible. The simplest way to change the counter would be to compile two copies of main with different constants. That mixes application policy into the native code and makes the binaries differ. Instead generate two local packages from the existing runtime and configuration templates. Give each its own raw archive containing its own `index.html` and configuration. Each runtime resolves its own content. Preserve the binary dependency on `lab/src/html_window/local`.

```text
                         lab/src/html_window/local
                                    |
                                 compile
                                    |
                      lab/bin/.../html_window/local
                             /             \
                    html_alpha           html_beta
                   /          \         /         \
              runtime     raw/alpha  runtime    raw/beta
                             |                     |
                        index.html            index.html
                         41 + 1                100 + 10
```

Keep one HTML template. Supply distinct title, color, starting value and increment during packaging. Use only the two fixed sets of literals. A general-purpose document templating language would add parsing and escaping rules that this experiment does not need. Retain the existing one-window defaults. Verify the actual documents on disk, since a stale generated package can make two different child names open identical content.

```text
build the shared executable once
for each fixed application description:
    create the raw and package directories
    generate its document from the counter
    give the host its instance name before WebEngine flags
    reuse the runtime and select this raw archive
    resolve the package dependencies
assemble the duo profile for each kernel
read back the documents and compare with local files
```

In the deployment file declare both children with distinct names and package paths. The existing configuration uses Genode's indented node syntax. A plus introduces a child node and a vertical bar separates fields. The following excerpt omits most routes. Copy the complete set of required service connections from the existing deployment when implementing it.

```text
+ child html_alpha | pkg: lab/pkg/html_alpha/local
  + connect
    + gui | + child wm
    + nic | + child network

+ child html_beta | pkg: lab/pkg/html_beta/local
  + connect
    + gui | + child wm
    + nic | + child network
```

Keep the desktop, network and window manager singletons. Two displays of the same desktop in two QEMU instances would not exercise focus arbitration. Use widths below half the 1024-pixel screen to leave room for decorations. Request different initial horizontal positions, then inspect actual window positions. The layouter has authority over placement. A requested geometry is insufficient evidence of what the user sees.

## Following a key through the desktop

There are two different focus decisions. The window system chooses the client that receives keyboard input. Inside that client, the document chooses the active element. Calling `input.focus()` makes the numeric field active inside a document. It cannot by itself prove that the enclosing window has desktop focus.

On this PC, `repos/gems/sculpt/event_filter/default` maps F12 to `KEY_DASHBOARD` and left Meta to `KEY_SCREEN`. The global keys configuration toggles the Sculpt control view. The window layouter's `KEY_SCREEN` and Tab sequence selects the next window and raises it upon release. Read `repos/gems/recipes/raw/window_layouter/window_layouter.config` and the explanation of assignments in `repos/gems/src/app/window_layouter/README`. The order of matching assignments matters when a generic rule also matches both applications.

```text
QEMU keyboard
    |
input filter ---- F12 ----> control view
    |
    +---- Meta + Tab -----> window layouter
    |                          |
    |                    select GUI client
    v                          v
ordinary Enter ----------> focused Qt window
                               |
                          numeric input
                               |
                          form submit
                               |
                          V8 handler
                               |
                    DOM update and painting
                               |
                         GUI framebuffer
```

The handler calls `preventDefault()` so a form submission does not reload the original document. Read the numeric field through `valueAsNumber`. Convert the output's string to a number before adding. Without that conversion a JavaScript plus can concatenate strings. Assigning the resulting string to `output.value` changes the document. Chromium then lays out and paints the updated content. A screenshot of the result tests more of this path than a console message printed from inside the handler.

Use a window-scoped close shortcut such as Ctrl+Q in the native host. Connect it to the local widget's close operation. Closing the last top-level widget should allow that application's event loop to return. Confirm this with a return marker and the supervisor's report. A browser page calling `window.close()` would make the experiment depend on browser script policy. Terminating QEMU would terminate both applications and destroy the evidence we need.

### API reference for the implementation

- `QApplication(argc, argv)` initializes the Qt application. Read the fixed role argument before Qt consumes its switches. `exec()` dispatches events until the application exits.
- `QFile::open(QIODevice::ReadOnly)` and `readAll()` retrieve the document. Preserve the existing error log if the open fails. Verify the mounted ROM before debugging JavaScript.
- `QWebEngineView::setHtml(QString)` initiates document loading. `loadFinished(bool)` reports completion of the load. A positive result does not prove that a particular value has reached the display.
- `QWidget::setGeometry(x, y, w, h)` requests placement and dimensions in pixels. `show()` exposes the view. `close()` requests a normal widget close.
- `QShortcut::activated` can be connected to a slot on the owning widget. Parent the shortcut to the view so it lives for the view's lifetime.
- `HTMLFormElement.onsubmit`, `Event.preventDefault()`, `HTMLInputElement.valueAsNumber` and `HTMLOutputElement.value` form the entire mutation path. Use the visible status line to identify whether the handler ran.

## Measuring memory and capabilities

A 2 GiB RAM quota tells you how much a component may draw against its budget. It does not tell you that the component has allocated 2 GiB. Likewise, a capability budget of 10,000 tells you little about how many objects the child uses. Query the supervisor while the windows are visible. Do not infer component consumption from the size of the shared library, the host QEMU process or the number of sectors read.

### Where the numbers come from

Read the following files in order. They already implement the measurement path.

1. `repos/base/include/pd_session/pd_session.h` defines the protection-domain statistics. A protection domain is the component's execution and resource-accounting context.
2. `repos/os/src/lib/sandbox/child.cc` calls `pd.stats()` while generating the child's state. `repos/os/src/lib/sandbox/types.h` maps the RAM and capability limits, amounts used and amounts available into report attributes.
3. `repos/os/src/lib/sandbox/state_reporter.h` schedules updates when resource reporting is enabled. Treat the output as samples. A change between samples may go unobserved.
4. `repos/gems/src/app/sculpt_manager/main.cc` receives the state ROM in `Sculpt::Main::_handle_runtime_state`. The existing handler processes requests and adjusts storage resources. Observe the node before changing any decisions.
5. `repos/gems/src/app/sculpt_manager/model/runtime_state.h` parses the budget with `Budget::from_node`. Its assigned field combines two inputs. Use the original `used` attribute for the measurement instead of subtracting availability from an assignment.

The manager is a useful observation point because it can see both children at once. Adding a JavaScript bridge would give the document a new native interface and would still require another source for the sibling's data. Read the existing report in the manager and emit a short serial record for the named children. Include the shared `depot_rom` service separately when available.

```text
on runtime state:
    if neither experiment child is present:
        do nothing for the experiment
    otherwise:
        for each observed child name:
            find its child node
            distinguish missing, exited and running
            read ram.used as Number_of_bytes
            read caps.used as a count
            emit child name, state and available measurements
    continue the manager's existing work
```

Read RAM with the byte-aware parser. A value with a size suffix cannot be parsed correctly by simply dropping its final letter. Distinguish missing statistics from a measured zero. A child can appear before its PD session becomes valid. On exit, its final state may remain in the report. Keep exit status separate from live usage.

### What can the numbers establish?

Record one report with both windows responsive and a later report after closing one. Use the same surviving child as the reference. The sum of the two children's reported usage is a useful accounting total. It excludes expenses charged to shared services. If one child has exited, report its status and keep any retained quota visible. A successful exit alone cannot prove that all memory has been reclaimed.

For a worked example, suppose the reports showed 90 MiB and 95 MiB used while both clients ran. Their combined charge would be 185 MiB. If the survivor later used 92 MiB, the change in the sum for live clients would be 93 MiB. These are illustrative values. They say nothing about whether the depot retained a 227 MiB library. A precise estimate of the incremental system cost would require a controlled one-client run and accounting for services and caches.

## Building and running the lab

The prepared build worktree on this machine is `~/code/others/sculpt-lab/source`. The research repository under `~/code/wesen/2026-12-15--genode-falkon-sel4` contains the ticket and a pinned `genode` submodule. Both refer to the same Genode project. The large compiler outputs live in the prepared worktree. Build there and update the research repository's submodule after publishing the tested source commit. On another machine follow GENODE-002's source-build report first. Cloning Git alone does not install the toolchain or generate the depot.

The following is the target invocation after the implementation is in place. Run the build and each VM in separate tmux sessions. Use the prepared build tools on the search path. The image driver checks the existing source closure and builds the small application. A C++ counter change should not require recompiling Chromium.

```sh
cd ~/code/others/sculpt-lab/source
./tool/build-sculpt-source build duo
cd ..
qemu-system-x86_64 -machine q35,accel=kvm \
  -cpu host -smp 2 -m 8192 \
  -vga none -device VGA,xres=1024,yres=768 \
  -drive file=source-duo-hw.img,format=raw,snapshot=on \
  -nic user,model=e1000 -serial stdio -display none \
  -monitor unix:duo.sock,server=on,wait=off
```

The original guest used 6144 MiB. Adding the second configured 2048 MiB budget gives 8192 MiB while preserving the earlier headroom. This is a starting configuration. The two virtual CPUs and display size are inherited from the control experiment. For seL4 use `source-duo-sel4.img` and a separate socket. A snapshot keeps guest writes off the measured base image.

### Test sequence

Connect to the QEMU human monitor using `socat - UNIX-CONNECT:duo.sock`. The following commands are individual actions. Wait for each expected state before continuing. A fixed delay that works on base-hw can be much too short on seL4.

```text
info kvm
info blockstats
sendkey f12
screendump initial.ppm
sendkey ret
screendump first.ppm
sendkey meta_l-tab
sendkey ret
screendump second.ppm
sendkey ctrl-q
screendump survivor.ppm
sendkey ret
screendump final.ppm
```

Start with whichever child has focus. If beta receives the first input, reverse the expected order. Verify the actual focus before issuing Ctrl+Q. Repeat the switch to prove it works in both directions. Save frames and selected serial measurements in this ticket's `sources` directory. Do not open a desktop viewer unless requested.

- If no child appears, inspect the generated deployment, package names and missing archive messages. A successful compile alone cannot satisfy a missing session route.
- If the child appears without a page, compare the application log with the package's VFS and the file extracted from the image. A white rectangle may be a transient paint state.
- If reads stop, sample `info blockstats` again and inspect the last quota request. An increasing flush count with fixed bytes read is insufficient to prove forward progress. The previous seL4 run needed a fresh snapshot.
- If only one application receives input, check F12, the active window decoration and the focused HTML control before changing the handler.
- If both windows disappear, check child exit records, runtime reconfiguration and VM state separately. Record exactly which boundary failed.

## Review and later work

The review should be possible from the Git revisions, readback manifests, screenshots and selected state records. The most useful result is a trace that connects a specific key to one visible mutation, a matching component name and the subsequent survival of the other application.

- **Later, measure cold-start variability.** A series of timed boots would distinguish a reproducible stall from a slow start.
- **Later, test narrower service routes.** Removing shared clipboard or network access changes the security question and needs separate tests.
- **Later, replace Qt.** A direct Chromium host needs platform integration for surfaces, input, events and resources. These two components establish the baseline for that work.
