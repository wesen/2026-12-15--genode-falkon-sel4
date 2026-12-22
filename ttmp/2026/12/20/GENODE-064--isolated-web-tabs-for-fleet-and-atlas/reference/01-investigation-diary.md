---
Title: Investigation diary
Ticket: GENODE-064
Status: complete
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Chronological engineering record for GENODE-064."
LastUpdated: 2026-12-20T22:38:16.060598598-05:00
WhatFor: "Reproduction and development history"
WhenToUse: "When resuming development or checking guest results."
---

# Investigation diary

## Step 1: Identify the browser and define the trials

I checked what the older launcher really loads. Its browser hash is the same as the original one-process build in the prepared depot. GENODE-011 already contains a more useful program with a separate renderer and a measured public page. I picked that program as the source starting point and kept the existing Fleet disk independent of the new build.

I wrote the guide and delivered it before starting implementation. It distinguishes the visible desktop controls, the browser context, the untrusted renderer and the child graph. Its acceptance procedure separates page response, visible content and interaction.

### Prompt Context

**User prompt (verbatim)**

> Ok, create a new docmgr ticket and work it out in detail so Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill).
>
> We want to be able to visit amazon.com, youtube.com, nytimes.com and have them work properly (or properly document the things that are not easily supported).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — Control revision `f74d0f7` on `sculpt-source`. Worktree `genode-064-tabs`.

### What I did

- Used docmgr to create the ticket, guide, diary and five tasks. Read `web_browser/gn/browser.cc`, `split_browser/generate.py`, `split_browser/pack.py`, the earlier public trace, the Atlas mount code and Fleet's manager and policy.

### Why

- A retained binary is useful for comparison but cannot be used as proof of process isolation.

### What worked

- `remarquee upload bundle` returned `OK: uploaded GENODE-064 - A browser service for Fleet and Atlas.pdf -> /ai/2026/12/20/GENODE-064`. This confirms cloud delivery. Created the private worktree and launched the two-stage generation with a queued source build.

### What didn't work

- `ls depot/lab/bin/x86_64/desk_browser/local` reported `No such file or directory`. This is a deployment package, not a distinct executable. `sha256sum depot/lab/bin/x86_64/web_browser/local/web_browser` returned `93c35af1…`, also listed by `../desk-hw.img.sha256`.

### What I learned

- The split source imposes a single renderer per pair. Chromium's own sandbox is disabled here. Public tests must not be promoted into a personal account or full site-isolation claim.

### What was tricky to build

- The older proof stitched together pre-existing objects. Current GN graph generation describes the native entry and transport, but a clean binary and disk need a full test.

### What warrants a second pair of eyes

- Review which endpoints can access the NIC, view session, other parent ROMs and Fleet reports. Verify that a session label cannot be selected by a manifest.

### What should be done in the future

- Finish a clean link, check its app and renderer gate separately, then inspect an actual run on the base-hw desktop.

### Code review instructions

- Read the guide and compare the graph to GENODE-011's `sources/split-public.txt`. Check `scripts/01-engine.sh` against GENODE-063's distributed build and GN targets.

### Technical details

- The prior desktop image remains under GENODE-063. The research repository owns this ticket and supporting scripts. Changes to Genode live on the separate branch in wesen/genode-sculpt.

## Step 2: Establish a control and separate Fleet’s browser authority

I used the earlier seL4 split browser as a control while rebuilding the complete GN graph. Only 145 of its 5,562 link inputs still existed. I used the clean Genode graph, verified two compiler probes and started the distributed build on uu.

I added Web A and Web B as built-in slots. Each generation owns a browser and a renderer. Only the browser may use the shell command channel. A fresh incognito BrowserContext keeps data in the tab.

### Prompt Context

