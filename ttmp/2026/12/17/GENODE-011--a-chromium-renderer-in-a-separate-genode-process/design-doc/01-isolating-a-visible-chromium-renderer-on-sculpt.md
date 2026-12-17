---
Title: Isolating a visible Chromium renderer on Sculpt
Ticket: GENODE-011
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/mojo_renderer/content_main.cc
      Note: Separate renderer and input-dependent Viz test
ExternalSources: []
Summary: A native renderer with an interactive document and a visible integration plan.
LastUpdated: 2026-12-17T17:10:44.342682403-05:00
WhatFor: Understand the Content launch, native transport and Viz events.
WhenToUse: Before changing a role, transport, image or page lifecycle.
---

# Isolating a visible Chromium renderer on Sculpt

An application can render a document successfully while giving all of its code access to one process's resources. The first public browser on this project did exactly that. It was an inexpensive way to identify the necessary files, fonts, network sessions, certificates and GUI events. Separate JavaScript services in the next window do not change the relationship between that browser and the page it is displaying.

The goal here is to put page execution in its own Genode protection domain and use Chromium's own Content protocol to control it. Start with the [roadmap](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md) and [the measured native launch](../../GENODE-009--a-qt-free-chromium-browser-for-genode/sources/07-native-renderer.md). Read this document before changing `repos/gems/experiments/mojo_renderer`, `web_browser` or a Sculpt runtime.

## Supported experiment

The input is one x86-64 Sculpt guest on seL4, one local browser component, one renderer component and a single top-level tab. Use a controlled local document for the first measurement. Use public HTTPS pages with no account data for the visible run. The first Internet document should be `https://genode.org/`. Test a public link on that origin and a history traversal. Record a separate origin trial only if the process model can host it. Record the actual result of any new launch request.

Keep the network service and software graphics in the browser. The page has no Folio bindings, no desktop evaluation service, no access to saved notes and no credentials. The guest has the Genode libc used in the prior images. Chromium's POSIX sandbox is disabled in the experimental launch. The separation being tested is the Genode protection-domain and session boundary. Document any authority retained by the broker. Do not use this configuration for personal browsing.

## What changes between the two experiments

The simplest implementation of the user experience is the single-process browser in GENODE-009. It already has navigation, input, a toolbar and a native framebuffer. It cannot answer whether a separate, unprivileged renderer can drive the window. A second independently started Blink demo could draw similar HTML, but would bypass the WebContents, navigation, Mojo and Viz paths we need to validate. Use the working Content launch from `repos/gems/experiments/mojo_renderer`. Reuse the browser's window and toolbar in the broker.

```mermaid
flowchart LR
  W["Sculpt window manager"] <-->|Gui| B
  N["NIC and clock"] --> B
  A["Read-only engine data and fonts"] --> B
  A --> R
  subgraph T["One application runtime managed by init"]
    B["Browser PD · Headless, WebContents, input, Viz"]
    R["Renderer PD · RendererMain, Blink, page V8"]
    B -->|launch arguments and invitation| R
    B <-->|Mojo and ipcz on packet streams| R
    B <-->|dataspace capabilities| R
  end
```

Use nested `init` to name the children and grant each one its sessions. A single ROM for the executable can supply the same code to both processes. The role and local routing determine what it can do. The outer application retains the deployed window-manager label. The parent gives the broker the GUI connection, NIC, clock, engine resources and private profile. It routes the renderer to its broker, the common ROM resources, timer and the minimal runtime services required by the build. Review the generated configuration and the image independently. No browser data is to be published to the local collection in this first isolated trial.

The first target uses a single pre-provisioned renderer. Genode starts it with its own address space and it waits on the broker. This is simpler than implementing arbitrary process spawning and process selection. One child is sufficient to prove a page commit, a calculation, an event and a repaint. Chromium remains responsible for deciding whether that child is suitable for a document. A process-count switch alone cannot promise that every cross-origin move can use the same renderer.

## Read the code in execution order

