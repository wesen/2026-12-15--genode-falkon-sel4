---
Title: Implementation diary
Ticket: GENODE-042
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Native HTML packages and the Relay document"
LastUpdated: 2026-12-19T13:35:15.12019041-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Trace the requested behavior and define the boundary

I followed the actual Relay entry document from the Slop checkout to the native Blink installation API. The measured inputs exceed a Report message before serialization. The guide separates document delivery from worker traffic.

### Prompt Context

**User prompts (verbatim)**

> What would be some pretyt "chunky" tickets. Also, I want the first major app to be ported to be relay, carrying over the lunaroute + qwen4 on bling.local LLM settings.
>
> Study and answer concisely

> Ok, create the tickets, or each ticket, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, impement the tickets, in parallel if you want, with each agent commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> After each ticket,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement and qualify Native HTML packages and the Relay document in the Relay series.

**Inferred user intent** — Run the actual workbench, preserve the model choices and establish a reproducible guest experiment.

**Commit (code)** — Planning and baseline probe before implementation.

### What I did

- Created six GENODE tickets through docmgr and compared Slop revision a96d1eb5 to the prepared c78bd53 Genode tree.

### Why

- The first deliverable must preserve the actual application. A second chat implementation would skip the integration work.

### What worked

- The direct entry inputs total 309674 bytes. The installed esbuild converted a module expression to an IIFE in Node v24.18.0.

### What didn't work

- The existing one-message build ceiling excludes this input by construction. No disk write was attempted at this point.

### What I learned

- The existing frame installs HTML synchronously and already exposes the genode API.

### What was tricky to build

- Classic scripts share state across files and require ordered evaluation.

### What warrants a second pair of eyes

- Check precise routing before the generic ROM rule and the provenance of local inputs.

### What should be done in the future

- Qualify both the new document and a normal Studio client in a single guest.

### Code review instructions

- Read index.html, fleet/stage.py and blink/renderer/document.cc together.

### Technical details

- The QEMU target remains base-hw, two virtual CPUs and a separate writable overlay.

## Step 2: Boot the packaged Relay document beside a Studio application

The first cold launch exercised a real Genode base-hw guest in KVM. QEMU presented two vCPUs and 12 GiB. The unprivileged window reached the fixture model through a separate service called Model Vault. I saved the first presentation, typed input and the second window as full-resolution frames.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify Native HTML packages and the Relay document in the Relay series.

**Inferred user intent** — Run the actual workbench, preserve the model choices and establish a reproducible guest experiment.

**Commit (code)** — 0b7d003

### What I did

- Added document selection to the Studio compiler, distinct role and HTML routes in Fleet, and a page queue in relay/channel.js. I compiled blink_window and js_service, packed a new disk, and verified every changed file through debugfs before boot.

### Why

- The document and its linked assets are much larger than the 64 KiB Report channel. Keeping them in ROM leaves catalog operations small. A second ordinary app tests whether the custom route accidentally redirected every window.

### What worked

- The first payload was 860,438 bytes. The worker reached ready at epoch 2. The shell registered handle 2 at 1440 × 900. Frame 1 painted 250 operations. I typed hello from sculpt through PS/2 and saw the fixture response in the sidebar. Tasks opened with its own Studio view. Locking the vault cleared its list of provider names.

### What didn't work

- The r1 image timed out on studio list. Serial reported service.js line 200. I had captured the native host function during script evaluation. Agent installs it only after evaluation, before start. Moving capture into start fixed the problem in r2.

### What I learned

- The paired evidence in sources/screenshots/hello.png showed two rendering faults. The sidebar updated but the main conversation remained on its introductory screen. Several controls lost borders and background colors.

### What was tricky to build

- Model calls and catalog operations share the operator socket. The vault needs a separate reply ID so a command waiting for a model can still receive an answer. Only the guest worker with the vault label can produce an inference request.

### What warrants a second pair of eyes

- Review operator access, process memory and fixture selection. The development vault lives only in RAM. The host remains trusted for SDK import and inference. Never place provision arguments in the command line.

### What should be done in the future

- Drive the Blink animation lifecycle at the native presentation boundary. Select the original light palette in the builder. Rerun the same exchange and capture the result.

### Code review instructions

- Inspect policy.js graph, worker.js view, the boot script and the staged fleet runtime. Compare boot-relay.png and two.png. The first reportable negative outcome is the stale central pane.

### Technical details

- The reference image SHA-256 is 01890dbff609441e8103f037992b96d32a8bfb28f8919d3e9bfefd8673c4c146. The first payload marker is ec6a30c3273432a1f1922cc73834641a3b57f4b958344bda8fd1db128793f74d.

## Step 3: Qualify the corrected presentation path and release image

I rebuilt the small Chromium embedding unit against the prepared native archive. The result ran in the application window and the desktop shell. I tested a source bundle with inline diagnostics, followed by an uninstrumented release package. The evidence separates the boots.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify Native HTML packages and the Relay document in the Relay series.

**Inferred user intent** — Run the actual workbench, preserve the model choices and establish a reproducible guest experiment.

**Commit (code)** — a3c073c, 7c32875, public overlay 96c2384

