---
Title: Mounting live application views inside a Chromium desktop
Ticket: GENODE-019
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/sculpt/option/duo_wm
      Note: Current deployment routes
    - Path: repo://genode/repos/gems/src/app/themed_decorator/window.h
      Note: Geometry and view offset example
    - Path: repo://genode/repos/gems/src/server/wm/decorator_gui.h
      Note: Import and position live content
    - Path: repo://genode/repos/gems/src/server/wm/gui.h
      Note: Regular client input and click observations
    - Path: repo://genode/repos/gems/src/server/wm/window_registry.h
      Note: Window identity and lifetime
    - Path: repo://ttmp/2026/12/18/GENODE-019--html-window-manager-for-independent-genode-applications/scripts/01-rectangles.html
      Note: Chrome host geometry fixture
    - Path: repo://ttmp/2026/12/18/GENODE-019--html-window-manager-for-independent-genode-applications/sources/host-rectangles.csv
      Note: Observed overlap errors
ExternalSources: []
Summary: Use HTML, CSS and JavaScript to control desktop layout, window chrome and interaction while retaining independent applications.
LastUpdated: 2026-12-18T16:12:18.643302201-05:00
WhatFor: ""
WhenToUse: ""
---

# Mounting live application views inside a Chromium desktop

A user opens Notes, drags Web across it, and opens the launcher. Notes keeps its selection and its process. Web continues scrolling inside its own window. The launcher covers both applications and takes keyboard input. Closing the launcher restores the previous focus. A designer can change the title bars, window arrangement and launcher behavior by editing HTML, CSS and JavaScript.

That is the acceptance example for this ticket. **A local Blink document becomes the window manager's user interface and policy engine.** Application content remains a native Genode view owned by the application. A small native component matches the document's layout to those views, maintains their authority and submits the display operations. The final desktop replaces the existing layouter and decorator and changes the window management service itself. A page running inside one ordinary Web window would lack the authority to manage its siblings.

## What it means to mount a window

