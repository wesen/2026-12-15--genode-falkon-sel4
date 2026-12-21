---
Title: Browser compatibility and reproduction notes
Ticket: GENODE-064
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Site results from stock Chrome, stock Chromium, the earlier Content builds and Fleet."
LastUpdated: 2026-12-20T23:38:18.521211522-05:00
WhatFor: "Separate HTTP decisions, presentation, capability routes and media behavior."
WhenToUse: "Before drawing conclusions from a blank page or changing the browser budget."
---

# Browser compatibility and reproduction notes

## What this test covers

The measurements below use an x86-64 Sculpt base-hw guest with two virtual CPUs, KVM, 16 GiB of guest RAM, software graphics and QEMU user networking. The window contains anonymous public web content. Local applications run on the same desktop. No user profile, shopping account, paid subscription or desktop cookie is involved. Site content, access decisions and ads can vary across visits. A successful page load establishes support for that interaction only.

Read the [intern guide](../design-doc/01-a-browser-service-for-fleet-and-atlas.md) for the architecture. Read the [diary](01-investigation-diary.md) for failed attempts and the [task list](../tasks.md) for acceptance. The branch is [wesen/genode-sculpt, genode-064-tabs](https://github.com/wesen/genode-sculpt/tree/genode-064-tabs).

## Compare the correct binaries

| Control | What is held constant | What changes | Evidence |
|---|---|---|---|
| Desktop Google Chrome 138 | Same machine and public URL | Linux and separate clean Playwright contexts | [Load counts](../sources/host-control.txt) |
| Installed stock Chromium 159.0.8154.58 | Same machine and public URL | Linux snap with a disposable profile | [Initial visit](../sources/stock-control.txt), [second fresh profile](../sources/stock-after.txt) |
| GENODE-009 | Same Fleet image, network and display | One Genode process runs the earlier Content embedder | [Binary hashes](../sources/legacy-hashes.txt), [serial events](../sources/single65-summary.txt) |
| GENODE-011 control on Fleet | Same host and current applications | One browser and one renderer per tab, previous executable with native controls | [Baseline](../sources/stage65-summary.txt), [changed memory allocation](../sources/size65-summary.txt) |

Chromium for Linux does not run directly inside the Genode component ABI. The earlier Content embedder tests a different question from the Linux build. It removes the inter-process transport while retaining a Genode network stack and guest display. `23-compare.py` replaces the executable, its matching packs, the role configuration and required shared-memory plugin on a private disk. It verifies all changed bytes and checks the filesystem. That control has a plugin named `vfs_qtwebengine_shm.lib.so`. The split deployment needs neither that plugin nor Qt.

[Browse the 16 control screenshots in Atlas Shots](https://apps.slop.f.scapegoat.dev/atlas-shots) under steps 064.3 through 064.5. The [readback manifest](../sources/gallery.json) maps filenames to gallery IDs and SHA-256 digests.

**How to read the control screenshots.** The two-process control contains the earlier native toolbar. The shell’s new address field remains at Starting because the old binary has no Report client. The lower toolbar was used in these tests. The 960×640 window reserves 60 rows for that earlier toolbar. In Tiles a narrow column clips the surface. Super+F reveals the full viewport. Super+W switches between Tiles and Atlas.

## Public site trials on the earlier engines

### Amazon

The first seL4 control reached a Continue shopping prompt with [HTTP 200](../sources/early-navigation.txt). In the base-hw guest, Web B survived retirement of A and loaded a populated [shopping homepage](../sources/screens/amazon.png) after HTTP 202 and then 200. I typed `notebook` in the site search field, submitted it and selected a notebook from the results. The [search capture](../sources/screens/notebooks.png) includes product thumbnails and filters. The [detail view](../sources/screens/product.png) includes a product image, title, price and delivery area. See scripts 19 and 21. The first click reached language preferences while the pointer was moving. I used that page’s search bar without saving preferences.

The test stops at public product detail. No cart, sign-in, passkey, payment, purchase or cross-restart profile claim follows from it. A real account would be inappropriate for this experimental engine with its conventional Chromium sandbox disabled.

### YouTube

The old 1 GiB renderer loaded a [placeholder layout](../sources/screens/yt.png) after the Amazon session. It asked for another 266,240 bytes with only 15,368 bytes left in its sampled quota. The browser component peaked at 279,367,680 bytes. The next trial moved 512 MiB of the browser allowance to the renderer.

| Same total budget per tab | Browser allowance | Renderer allowance | Renderer peak | Outcome |
|---|---:|---:|---:|---|
| Amazon product then YouTube | 1,024 MiB | 1,024 MiB | 1,072,922,624 bytes | Resource request and no working search in the sample |
| Fresh tab, video workflow | 512 MiB | 1,536 MiB | 1,072,570,368 bytes | Homepage, results, watch page and local playback |
| Fresh tab, Amazon search then YouTube | 512 MiB | 1,536 MiB | 1,247,293,440 bytes | Both sites populated results in the same tab |

These are sampled guest PD high-water marks. They include backing outside the JavaScript heap. A quota is a ceiling. A peak is neither a simultaneous sum nor a count of physical host pages. The last run crossed the first renderer’s whole allowance. The requests, product sequence and responses differ, so this is evidence of capacity pressure, not a controlled estimate of speedup.

The [guest home](../sources/screens/yt-home.png) showed the same signed-out search prompt as the host browser. A query for `genode` produced [search results](../sources/screens/ytresults.png). Selecting the Genode Labs presentation opened a [watch page](../sources/screens/watch1.png). An advertisement followed. The [later sample](../sources/screens/watch3.png) showed the talk’s duration but a position of 0:00. I could not confirm sustained playback of that talk. The repeat used [Amazon](../sources/screens/second-search.png), [YouTube home](../sources/screens/second-yt.png) and [YouTube results](../sources/screens/second-results.png) in order.

A local media test separates decoding from the service. FFprobe counted 240 frames in a ten-second 640×360, 24 fps, silent VP8 WebM. On the host the media element ended at 10,140 ms with no reported drops. In the guest it ended at 12,720 ms with 58 of 240 frames dropped, about 24%. The [counters](../sources/clip.txt) encode event, current media time in ms, total frames, dropped frames, elapsed time in ms and error code. The first sequence is the host. The second is the guest. See the [guest result](../sources/screens/media.png). The compiler was active. HTML media counters do not measure physical display scanouts. Audio, encrypted streams and proprietary codecs require separate evaluation. This deployment routes no Play session to the browser. The experimental GN graph has FFmpeg, VPx and dav1d enabled and proprietary codecs disabled.

### The New York Times

Every measured configuration received HTTP 403 for the public front page. The one-process guest reported `committed=1 error=0 net=0 http=403`, a first paint at 3,906 ms, and load stop at 6,212 ms. That proves it received a response and painted content. It does not demonstrate a newspaper front page. Its probe counted 13 resource completions and four failures. The old probe does not identify their causes. Article navigation, consent and subscriber behavior remain unverified.

After a desktop user completed a challenge independently, a second clean profile of stock Chromium still returned 403, with two document responses, one script response and no main-document body text. The top-level 403 preceded that page’s script execution. The status alone describes a [server refusal](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/403). It does not show which observation determined the response. Language, time zone and fonts are examples of [browser fingerprinting inputs](https://developer.mozilla.org/en-US/docs/Glossary/Fingerprinting). These tests do not establish which properties were read or how they were used. There is no evidence that this initial response requires a Genode-specific defect. Rendering or interacting with a later challenge can still present independent compatibility problems.

## Private state and process checks

Each Web A or Web B instance has two children and a private in-memory BrowserContext. Browser PID 1 and renderer PID 2 are logical IDs reused across pairs. Use the distinct init child names, IDs and versions in [the guest log](../sources/guest-control.txt). After Web A stopped, Web B retained child IDs 5 and 6. Each browser obtained its own lease on the default network. The local inbound HTTP server uses a separate routing domain.

In the [two-tab comparison](../sources/screens/peer.png), A had reopened the seeded origin and B visited the same origin with no state. All eight checks succeeded in seed, read and empty modes. These cover script cookies, HTTP-only cookie round trip and script invisibility, local storage, session storage, IndexedDB, explicit CORS permission, refusal without permission, and absence of the local `genode` binding. The fixture also observes both cross-origin GETs on its second port. This is not an exhaustive security test. Separate Genode protection domains limit direct sharing across tabs, while subframes within each browser can share one renderer. The Chromium process sandbox and Site Isolation trials are disabled in this port.

## Reproduction paths

Run from the Genode checkout and use absolute paths to this ticket’s scripts. The number identifies a script, not an instruction to run every script in succession. Use tmux for persistent jobs. The earlier binary controls are optional and belong in a separate worktree.

- `01-engine.sh` uses the lab’s distributed toolchain after setting up the clean graph. `02-fleet.sh` accepts a verified GENODE-063 image as the local-application input. It extracts and verifies the application bytes. `05-overlay.py` and `06-gn-tools.py` document development of the private overrides. A checkout with the committed patches already has those changes.
- `04-manager.mjs` checks the manager without a guest. `09-ui.sh` builds each shell after the ordinary desktop tests and runs `10-controls.mjs`. Do not run the UI build concurrently with disk assembly.
- `07-early.sh` through `08-control.sh` and `16-early-smoke.sh` through `19-early-site.sh` describe the old controls. `21-amazon.sh` and `22-youtube.sh` use the same focused test window. The coordinates assume the recorded geometry. Verify the last committed origin before associating a sample with a site.
- `15-sites.mjs` and `20-stock.sh` compare host contexts. `23-compare.py` through `25-single-sites.sh` describe the one-process guest. Single-process page observations are serial only. `26-size.sh`, `31-watch.sh` and `35-mixed.sh` exercise the revised quota on the earlier binary.
- `12-fixture.py` and `32-media.py` bind only loopback. Each prints its port. `13-host.mjs` and `33-media.mjs` use clean host contexts. Use the same services from QEMU through its host alias. `30-summary.py` retains selected events and peak counters. `39-control-clean.sh` applies only to the original scratch runs and intentionally excludes the retained application inputs.
