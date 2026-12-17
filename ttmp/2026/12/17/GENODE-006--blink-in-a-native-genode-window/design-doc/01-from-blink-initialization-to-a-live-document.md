---
Title: From Blink initialization to a live document
Ticket: GENODE-006
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md
      Note: Shared intern guide and roadmap
ExternalSources: []
Summary: From Blink initialization to a live document
LastUpdated: 2026-12-17T13:55:28.148781021-05:00
WhatFor: Build the complete Blink controller closure without Qt and record its linked inputs
WhenToUse: Before implementing or reviewing this milestone.
---

# From Blink initialization to a live document

Part 1 of the [GENODE-005](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md) roadmap. The [intern guide](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md) introduces the shared system, build and test environment.

## The smallest convincing experiment

Build a Genode program that paints a local HTML document through Blink, executes its inline program in the document's main world and visibly responds to a real GUI event. Use two independent instances on the same Sculpt desktop to determine whether focus and lifetime remain per component. The first input is trusted UTF-8 HTML with embedded CSS and JavaScript, a button, a text field and an output. The test excludes external resources. The parent guide defines the reference seL4 guest.

The previous control program uses Gumbo, litehtml and a script that implements a few DOM operations. It can test Genode input and resource consumption. It cannot answer whether Chromium's actual layout engine handles the input. The other control is the source-built Qt client. Reusing its C++ objects would save time but several Chromium declarations change under Qt preprocessor conditionals. Build all interacting translation units from the same non-Qt GN configuration.

## Build and linkage

Read `repos/gems/experiments/native_html/build-v8.py`, its `gn/BUILD.gn` and GENODE-004 `scripts/10-blink-core.py`. Retain the Linux host toolchain for generators and the Genode target compiler for the guest. Reuse the V8 platform fix. Extend the private overlay to cover paths that require port patches. Place the binding translation unit within Blink's visibility scope. The controller target selects core, platform, modules and V8 together. A generated dependency list includes tools and their own dependencies. For the final link ask GN or Ninja for the actual link inputs, not every file ever read by the build.

```text
GN target under third_party/blink
  -> renderer/controller -> modules, core, platform
  -> cc/paint, Skia, V8, ICU and data
  -> application object compiled with inside_blink
Genode target.mk
  -> application objects and libraries
  -> Genode startup, libc and stdcxx
  -> component ELF and map
```

Check for unexpected host headers, Qt flags, external libraries, missing generated data and references to unselected platform factories. Measure disk growth and compile time on a representative slice. Tune concurrency to observed memory demand. Avoid a clean rebuild when a platform change affects only one source. Keep a reproducible script that creates the same overlay from the pinned archive. The final binary, rather than the name of the source archive, determines what runs on the guest.

## Frame ownership

Use `third_party/blink/renderer/core/inspector/inspector_overlay_agent.cc` as the main local reference. It creates a nonordinary page with an empty frame client, installs a local document and handles input and paint. `core/frame/local_frame.cc` implements `ForceSynchronousDocumentInstall` for the initial empty document. This path avoids a URL loader and gives a smaller local experiment than a full browser navigation. The page must keep its scheduler, client, frame, fonts, ICU data, platform and task runner alive. Initialize Blink and obtain its own isolate. Initialize the platform's default resources from the Blink data packs before layout. Bind local operations in `DidCreateScriptContext` for the chosen document and main world. Release persistent handles in `WillReleaseScriptContext`.

```text
component start
    establish task runner, resources, font config and platform
    create page, LocalFrame and viewport
    install a trusted document once
    hold an identity-bearing JS reference
    run lifecycle phases and publish pixels
gui.input signal
    enter Libc::with_libc on the owning entrypoint
    map local coordinates and key state
    dispatch through the frame event handler
    complete tasks, test the held reference, repaint
```

Verify both a DOM identity and a JS object identity after the call into C++ and back. A closure containing a reference to the original element should see `document.querySelector` return that element. A WeakSet membership test can detect accidental reconstruction of an object. The callback must operate on a state change, not a predetermined counter string. Blink's native event handling must perform editing and hit testing.

## Pixels and evidence

Use `LocalFrameView::UpdateAllLifecyclePhases` and `cc::PaintRecord::Playback` on a CPU canvas. Validate the canvas dimensions, stride and channel order against the GUI buffer. Inspect the first frame at the guest's natural size. Compare text before and after editing and confirm the corresponding script value from the component. Change focus to the other window, activate it and verify both numbers. Close one child and update the survivor. Reconcile the serial events with screenshots, runtime reports and the image readback in `tool/check-sculpt-image`.

A successful library build is a useful intermediate checkpoint. The milestone ends with the visible guest and matching evidence. Preserve the first failing build command and relevant error in the diary. The first questions for a blank screen are whether JS ran, whether layout produced bounds, whether a paint record contained operations and whether the framebuffer refresh reached the GUI server.

## Later

- Network navigation belongs in GENODE-009 because the local host has process bindings.
- GPU rasterization depends on measured software performance and a separate GPU policy.
