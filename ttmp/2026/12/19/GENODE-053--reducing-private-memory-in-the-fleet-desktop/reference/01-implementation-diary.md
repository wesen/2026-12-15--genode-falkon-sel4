---
Title: Implementation diary
Ticket: GENODE-053
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T17:34:58.117506749-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary


## Step 1: Publish the first pass and establish one experimental protocol

I finished the retrospective before creating this ticket. I wrote an integrated guide that treats the six areas as one accounting problem, with a single workload and explicit component boundaries.

### Prompt Context

**User prompt (verbatim)**

> ok create a new design document that describes all these tasks and investigations, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Use a new ticket, but a single design document for all of it. Then, implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill).
>
> Update the tap / viewer when appropriate. I would go even lower on fleet desktop /blink window / v8 worker if possible, or have a proper explawnation of why they need so muchmemory, it's not like they're complex applications at all or have all that much code / data / graphics

**Additional user prompt (verbatim)**

> actually before you stasrt,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).    about this first pass

**Assistant interpretation** — Deliver the first report before starting the investigation, then measure and reduce the costs in the same workload.

**Inferred user intent** — Understand the fixed cost of small independent apps and improve it without merging their isolation domains.

**Commit (code)** — go-go-parc `9a25ea7`. The source copy is under GENODE-052/sources/first-pass-report.md.

### What I did

- Verified the sparse52 SQLite reports, readelf frame counts, releases and prior source traces. Pushed the report, created GENODE-053, added the design guide and eight tasks, related four source files, and used remarquee upload bundle after a dry run.

### Why

- Scope the work using evidence from the previous replay rather than assuming that every byte requested was retained.

### What worked

- The guide contains 3,605 whitespace-delimited words. The upload returned OK for /ai/2026/12/19/GENODE-053. The report has two locally linked figures and a reproducible ELF inspection.

### What didn't work

- The first shell glob for sources/local matched nothing because the directory did not yet exist. A literal GENODE-053--* directory made head fail with No such file or directory. Removed only the empty directories created by this command and resolved the parent ticket first.

### What I learned

- The V8 file-based ICU implementation includes a private new[] plus fread. Blink instead requests a mapped file. This needs separate validation.

### What was tricky to build

- The application pair disappearing and the full desktop changing are different measures. Stopping Tasks removed 108.746 MiB compared with a 109.125 MiB initial charge.

### What warrants a second pair of eyes

- Review the populations, source versus staged inputs and distinction between data-plane RAM and capability accounting.

### What should be done in the future

- Start with the existing binary and staged phases. Use controls before replacing any allocator.

### Code review instructions

- Open design-doc/01, then check its SQL against sparse52.db. The baseline code is in the source checkout at 5b671e3.

### Technical details

- The baseline uses locally built standalone V8 and Blink with packaged Genode libraries, base-hw and two vCPUs. No new browser engine compilation was performed for the report.

## Step 2: Measure worker startup and test the rendering path

I replayed the six applications in separate disk copies with the same two guest CPUs. The entry sample is already 13.30 MiB. Loading ICU adds 16.06 MiB even though the file is only 10,717,680 bytes. Mapping the file read-only brings the measured increase to 8 KiB. This observation is independent of what the V8 heap counter reports.

I then combined the worker change with an application-specific ELF layout and an optional single-buffer renderer. The first two combined runs reached the full and held checkpoints but stalled on relaunch. I kept their observations and screenshots. The direct run passed, including keyboard and pointer input and the second Tasks lifetime.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Reduce the actual per-process charge and make each cause independently inspectable.

**Inferred user intent** — Preserve six windows, eight workers and normal interaction.

**Commit (code)** — 37d44df (genode-sculpt)

### What I did

- Added 01–07, a private core and ROM probe, WORKMEM, ICU and unwind checks, SQLite export and the Fleet footprint Tap board. Ran probe53, owner53, share53, clean53 and direct53.

### Why

- The current worker already contains an isolate-free point. Measuring there keeps the ELF and loaded libraries constant.

### What worked

- probe53 measured 724.97 MiB. Direct paint and mapped ICU with split exception tables measured 510.88 MiB at full and 512.11 on repeat. Tap checked all seven panels.

### What didn't work

- tmux reported `duplicate session: probe53` until I separated the driver and guest names. The private build reported `Library-description file 'core-hw-pc.mk' is missing` until I copied specs.conf. share53 and clean53 stalled on Tasks. No crash cause established.

### What I learned

- The packaged cproc libc uses jemalloc. Its managed anonymous mapping path differs from the libports source I read initially. Correct the reports and test reclamation directly.

### What was tricky to build

- A worker readiness line does not prove the new GUI has painted. Do not impute a repeat checkpoint to a partial run.

### What warrants a second pair of eyes

- Review ICU mapping lifetime, layout relocations, the difference between diagnostics and clean builds, and the direct path's refresh area.

### What should be done in the future

- Verify core lifetimes, allocator policy and repeatability. Keep normal depot binaries intact.

### Code review instructions

- Run 03-unwind.py, 01-build.sh and 02-image.sh from the source root. Replay with GENODE-049 01-replay.py --hold-stop. Run 06-export.py on completed databases.

### Technical details

- The scripts keep disk images, compiler output, raw serial and local state under ignored sources/local. Only aggregate records and selected screenshots go to Git.

## Step 3: Reconcile core objects and measure the runtime before application startup

I used small entry-only components in the manager slot to find the charge before running an application. A native component used 413,696 bytes. Linking the ordinary libc, libm and stdc++ combination raised the entry sample to 12,697,600 bytes. The real worker with the split ELF layout entered at 13,099,008. The library control accounts for most of that cost even before the engine starts.