**User prompt** — See [Step 1](#step-1-identify-the-browser-and-define-the-trials).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — `fd51469` and `304e4f9` in genode-064-tabs

### What I did

- Recovered and verified Fleet modules from the GENODE-063 disk. Ran the earlier control in a disposable overlay. Generated three private overrides and tested reapplying them with zero fuzz.

### Why

- Use a known baseline and a host protocol test before interpreting live site behavior.

### What worked

- Node accepted the lifecycle tests, rejected renderer and sibling reports, ignored stale exits, consumed a command once and retired the correct pair. The control showed Amazon’s Continue shopping page, HTTP 200 on YouTube and HTTP 403 on the Times.

### What didn't work

- Two GN actions reported `AssertionError: Error: root_dir (../tree/third_party/lit/v3_0) should be within gen/third_party/lit/v3_0 or ../../../blink/tree/third_party/lit/v3_0` and the equivalent for Polymer. I put the scripts in the private source root and replayed both. Ninja needs another invocation to clear the original failures. Running the manager fixture from the primary checkout also produced `ENOENT` for web-tabs.js. Running it from the test worktree fixed that.

### What I learned

- The YouTube samples showed loading. Both early Times frames still showed YouTube. The last capture showed the Times URL but no article. I kept the origin and status lines together in the control evidence.

### What was tricky to build

- Browser input and Chromium callbacks must stay on the UI thread. The bridge uses a pending Report and reads on a later pump. The browser strips query and fragment before sending an address to the shell.

### What warrants a second pair of eyes

- Check process isolation across tabs and the disabled site isolation within a renderer. Workers must never acquire built-in labels.

### What should be done in the future

- Test a separate outbound route, exercise the controls and repeat the public navigations with per-origin completion checks.

### Code review instructions

- Run `node scripts/04-manager.mjs` using the absolute path from the Genode worktree. Inspect `fleet/web-tabs.js` and the private split_browser patches.

### Technical details

- 01–03 drive build, verification and guest. 05 regenerates patches from edited files in build/controls. 06 handles only the initial script-root migration. 08 records control timing. Five local preprocessor slots limit host CPU use. The 24 and 35 second waits describe the samples and do not establish performance limits.

## Step 3: Exercise the two processes per tab on the current Fleet disk

The manager and trusted HTML were ready before the new engine. I put the earlier GENODE-011 split executable in a separate Fleet image with its original matching packs. This is a control. It retains its own native toolbar and cannot send the new browser status report. The extra address field in the pictures belongs to the new shell and will say Starting for this old binary. I used the native input path to test the deployment independently of the new browser interface.

A control run captured two browser components, two renderer components and Tasks. I used Web A to seed synthetic state, navigated again and read the state, and verified Web B remained empty on the same origin. I retired A, verified that B kept init IDs 5 and 6, searched Amazon for notebook and followed a product link. No account was used.

### Prompt Context

**User prompt** — See [Step 1](#step-1-identify-the-browser-and-define-the-trials).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — `1ed2aac`, `4c1bdb6`, `fe59b18` on wesen/genode-sculpt

### What I did

- Implemented both HTML control strips, reserved browser labels, checked real ROM content and linked the new product into Fleet’s packaging path. Reused each browser’s standard font and NSS routes. Used the existing public split binary as the first input to the image audit.

### Why

- The inbound HTTP service occupies the http network domain, which leases only a single address and has no general outbound rule. Sending both browsers through it would give misleading network failures. The named outbound route now uses the network component’s default domain.

### What worked

- Both web applications obtained leases and rendered genode.org. All eight checks passed on seed, read and empty. Verified CORS server requests for both allowed and denied responses, HTTP-only cookie round trip and invisibility to scripts, JS cookie, local and session storage, IndexedDB and absence of window.genode. TypeScript, desktop regressions and both Playwright control tests passed.

### What didn't work

- Packaging first complained about missing source archives and used_apis. I restored the matching metadata. Readback caught an index.html mismatch during an overlapping UI rebuild. I waited for both layouts and repacked. The first boot then showed `fleet: configured caps exceed available caps, proceed with 34715` and `illegal READ at address 0x0` in runtime. The corrected image passed the audit and booted.

### What I learned

- The parent supplies 50,000 capabilities across the desktop. The old 5,000 per browser role did not fit together with a 22,528 capability Fleet and the 7,952 shell. The control measured up to 1,150 per role. I reused Fleet’s 2,048 view allowance for each, giving Fleet 30,720 and the shell 2,048. These are policy ceilings.

### What was tricky to build

- Tiles allocates space independently of fixed 960×640 browser surfaces. Super+F shows an unobscured viewport. The first impatient click opened language preferences. I entered a search in that page’s search bar. The results and actual product detail are in the screenshots. I did not change any preferences.

### What warrants a second pair of eyes

- Check the label-specific Nic route before the general one. Verify that web content never sees a Fleet Report or the local V8 bindings. Treat the Playwright controller tests separately from the guest’s original native navigation.

### What should be done in the future

- Investigate the renderer memory limit hit on a YouTube navigation following the shopping sequence. Test the clean graph when complete and compare private tab replacement.

### Code review instructions

- Compare `sources/guest-control.txt` with `scripts/16-early-smoke.sh` through `19-early-site.sh`. Follow the two role labels, epoch and child IDs. Review the three browser screenshots for loaded state. The control executable SHA starts ea0ef0b5.

### Technical details

- The fixture uses QEMU’s host alias over two loopback ports. It keeps only booleans and deliberately fixed marker values. The initial clean GN probes compiled entry.o and window.o but browser.o still needed a generated Mojo header. The real graph remained in progress.

## Step 4: Separate site refusal, memory pressure and video playback

I compared three Chromium configurations with no borrowed sessions. The Times denied access in both the one-process and two-process Genode browsers and on the Linux host. The measurements tell us when the response arrived and when the document painted. They do not show that a particular piece of browser state was queried.

I tested video independently of web service policy. A local VP8 clip is small, has a known frame count, and does not require sign-in or an audio device. I measured that clip in the host and guest and recorded their HTML media counters.

### Prompt Context

**User prompts (verbatim)**

> does nytimes render in a the stock chromium? (if you can make that one run in the latest genode desktop too, just for comparison, even though we want to move away from it, but it could give us insight into if we broke something)

> ok it was due to a captcha i guess so that points to somethiing that might have been exposing a problem with our OS, I solved it on my desktop so it might not happen again on genode, but i'm curious what it tried to fingerprint

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — `abb4e9f` and `cd0a1e6`

### What I did

- Ran the installed Chromium snap from a new, private profile via its normal launcher. Ran GENODE-009’s single-process Chromium Content browser as an independent comparison in a copy of the current desktop. I then changed the RAM split in the experimental pair, added network and media counters and measured the guest’s ability to finish a known clip.

### Why

- Stock Linux Chromium requires a Linux environment. The strongest controls available here are that browser on the host and the earlier Genode Content embedder on the same base-hw desktop. They test different possible regressions.

### What worked

- The earlier native embedder loaded the Times response with HTTP 403, no network error, first paint at 3,906 ms and load stop at 6,212 ms. Chrome 138 and Chromium 159 each got 403 too. After the user completed a desktop challenge, another clean Chromium 159 profile still received 403. The first response preceded the page’s scripts.

### What didn't work

- Direct execution of the snap’s inner binary complained of missing GLIBC_2.43 and GLIBC_2.42. Running chromium-browser through its own snap resolved this. The first lock acquisition for the guest overlapped QEMU shutdown. Waiting for flock before starting the next guest resolved it.

### What I learned

- A 403 response does not identify a particular fingerprint. I collected the top-level status, aggregate resource observations and load events without scripts, cookies or an image of the news site. The old browser recorded four resource failures. No evidence identifies the properties, if any, tested by the challenge.

### What was tricky to build

- The first renderer reached 1,072,922,624 bytes and requested 266,240 more on YouTube. Browser high-water usage was much lower. I assigned the browser 512 MiB and the renderer 1,536 MiB within the original 2 GiB. A fresh trial produced a real YouTube homepage, thumbnails and the Genode Labs watch page. The talk itself was still at 0:00 at the last sample.

### What warrants a second pair of eyes

- Do not infer that memory explains every stall. The guest played a 640×360 silent VP8 WebM to completion in 12,720 ms. The HTML video API reported 240 total frames, 58 dropped. The equivalent host result was 10,140 ms and zero drops. The compiler was running. This is an observation under contention, not an idle benchmark or a count of physical scanouts.

### What should be done in the future

- Repeat the same sites with the new controls and inspect native completion categories. Separate successful demux, playback progression, audio routing, video presentation and service authorization.

### Code review instructions

- Read `23-compare.py` and `24-single-trial.sh`. Check the single process and the byte comparisons. Read `sources/single65-summary.txt`, `sources/stock-after.txt` and `sources/clip.txt` alongside `32-media.py`. Clip records give event, media milliseconds, total frames, dropped frames, elapsed milliseconds and the media error number.

### Technical details

- The native observer records request destination enum, net error and status once per distinct combination per loading interval. It omits URLs and bodies. The compile probe passed with the generated Mojo headers. The new executable still needed to link and boot at this point.

## Step 5: Repeat the high-memory transition and prepare the release trial

I navigated from Amazon search directly to YouTube in a fresh web pair. Both YouTube home and search rendered after the shopping page, with the renderer using more than the original 1 GiB allowance. The repeat omits the extra product click. I retained separate evidence rather than treating it as a byte-for-byte replay.

### Prompt Context

**User prompt** — See [Step 1](#step-1-identify-the-browser-and-define-the-trials).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — `cd0a1e6` and the release scripts in this ticket

### What I did

- Captured the second sequence and wrote a table identifying the controls, inputs, resource units and remaining gaps. Added an interactive launcher and scripted the clean link, deployment and guest trial.

### Why

- Heavy page transitions can fail even with a working isolated page. The revised run must include earlier site activity before interpreting the larger allowance.

### What worked

- Web B reached 1,247,293,440 bytes charged in the renderer and 311,939,072 bytes in its browser. Both home and results included real controls. Entry, browser and window compiled with the generated GN flags. I queued full assembly after the graph and incremental retry.

### What didn't work

- Automatic approval review declined a cleanup list that included build/retained. I left the verified application inputs and the build trees intact and changed cleanup to operate on closed, individually named control images and two dedicated temporary profiles only. The narrowed cleanup was approved.

### What I learned

- The earlier trial’s failed allocation is consistent with the revised peak. The two trials do not have identical site responses, so I avoid causal claims about performance or every other failure.

### What was tricky to build

- The full build needs generated Mojo headers. I used the final GN compiler invocation with output redirected into a private probe directory. Retrying only after the missing header appeared avoided creating a second concurrent Ninja writer.

### What warrants a second pair of eyes

- Review `sources/size65-summary.txt`, particularly the two roles on the second tab. Verify the HTTP control count and that no old Headless pack is paired with the clean graph.

### What should be done in the future

- Keep the final runnable desktop and launcher, finish guest validation and report any remaining unsupported site features.

### Code review instructions

- Read `reference/02-browser-compatibility-and-reproduction-notes.md`, then inspect scripts 28, 30, 35 and 36. Check the startup deadline against the lab’s existing trials.

### Technical details

- Before and after the control cleanup, free capacity on the root filesystem was approximately 130 and 133 GiB. The selected files used 2.4 GiB. The verified application extracts in g64/build/retained remain available. The terminal control disk can be reproduced using GENODE-063’s retained disk and the previous browser binaries.

## Step 6: Publish the comparison gallery through its own Slop verb

Published sixteen selected guest captures in [Atlas Shots](https://apps.slop.f.scapegoat.dev/atlas-shots). The gallery already had forty items. The published frames use the GENODE-011 control engine in Fleet. Its native toolbar and an unconnected shell strip are visible in the same image.

### Prompt Context

**User prompts (verbatim)**

> can you publish the screenshots to https://apps.slop.f.scapegoat.dev/atlas-shots ?
>
> it's maybe in a past diary or script or overall it's through `slop help --all` and jsverbs
>
> what's the command to `slop` ?

**Assistant interpretation** — Publish the tested control set and show the command.

**Inferred user intent** — Use the existing Atlas gallery and preserve the earlier captures.

**Commit (code)** — Ticket script and verified manifest in this commit. The shared client is `repos/gems/experiments/host/publish.mjs`.

### What I did

- Checked `slop mount ls apps.slop.f.scapegoat.dev --server local -o json` and `slop on atlas-shots ls --server local --format json`. Used the existing client on each reviewed PNG.

### Why

- The app defines its own add verb. Reusing it preserves its caption and chunk conventions.

### What worked

- All 16 PNGs reconstructed from stored parts matched the ticket byte for byte. The final list contained the 40 original IDs and 16 new ones.

### What didn't work

- The first upload succeeded but `assert.ok(id)` failed. JSON output for `add` is an array of one row. On retry, the unique chapter and caption matched the first upload and prevented a duplicate. Automatic review also declined a push directly to the default branch, so I recorded the addendum on a local ticket branch.

### What I learned

- The correct direct call for a new PNG is `base64 -w0 shot.png | slop on atlas-shots add "Window resize" --caption "Web A after resizing" --step 064.6 --server local --format json`.

### What was tricky to build

- Images can span several documents. Concatenate the data fields in part number order before decoding base64.

### What warrants a second pair of eyes

- Compare `sources/gallery.json` and `sources/screens/` before sharing a capture. Each caption distinguishes control behavior from later integration.

### What should be done in the future

- Keep separate chapter labels for the rebuilt service and test responsive layout.

### Code review instructions

- From the fork root run `SHOTS_SERVER=local node "$s/40-gallery.mjs"` with `s` set to the absolute ticket scripts directory. The command writes missing entries.

### Technical details

- Steps 064.3, 064.4 and 064.5 cover two tabs, memory changes and a repeat visit. Each manifest row contains the source filename, assigned ID and SHA-256.

## Step 7: Carry shell geometry through Chromium and test reflow

The gallery made two integration gaps visible. Sketch and a pair of browsers shared a screen with Tasks. Web A occupied less than its column height and Web B was clipped at the bottom. Both showed two address fields. The control executable still paints its own 960 × 640 surface. Its second toolbar belongs to the previous embedder. Only the local header should survive in Fleet.

### Prompt Context

**User prompts (verbatim)**

> also does the resize of the window / responsive not make it through to the renderer? [Image #1]
>
> also why the double chrome for the address bar? [Image #1] which one is supposed to be the right one?

**Assistant interpretation** — Explain which toolbar has authority and follow a size change down to the document.

**Inferred user intent** — Make page layout track the visible body of the window while preserving tab state.

**Commit (code)** — `da408f1d29e0f87764c971b9671537215ebabd46` on genode-064-tabs.

### What I did

- Read Tiles fit(), the Atlas grip, atlas.cc, Gui::Connection::window(), the browser’s input pump and HeadlessWebContentsImpl::SetBounds(). Removed the web exclusions, retained the legacy area fallback only for ordinary Fleet workers, and reset remembered sizes when a window ID goes away.

### Why

- The previous guest logged resize requests for Sketch and Tasks alone. Even if the shell had published the request, Window::changed() checked only for close and the Viz consumer expected its startup dimensions.

### What worked

- All three Genode target objects compiled with the generated flags. Both shell bundles passed TypeScript, desktop regressions and Playwright. The Atlas grip requested 633 × 497 and the single Tiles body requested 1910 × 1023. On the host, one live document reported two columns at 960 × 640, one at 633 × 497 and two again at 1910 × 1023.

### What didn't work

- The older comparison binary cannot consume shell navigation or window sizes. Its lower native bar is operational and its upper bar never gets a Report. The first fixture restart command used a session selector where tmux expected a pane. I verified the owner and targeted its particular pane.

### What I learned

- HeadlessBrowserImpl::PlatformSetWebContentsBounds in headless_browser_impl_aura.cc resizes the native view and calls RenderWidgetHostView::SetSize. Reconfiguring the capture dimensions alone would not trigger CSS reflow.

### What was tricky to build

- The Genode entrypoint runs concurrently with Chromium. An atomic area transfers the latest request to the UI pump. The same thread changes the GUI mapping, sets the view area, drops the previous capture generation and sets bounds. Only an active stream restarts. This preserves the document and pending input.

### What warrants a second pair of eyes

- Check odd-sized frames and a resize while the first navigation is pending. Confirm that the lower toolbar disappears in the actual new image. At this checkpoint those guest checks are pending.

### What should be done in the future

- Run `41-viewport.py` after `28-accept.py` and compare DESK request lines, web_browser content frame dimensions, JS innerWidth/innerHeight and computed grid columns. Check that the same process IDs survived and /seed was delivered only once.

### Code review instructions

- Inspect `desktop_shell/ui/{main,tiles/main}.tsx`, the split_browser browser and main.cc patches, `10-controls.mjs` and `12-fixture.py`. `38-finish.sh` rechecks the incremental graph after the preceding full compile so changes during a build cannot silently miss the final link.

### Technical details

- The lab uses the same 4096-per-edge cap as blink_window. The fixture breakpoint of 756 CSS px is two 320 px cards, one 12 px gap and two 52 px margins. See `sources/resize-controls.txt`.

## Step 8: Link the Fleet allocator and observe two independent browser pairs

The fresh GN build completed. It selected a Qt-free split executable, its direct entry object and 12,920 thin-archive members before enabling the allocator. The first link exposed two dependency mismatches. Once resolved, the desktop booted and served two independent private tabs under a single set of Atlas controls. Its first live resize also exposed an incorrect assumption in the frame consumer.

### Prompt Context

**User prompt** — See [Step 1](#step-1-identify-the-browser-and-define-the-trials).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — `4dd45981002e5a0a982b351c25aa4ddb450cc095` and the browser integration in `da408f1`.

### What I did

- Reused the ABI-only repository pattern in `mojo_renderer/check`. Selected `--sparse-pool` for the Fleet Chromium tree and compiled pool.cc with BLINK_WINDOW_POOL so the Gin provider has a Genode environment. Updated the guide’s GN command for this source selection.

### Why

- Genode’s final link consumes compiled objects. Importing whole API build rules pulled in optional ports. The Fleet Gin and PA implementations both call the project pool. The provisional graph had omitted it.

### What worked

- The private program was 212,376,040 bytes. The image audit checked 30 ELF files and found no Qt. A started at component IDs 1 and 2, B at 3 and 4. Restart changed only A, to 5 and 6. Stopping both left Tasks running. Both profiles passed HTTP-only and JS cookies, local and session storage, IndexedDB, CORS allow and deny, and absence of a desktop binding. Published and read back four more images in 064.6.

### What didn't work

- First `Ports not prepared or outdated: expat libc stdcxx`, then unresolved `genode_pa_*`, `Genode_code::*` and `_M_pbump`. I repaired a quoting mistake in the generated link script before rerunning. The first viewport test timed out on Web A. A had requested 632 × 1023 and its JavaScript reported one column but the browser latched `Surface error`. B delivered the expected 633 × 1023 frame.

### What I learned

- `genode-x86-g++ -dM` gives `long long int` for the signed 64-bit type. The runtime DSO exports the streamoff overload with mangling ending in x. The API list names the overload ending in l. The private stub checks the real DSO and changes this one entry. The shared library and original API file remain unchanged.

### What was tricky to build

- Generating the GN archive takes time even with one changed source. `42-sparse.sh` restored the distributed build rules after GN regeneration and `38-finish.sh` rechecked the source graph before linking. The regular Sculpt packer also creates its dated image under the shared genodelabs depot.

### What warrants a second pair of eyes

- The new browser must discard transient content rectangles without accessing memory through incompatible strides. Decoding the layout change and displaying it are separate tests.

### What should be done in the future

- Repeat the identical viewport sequence, including the one-column pair, zoom and restore. Retain only the tested final desktop image once the check passes.

### Code review instructions

- Inspect `scripts/42-sparse.sh`, `split_browser/link`, `split_browser/gn/native.gn`, and `sources/first-source.txt`. Check `sources/screens/profiles.png` for the single header and `resize-check.png` for the first reflow failure.

### Technical details

- The browser and renderer each initialize a private pool. The archive is thin, so its objects must survive through linking. `nm -D --defined-only` checked the installed stdcxx. The V8 and Chromium toolchain trees are independent of the runtime library.

## Step 9: Verify the one-bar desktop, distinguish a partial frame from failure and locate a resolver mismatch

The second build preserved the same browser and renderer while the visible grid changed from two columns to one and back. Full-size painting followed each partial frame. The single Atlas bar accepted a typed URL. The resulting DNS error was visible on the native side of the request.

### Prompt Context

**User prompt** — See [Step 1](#step-1-identify-the-browser-and-define-the-trials).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — `42bcd2c6d84dede55f2495e78df1896334907d72` for presentation. Resolver verification follows.

### What I did

- Ran the private-state and layout suites on a new overlay. Sent mouse and keyboard input to the actual HTML field, captured the URL origin in the serial log, and compared the ELF symbol tables to the older control.

### Why

- The original guest observation could only distinguish a size mismatch from a stopped stream by recording both visible and coded rectangles. A successful host Playwright test cannot establish the guest’s CSS layout.

### What worked

- Web A requested 632 × 1023 and first received visible pixels of 632 × 679 in a 632 × 1023 buffer. The next frame fit. Web B was 633 × 1023. A expanded to 1918 × 1031 then returned to 960 × 640. The /seed document was requested exactly once, and A’s two component IDs stayed 9 and 10. Published and verified 23 gallery items in total through 064.7.

### What didn't work

- Typed www.amazon.com produced net=-105. The network had a DHCP lease and 10.0.2.3 nameserver. Chromium’s `libc_interceptor.cc` logged `Cannot find getaddrinfo with dlsym.` The earlier control had the same DNS file-watcher warnings but no such lookup failure.

### What I learned

- `nm -D` on the old program showed `U getaddrinfo`. On the failed build it showed `T getaddrinfo`. The deployed libc already exports the resolver. The Qt-free graph had compiled a Linux forwarding wrapper whose RTLD_NEXT lookup did not work on this system.

### What was tricky to build

- A letterboxed frame belongs to the new capture generation. A generation counter alone cannot guarantee that the content rectangle has settled. Keep the frame checks and wait for the full rectangle during the transition.

### What warrants a second pair of eyes

- Inspect the full-size path on a non-animated page. Inspect the renderer routes independently of DNS in the browser PD. No new renderer service is required.

### What should be done in the future

- Check the direct resolver import and repeat the typed Amazon request before accepting the disk. Run the other public sites independently and report their exact support.

### Code review instructions

- Read `sources/second-source.txt` and compare `screens/resize-check.png` with `screens/narrow.png`. Review `scripts/41-viewport.py`, `44-resolver.sh` and `45-address.sh` in order.

### Technical details

- QEMU uses the base-hw desktop, two virtual CPUs and a private overlay. The browser uses its own NIC session. No rendering test read page content from a logged-in account.

## Step 10: Verify public browsing through the Atlas field and isolate renderer pressure

Using the rebuilt browser, I entered www.amazon.com in the shell and followed a result to a product. I then checked a YouTube watch page in the same pair. The two source trials preserve separate evidence of the initial capability shortage and behavior after moving slots to the renderer.

### Prompt Context

**User prompt** — See [Step 1](#step-1-identify-the-browser-and-define-the-trials).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — `272f684989d51aa2274ac50fe6c159c8df1184b8`, `cbe0fb7a53f38645eb861d84cc9bbccee03f99b8` and `a836cb337f8bf0463159b89847fb2324b3441c8e` in wesen/genode-sculpt.

### What I did

- Checked the ELF import, drove the real Atlas and Amazon inputs with the mouse and keyboard, inspected a product, requested the YouTube home and results URLs from Fleet, and clicked a public talk. Replayed with the final quota split and repeated the private-state, resize, local video and log-only Times trials.

### Why

- A command entered via the serial operator cannot establish whether the visible address field works. A watch URL cannot prove that video time advances.

### What worked

- The executable now imports `U getaddrinfo`. Amazon returned 202 and then 200. Suggestions, product photos and product information appeared. Search retained 200 on a same-document update. YouTube returned 200 for home and search. A fresh Web A played a local 10-second silent VP8 file to the end, with 240 frames and one reported drop in 11,586 ms elapsed.

### What didn't work

- The initial pointer displacement missed the search field. Script 46 corrects the position. The original observer lost the response status on a same-document change. The web66 trace recorded `child "web_a_render" requests resources: cap_quota=4` at 1,345 slots out of 1,345. On web67 the talk was still at 0:00 of 27:38 after 42 seconds. The final Times visit returned 403.

### What I learned

- The replay reached 1,520 of 1,829 slots in the renderer without requesting more. This relieved the measurable pressure. It did not establish the reason for the stalled player.

### What was tricky to build

- A same-document change can update the address without creating a new HTTP response or capture session. I preserved both. The renderer transfers 512 capability slots to its sparse region map and the browser had sufficient headroom to give up that many slots.

### What warrants a second pair of eyes

- Inspect the ten 2 MiB rejections at the 128 MiB shared grant limit. All appeared during Amazon before the first YouTube navigation. Check the cap limit at the peak of the cap counter separately from the limit at the RAM peak.

### What should be done in the future

- Measure codec selection, media buffering transitions and decoder events around the ad to presentation transition. Keep the public tests signed out.

### Code review instructions

- Review `split_browser/generate.py`, `split_browser/patches/gn/browser.cc.patch`, `tool/stage-web-tabs`, scripts 45–50 and `sources/acceptance.txt`. Compare `sources/cap-limit.txt` with the last two counter lines in the replay.

### Technical details

- The final browser and renderer receive 512 and 1,536 MiB respectively, with 1,536 and 2,560 capabilities. The mixed sequence reached separate high-water marks of 358,424,576 and 720,953,344 bytes. The configured allowances are ceilings.

## Step 11: Keep the tested desktop and publish the observations

The retained disk opens the new Web A in a disposable session. I verified the launcher on a fresh guest, shut it down, recorded the evidence and removed the obsolete private images and large build outputs. The gallery separates the older control from the shell that can actually drive the new browser.

### Prompt Context

**User prompt** — See [Step 1](#step-1-identify-the-browser-and-define-the-trials).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — `a836cb337f8bf0463159b89847fb2324b3441c8e` on the remote Genode feature branch. The preceding local ticket evidence is `a064168523fddc91eab55f3dfb171cc71b9bdf9a`.

### What I did

- Used `51-keep.sh` to verify the candidate against the recorded digest and choose it as the runnable desktop. Ran `36-play.py --display none --verify` under tmux. Stopped the two loopback servers. Collected GN arguments, navigation and frame events, executable imports and module hashes before reclaiming the temporary build products. Completed all five docmgr tasks and closed the ticket.

### Why

- The copy that a user launches has to work independently of the experimental browser binaries, control overlays and build trees. The screenshot captions distinguish different binaries, which matters because only the lower bar worked in the legacy control.

### What worked

- Web A committed a page and delivered a frame in a fresh guest. `git ls-remote` returned a836cb3 for `github` branch `genode-064-tabs`. Script 40 verified all 32 PNGs byte for byte after publication. The gallery contained 72 IDs. All 60 local Markdown file references resolved. The reMarkable cloud listing contains both the original guide and the new guide with measurements. `docmgr doctor --ticket GENODE-064 --stale-after 30` passed.

### What didn't work

- An initial byte comparison differed at byte 529. The packer renames the third GPT entry from `GENODE` to `GENODE*` on the output copy. I repeated the same rename on a disposable copy, then compared every byte successfully. The cleanup paused on three read-only files. I checked those font and license copies against the shared originals before confirming removal. Automatic review declined an earlier command to push the diary to the research repository’s main branch because the target branch was unclear. Ticket commits remain on the local branch `genode-064-gallery`. A later review of the combined local write timed out. Saving the evidence and committing locally in separate steps succeeded.

### What I learned

- The 1,087,373,312-byte raw image takes about 440 MiB of disk and has no backing file. The trial overlays can be discarded once the raw disk and the launcher have passed. The image’s SHA-256 is `a4134b01dba435851aed5bd7fa37b136e430aeccf28093b6f05b2579f7f91cbf`.

### What was tricky to build

- Reused the common packer and preserved its actual partition naming behavior. The dry run itemized 7.2 GiB. Free space on the filesystem went from 137,771,171,840 to 145,480,187,904 bytes during final cleanup. This excludes the earlier 2.4 GiB control cleanup. The remote scratch cleanup reported 43 MiB and completed.

### What warrants a second pair of eyes

- The generated `depot/genodelabs/image/sculpt-pc-2026-12-21.img` and its boot directory are in the shared source depot. I left that dated publishable copy in place for shared-depot lifecycle management, separate from the ticket launcher. Retire it when that depot version is superseded and no consumer depends on it. Earlier automatic review excluded `g64/build/retained` from cleanup. Its 423 MiB of verified application inputs remain available for staging future Fleet images. Revisit these inputs when replacing that baseline.

### What should be done in the future

- Regenerate the GN trees and distributed build graph before another browser link. The run-specific intermediate outputs, test overlays and obsolete private disks have been removed. Keep the disk for interactive public trials until a replacement passes the same launcher check.

### Code review instructions

- Read `reference/02-browser-compatibility-and-reproduction-notes.md`, then compare `sources/build.txt`, `sources/desktop.sha256`, `sources/acceptance.txt`, `sources/gallery.json`, `sources/cleanup.txt` and `sources/delivery.txt`. Scripts 51–53 are specific to this run. Use the separate launcher for a new interactive session.

### Technical details

- The retained base-hw disk lives at `sources/local/desktop.img`. Its use is independent of the shared depot copy. QEMU uses two virtual CPUs and 16 GiB of guest RAM in a memfd. The run kept build outputs and test images on disk. No QEMU or fixture process from this ticket was left running.
