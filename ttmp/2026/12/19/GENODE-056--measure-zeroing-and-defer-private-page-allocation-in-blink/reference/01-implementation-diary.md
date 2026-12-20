---
Title: Implementation diary
Ticket: GENODE-056
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/19/GENODE-056--measure-zeroing-and-defer-private-page-allocation-in-blink/scripts/08-verify.py
      Note: Check the measured lifetimes
    - Path: repo://ttmp/2026/12/19/GENODE-056--measure-zeroing-and-defer-private-page-allocation-in-blink/scripts/12-repeat.sh
      Note: Reverse-order reproduction
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T19:09:26.421429142-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Reconstruct Relay and decide what to measure

I traced one displayed Relay process back to its private RAM grants and the inputs to the dynamic linker. The existing capture is a useful control, but it has no elapsed time for clearing and no record of accesses to the zero tail.

### Prompt Context

**User prompt (verbatim)**

Ok, create a new ticket, and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.


Then implementi t, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

when done,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
 Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Turn the six investigations from the preceding discussion into one experiment with an intern guide, diary and report.

**Inferred user intent** — Determine whether the memory saving survives a real launch and restart without weakening the fresh memory guarantee.

**Commit (code)** — Genode 958a5eb and lab 4099974 are the input revisions.

### What I did

- Created GENODE-056 with docmgr. Read native55 events 994 and 4592, core, ldso, the grant hook and tx_template.c. Uploaded the 2,280-word guide before modifying the guest. Created 01-core.sh and 02-clock.py to time _clear_ds in an isolated build.

### Why

- Preserve guest isolation and measure the timer outside the diagnostic output path. A fresh factory sequence distinguishes the two Tasks launches.

### What worked

- remarquee upload bundle returned OK for /ai/2026/12/19/GENODE-056. The six largest FFmpeg transform table sections add up to 4,128,792 bytes. The full Relay epoch 2 sample has 137 live grants and an 816 KiB difference from the PD charge.

### What didn't work

- Calling ledger(db) on the mode=ro SQLite connection raised sqlite3.OperationalError: attempt to write a readonly database at DELETE FROM ram_grant. An in-memory backup accepted reconstruction without modifying the capture.

### What I learned

- The factory calls _clear_ds before publishing the dataspace. ldso then copies file bytes and zeroes the remaining tail again.

### What was tricky to build

- Grant events describe backing. The loaded segment size needs independent verification from the program headers.

### What warrants a second pair of eyes

- Check that the selected linker output keeps all unrelated initialized data and that no pre-main constructor accesses a deferred page.

### What should be done in the future

- Compare the unmodified window and a private pager build using the same core.

### Code review instructions

- Read the guide and compare the timer boundaries in 02-clock.py with ram_dataspace_factory.cc.

### Technical details

- The Chromium and V8 binaries are local source builds with staged Genode and cproc packages. The experiment uses fixture traffic and two x86-64 vCPUs on base-hw.

## Step 2: Boot the timing control and prove the fault path

The instrumented core completed the normal Fleet replay. I then sent a read to an empty map, wrote through a protected alias and touched the bounds of the linked FFmpeg section in an isolated control. Relay resumed after all three checks.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Measure actual elapsed clearing time and demonstrate the difference between sparse and eager backing.

**Inferred user intent** — Keep a usable path for rare table access and quantify the cost of the first fault.

**Commit (code)** — Lab f585b86, Genode 7f7105d.

### What I did

- Built the private core, recorded eager56 and exported its data. Added the optional pager, linker layout and the probe-only exercise in table_pages.h. Checked the cross linker on a miniature NOBITS input before linking Blink.

### Why

- The linker probe left a four-byte PT_LOAD at 0x01000000 while retaining 65,540 bytes of addressable NOBITS at 0x18000000. This PC layout is outside the 350 MiB linker area and below the stack area. The actual guest attach provides the runtime collision test.