### What I did

- Inspected Page::Animate and the lifecycle methods in the local Chromium source. Added Animate before lifecycle advancement and selected the light branch of the original CSS. Compiled the native adapter from the GN command and rebuilt both executables. Booted the new image in a fresh desktop.qcow2.

### Why

- The inbox and the chat title had updated in r2. Their common state was correct. The remaining difference was how touch() schedules updates in the original Relay UI. Native scheduling also serves timers in the Notes page.

### What worked

- Frame one in the clean guest took 33,113 µs for raster and 8,749 µs for publication. The final page has 862,234 bytes. The build and guest both reported digest d75e2a28c035215daec96c61c37d8321e95311736e7e39d93f1ee15ed90ba0a7. The screenshot is [clean-desktop.png](../sources/screenshots/clean-desktop.png).

### What didn't work

- The broad Ninja dry run requested 1,125 operations. The prepared archive was thin. I extracted the actual compiler command with ninja -t commands and rebuilt the one adaptation object followed by the archive index and native links. scripts/04-frame.sh records the procedure.

### What I learned

- The first full frame of the r3 diagnostic boot took 51,836 µs for raster. The diagnostic run and the release run have different document inputs, load and timing. They cannot establish a speedup.

### What was tricky to build

- The bundle marker is inserted after hashing. The release disk digest is a separate check. The viewer export includes literal HTML close tags, so a diagnostic injection must select the final body closing tag.

### What warrants a second pair of eyes

- The native timer still requests a raster when the page may be idle. Measure the quiet cost before increasing the frequency.

### What should be done in the future

- Investigate scheduling on invalidation. Keep a real display test separate from host browser checks.

### Code review instructions

- Run scripts/07-launch.sh fixture none from the source checkout, use the operator to list packages and capture an HMP frame. Run scripts/08-stop.sh. For a full rebuild start with the prepared tree described in the article.

### Technical details

- The release file digest is b6a88ea1c194990bb3c15876c0d330e89ab525c849f27f35ab19dc940617b042. A fresh upstream checkout reproduced tree a57a97be0eacd3f7ad5764f947dc4fdc37ec4429. Vault article f62c0bb.

## Step 4: Run the ticket gallery and release RAM-backed scratch storage

A follow-up request added a local screenshot browser and rendered ticket notes. I also checked the host memory footprint with the clean guest active, then stopped the guest and preserved the historical experiments that still needed their backing data.

### Prompt Context

> take screenshots for the diary / reports

> also run a ittle app that shows the screenshots (and updates as new ones come in), along with rendered versions of the ttmp docs

> what's using all the memory?

> ok why are we saving things in shm? clean it for sure

> you can just delete the qemu disks if we don't need them anymore

**Assistant interpretation** — Serve the local evidence, account for memory and clear unneeded QEMU build products.

**Inferred user intent** — Inspect progress without opening every file and recover workstation capacity.

**Commit (code)** — Gallery 9925ecc, storage and launch scripts 2f4f02f

### What I did

- Started the loopback gallery in relay-gallery. Traced the React crash and tested Firefox and Chrome. Scanned file usage, proportional set sizes and the qcow2 backing paths in the lab before removing scratch data.

### Why

- Thirty GiB of tmpfs usage was larger than the resident guest. Removing backing images from underneath saved overlays would make old experiments inaccessible.

### What worked

- Both browsers rendered the gallery. Firefox observed a new cold-restart capture and switched to a ticket. A separate Playwright run covered screenshots, a document with tables and code, mobile overflow and external requests. The source tree remains outside the HTTP root.

### What didn't work

- Firefox originally reported a null useMemo dispatcher. The external bundle had resolved two React instances. Explicit esbuild aliases fixed it. A full directory rescan also exceeded the desired polling period, so the gallery now reuses its index for unchanged files.

### What I learned

- Before cleanup QEMU used roughly 1.2 GiB resident and the gallery about 119 MiB. At a separate sample Firefox accounted for 13.4 GiB proportional across 80 processes. Tmpfs reported 30 GiB used. The measurements describe distinct accounting domains.

### What was tricky to build

- Eleven writable overlays referenced nine raw images. A one-MiB conversion probe passed. scripts/09-preserve.py converted each idle overlay into a compressed independent qcow2, checked the image and compared its virtual contents before replacement. I inspected the remaining references again before clearing the bases.

### What warrants a second pair of eyes

- The old benchmark scripts record historical scratch paths. The working launcher and current staging process use disk. Check historical scripts before deliberately reproducing them.

### What should be done in the future

- Retire disposable diagnostics promptly. Keep release.img with desktop.qcow2. A named, retained overlay always needs either its backing image or an independently verified conversion.

### Code review instructions

- Check sources/storage.txt and the preserved release marker. The viewer starts with scripts/gallery/start. It serves the ticket tree on loopback port 8844.

### Technical details

- After cleanup /dev/shm had 39 MiB used and available system memory rose from roughly 10 to 38 GiB. I also deleted the r1 through r4 diagnostic disks after retaining screenshots, the test scripts and the selected measurements. QEMU and the inference bridge were stopped.