|File relative to `repos/gems/experiments`|Entry point or contract|Question to answer|
|---|---|---|
|`mojo_renderer/run/mojo_renderer.run`|Component declarations and session routes|Where are the two address spaces created?|
|`mojo_renderer/main.cc`|`Transport::Worker`, `Broker::ready`, region operations|Which thread can still answer session calls while Chromium runs?|
|`mojo_renderer/include/native_launch.h`|`Launch`, `Endpoint`, `Run`|Where do the browser's launch arguments and the renderer's identity meet?|
|`mojo_renderer/include/transport/ipcz.h`|`Ipcz_session`|Which data travel through RPC and which bytes travel through streams?|
|`mojo_renderer/channel_genode.cc`|Channel transmission and delivery|How are fragments reassembled before the receiver sees a message?|
|`mojo_renderer/content_main.cc`|`ContentMain`, `TitleWasSet`, `Frame`|Which events establish that the intended renderer ran and repainted?|
|`web_browser/src/app/web_browser/main.cc`|Native GUI session, input and screen update|Who owns the window and how long does an input or image pointer stay valid?|
|`web_browser/gn/browser.cc`|`Browser::Start`, `DidFinishNavigation`, `StartFrames`, `Frame`|Which surface belongs to the current navigation?|
|`web_browser/gn/toolbar.cc`|Address editing, history and commands|How does the user initiate a navigation without exposing a JS binding to the page?|

The worker runs Chromium on a pthread. The Genode entrypoint remains available for incoming session requests, notifications and packet acknowledgments. Running `ContentMain` directly from the entrypoint would prevent that dispatch. In the graphical version the close flag crosses the GUI and Chromium threads and needs a synchronized access. Keep the widget callback on Chromium's UI sequence. Consume a frame while its mapped buffer is valid. Invalidate callbacks when the tab closes.

The renderer receives the actual arguments generated by Chromium. The launcher associates the process expected by Content with the child that reported readiness. The browser sends its original Mojo invitation. In the renderer, the patched `content/child/child_thread_impl.cc` takes the native endpoint and accepts the invitation. The three bootstrap pipes establish the child receiver, the browser remote and the legacy IPC bootstrap. `content/browser/child_process_launcher_helper.cc` is the launch integration point. The tested patches are applied by `mojo_renderer/compile.py` after the common `mojo_transport` patches.

```text
on ready from the expected child
    start the browser worker
when Chromium asks to launch its renderer
    publish its command line and signal the waiting child
    associate that child with Chromium's process handle
    send the invitation over the Genode transport
in the renderer
    enter ContentMain with the supplied renderer arguments
    accept the invitation over the native endpoint
    commit the document and process input
in the browser
    check the committed origin and renderer identity
    take ARGB frames from the active surface
    draw only into the bounded content area underneath the toolbar
```

Native descriptor integers belong to the process that obtained them. Passing that number in a packet did not give the other process a working font stream. The local test keeps the same read-only font files in both processes and selects the existing direct Fontconfig path. Shared rendering buffers require actual dataspace capabilities. Check the mode, the identity and the requested extent at the broker. Preserve the bounds on each packet, on reassembled messages and on all retained grants. The measured prototype keeps grants until teardown. A successful first page does not establish bounded resource use across an indefinite session.

## Reproduce the first result and extend it

Start with the frozen test at `32ae6e924ff85db3734bed60647d3bba430f3e9f`. Its controlled page has a 135 CSS pixel content box with one pixel of border on each side. The script reads its bounding rectangle and sets the title. Receiving `Genode split 137` at the browser checks the layout result. The frame has two adjacent cells. Sample an interior pixel, away from edges where antialiasing could affect the value. A browser-injected mouse down and up changes a red cell to blue. A white control remains white. The width of the two cells is 274 pixels, and at four bytes per pixel the observed stride is 1,096. These checks exercise page script, input targeting and an update after initial layout.

For the next stage keep the launch code, substitute the existing interactive browser for the test observer and put the executable behind the real Sculpt package. Start directly at the public origin. This avoids a transition from the local file scheme that can itself request another process. Inspect the actual process identifiers, the successful TLS navigation, title and compositor delivery, then capture the monitor framebuffer. Click an ordinary same-origin link and use Back. Record each address and the browser's result after it changes. Verify that the renderer still lacks a direct NIC and GUI route and that the parent has not introduced a locally privileged scripting interface.

Compare the original one-process and two-process builds on the same page, screen size, CPU count and kernel. The elapsed 334,581 ms for the local pixel experiment included a software-emulated QEMU boot. It cannot be compared directly with a KVM page-load duration. Use source-backed object lists to document each link. The early executable still reuses the previous toolkit-compiled Chromium ABI. Repeat with the independent graph after its objects are built.

## Later

- Coordinate multiple renderer launches and process replacement for site transitions that require another child.
- Add lifetime-based release of shared grants before evaluating sustained browsing.
- Qualify production account handling separately after validating the broker boundary and platform sandbox.