### What worked

- The first six eager windows cleared 293.68 MiB in a cumulative 816.807 ms of TSC intervals. TEST56 PASS follows 17 read faults, one COW write and two boundary faults. The latter accesses were forced only in the positive control.

### What didn't work

- bash 01-core.sh failed with -Werror=misleading-indentation in ram_dataspace_factory.cc at the trace if. Added braces. bash 05-build.sh probe56 probe reported a stray backslash in program at table_pages.h:214 from a literal newline escape. Replaced it with the closing brace. python3 -B 06-export.py eager56 produced StopIteration at the serial path. Corrected the parent index and reran. Tap requires slop on sculpt-mem on this host.

### What I learned

- Timing the client while core prints an allocation record also measures serial I/O. The ordinary grant trace alone cannot give the cost of a page fault without logging.

### What was tricky to build

- Sequence numbers restart for Tasks. Clock association uses the child, factory generation and sequence number. Host and KVM observations have different sample timestamps.

### What warrants a second pair of eyes

- Verify the nested write-protection path in region_map_component.h and confirm the template remained unchanged byte for byte. Inspect the use of a separate signal EP.

### What should be done in the future

- Run the untouched pager build and compare against eager56. Recheck costs with the ordinary core.

### Code review instructions

- Run 04-link.py with the linked candidate and inspect the recorded read and write counts. Compare the 03-run.sh launch with GENODE-049.

### Technical details

- The linked range occupies 1,009 PC pages. The probe uses a separate 17-page anonymous range matching the smallest selected table rounded to pages. The source and destination of the COW test are views in the same address space.

## Step 3: Compare idle windows with forced accesses

The ordinary paged windows did not request any of the 1,009 selected pages through the last sample. The keyboard, pointer, hold and restart sequence worked. A second control boot without per-grant printing separated the fault mechanism from serial overhead.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Test actual memory behavior after interaction. Preserve the counterexample where eager allocation is cheaper.

**Inferred user intent** — Decide which objects justify sparse backing and give the reader enough evidence to reproduce that decision.

**Commit (code)** — Genode 7f7105d, experiment 096a6d1 and the following evidence commit.

### What I did

- Ran paged56, probe56 and quiet56. Added the offline ledger verifier, isolated control records, pair exporter and first-touch board. Used the existing Chromium/SQLite Tap renderer and checked the published store.

### Why

- An initialized COW test requires a protected attachment, a copied page and independent verification of the source. Comparing process memory before and after startup cannot establish those semantics.

### What worked

- The full checkpoint fell from 308.113 to 285.312 MiB. The ordinary desktop showed zero table demand in 325 observations across six names, including installation and a restarted Tasks. The quiet eager versus lazy 17-page comparison cost 0.306 versus 2.811 ms through the last first touch. The template read and COW write verified all bytes. The public overlay reproduced the source tree with apply.sh.

### What didn't work

- python3 -B 09-controls.py paged56 quiet56 initially raised AssertionError on min(counts.values())>1. Atlas emits one installation event and no Fleet timer. Verify its single record separately and exclude it from access claims. The first browser run omitted paging from the evaluation arguments and repeated the default. Passed it explicitly. A direct data.charge.length assertion produced TypeError: Cannot read properties of undefined because query IDs differ from panel IDs. Locate the grant table by its touched field and assert both its size and Tasks epoch. slop tap sculpt-mem batch --help said unknown command tap. Used slop --server https://slop.f.scapegoat.dev on sculpt-mem. The batch created tables56 implicitly with a warning about run start.

### What I learned

- Core timing includes scheduling and mapping costs. Relay frame time moved much more than the timed region. The initial eager boot overlapped compiler activity and had higher host runqueue delay. This motivated reverse-order replication.

### What was tricky to build

- A control uses the same executable for Atlas and Fleet, with only the Relay fixture doing the explicit test. Use exact component identities, not substring counts.

