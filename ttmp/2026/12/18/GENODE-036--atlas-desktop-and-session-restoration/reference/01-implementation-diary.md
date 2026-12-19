---
Title: Implementation diary
Ticket: GENODE-036
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Atlas desktop and session restoration"
LastUpdated: 2026-12-18T21:33:04.204452708-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish the boundary and deliver the guide

I followed the Atlas registry from the Gui client label into Redux and identified where to attach catalog and session state. I used the existing manager and reserved a separate Report connection for the trusted shell.

I stored the guide in the ticket before implementation and delivered it to the reMarkable cloud.

### Prompt Context

**User prompts (verbatim)**

> ok, create the tickets 036-041 and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable. (for each ticket).
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

> after each ticket, wr write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement and qualify Atlas desktop and session restoration as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — Baseline cf19161 in the Genode checkout.

### What I did

- Created the ticket, guide, diary and tasks with docmgr. Reviewed the GENODE-035 data and code paths before writing.

### Why

- The existing launcher knows only live window handles. The package catalog is the authority for stopped applications.

### What worked

- The local Node probe returned the JSON application order from an SQLite upsert, and a compiled service factory returned Hello. The cloud returned OK: uploaded for GENODE-036 under /ai/2026/12/18/GENODE-036.

### What didn't work

- The first tmux heredoc for the ticket batch created an empty log and no workspace. I created 036 with docmgr directly and placed the other commands in its scripts/00-tickets.sh. The batch then created all six workspaces.

### What I learned

- A persistent position has to be keyed by package ID. A native view handle is only meaningful within a live desktop.

### What was tricky to build

- Keeping the admin path independent from worker replies is necessary during startup and live change.

### What warrants a second pair of eyes

- Review trusted labels and the matching behavior under asynchronous startup. The old five-view allocation must also be checked with a sixth view.

### What should be done in the future

- Run an integrated base-hw guest after the six guide uploads and check real process reports.

### Code review instructions

- Read design-doc/01 and its file references, then compare the event paths with the preceding ticket’s replay.

### Technical details

- The baseline used two virtual CPUs and 12 GiB with existing source-built V8 and Blink components. No new guest result claimed yet.

## Step 2: Connect Atlas to Fleet through a labeled Report session

The shell already publishes a scene and sends HID control requests. I added a separate Report connection for package and workspace operations. Only a Fleet build asks for this connection. The desktop keeps ownership of placement and the manager keeps ownership of persistent data.

I started the native shell relink in tmux while the storage and runtime changes were being prepared. The next step is an integrated guest test with a disposable named overlay.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify Atlas desktop and session restoration as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — 0536a04, d1faf0a

### What I did

- Extended Desktop, the deployment option, the esbuild mode and the React launcher. Added explicit workspace save, theme, review, activity, start, stop and restart controls.

### Why

- The existing registry only describes mounted windows. A launcher must also represent stopped packages and running headless services.

### What worked

- GENODE-019 scripts/04-build.sh relink finished successfully. pnpm run check passed. The bundled Fleet shell measured 281779 bytes.

### What didn't work

- The old registry alone could not supply package permissions or startup choices. I kept it authoritative for window handles only.

### What I learned

- A Report client permits one pending request. The shell waits for a response before submitting another.

### What was tricky to build

- Native handles can change at restart. Layout is indexed by the application label and coordinates are clamped to leave controls accessible.

### What warrants a second pair of eyes

- Check first-boot route availability, especially on deployments that also include atlas_wm without a Fleet manager.

### What should be done in the future

- Exercise review with a new package, then cold boot and confirm placement using captured frames.

### Code review instructions

- Compare desktop_shell/ui/main.tsx with the callback in src/app/desktop_shell/main.cc. Run scripts/03-build.sh from the Genode root.

### Technical details

- The image packer runs in tmux pack36 and writes its transient files under GENODE-030. I stopped desk35 through the QEMU monitor before transferring port 8082.

## Step 3: Recover the saved desktop twice and compare the registry with the catalog

I started an empty Fleet disk, used Atlas to approve Monitor and started it with keyboard search. In the first session I moved a new counter window from the right to the left, minimized Tasks, selected Slate, enabled application startup and saved. I then shut QEMU down through its monitor and booted the existing disk without an install or start command.

The same exercise ran a second time after a UI review. The final review card names the package ID and shows worker and window budgets separately. The first three reports completed in parallel and I pushed the vault after each. I published the Atlas article at a59329b.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify Atlas desktop and session restoration as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — c78bd53, 4884610, 7fd3952, 5e05f85, vault a59329b

### What I did

- Used scripts/02-boot.sh with desk36, run1 and run1 again as the image stem. Repeated with run2. Captured the full guest display with scripts/06-input.py. Retained the curated launch trace in sources/guest.txt and the final integration log in sources/second-boot.txt.

### Why

- The key question was whether a saved window is associated with a package ID or a transient native handle. Reboot and host replay cover both normal startup and reversed delivery.

### What worked

- Nine ready workers returned. The counter handle changed from 7 to 3 in the first test. Slate, left placement and the minimized Tasks window persisted. The Playwright fixture passed both arrival orders, including a saved title at (233,180) and client at (233,214).

### What didn't work

- The first attempt to reuse a tmux session immediately after quit found a duplicate name. Another immediate restart produced a zero-length serial file because the boot lock had not cleared. I waited for the old process to finish and reopened the same overlay. Neither failure called for recreating the disk.

### What I learned

- Restoration of position and visibility does not specify stacking order. The frontmost window may change as clients appear.

### What was tricky to build

- The first guide described the previous Studio mode. I corrected the build command to Fleet and uploaded the revised PDF as a separate file to preserve any annotations on the initial document.

### What warrants a second pair of eyes

- Review saved.png and recovered.png in the article alongside the two trace orders. A hidden Tasks view remains a running worker and window.

### What should be done in the future

- If z-order becomes a requirement, define when to reorder clients that register at different times and cover interactions during startup.

### Code review instructions

- Run node scripts/07-launcher.mjs from the Genode root using the ticket path. Review the desktop snapshot, registry reducer and geometry clamp. Compare the two approvals and host assertions with sources/launcher.txt.

### Technical details

- The native disk digest starts 585eccf7. The derived images start 2ba8377b and 1b282502. The second run shared the native executables and replaced only checked raw assets. Verified public reconstruction at eb091a23f9f5704448bcaf73af80018c0489a133.
