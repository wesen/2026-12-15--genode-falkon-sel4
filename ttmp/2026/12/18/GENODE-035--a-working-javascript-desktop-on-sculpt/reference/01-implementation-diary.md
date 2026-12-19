---
Title: Implementation diary
Ticket: GENODE-035
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Seven cooperating JavaScript applications on Fleet and Atlas"
LastUpdated: 2026-12-18T20:47:00.888589026-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Plan the desktop

I traced the earlier five-child experiment through the package compiler, broker, records service and view. I chose the existing Fleet profile so we can compare identities, grants and resource accounting with the control run.

### Prompt Context

**User prompt (verbatim)**

> Ok, create a new docmgr ticket for:
>
>
>
> - Notebook — persistent documents, full-text search and autosave.
> - Tasks — independent task management application.
> - Files — filesystem browser.
> - Monitor — live process, memory, capability and IPC inspection.
> - Web server — exposes selected application functionality to the host.
> - Background indexer — headless JavaScript service.
> - Developer console — inspect services and deploy changes without rebooting.
>
> ---
>
> Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Build and exercise the seven applications in one running guest.

**Inferred user intent** — Make the standalone V8 desktop useful for writing, inspection and live development.

**Commit (code)** — Baseline `fe8cbb5`.

### What I did

- Created GENODE-035 and its tasks. Wrote the analysis and implementation guide with call traces and an acceptance plan.

### Why

- The existing Tasks worker already supplies persistent management. The other six roles fit the same package model. A separate headless search process exposes the cost of keeping a derived index current.

### What worked

- node --input-type=module with node:sqlite created an FTS5 table and matched row ID 1. The records target defines SQLITE_ENABLE_FTS5. GENODE-030 sources/live.txt establishes the renderer charges.

### What didn't work

- The earlier 2 GiB renderer assignment does not fit five windows inside the 5 GiB parent. This is arithmetic, before a new boot. No build attempted yet.

### What I learned

- The manager has a provider profile and the raw HID child report already. Actual directory enumeration belongs in the mounted records component.

### What was tricky to build

- A response acknowledging a durable document does not imply a corresponding search hit. Use the indexed revision as persistent pending work.

### What warrants a second pair of eyes

- Review label-derived authority, in-flight drafts, restart behavior and the outer capability budget.

### What should be done in the future

- Exercise seven workers and five windows on base-hw. Keep raw data under sources/local.

### Code review instructions

- Start at design-doc/01, then inspect fleet/manager.js, worker.js, policy.js and services/include/database.h.

### Technical details

- The 4,288 MiB child plan uses seven 64 MiB workers and five 768 MiB views. Source-built standalone V8 and existing Blink artifacts are the intended inputs.

## Step 2: Add the Fleet interfaces and isolate the native build

The reMarkable cloud accepted the guide before implementation. I reused the two existing worker control sessions and the records component's filesystem. The first native build exposed an include problem, and a second pass revealed a more important initialization-order defect.

I kept the first disk separate from the corrected build. The packer temporarily edits the existing Sculpt manager source and restores it from its EXIT trap. The application commit deliberately excludes that transient edit.

### Prompt Context

