---
Title: Implementation diary
Ticket: GENODE-030
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Design and implementation evidence for the independent application manager"
LastUpdated: 2026-12-18T20:15:23.713420063-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish the system boundary

I started from the single active service in GENODE-029 and compared the existing child routes with init’s implementation. This ticket covers all five stages, leaving the proposed 035 demonstration for later.

### Prompt Context

**User prompt (verbatim)**

> ok, group 030-034 actually into onebig ticket, and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Implement, ccommit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> THen write a super long  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Consolidate 030 through 034 and investigate the whole path from installation to resource observation.

**Inferred user intent** — Support concurrent JavaScript applications with distinct process lifetimes in Sculpt.

**Commit (code)** — Basis 6239282

### What I did

- Read the existing supervisor, Report transport, deployment and Genode init sources. Created the ticket, design document, six tasks and this diary using docmgr.

### Why

- Maps of closures cannot isolate faults or allocate independent quotas. A second init can host each service and its optional renderer.

### What worked

- The existing nano3d deployment routes a config ROM to a dynamic producer. The source for sandbox children supports a version change on a single start node.

### What didn't work

- ls /dev/kvm returned No such file or directory in the restricted view. The approved build context exposes the device. Only 1.8 GiB remained in /dev/shm. Use separate disk-backed staging for this image.

### What I learned

- The outer depot deployer can rewrite the last label element. Keep the routed identity in the nested label.

### What was tricky to build

- A worker needs a waiting receive path distinct from its outgoing calls. The manager must not hold the catalog queue while a response needs that queue.

### What warrants a second pair of eyes

- Check that grants affect Genode routes and that records keys come from authenticated sessions.

### What should be done in the future

- Boot a separate fleet guest and compare observed identities, including the surviving neighbor.

### Code review instructions

- Read design-doc/01, then repos/os/src/init/main.cc and repos/gems/src/app/depot_deploy/child.h.

### Technical details

- The prior guests on ports 8080 and 8081 remain independent. Use base-hw, source V8 and Blink, and a dedicated operator socket.

## Guide delivery

The reMarkable cloud accepted the intern guide in /ai/2026/12/18/GENODE-030.

## Step 2: Connect the manager to init and qualify the host path

I built the manager, worker and the first three packages. Host replay succeeded, but the first running desktop reported a corrupt fleet package. The distinction between a desired start and a real child caught the defect before any application could be declared ready.

### Prompt Context