### What warrants a second pair of eyes

- Review the seven-data-panel board and the four selections. The local renderer must show five rows when Tasks is held. Do not interpret an empty eager touch column as instrumented access coverage.

### What should be done in the future

- Repeat in reverse order and assess the direction of time and memory changes separately.

### Code review instructions

- Run 08-verify.py directly against the sample files. See 09-controls.py for the two controls. Compare paged56-full.png to first-touch.png. The dashboard version 1 validated seven of seven data panels.

### Technical details

- Saved 27 pair and control events into tables56. Source-built Blink and V8 use the same document archive in all cases. Both measured builds use jemalloc in the window and slabs in the worker. Quiet uses the release core.

## Step 4: Repeat the measurements and publish the complete article

I replayed the original disk images on fresh overlays in reverse order. The fixed-size change in Blink's writable data was identical. The whole-window measurements varied, as did the host scheduler observations. The article preserves the two pairs instead of attributing the entirety of the wall-time difference to clearing.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Finish the technical analysis with a reproducible comparison and make the report available in the vault.

**Inferred user intent** — Separate observations that survive replication from a timing result confounded by host load.

**Commit (code)** — Experiment 693556f, source 7f7105d, public overlay d1a0afb, go-go-parc 7167c4e.

### What I did

- Ran 12-repeat.sh, exported the reversed pair and compared five complete grant histories offline. Updated the First touch Tap board to version 2 with a separate four-boot table. Published the guide, code and observations to wesen/sculpt-lab. Wrote the report with two figures and committed and pushed only these vault files.

### Why

- Repeated observations help distinguish stable differences in object sizes from variations in timing. The staged capability and clock counters make that distinction reviewable after the guests shut down.

### What worked

- The two full-window differences were 22.80078125 MiB and 25.30859375 MiB. The individual ELF grants fell by 4,116,480 bytes in every observed window. Both paged boots reported zero bytes in all 325 and 364 complete Fleet records. The previously omitted browser argument now reaches Tap, with five rows and no Tasks at held, six rows with Tasks epoch 9 at repeat. The live board passed 8/8. The verified public tree is 3ac7f4444971926af90ef2091ada26db681158f5.

### What didn't work

- python3 -B 09-controls.py paged56r raised AssertionError on event 7848 ending in PAGER56 window pages=1009 reads=0 write. The monitor quit during the last line after the last sample. Check the last event identity and terminal timestamp, exclude that fragment and retain strict in-interval tests. Ran bash 12-repeat.sh eager56 to finish the other half. Existing munmap lookup warnings occurred eight times in each first-pair and forced-control capture. Tap created the two named runs from the submitted events and warned that no run-start command had been sent.

### What I learned

- The reverse eager trial had 14.269 seconds of accumulated runnable delay across QEMU threads. This cannot be assigned to a specific window. The application charge reduction survives the reversal, while the elapsed differences are not suitable for a speedup claim.

### What was tricky to build

- The terminal record is intentionally excluded and the shell produces only an install marker. Positive controls, regular application samples and per-VM observations have different scopes.

### What warrants a second pair of eyes

- The optional pager has a fixed PC interval, a separate EP and finite resources. Check actual media output, simultaneous faults and full capability demand before general deployment. The quiet trial uses an already constructed pager.

### What should be done in the future

- Investigate broad native-page utilization and relocation behavior in a separate study. Leave the ordinary desktop image unchanged.

### Code review instructions

- Follow design-doc/02 and run python3 -B scripts/08-verify.py. Confirm images exist next to the ticket and in the vault. Compare the two published bodies after normalizing relative image locations. docmgr doctor --ticket GENODE-056 reported All checks passed.

### Technical details

- The source revision for this experiment is 7f7105d on sculpt-source. Both repetitions reuse identical image hashes. The raw databases and QEMU images remain in ignored local storage. The two unrelated untracked files in the November vault directory were left untouched.