See [the original request](#step-1-plan-the-desktop).

**Assistant interpretation** — Build and exercise the seven applications in one running guest.

**Inferred user intent** — Make the standalone V8 desktop useful for writing, inspection and live development.

**Commit (code)** — `ada42e0` — Give Fleet workers scheduled work, directory inspection and staged operator releases. Ticket guide `b431c2e`.

### What I did

- Added the one-shot V8 alarm in services/include/agent.h, the Files-only directory request in database.h, and observe, stage and apply operations. A Console request identifies a previously staged version. The manager repeats the normal release checks. Monitor gets observations without deployment rights.

### Why

- The normal operator reload already implements prepare, catalog update and activation. Reusing it prevents the in-guest and host paths from diverging. A scheduled turn allows Notebook to acknowledge a durable write while the indexer is offline.

### What worked

- remarquee upload bundle returned `OK: uploaded GENODE-035 Seven cooperating applications on Sculpt.pdf -> /ai/2026/12/18/GENODE-035`. scripts/03-host.sh passed the C++ storage fixture, actual Fleet bundle tests and pnpm run check. The original seven package builds ranged from 992 to 7,543 bytes.

### What didn't work

- `bash GENODE-021--*/scripts/01-build.sh studio stage` failed at store.o in libc/sys/types.h:393 with `error: conversion from ‘dev_t’ {aka ‘long long unsigned int’} to ‘int’ may change value [-Werror=conversion]`. Localized a diagnostic pragma around sys/stat.h. The next build warned `‘*this.Services::Agent::env’ is used uninitialized [-Wuninitialized]`. Moved alarm after env and heap in member declaration order.

### What I learned

- An incremental build can accept the old object if a header is edited during compilation. The first main.o timestamp was later than my correction, but the compiler had read the previous source. A warning-free no-op make was insufficient evidence.

### What was tricky to build

- Touched agent.h after compilation ended, then queued a clean dependency rebuild and distinct desktop35 image. The earlier desk35 image must not be used. Use scripts/01-build.sh from the corrected checkout.

### What warrants a second pair of eyes

- Check the derived label in Database::run and the restricted manager operations. A staged release is volatile. The administrator controls the identities that get installed.

### What should be done in the future

- Qualify the timer, mount, capability margin, HTTP client and real native views inside the guest.

### Code review instructions

- Inspect ada42e0 and the two scripts under this ticket. Compare the original control session routes with the added reserved identities.

### Technical details

- The guest uses the existing standalone V8 source archive and the prior Blink build. The first pass used two make jobs. Logs are under sources/local including native35.txt, native35b.txt, check35.txt and repack.txt.

## Step 3: Exercise the editor and the native event loop

I assembled seven application packages, reused the independent Tasks application and added a deterministic browser test of an overlapping edit. I found a missing timer opportunity during the review of the native browser bridge. The second disk image failed a binary identity check and was rebuilt as a separate disk before boot.

The user added a request about visual evidence during qualification.

> remember to take screenshots for the report

### Prompt Context

See [the original request](#step-1-plan-the-desktop).

**Assistant interpretation** — Build and exercise the seven applications in one running guest.

**Inferred user intent** — Make the standalone V8 desktop useful for writing, inspection and live development.

**Commit (code)** — `881f02f` — application set. `6e8c8ab` — pump pending Studio browser callbacks while idle. `cf19161` — Notebook draft handling and search outage feedback.

### What I did

- Implemented the seven packages under workspace/studio/apps and used a Node SQLite fixture with the actual React document for scripts/04-browser.mjs. Staged an index replacement with FTS5 INSERT OR REPLACE on a fixed row ID.

### Why

- Waiting for an actual held acknowledgement provides a deterministic opportunity to type while the first revision is pending. A sleep alone could miss the condition.

### What worked

- pnpm run check passed. The fixture saw exactly one row at revision 2, rejected a stale revision, removed a previous token, and read the expected Tasks summary through Web. The final test also passed after the Notebook update.

### What didn't work

- `node scripts/04-browser.mjs` initially reported `locator.fill: Timeout 30000ms exceeded` waiting for Title. The fixture had omitted the initial genode.onstate changed notification. The native watch normally supplies it. The corrected fixture sends that event after loading Studio. Separately, the packer reported `depot/lab/bin/x86_64/blink_window/local/blink_window: FAILED` followed by `sha256sum: WARNING: 1 computed checksum did NOT match` because the new ELF finished linking after package collection.

### What I learned

- The Studio window called blink_pump during input and paint. A delayed callback needs a scheduling opportunity while the user is idle. The revised timer gives it one every quarter second, without forcing a view request.

### What was tricky to build

- Used the existing GENODE-021 image refresh script with an absolute input stem, preserved the original disk, compared the refreshed file and ran e2fsck and the full tool/check-sculpt-image pass on desktop35.img. Debugfs warned `dump_file: Operation not permitted while changing ownership` on the host copy. The binary checks passed and the guest executed the corrected client.

### What warrants a second pair of eyes

- Review the difference between the periodic native event-loop pump and application polling. Monitor actually refreshes once a second. Notebook schedules work while dirty or awaiting indexing.

### What should be done in the future

- Measure overhead from idle event-loop wakeups with more windows before adopting a different scheduling strategy.

### Code review instructions

- Compare blink_window/main.cc and services/include/agent.h. The on-screen editor and its indexing client use separate timers. Repeat the browser fixture from the source root.

### Technical details

- The corrected image hash is dbd57f5498ae79df88bfd403b5df04aee9488793abc712bfa989c6f70336bbb8. The standard 01-build.sh now builds the native client before packing. 09-refresh.sh records the exceptional recovery used here.

## Step 4: Verify seven applications and capture both boots

I started a fresh disk overlay on base-hw, installed all seven apps and drove the keyboard and mouse via the QEMU monitor. I retained the live deployment and editor frames, then booted the same writable overlay in another QEMU process and checked the data before installing anything.

The new desk35 session replaced the earlier lab guest on loopback port 8082. The old guest disk was preserved.

### Prompt Context

See [the original request](#step-1-plan-the-desktop).

**Assistant interpretation** — Build and exercise the seven applications in one running guest.

**Inferred user intent** — Make the standalone V8 desktop useful for writing, inspection and live development.

**Commit (code)** — `cf19161` — final source checkout for the guest qualification. The new release of Notebook was loaded from the private operator while the guest was running.

### What I did

- Ran 05-replay.py initial, verify and recover. Used 06-input.py with the calibrated GENODE-019 mouse routine. Clicked Refresh and Deploy in Console. Created Garden journal through the real view, typed its body, waited for autosave and searched for greenhouse. Saved the complete frames rather than opening them on the user desktop.

### Why

- Observing the worker records, the rendered frame and the returned JSON separately helps distinguish a successful operation from stale pixels.

### What worked

- Initial, verify and recover each reported PASS. The original Tasks ID pair was 2 and 3. All twelve IDs survived deployment. The deleted Indexer child 1 returned as 13. The second boot loaded both version-two apps. Three tasks, one completion, two notes and a body-only match survived. Monitor recorded a successful increment in provider calls on each pass.

### What didn't work

- The operator intentionally tried a network permission change and received `incompatible replacement`. Listing /data/.. returned `directory`. Indexing during the controlled outage logged `Background deferred unknown export`. The first Notebook release used a plus glyph missing from the guest fonts. Removed the glyph and added discard and offline states to version two.

### What I learned

- At first launch the 12 children reported 940.39 MiB and 1,279 capabilities. After live changes they reported 948.68 MiB and 1,318 capabilities. The second boot reported 940.52 MiB and 1,280 capabilities. The screenshot at 61.1 seconds is a later reading.

### What was tricky to build

- The CLI staged a trusted Tasks package while the existing console displayed a previous observation. Refreshing the list exposed the candidate. Activation advanced the view version while leaving child IDs unchanged. An automatic install on boot would have invalidated the persistence test.

### What warrants a second pair of eyes

- Search displays the top eight matches. The serialized editor is single-user. Files is read-only and the monitor reports Fleet-level calls only. The headless indexer depends on the application's durable retry queue.

### What should be done in the future

- Exercise unplanned exits during activation, with separate failure tests for catalog update and view activation. Profile idle Monitor memory over a longer run.

### Code review instructions

- Read the saved reports under sources, compare staged.txt with activated.txt, and inspect the screenshot sequence. The helper scripts record the individual steps and the consolidated first-run command for a fresh build.

### Technical details

- QEMU had 12 GiB and two virtual CPUs. Native applications and the desktop reused the existing source-built V8 and Blink components. The separate clean Chromium compile remained in progress. The desk35 guest is left running.

## Step 5: Publish the illustrated report and verify the source overlay

I collected eight frames from the two QEMU sessions and one from the host Chrome test. I wrote the report from the actual transcripts and linked its source references to a fixed public commit. I also made a local keyboard-navigable gallery for the requested Firefox viewing session.

**Additional user prompts (verbatim)**

> open the screenshots in firefox with `oepn`

> `open`

### Prompt Context

See [the original request](#step-1-plan-the-desktop).

**Assistant interpretation** — Build and exercise the seven applications in one running guest.

**Inferred user intent** — Make the standalone V8 desktop useful for writing, inspection and live development.

**Commit (code)** — `cf19161` in the source branch, `4e78f03` in wesen/sculpt-lab, `d5a1c8c` in the ticket repository and `8733e09` in go-go-golems/go-go-parc.

### What I did

- Verified that applying the public changes to an isolated checkout of 04b91c7 reproduced the intended source tree. Pushed the source branch, public overlay and vault. The local gallery references the full-resolution PNGs directly.

### Why

- The user asked for screenshots in Firefox via open. The default PNG handler was Chrome and the default HTML browser was Firefox. One HTML file provides the requested browser and preserves the full PNGs.

### What worked

- `open` accepted the local gallery. All 27 source references resolved in the pinned public Git tree. The Markdown bodies compared equal after normalizing image paths. Both copies contained 6,449 words by whitespace count, ten main sections and nine PNGs.

### What didn't work

- Individual frames taken before the Notebook UI correction showed the missing plus glyph. I retained those frames as evidence of the earlier release and identified the change in the caption. The later search and recovery frames use the corrected release.

### What I learned

- The separate GENODE-016 log ended with `[2384/2384] AR obj/genode_browser/libbrowser.a` and `COMPLETE` during report writing. It did not supply the rendering object used in these boots.

### What was tricky to build

- The run used multiple phases to drive the actual guest. 07-first-run.sh combines the previously exercised input operations for a fresh replay. Do not conflate the consolidated wrapper with an independent additional test run.

### What warrants a second pair of eyes

- Review the inclusive RPC timing interpretation, the application-only memory subtotal and the distinction between physical delivery and the cloud upload receipt.

### What should be done in the future

- Keep the browser archive build result separate until a dedicated boot with that artifact. The working demo remains in tmux desk35.

### Code review instructions

- Compare the article to design-doc/02, use sources/gallery.html or the PNGs, and run scripts/08-metrics.mjs on the saved reports. Review the scope notes under the ticket index.

### Technical details

- The article is Research/2026/12/18/ARTICLE - GENODE-035 - Seven JavaScript applications on Sculpt from autosave to live deployment.md. The guide was the artifact requested for reMarkable.
