---
Title: Browser compatibility and reproduction notes
Ticket: GENODE-064
Status: complete
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Site results from stock Chrome, stock Chromium, the earlier Content builds and Fleet."
LastUpdated: 2026-12-21T19:47:00-05:00
WhatFor: "Separate HTTP decisions, presentation, capability routes and media behavior."
WhenToUse: "Before drawing conclusions from a blank page or changing the browser budget."
---

# Browser compatibility and reproduction notes

## What this test covers

The measurements below use an x86-64 Sculpt base-hw guest with two virtual CPUs, KVM, 16 GiB of guest RAM, software graphics and QEMU user networking. The window contains anonymous public web content. Local applications run on the same desktop. No user profile, shopping account, paid subscription or desktop cookie is involved. Site content, access decisions and ads can vary across visits. A successful page load establishes support for that interaction only.

Read the [intern guide](../design-doc/01-a-browser-service-for-fleet-and-atlas.md) for the architecture. Read the [diary](01-investigation-diary.md) for failed attempts and the [task list](../tasks.md) for acceptance. The branch is [wesen/genode-sculpt, genode-064-tabs](https://github.com/wesen/genode-sculpt/tree/genode-064-tabs).

## The Fleet browser that ships in the test disk

The selected [source revision](https://github.com/wesen/genode-sculpt/commit/a836cb337f8bf0463159b89847fb2324b3441c8e) uses Chromium Content without Qt. The browser and its resource packs were compiled for this ticket. The local Fleet application binaries came from the verified GENODE-063 desktop. The desktop shell was rebuilt with the HTML controls. The [graph and link checks](../sources/build.txt), [GN flags](../sources/browser-args.gn), [binary hashes](../sources/desktop-modules.sha256) and [disk digest](../sources/desktop.sha256) identify this combination. The image audit checked 30 ELF files and the depot paths for Qt dependencies.

### Which address bar controls a page

Use the **upper field in the window decoration** in the new build. It belongs to the local Atlas or Tiles document. Fleet sends navigation requests to the browser. Only the browser reports the address, load state and available history operations. The public document has no access to the local desktop bridge. In the [earlier experiment](../sources/screens/loaded.png) the older program still drew its own toolbar. Only its lower field worked. The shell could not get a status report from that executable, so it stayed at Starting. A current pair has a [single working field](../sources/screens/profiles.png) and reserves zero rows inside the page for native controls.

The browser retains the last HTTP result across a same-document history change. Amazon search exposed a bug here. A page script changed the address after a successful request and the observer showed 0. An in-document change supplies no replacement HTTP response. Handling it without tearing down capture preserved both the displayed page and the 200 response.

### How to distinguish a cropped window from reflow

A successful resize requires agreement between the requested client area, the visible Chromium frame, and the layout observed by the page. Script 41 collects those three independent observations. The test document reports its CSS grid column count alongside `innerWidth` and `innerHeight`. Chromium can briefly supply a 632 × 1023 coded buffer with only 632 × 679 visible pixels. Waiting for the first full-sized frame fixes the blank area seen in the [intermediate trial](../sources/screens/resize-check.png). The guide identifies the C++ methods and bounds checks involved.

| Arrangement | Web A viewport in CSS pixels | Columns | Capture |
|---|---:|---:|---|
| Tiles with Sketch | 952 × 1023 | 2 | [Wide](../sources/screens/wide.png) |
| Add Web B in a third column | 632 × 1023 | 1 | [Narrow](../sources/screens/narrow.png) |
| Close Web B | 952 × 1023 | 2 | [Measurements](../sources/acceptance.txt) |
| Expand in Tiles | 1918 × 1031 | 2 | [Expanded](../sources/screens/expanded.png) |
| Return to Atlas | 960 × 640 | 2 | [Restored](../sources/screens/restored.png) |

The document was requested once. Both of Web A’s child IDs stayed the same. Web B independently reported 633 × 1023 and a single column. A site with a wide minimum layout may still need horizontal scrolling at these widths. A partial screenshot of an arbitrary site cannot distinguish its CSS rules from a stale browser viewport.

### Public results on the source build

| Exercise | Evidence | Remaining limit |
|---|---|---|
| Amazon | Entered `www.amazon.com` in Atlas. HTTP 202 was followed by 200. Typed `notebook`, observed [suggestions](../sources/screens/search-entry.png), pressed Enter for [results](../sources/screens/live-search.png) and clicked a photo for [product detail](../sources/screens/live-product.png). | Several resource failures and ten shared-buffer grant denials were logged during this sequence. No shopping account, cart change, checkout or purchase was tested. |
| YouTube | The same session reached [home](../sources/screens/live-youtube.png) and [search results](../sources/screens/live-results.png) by URL through Fleet. Clicking a presentation opened a watch URL. | At the [42-second observation](../sources/screens/live-later.png) the 27:38 talk was still at 0:00. Sustained playback is unverified. |
| Local silent VP8 | In a fresh pair, [playback completed](../sources/screens/source-media.png) at media time 10,000 ms. The browser counted 240 frames, one dropped, in 11,586 ms of elapsed time. | This isolates a simple HTTP range and decode path. Audio, a service’s stream selection, adaptive playback and encrypted media require separate trials. |
| The New York Times | A fresh Web A reported HTTP 403 at 3.29 seconds, still 403 at 31.33 seconds with loading complete. [Numeric results](../sources/acceptance.txt) | No front page or article was verified. See the independent stock browser controls below. |

For the [32 reviewed guest screenshots](https://apps.slop.f.scapegoat.dev/atlas-shots), steps 064.3–064.5 show the earlier engines. Steps 064.6–064.7 show the control and resize changes. Steps 064.8–064.9 show the first working public sequence on the rebuilt browser, including its capability shortage. Step 064.10 shows the follow-up after reallocating the same total budget. Script 40 checks each caption and reconstructs each PNG from the stored parts for a byte comparison. All 40 pre-existing IDs remained present when the set reached 72.

### What the resource adjustment did

The [first source trial with working DNS](../sources/web66-summary.txt) used an equal split of the 4,096 capability slots assigned to a pair. The renderer exhausted its effective allowance of [1,345 slots](../sources/cap-limit.txt) and asked for four more. The browser’s observed peak was 370. Transferring 512 slots accounts for the renderer’s initial transfer to its sparse region map. Increasing the total would also consume the parent’s remaining capacity.

| Web A role | Configured RAM | Configured slots | Final sampled RAM peak | Observed slots at the cap peak |
|---|---:|---:|---:|---:|
| Browser | 512 MiB | 1,536 | 358,424,576 bytes | 414 of 859 |
| Renderer | 1,536 MiB | 2,560 | 720,953,344 bytes | 1,520 of 1,829 |

The [replay](../sources/web67-summary.txt) exceeded the former renderer limit without additional web child quota requests. The session and region-map transfers explain why the available count can change and is smaller than the configured count. The [acceptance trace](../sources/acceptance.txt) records the last counter pairs from this sequence. The summary’s `cap_limit_at_ram_peak` is sampled at a different event. Preserve this distinction when comparing runs.

The transfer broker separately limits live grants to 128 MiB. The ten denied 2 MiB requests precede the first YouTube navigation in the same log. The watch page still stalled after removing the observed capability shortage. Neither counter identifies the underlying playback problem. A follow-up should record media selection, decoder startup and buffering transitions with timestamps, omitting URLs and response content.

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

### Launch the saved disk

The disk is local and ignored by Git. On the build machine, use the tested worktree and start a disposable guest. The shell variable `s` below points at this ticket’s scripts.

```bash
cd /home/manuel/code/others/sculpt-lab/g64
s=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/20/GENODE-064--isolated-web-tabs-for-fleet-and-atlas/scripts
tmux new-session -s fleet-browser "python3 -B '$s/36-play.py'"
```

The default GTK session opens Amazon in Web A. An optional URL argument changes the starting page. Open Web B from Atlas. Super+W changes the layout. Super+F expands a tile. Exiting QEMU discards the overlay and the private browser state. For the smoke check, use `python3 -B "$s/36-play.py" --display none --verify` in tmux. Its success condition is a committed HTTP response and a delivered frame. Even an HTTP refusal can satisfy this limited check.

### Repeat an instrumented trial

1. To rebuild after removing Ninja outputs, prepare the toolchain, source tree and GN outputs in section 7 of the guide. Script 02 takes the previous build worktree as an argument. Script 01 takes the compiler worktree as an argument. The distributed setup depends on the earlier ticket’s remote toolchain and `uu.ninja`. Script 38 rechecks the graph, links, tests the shell, stages both roles and assembles the disk. Supply an explicit new output path to 38 to preserve the verified desktop. Script 48 does this for a candidate. Scripts 42 and 44 document the repairs to an existing graph.
2. For a controlled run use a fresh lowercase guest name, such as `trial64`. From g64 set `l="$s/../sources/local"`. After ensuring prior test services have stopped, run `python3 -Bu "$s/12-fixture.py" >"$l/fixture.log"` and `python3 -Bu "$s/32-media.py" >"$l/media.log"` in separate tmux sessions. The harness reads the ephemeral ports from those logs.
3. In a separate tmux session run `bash "$s/03-guest.sh" trial64 boot "$l/desktop.img" 16384 >"$l/trial64.log" 2>&1`. Use another pane in g64 to run `python3 -Bu "$s/28-accept.py" trial64` and then `python3 -Bu "$s/41-viewport.py" trial64`. Preserve the latter output as `"$l/viewtest.log"` for script 45. The two scripts share one guest. The standalone launcher sends its own startup commands and is for a separate run.
4. For public trials use scripts 45–47, 49 and 50 with the same guest name. Inspect each pointer target first. The recorded coordinates depend on the layout and site content. Script 47 starts with the pointer already over the reviewed photo. Run `python3 -Bu "$s/43-live.py" trial64 times` for a numeric-only measurement. Shut down with `bash "$s/03-guest.sh" trial64 quit`, stop both fixtures, and run `python3 -B "$s/30-summary.py" trial64`.
5. Scripts 51–53 encode the exact disk selection, cleanup and evidence collection for the named lab runs. Collect build metadata before cleanup. The [standalone image check](../sources/kept.txt) and [cleanup record](../sources/cleanup.txt) show which files remained after this trial.

### Publish a reviewed screenshot

The gallery uses the app’s `add` verb on the local Slop server. For one new image, supply the PNG bytes as base64 on standard input.

```bash
base64 -w0 shot.png | slop on atlas-shots add "Window resize" \
  --caption "Web A after resizing" --step 064.7 --server local --format json
```

For the recorded set, `SHOTS_SERVER=local node "$s/40-gallery.mjs"` checks the mount and existing captions before sending anything missing. The [manifest](../sources/gallery.json) records the verified object IDs and digests.

### Earlier experiments

Run from the Genode checkout and use absolute paths to this ticket’s scripts. The number identifies a script, not an instruction to run every script in succession. Use tmux for persistent jobs. The earlier binary controls are optional and belong in a separate worktree.

- `01-engine.sh` uses the lab’s distributed toolchain after setting up the clean graph. `02-fleet.sh` accepts a verified GENODE-063 image as the local-application input. It extracts and verifies the application bytes. `05-overlay.py` and `06-gn-tools.py` document development of the private overrides. A checkout with the committed patches already has those changes.
- `04-manager.mjs` checks the manager without a guest. `09-ui.sh` builds each shell after the ordinary desktop tests and runs `10-controls.mjs`. Do not run the UI build concurrently with disk assembly.
- `07-early.sh` through `08-control.sh` and `16-early-smoke.sh` through `19-early-site.sh` describe the old controls. `21-amazon.sh` and `22-youtube.sh` use the same focused test window. The coordinates assume the recorded geometry. Verify the last committed origin before associating a sample with a site.
- `15-sites.mjs` and `20-stock.sh` compare host contexts. `23-compare.py` through `25-single-sites.sh` describe the one-process guest. Single-process page observations are serial only. `26-size.sh`, `31-watch.sh` and `35-mixed.sh` exercise the revised quota on the earlier binary.
- `12-fixture.py` and `32-media.py` bind only loopback. Each prints its port. `13-host.mjs` and `33-media.mjs` use clean host contexts. Use the same services from QEMU through its host alias. `30-summary.py` retains selected events and peak counters. `39-control-clean.sh` applies only to the original scratch runs and intentionally excludes the retained application inputs.
