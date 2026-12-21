---
Title: Investigation diary
Ticket: GENODE-064
Status: active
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