See [the original request](#step-1-establish-the-system-boundary).

**Assistant interpretation** — Consolidate 030 through 034 and investigate the whole path from installation to resource observation.

**Inferred user intent** — Support concurrent JavaScript applications with distinct process lifetimes in Sculpt.

**Commit (code)** — 2bf3a78, 650b784, 72b3980, bddd799, 360236a and 753f6fa

### What I did

- Reused Dynamic_rom_session and Static_root in graph.h. Extended the existing Agent for manager and worker roles, added a separate receive session, staged a fleet package and tested its actual bundled scripts with scripts/04-host.mjs. The CLI, per-session storage and Atlas paths were developed in separate scoped commits. The guide cloud result was OK: uploaded GENODE-030 - Independent JavaScript applications on Sculpt.pdf.

### Why

- Genode already owns resource accounting and child reconciliation. JavaScript generates policy and handles catalog changes. Distinct sessions let a waiting worker accept an incoming job while its outgoing service can still progress.

### What worked

- The CLI private socket fixture exercised all eleven verbs. The storage host test in scripts/80-storage.cc preserved different values despite conflicting names. The Atlas label, placement and Playwright tests passed. The Node probe of DatabaseSync bound ?1 and returned 7. Host replay reached 6 after a live +5 replacement and confirmed a surviving Tasks service. The guest successfully reported manager -> call and Fleet ready packages=0.

### What didn't work

- git diff --cached --check flagged trailing spaces on the prompt. I trimmed those. services/build studio first failed with “Database::directory should be initialized in the member initialization list” then “memset is not a member of Genode”. Added value initialization and used ::memset. The first pack said “sculpt/fleet-pc.sculpt not present in any repository”. Added the profile. The next pack captured early JS before staging finished. Readback caught “differ: byte 551, line 17”. I refreshed both programs and the HTML, then ran tool/check-sculpt-image on the derived disk. All 28 ELFs passed. The host mock initially returned raw SQLite strings, causing “Cannot read properties of null (reading 'id')”. I matched the actual response encoding. Tcl could not open /dev/stdin from a Node socket so the test writes its generated configuration before tool/hid check.

### What I learned

- An image can pass file readback and still fail depot package resolution. An empty report and perpetual starting state prompted a Sculpt screenshot. It said “corrupt lab/pkg/fleet/local”. Resolving every ROM against the image archives identified the missing DejaVu and Lato files. Added all remaining staged Notebook raw assets to fleet and retained the license texts.

### What was tricky to build

- Genode writes HID state on a one-way Report session. Normal service commands return a response. The state session must return to idle without waiting for a response reader. The operator belongs only to the manager.

### What warrants a second pair of eyes

- Review the database label lookup, the capability grant path in policy.js and the handling of a worker that exits with an outstanding job. The host test cannot establish the identity supplied by real nested init.

### What should be done in the future

- Exercise the repaired image and check actual resource reports, renderer labels, stop, restart and cold recovery.

### Code review instructions

- Start at fleet/stage.py and the deployment file. Run python3 -B repos/gems/experiments/workspace/studio/fleet/stage.py and node GENODE-030/scripts/04-host.mjs using the actual ticket path. Host emulation is separate from guest qualification.

### Technical details

- QEMU uses 12 GiB of guest memory and two vCPUs. The separate 5 GiB init allocation covers two 2 GiB renderers and the smaller service children. A single address in the lab HTTP domain explains the one-network-child admission rule. V8 and Blink are the existing source builds, the nested init comes from genodelabs 2026-10-26.

## Step 3: Prove independent lifetimes on base-hw

I qualified the complete deployment on a clean writable overlay and booted a second QEMU process against that overlay. The original applications recovered with the catalog intact. The experiments used a separate monitor, UART, disk and local port from the previous demos.

### Prompt Context

See [the original request](#step-1-establish-the-system-boundary).

**Assistant interpretation** — Consolidate 030 through 034 and investigate the whole path from installation to resource observation.

**Inferred user intent** — Support concurrent JavaScript applications with distinct process lifetimes in Sculpt.

**Commit (code)** — fe8cbb5 on the Genode branch

### What I did

- Resolved each ROM against its declared archive before packaging. Lowered fleet to 12,288 caps, assigned 3,072 to each window and kept 1,024 per service. Ran scripts/01-build.sh staged after the native and UI builds. Started scripts/02-boot.sh test30 fleet30 fleet30, then python3 -Bu scripts/06-replay.py fleet30 initial from the checkout using the ticket paths. Sent quit through 006/04-monitor.py and repeated with recover after moving the original trace aside.

### Why

- The original parent had 64,536 caps for the whole system. Requesting 30,000 for fleet left the shell only 3,928 and Sketch none. Reserving 3,072 per window accommodates the observed 648-cap drop between assigned and available quota and more than one service allocation beyond the observed 138 in use. The parent has 3,072 left after reserving all five target children.

### What worked

- All five children became visible. The live change took 666 ms to the native view log and preserved IDs 1 through 5. Restart replaced Tally IDs 3 and 4 with 6 and 7. Stopping it left 1, 2 and 5. The counter reached 8 and local clicks reset to 0 during recovery. Tasks retained three rows. Reader could call total and received grant when attempting count. The CLI reported the log and profile. The HTTP response was checked at port 8082.

### What didn't work

- The second boot said “pad: configured caps exceed available caps, proceed with 0”, followed by “PD session (label=\"wm\", ram_quota=196608, cap_quota=13) unavailable” and an illegal READ in runtime at 0x736e0. Adjusting the reservations removed the observed failure. The first curl to 127.0.0.1:8082 returned 400. Supplying Host 127.0.0.1:8080 to the same listener returned the correct count. I selected the validated Host port by role and rebuilt the native host. I corrected a doubled regex escape in the replay before running the replacement assertion.

### What I learned

- The child list and the compositor list use separate identifiers. The service's database row, closure, init epoch and React mount also have distinct lifetimes. A successful deployment command is only a desired-state change.

### What was tricky to build

- Using the historic 10,000-cap renderer allocation twice was too expensive in this shared parent. An initial missing font failure masked this second defect. I checked parent logs, then the live report and the disappearance of the renderer on stop. The earlier scratch-image refresh writes were temporary. The final guest comes from the fully packed disk.

### What warrants a second pair of eyes

- Check broker failure semantics when a worker never returns, the trusted code assumption, report freshness, and the window suffix policy. No crash recovery or hostile code execution guarantees were tested.

### What should be done in the future

- An external watchdog and transactional recovery for interrupted live deployment need distinct failure tests. Keep the broader 035 desktop demonstration separate.

### Code review instructions

- Compare sources/{baseline,live,restart,stopped,cold}.txt with scripts/06-replay.py. Follow the real guest labels in first-run.txt. The clean disk SHA-256 begins 0c51d4fa. Reproduce with a separate overlay.

### Technical details

- V8 12.2.281.28 and the existing Blink source archive were linked into the lab hosts. The image checker covered 28 ELFs. The guest uses depot init and 12 GiB with two vCPUs. The independent GENODE-016 full-browser rebuild was running concurrently. No timing value is a controlled throughput benchmark.

## Step 4: Publish the evidence and close the combined ticket

I reconciled the first-run trace with the manager counters and the per-child reports, then published the narrative and the five frames. This step closes the combined GENODE-030 through GENODE-034 scope.

The experiment remains available in the headless fleet30 guest. I repeated the read-only operator and HTTP checks after pushing the vault.

### Prompt Context

See [the original request](#step-1-establish-the-system-boundary).

**Assistant interpretation** — Consolidate 030 through 034 and investigate the whole path from installation to resource observation.

**Inferred user intent** — Support concurrent JavaScript applications with distinct process lifetimes in Sculpt.

**Commit (code)** — `fe8cbb5` in the Genode checkout, `5427632` in wesen/sculpt-lab, `e077dff` in go-go-golems/go-go-parc.

### What I did

- Wrote the fifteen-section [report](../design-doc/02-running-independent-javascript-applications-on-sculpt-with-genode-init-v8-and-blink.md). Compared both Markdown bodies after normalizing the asset paths. Verified all five PNGs for both copies and used git cat-file against the public snapshot for all 37 linked code and evidence files.

### Why

- The lifecycle claims are easiest to review when the parent reports, serial log, method results, screenshot and independent HTTP response can be checked together. The distinction between assignment and use also matters when planning another window.

### What worked

- The vault push advanced main from 7174881 to e077dff. The repeated studio list showed Reader 1, Tally 2 and Tasks 1 ready. curl to http://127.0.0.1:8082/ returned total 8 and clicks 0. The unrelated vault files in the November 26 directory remained untracked.

### What didn't work

- Closing the ticket with docmgr set the metadata to complete but left the body line saying active. Updated the human-readable status and linked the report explicitly. The separate GENODE-016 clean build was still running, so I limited the build claim to the prepared artifacts in this test.

### What I learned

- The sum of the first four successful Tally dispatches was 120,399 µs. The 7,032 µs inner call is already inside Reader's 14,462 µs observation. Adding the two would count the same time twice. The 1,200 µs denied call ran in Reader and never entered Tally's profile.

### What was tricky to build

- An initial budget from the single-window Notebook package survived in the original design. I kept that history and recorded the superseding 3,072 capabilities per renderer in the index and report. Published source and the development checkout have different revision identifiers. The report points to the public overlay revision and the parent pins the Genode revision.

### What warrants a second pair of eyes

- Check sources/live.txt against section 11, then scripts/06-replay.py against section 10. Pay attention to the ordering of the HTTP sample, native view notification and screenshot. The 666 ms measurement ends at the view log.

### What should be done in the future

- Measure repeated calls by operation and investigate termination with a job outstanding before introducing retry behavior. The larger GENODE-035 desktop exercise remains separate.

### Code review instructions

- Read the intern guide for structure, then compare sources/baseline.txt, live.txt, restart.txt, stopped.txt and cold.txt with sources/evidence.txt. For code, begin in workspace/studio/fleet/manager.js and policy.js. For the article, inspect the six files in go-go-parc commit e077dff.

### Technical details

- The comparison counted 15,056 whitespace-delimited words including examples and references. The five selected child rows total 380.59 MiB and 519 used capabilities. This excludes the surrounding desktop. The original guide was accepted by reMarkable under /ai/2026/12/18/GENODE-030.
