---
Title: Content embedding and browser isolation
Ticket: GENODE-009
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
Summary: Content embedding and browser isolation
LastUpdated: 2026-12-17T13:55:33.423020698-05:00
WhatFor: Produce a complete Qt-free Content graph and source provenance
WhenToUse: Before implementing or reviewing this milestone.
---

# Content embedding and browser isolation

Part 4 of the [GENODE-005](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md) roadmap. The [intern guide](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md) introduces the shared system, build and test environment.

## Put the web platform in its own component

The target is a navigable Chromium browser without Qt, on the x86-64 Sculpt guest, with a local address control, back and forward history, reload, keyboard and pointer input, scroll, real HTTPS and a profile separated from the trusted desktop. Web pages can contain arbitrary remote code. A local Blink document with privileged bindings cannot host them safely. The supported test includes ordinary user-driven browsing and a separate controlled origin for form and cookie behavior. It does not grant web content a JavaScript bridge to the operating system.

Use the Chromium source already selected for GENODE-006. The existing Qt build changes public C++ layouts. For example, inspect `content/public/browser/web_contents.h` and `browser_context.h` for conditional virtual functions. Rebuild interacting C++ objects together. The smallest conceptual embedder is Content directly. This branch also ships Headless, which provides a concrete Content delegate and browser context. Use the smallest existing host whose source closure can be completed. Do not build two product shells. Record why the selected path worked and measure its missing inputs against the prior graph audit.

## Build and data dependencies

Trace `headless/BUILD.gn`, `build/args/headless.gn` and `content/utility/BUILD.gn`. The earlier Linux-hosted GN audit listed 44 missing named paths in Content and 301 in Headless. Use the pinned [Chromium dependency manifest](https://chromium.googlesource.com/chromium/src/+/refs/tags/122.0.6261.171/DEPS) to recover required sources. Restrict any conditional changes to genuinely optional features. Retain the local Genode port patches and the upstream checks on certificate validity, origin policy and renderer messages. Record archive hashes and effective build flags in the ticket.

The old profile supplies working examples of NSS modules, clocks, entropy, pipes, lwIP and memory-backed files. Check the actual ELF dependencies of each reused plugin. Trace `repos/libports/src/lib/libc/internal/config.h` to the nameserver path and verify DHCP and name resolution through the guest. Map the ICU and resource packs, locale and font data into the process. An incognito profile still requires usable paths for temporary files. Ensure the browser context sees its own storage and has no route to the local collection.

## Embed and transport

Read `headless/app/headless_shell.cc` for process startup and `headless/lib/browser/headless_web_contents_impl.cc` for the underlying WebContents. In a Headless embedding use the delegate's startup callback to create a context and a tab without a remote debugging endpoint. The resource paths, task pump and process startup must work on Genode before loading a URL. Start the software surface with actual viewport dimensions. Follow `ui/ozone/platform/headless/headless_surface_factory.cc` to the CPU canvas and `content/public/browser/render_widget_host_view.h` to supported surface capture. Choose one working path after measuring the first frame.

```text
trusted address action
    validate the URL using Chromium's URL library
    request navigation through WebContents.GetController()
observer receives commit or load failure
    display the committed top-level origin or the failure
renderer frame arrives
    validate extent, format, stride and damage
    copy the affected region to the guest surface
user presses a key in the page
    send the keyboard and text events to the focused widget
```

A single-process diagnostic can help localize startup while loading a packaged test page. It is not a successful isolation result. Inspect the branch-specific child launcher, Mojo transport, shared memory and handle transfer requirements. Implement the missing Genode launch and transport work in the platform layer. A child should receive only the communication endpoints and buffers needed for its role. Validate dimensions and access rights at the receiving boundary. A website must have no way to request the collection, supervisor or parent state directly. Verify the actual process tree and capabilities in the guest. A command-line flag alone cannot prove this.

## Experiments

Start with a local test page and a rendered link. Exercise a normal public HTTPS request, verify the committed URL and expected visible content, then use a link and Back. Test page scroll, typing, focus transfer and refresh. Test a controlled page with a script that displays the availability of the local binding as ordinary text. Inspect its component routes directly. The absence of a JS property is one observation among several. Disconnect and restore the network and use a fresh request to establish recovery. Verify a separate profile receives its own state. Keep the application version and isolation limitations visible in the report.

## Later

- GPU and media acceleration require independent driver and codec testing.
- Account qualification depends on GENODE-010 and a supported engine, browser process boundary and suitable test account.
