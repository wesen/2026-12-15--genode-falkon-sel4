---
Title: Implementation diary
Ticket: GENODE-056
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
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