The grant ledger confirms that the charge corresponds closely to allocated RAM objects. At full, the instrumented buffered desktop used 535.19 MiB and had 530.30 MiB of live grants. The numbers come from different observations. For Monitor on repeat, the ledger exceeds the parent report by exactly 2 MiB. Keeping the signed difference makes the limitation visible.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Account for fixed application costs and test whether allocation policy improves them.

**Inferred user intent** — Use direct observations wherever possible and explain every important distinction on the board.

**Commit (code)** — 2e8ed73 (genode-sculpt), 6f4d649 (go-go-parc)

### What I did

- Built native53 and libc53. Added 08-ownership.py for opening and closing grants by epoch. Added 09-render.mjs and scripts 10–12. Resolved mallctl in cproc libc and instrumented Blink and workers.

### Why

- The 8 MiB group of grants exists before isolate creation. A library-only comparison separates it from JS state.

### What worked

- With retention enabled, one arena and no thread cache, low53 passed at 409.895 MiB full, 345.215 held and 408.871 repeat. Tap validated all ten queries. Chrome rendered all sixteen selector combinations.

### What didn't work

- The first script failed with 'sgdisk: command not found' until I added /usr/sbin. SQLite reported 'ambiguous column name: bytes' until I qualified fleet_rom.bytes. The first allocator override passed through CC_OPT_main did not export the symbol. trim53 therefore measures the default. After explicit export, lean53 reported retain=0, then 'Error: illegal WRITE' in Relay. I stopped that guest and discarded the retain:false setting.

### What I learned

- Ordinary free after a 256 KiB request left mapped capacity higher. munmap released all data pages and a second map and unmap reproduced the post-release PD reading. Provider identities are a separate ledger.

### What was tricky to build

- The manager controls intentionally do not start Fleet. The recorder's missing readiness markers are expected there. Full PD usage and the core grant inventory are asynchronous.

### What warrants a second pair of eyes

- Review the libc control dependencies and the trace of the first Tasks teardown. Peak reference counts belong to provider objects.

### What should be done in the future

- Avoid deploying retain:false. Rebuild the clean variant, compare direct and buffered paint and verify source delivery.

### Code review instructions

- Run scripts 10 and 11 in order with no other KVM trial. Use 08-ownership.py on the owner53 and trim53 databases after 06-export.py. All test data use the existing fixture bridge.

### Technical details

- The renderer loads the same Tap DSL and renderer as Slop. These controls require a staged lab build. Replacing the manager binary in a private disk is sufficient for the two entry measurements.

## Step 4: Validate the rebuilt images and publish the measurements

I ran the buffered build with the Blink allocator policy, then a direct-paint build with first-frame statistics and core grants, then a clean rebuild from the checked-in source. All three completed the keyboard, pointer, stop and restart sequence. The measured full charges were 425.30 MiB, 410.38 MiB and 412.91 MiB respectively. The built-in selective path preserved partial updates. I kept both clean variants for further testing and left the default disk alone.

I reviewed the loader segments, provider identities and first-frame counters alongside the observed grant histories. The final board adds the twelve-checkpoint matrix and uses a new row for a relaunched process. The user can see why 409–413 MiB is possible and why adopting full refresh has a cost.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Keep the implementation tied to measured evidence and report the first pass separately.

**Inferred user intent** — Make the experiment legible to someone without access to the workstation or to the live Tap store.

**Commit (code)** — 2e8ed73 (Genode), e6e0cc1 (pin), bf88fa0 and 17cd5e9 (public lab), 90de660 (go-go-parc)

### What I did

- Added the ELF and matched-frame audit, grant CSV, offline verification, capture gallery and measurement chapter in the one guide. Sent the revised edition to reMarkable and verified its cloud listing. Linked the separate articles in the vault.

### Why

- An offline replay check allows inspection without QEMU. Keeping stock, diagnostic and combined results separate avoids assigning probe overhead to the product.

### What worked

- 14-verify.py passed in the research and public checkouts. All 1,239 keys were unique. The first Tasks pair returned 44 and 98 grants respectively. Live Tap checked 15 of 15 panels. Local Chromium rendered all worker and detail combinations. The overlay reproduced the fork tree on a clean upstream checkout.

### What didn't work

- The old overlay reported 'Overlay did not reproduce TREE'. Its files matched 5b671e3, but its TREE value was stale. I updated the manifest and tested the rebuilt overlay on a fresh checkout. The two earlier relaunch stalls and the rejected allocator fault are still unexplained.

### What I learned

- The new writable segments save 66.24 MiB in aggregate capacity. The cost of a JS worker is dominated by its linked runtime. The memory benefit of full redraw must be weighed against 39,852 versus 2,851 reported dirty rows on 50 matching presentation ordinals.

### What was tricky to build

- The two phase samples and the provider reference counts are different measurements from the per-PD RAM charge. A snapshot of open grants is not a retained stack profile.

### What warrants a second pair of eyes

- Audit the first and last rows of meter53-grants.csv and inspect the signed discrepancy in trim53. Review the startup controls and the interval view side by side.

### What should be done in the future

- Investigate relaunch stalls and the client using the second ICU path. Add explicit mapping identities before presenting live allocation stacks.

### Code review instructions

- Run python3 -B scripts/14-verify.py. Follow section 11 of the guide for a fresh local run. The compiled images are sources/local/buffer53.img and sources/local/final53.img.

### Technical details

- Removed 13 GiB of obsolete trial disks and overlays after verifying the exports. Retained the two clean disks, grants template, databases, logs, hashes, selected screenshots and the underlying source. No user data or model credentials were needed for these replays.