The [catalog desktop](https://site.slop.yolo.scapegoat.dev/catalog/desktop/) uses DOM windows, draggable title bars, a resize grip, launch icons, a task strip and a searchable start menu. Its script changes stacking order on focus and suppresses iframe pointer handling during a drag. It also limits how many embedded pages remain live. Those decisions are appropriate for a catalog of web pages. Here the hosted program might be a native GUI client, a Chromium browser with a separate renderer, or a document attached to a standalone V8 service.

Reuse the interaction model. Change what occupies the window body. A proposed custom element named `genode-view` reserves a rectangle. Its application is identified by an opaque handle issued by the window manager. There is no URL to fetch. The app owns a GUI session, input queue and framebuffer. The shell owns the surrounding HTML. JavaScript can place the handle and request focus without receiving an app's DOM, JavaScript references, keystrokes or framebuffer mapping.

Proposed shell markup, shortened to show one window:

```html
<article class="window" aria-labelledby="notes-title">
  <header>
    <strong id="notes-title">Notes</strong>
    <button aria-label="Minimize Notes">−</button>
    <button aria-label="Close Notes">×</button>
  </header>
  <genode-view aria-label="Notes content"></genode-view>
  <footer class="resize-grip"></footer>
</article>
```

```css
.window { position: absolute; display: grid; grid-template-rows: auto 1fr auto; }
genode-view { display: block; min-width: 0; min-height: 0; overflow: hidden; }
```

Proposed TypeScript use inside the trusted local shell:

```ts
const handle = windowList.get(selectedKey)
if (handle) {
  mounts.set(element, handle)
  desktop.requestFocus(handle)
}
```

Here `mounts` records which live window belongs in a DOM element. The bridge verifies membership independently. An app title is display text. Use React text interpolation or `textContent` and keep the trusted app name from the deployment visible beside the app-supplied title. Do not derive authority or element identity from the title.

### Supported first desktop

Use one fixed display in the existing x86-64 base-hw desktop, with one CSS pixel per output pixel, integral positions, opaque axis-aligned rectangles and one mounted top-level view per application window. Support overlap, edge clipping, focus, pointer movement, left-button drag, keyboard navigation, minimize, restore and close. Exercise resizing with a client that actually accepts size changes. Keep fixed-size clients at their reported size. The shell uses packaged local resources and has no public browsing or arbitrary navigation role.

Each application may repaint, stop or restart independently of the shell. Minimize hides a view and transfers focus. It does not terminate the app or its service. The supervisor controls process creation and teardown. A close request targets a window. The Notes service introduced by GENODE-018 can therefore survive the last window closing.

Render a warm neutral desktop with graphite text, fine rules and a muted teal focus indicator. Pair color with a visible focus outline, a foreground task state and accessible button names. Reserve a consistent strip for running tasks. The launcher should accept keyboard search and restore the same window when its existing task is selected. Avoid scaling the whole desktop during a move. Draw a resize outline until the application accepts the new size. The reference's dotted or striped grip is useful because it exposes an action without a permanent label.

### A window's lifetime

Start with an existing client and skip the launcher. Suppose the native registry reports ID 7 with a valid area. The broker pairs that ID with the creation generation, for example 31. The shell renders one task and one slot. Dragging the window changes the measured position of that slot. The associated client view stays alive throughout the drag. Minimizing removes its visible placement but keeps the task. If the app exits, retire (7, 31). A new client that later receives ID 7 has a different generation. Even if the old shell callback runs late, it cannot close or move that new client.

For a launch from the menu, the supervisor starts an installed package. Show a pending task while waiting for the corresponding authorized client label and its first valid view. Bind the new handle from the registry, not a predicted window ID. This is why registration and process creation have separate completion events.

## 1. Trace the current desktop

Most of the required mechanism already exists in the pinned Genode tree. Inspect the following paths under `genode/` before changing the deployment.

| Source | Responsibility and consequence |
|---|---|
| `repos/gems/sculpt/option/duo_wm` | Connects the current `window_layouter`, `themed_decorator` and `wm` children. Keep this profile available as a control. |
| `repos/gems/recipes/pkg/wm/runtime` and `repos/gems/recipes/raw/wm/wm.config` | The package runs init, wm and report_rom. Label policies route the special Gui sessions and the focus, resize, pointer and layout data. |
| `repos/gems/src/server/wm/window_registry.h` | Publishes window ID, label, title, area and flags such as `resizeable`. A window without a valid size is omitted. IDs are freed for reuse. |
| `repos/gems/src/server/wm/gui.h` | Regular GUI sessions retain input translation and child views. `Root::Click_handler` also informs the layouter of client clicks. |
| `repos/gems/src/server/wm/main.cc` | `_handle_focus_update` resolves an ID to a GUI session and calls focus. `_handle_resize_request_update` asks the GUI root to resize. |
| `repos/gems/src/app/window_layouter/main.cc` and `user_state.h` | Implement the policy for focus, arrangement, drag operations and resize requests that moves into the shell. |
| `repos/gems/src/app/themed_decorator/window.h` | `Content_view` creates a view using a numeric window ID as the title. `Gui_view::place` computes clipped geometry and offsets. |
| `repos/gems/src/server/wm/decorator_gui.h` | `Decorator_gui_session::view` obtains the existing client capability through `content_view` and associates a local ID with it. Geometry and offset changes propagate the content origin for input. |

The last two rows supply the central implementation idea. The decorator already has a way to position a foreign view. It need not read the pixels to do so. But this special use of a numeric title belongs to the **decorator session**. Giving a regular browser window a numeric title will not acquire another app's view. The current code also falls back to an ordinary view on an invalid association. The new mounting path must detect a failed association explicitly. A blank rectangle is insufficient evidence of a live mount.

One more detail matters for interaction. The decorator's public `input()` returns a dummy session. Its internal input handler forwards decoration events to the layouter. A direct replacement of the decorator binary with `blink_window` would receive neither the intended input stream nor the privileges required to manage the complete desktop.

## 2. Divide policy from authority

```text
 trusted desktop package
 ┌───────────────────────────────────────────────────────────────┐
 │ desktop_shell   local Blink document, TypeScript and CSS       │
 │   app list → DOM → measured slots + painted chrome             │
 │          ▲ window snapshots and chrome input       │          │
 │          │                                         ▼          │
 │ html_wm   native Gui service, view registry and presentation   │
 │   validate handles → arrange views → apply focus and resize    │
 └───────▲─────────────────────────▲─────────────────┬───────────┘
         │ Gui                     │ Gui             │ Gui + focus
   Notes view process       Web browser process       ▼
         │                                       Nitpicker
   Notes V8 service                              display/input
```

Use the Chromium-derived Blink host under `repos/gems/experiments/blink/renderer/` for the shell. It already runs self-contained HTML, V8, CSS layout and painting. The C boundary in `document.h` provides `blink_start`, `blink_pump`, `blink_paint`, `blink_pointer`, `blink_key`, `blink_focus`, `blink_state` and `blink_stop`. The existing full Web browser adds navigation, networking, profile state and untrusted documents. None of those belong in a window manager.

Build the shell UI with the same pnpm, TypeScript, React and Redux Toolkit stack as Folio. Keep position, normal bounds, maximized state, stacking, active task and launcher state in one reducer. Use the existing query/subscription patterns for the application catalog and launch results. Keep frame submission and pointer motion off the request/response mutation path. A DOM style edit drives chrome measurements. The native half should not duplicate title heights, button widths, colours or snap policy.

### Bring-up and final deployment

For **je74**, keep the stock wm beneath a private desktop profile. Give a native test host one properly routed layouter session and one decorator session using the existing role labels. Route the window list and focus-request ROMs to it. Test one view import and one real input round trip. Use the existing `duo_wm` profile for recovery. Confirm the parent rewrites client labels as intended. A regular client must not obtain a privileged role by choosing a session label.

For **b2w2** and **djog**, implement `html_wm` as a new deployment of the existing wm service machinery. Extract the registry, regular GUI root, content association and command handling into shared internal code used by the reference wm and the new service. Both need identical view identity and input translation. Reuse the same implementation during the transition. Replace numeric-title lookup inside the new privileged path with a typed lookup and checked result. Replace the stock layouter and decorator with one `desktop_shell` process connected through a private session. The final profile should run without either old policy component or a second stock wm instance.

Keep the GUI service alive across shell restarts. Starting Chromium inside the component that must answer every client's Gui RPC would block client progress during a long script or a compositor crash. The separate native service permits a shell restart without recreating app sessions. This is also the boundary at which untrusted data must be validated. The shell is trusted to display the desktop, so a compromised shell could still deceive a user visually. This design does not eliminate that trust.

## 3. Define the private session

Keep the HTML API deliberately small. In `blink/renderer/document.cc`, extend `DidCreateScriptContext` with a shell-specific binding installed only for the local desktop package. Expose snapshot notifications and operations such as `requestFocus(handle)`, `close(handle)` and `launch(appId)`. Add a native registration callback for slot elements that checks their creation context, retains them only for the current document and clears them in `WillReleaseScriptContext`. Bind the supplied handle to the element in the host. Ordinary Blink clients retain their existing bindings. The public browser must never receive the desktop session.

A new shared session interface is justified by two participants, the shell host and `html_wm`. Use Genode's existing session/client/server and shared-dataspace patterns. Define the interface with the wm sources and expose the client header to the shell package. A Report/ROM pair is suitable for latest-state metadata. It cannot carry a pixel plane or preserve every input transition. Do not overload the Notes protocol with desktop frames.

| Proposed operation | Semantics |
|---|---|
| `windows()` plus update signal | Obtain the current registry revision, output bounds and authorized handles, titles, flags, current areas and focused window. |
| `input()` | Receive shell-directed pointer and key events through an Input session. Send app clicks as activation observations distinct from shell button presses. |
| `acquire_frame()` | Obtain a writable slot for chrome pixels and a bounded scene descriptor. The host retains the slot until it submits or abandons that frame. |
| `submit(sceneSerial, registryRevision, slot)` | Commit one complete description of the arranged windows and their matching painted chrome. The broker validates and copies descriptors before using them. |
| Completion signal | Release the slot after the presenter finishes consuming it. During backpressure retain the latest unsent layout and keep input transitions ordered. |
| `request(action, handle)` | Propose focus, close or client resize. Resolve the handle in the current native registry. Launch uses a separately routed supervisor and an installed app identifier. |

Every handle includes a broker incarnation and a per-window creation generation as well as the registry ID. Allocate the generation in the registry when the view is created. A shell-side counter inferred from snapshots would miss destruction and recreation between updates. Retire the handle synchronously on native destruction. Bind the private session to the active shell instance and invalidate it on restart. Never let the document send addresses, view capabilities or arbitrary route labels.

Each submitted scene contains ordered rows with a handle, requested body rectangle, clip, a list of chrome rectangles and explicit shell overlays. The native service owns the actual GUI handles. Validate all count and offset arithmetic against the granted dataspace size, bound allocations by session quota and check pixel extents, stride, ordering, duplicate handles and current ownership. Snapshot untrusted descriptors before dispatch. Clear visible slot data when ownership changes. A stale registry revision triggers a fresh snapshot and layout. Do not keep an association to a recycled ID.

## 4. Compose rectangles rather than screenshots

Suppose Notes lies underneath Web. A full-screen shell image behind the two applications cannot show Web's title bar over the Notes document. Placing the shell entirely above them would obscure both documents. The stacking order must interleave chrome and client views.

```text
front       launcher or menu                 shell pixels
            Web title, borders and grip      shell pixels
            Web content                      Web's own view
            Notes title, borders and grip    shell pixels
            Notes content                    Notes' own view
back        desktop and launcher icons       shell pixels
```

Use the painted shell framebuffer as a common source for multiple rectangular chrome views. The slot itself is a blank, opaque placeholder in Blink. It is covered by the live client at presentation. Keep a desktop background view behind the clients. Place opaque border strips, title bars, taskbar and explicit popups using their measured positions. A chrome view exposing a rectangle of the full-screen source must select the corresponding source origin using the GUI offset convention. Do not replicate an entire framebuffer for each decoration. Avoid translucent shadows across live content in the first version.

For integral geometry, express rectangles as left/top inclusive and right/bottom exclusive. For example, if the app starts at x = −47 and the visible clip starts at x = 0, the first visible pixel corresponds to client x = 47. The reference decorator applies `offset + rect.at - intersection.at`. Test both the pixel and where a click lands. Skip empty intersections. Translate from global to app coordinates once, in the native GUI path.

Proposed render loop:

```text
on registry update or shell interaction:
    update the window model and commit React layout
    after layout, read each mounted body and its chrome rectangles
    collect the explicitly ordered popups and taskbar
    wait for an available frame slot without blocking a Gui RPC
    pump Blink and paint the matching local document
    submit pixels and rectangles with the same serial

on accepted scene:
    resolve live handles and clip against the display
    prepare chrome regions from the submitted shell pixels
    position real client views and apply stacking from back to front
    update child views, input origins and focused session
    publish the presented serial and release the slot
```

Make the host collect layout after DOM updates and associate it with the actual paint. A request from JavaScript made before style recalculation is not that guarantee. Freeze the first version's geometry while capturing a frame. Verify that `blink_paint` does not advance layout independently. If it does, extend `document.cc` to extract the registered rectangles at the same lifecycle boundary as painting. Keep graphics buffers in the host, not JavaScript arrays.

There is an existing point at which to check the geometry. The local document paint path calls `UpdateAllLifecyclePhases` and then `GetPaintRecord`. Measure the registered elements after the lifecycle update and before consuming that record. Read native layout results without reentering author JavaScript. For the initial static fixture, verify these rectangles against the host DOM readings. This avoids asking the app to guess when a queued style mutation has become visible.

At the desktop's 1,920 × 1,080 resolution, an XRGB8888 plane occupies 8,294,400 bytes before stride padding. Double buffering would require 16,588,800 bytes. Begin with one leased producer slot and one stable presentation buffer so an untrusted writer cannot change active pixels during validation. Record the actual allocated bytes and copy cost. A client repaint with unchanged shell state should require no Blink repaint and no application-pixel copy through the shell.

A release of a slot means its bytes have been consumed. It is not evidence of physical display scanout. The GUI command buffer in `repos/os/include/gui_session/gui_session.h` holds 64 commands, and `connection.h` can flush a full buffer automatically. A single client call to submit a scene is therefore not an atomic screen transaction. Count commands and test scenes across the actual buffer boundary. If intermediate states expose wrong content or input, add a staged scene commit in the native compositor path before enabling the profile. Keep the last coherent scene active during preparation.

## 5. A measured host experiment

The [HTML fixture](../scripts/01-rectangles.html) builds two overlapping windows and a launcher in headless Chrome. Run `bash scripts/02-measure.sh` from this ticket. It needs a local Google Chrome installation. The [recorded CSV](../sources/host-rectangles.csv) came from Chrome 138 with device scale one. The fixture uses no external site or app process.

The probe partitions the desktop using every horizontal and vertical rectangle edge. Inside each resulting open cell, coverage is constant for this opaque, axis-aligned model. Sampling its midpoint tests the ordering across that entire cell. The flat candidate always places live app bodies above the shell. The ordered candidate interleaves the same rectangles in DOM paint order. The oracle is `document.elementFromPoint`.

| State | Cells | Flat errors | Wrong CSS pixel area | Ordered errors |
|---|---:|---:|---:|---:|
| Launcher above overlapping windows | 63 | 4 | 18,384 | 0 |
| Overlap without launcher | 35 | 1 | 8,448 | 0 |
| Raise Notes | 35 | 0 | 0 | 0 |
| Clip and resize Notes | 28 | 0 | 0 | 0 |
| Minimize Notes | 12 | 0 | 0 | 0 |

This is a falsification of the flat placement rule on the chosen geometry. It is not a rendering benchmark. It does not exercise native GUI routing, compositor clipping, pointer capture or frame timing. Use the same geometry as the first guest test, then compare actual captured pixels and event recipients.

## 6. Input, focus and recovery

**Press in content.** The regular client receives its native event. Observe activation once, request a raise through the shell and focus the corresponding GUI session. The existing click handler can inject a synthetic press and release into the layouter queue. Tag this path explicitly so it cannot also activate a DOM button. Never round-trip arbitrary client input through shell JavaScript.

**Press on a title bar or grip.** The shell receives the press. Retain native pointer ownership until release or cancellation even when crossing a live app body. Update CSS position while moving. The reference page disables iframe pointer handling during drag. Here CSS cannot change a foreign GUI session's routing. Verify the existing GUI grab semantics and add capture in the input dispatcher if necessary. On release over another app, neither the release nor a fabricated click may enter that app. Cancel on lost focus, app exit or shell restart.

**Keyboard and launcher.** Focus the shell only while it owns an active control or launcher. Save the previous live app handle, give the shell keyboard input, route Escape to dismiss, then restore the validated target. Preserve Sculpt's supervisor shortcut. Route a global launcher chord through the trusted input policy because a background Blink document cannot receive another app's keys. A focused Notes field must never echo text into the shell's search box.

**Resize.** A grip changes a requested size, not the client framebuffer. Use the window's reported area until the client acknowledges the new geometry. The existing Web host's `Window::changed` primarily observes closure. Its callback dimensions are established when starting the browser. Add a real resize event to `web_browser/gn/browser_api.h`, update the browser viewport and presentation buffer, and acknowledge the new area before advertising live Web resizing. The local Blink host likewise needs a resize path beyond `blink_start` for dynamically sized documents. First exercise the protocol with a test client that can resize. Handle refusal by restoring the actual bounds.

**Restart.** Kill a client while its window is moving and immediately create a new one. Retained callbacks for the previous generation must not affect the replacement. Kill the shell, leave the broker and app sessions alive, cancel capture and stop forwarding events to stale chrome. Restart the shell from its local package and reconstruct the DOM from the current registry. Keep an independent supervisor recovery action to return to the stock desktop if the shell cannot start.

## 7. Implementation and acceptance

| Task | Deliverable | Evidence |
|---|---|---|
| je74 | Instrument the current wm and import a single view through the decorator role. Bind one DOM slot to the issued identity. | Trace registry birth, association, position, click coordinates and destruction. Pause shell painting while an app counter continues changing. |
| b2w2 | Build the packaged shell and native wm service, replace the stock policy components and render at least two independent app views. Two are required to expose overlap. | Capture the five host fixture states in the guest. Include Notes or Folio and Web, menu above both, taskbar restore and a CSS-only title-bar change without relinking the client binaries. |
| djog | Qualify input ownership, real resize, fixed-size behavior, crash recovery and quota pressure. | Match screenshots to scene serials and recipient event logs. Test stale IDs, duplicate mounts, app failure, shell failure and command-buffer rollover. Compare launch, CPU, backing bytes and key-to-visible intervals against stock wm using GENODE-017. |

Place new application code in `repos/gems/experiments/desktop_shell/`, the service changes with `repos/gems/src/server/wm/`, and the new profile beside `repos/gems/sculpt/option/duo_wm`. Add the package recipes, routing policy, asset staging, readiness markers, quota measurements and reference selector to the build graph from GENODE-016. The first native-view test can start with existing clients before GENODE-018 is complete. The full demonstration should reopen a Notes document after restarting only its view.

**Later**

- Arbitrary transforms, rounded live-content clips, opacity and backdrop effects need compositor support beyond rectangular view placement.
- A Chromium Viz surface implementation is worth evaluating if those effects become necessary. It would add cross-process GPU or software-buffer transport and synchronization to the current path.
- Multiple displays, fractional scale, touch and accessibility-tree federation need explicit coordinate and focus contracts.
- Public website compatibility remains separate from the privileged desktop. Never load a public page into the shell's main world.
