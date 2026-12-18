---
Title: Implementation diary
Ticket: GENODE-014
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-18T14:00:57.766250801-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish a measured baseline and deliver the intern guide

The first deliverable was the go-go-parc chapter. I followed the linked inputs from deployed hashes to compiler commands and examined CPU counters on the same builds. Only after publication did I create this ticket and send the guide.

### Prompt Context

**User prompt (verbatim)**

> ok, create a new ticket, and flesh all of this out in a design doc: Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> ---
>
> But first,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Publish the existing work first, then turn the performance hypotheses into reproducible experiments.

**Inferred user intent** — Let someone new to this desktop identify and optimize a bottleneck without losing the control.

**Commit (code)** — go-go-parc bfba578ac0f1713e854e0528185a855c6370cb69, pushed to main.

### What I did

- Read the deployment routes, session code and original SQLite data. Created GENODE-014 with docmgr, related three inputs and the parser, wrote the guide and requested bundle delivery.

### Why

- A target name alone cannot identify the engine linked into the guest. Different V8 builds have different runtime properties.

### What worked

- remarquee upload bundle returned OK: uploaded GENODE-014 - Optimizing Sculpt from boot to pixels.pdf -> /ai/2026/12/18/GENODE-014. This is cloud delivery. The article was pushed first.

### What didn't work

- The initial restricted ls /dev/kvm reported No such file or directory. The authorized host check showed the kvm character device. sgdisk -p ../desk-budget.img initially returned command not found. Including /usr/sbin resolved it.

### What I learned

- The two baseline runs showed roughly 97 percent of exits on one device between storage and the browser marker. Exit frequency does not establish cost.

### What was tricky to build

- CMake selects the FSGSBASE instruction path before the Genode makefile rewrites the generated header to MSR mode. Read the final header before designing any kernel variant.

### What warrants a second pair of eyes

- The observation window includes several services. It cannot isolate a driver or JavaScript function.

### What should be done in the future

- Compare CPU counts with a reversed pair schedule. Keep timed runs sequential.

### Code review instructions

- Read design-doc/01, then inspect GENODE-013 sources/boot-comparison.csv and GENODE-010 scripts/10-serial/profile.py.

### Technical details

- Lab checkout at 70c179b plus existing experiments. Source-built Chromium objects from the Qt WebEngine build, native browser host, standalone source-built V8 service. No new binary was required to establish this control.

## Step 2: Reconstruct compiler inputs and reverse the CPU comparison

I ran a 1, 2, 2, 1 vCPU series with the source-built desk-budget image. Each run reached both frames. The ordering reversed which configuration won.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Quantify the performance and build claims against the reference image.

**Inferred user intent** — Avoid treating the busiest virtual CPU as proof of a scheduler bug.

**Commit (code)** — The guide is f9f349e. This checkpoint adds the recorder analysis and audit.

### What I did

- Added scripts/audit.sh, phases.py, test_phases.py and cpu-pairs.sh. Collected four otherwise identical 8 GiB memfd boots before starting the next build.

### Why

- Pair reversal exposes warmup and order effects. The analyzer uses raw event timestamps and common sample sets for virtual CPUs.

### What worked

- The application hashes and staged kernel matched. Three tests covered counter gaps and resets, clipped overlap and transfer pairing. One CPU took 45.430 and 51.488 seconds. Two took 51.128 and 49.775. No terminal mapping failure occurred.

### What didn't work

- A straightforward build-tree lookup during repacking raised FileNotFoundError for build/x86_64/var/run/sculpt_image/boot/sel4. The packer reconstructs that directory. The durable control lives in GENODE-013 sources/local/core/bin/sel4-pc. I compared the staged file after the stage completed.

### What I learned

- One-CPU times straddle the two-CPU times. Exit share on the busier device was 97.17 and 97.19 percent with two CPUs.

### What was tricky to build

- A cumulative counter can drop, especially the difference of two rounded CPU counters. The report leaves such a delta empty instead of manufacturing a negative duration.

### What warrants a second pair of eyes

- Inspect raw sampling bounds in sources/cpu.csv. A blank backup field indicates missing accounting. It does not certify an idle host.

### What should be done in the future

- Expose the duration of cache fills and test a lower-cost kernel timestamp.

### Code review instructions

- Run python3 -B scripts/test_phases.py in the ticket. From the Genode tree run the audit and compare against sources/audit.txt. Match CPU(s) detected against the run settings.

### Technical details

- The host process has separate guest and system counters. Both may accumulate concurrently. The per-device paths are local to a QEMU instance.

## Step 3: Trace multi-packet ROM fills on a private boot image

A rebuilt cached_fs_rom emits begin and end records for the largest files. I reused the previous core and resources and recorded partial runs as failures. An early kernel experiment ran against the same probe image.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Time actual file delivery and attribute cache pressure to a service.

**Inferred user intent** — Separate changes to the boot modules from changes to the applications.

**Commit (code)** — 1ec21dc contains the analyzer. This checkpoint contains the probe and its data.

### What I did

- Generated a private server source in scripts/instrument.py. Staged the server with scripts/rom.inc at build_core entry using the GENODE-013 budget hook. I extended pack-reserve.sh to accept a custom include.

### Why

- The manifest covers deployed applications. The boot server must be staged separately. One pair per multi-packet file avoids adding synchronous output to every packet.

### What worked

- The stock server digest began 8383f0ad and the staged probe 03054593. The depot comparison matched all 41 inputs. rom14_2c reached both frames at 54.626 seconds. Multi-packet delivery spanned 14.395 of 29.558 seconds after clipping and merging.

### What didn't work

- profile.py rom14_2a reported Missing {'folio_frame'} after I stopped it at about 105 seconds. rom14_2b reported Missing {'folio_frame', 'browser_frame'} after I stopped it at 80 seconds. Transfer 16 had a begin without an end. Both have screenshots and ordered marker extracts.

### What I learned

- The 203114448-byte browser took 97 replies of at most 2095584 bytes. Transfer time varied from 4.958 to 6.701 seconds on the original kernel for the two trials reaching browser startup. No registry failure explained the incomplete trials.

### What was tricky to build

- Multiple files were in flight together. Transfer IDs are scoped to one process lifetime. Use interval union. An unfinished attempt cannot contribute a successful throughput for that transfer.

### What warrants a second pair of eyes

- The trace changes memory layout and execution order. The two incomplete boots warrant investigation. The clock experiment therefore needs controls on the earlier image too.

### What should be done in the future

- Keep the probe private. Pair the unmodified image with the experimental kernel using the same disk interface.

### Code review instructions

- Inspect sources/incomplete.txt, probe.csv and transfers.csv. Check that the transfer constructor logs after packet allocation and the end event follows sealing.

### Technical details

- The source-built runtime contents were held constant. In time14_2a and time14_2b the experimental timestamp sequence reduced measured executable fill to 1.892 and 2.064 seconds. The following checkpoint details that kernel.

## Step 4: Measure and reduce the cost of the kernel utilization clock

The control kernels use two CPUID instructions around a timestamp read. I tested an LFENCE, RDTSC, LFENCE sequence on KVM, leaving utilization tracking enabled. The clock-only overlay accelerated successful starts but also exposed a repeatable hang. I kept the configuration opt-in.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Localize the large asymmetry in KVM exit counts and isolate the likely cause.

**Inferred user intent** — Deliver a faster desktop with explicit controls and a way to inspect failures.

**Commit (code)** — b5bd3f4 recorded the server intervention. This commit adds the seL4 variant and launcher.

### What I did

- Built a private copy of the same kernel port under sources/local, compared generated headers, replaced the exact kernel byte ranges in an overlay and verified both ranges through QEMU. Tested control, variant, variant, control. Added --fast and checked all three launcher argument expansions.

### Why

- include/kernel/traps.h calls timestamp on kernel entry when tracking utilization. In include/arch/x86/arch/benchmark.h the two serializing CPUID operations occur even during frequent requests. A selector or compiler change would leave this behavior intact.

### What worked

- The controlled original overlays reached both frames at 51.544 and 56.456 seconds. The completed clock trial reached both at 20.670 s. Storage-to-browser exits fell from 13.98 million to 704155 in the first pair. Both ROM clock runs reached both frames. The independent host timer measured the change.

### What didn't work

- The first qemu-img dd readback said cannot skip to specified offset and the verifier raised kernel readback differs. I corrected count to the absolute end block and used a fresh overlay. pair14_2c stalled after cap_quota=4. verify14guest repeated this at 361717760 bytes and 583 caps. I stopped both test guests. The first live URL entry targeted the open component graph. I sent F12 and focused the browser, then corrected scripts/smoke.sh.

### What I learned

- Budget::wanted adds assigned and requested. Starting at the maximum of 464 prevented a four-cap increase. The new optional overlay allows up to twice the starting budget, 928. This preserves the starting assignment. Four boots took 19.311 to 21.780 seconds. None requested more capabilities, so the hypothesis remains unconfirmed.

### What was tricky to build

- The disk contains a 4096-byte metadata block between the first twelve data blocks and the remainder of the kernel. debugfs stat /boot/sel4 identified the split. The overlay requires exact matching of the original before writes. The linker warning about an RWX LOAD segment was also present in the control ELF.

### What warrants a second pair of eyes

- LFENCE does not provide every CPUID serialization property. The test changes kernel measurement semantics, and does not prove kernel-wide correctness. Additional trials should force a controlled cap request.

### What should be done in the future

- Measure guest-side service delays and exercise a service restart. Check why the failure occurs only on some interleavings.

### Code review instructions

- Follow scripts/01-reproduction.md. Compare sources/kernel.csv, ceiling.csv, stall.txt and requests.txt. Verify the HTTP 200 marker and second frame in sources/interactive.txt and the screenshot growweb14-page.png.

### Technical details

- The extended launcher accepts disposable qcow2 backing images. Normal startup and --trace retain their raw images. The successful final smoke loaded example.org beside Folio. Some scripts on the page lack glyphs in the guest font set.

## Step 5: Compare visible boot with published results and test presentation costs

I measured the first visible menu independently of application startup. The experimental kernel brings it closer to Genode’s reported boot time, but a large interval remains before init. I also built compiler and framebuffer controls to decide which changes merit a guest test.

### Prompt Context

**User prompt** — See Step 1.

**Additional user prompt (verbatim)** — what are published "benchmarks" around genode and sel4 and v8 (if that applies) saying? are we somehow in the ballpark or are we missing something here

**Assistant interpretation** — Identify the closest public benchmark for each layer and repeat the observable portion here. Retain failed controls so the result can be checked.

**Inferred user intent** — Determine whether waiting for Chromium explains the delay, and choose the next experiment using measurements.

**Commit (code)** — 56e1487 (kernel and launcher), go-go-parc 4ac0afb (published comparison). The remaining scripts and samples are in the commit containing this step.

### What I did

- Added scripts/menu.py using the existing QMP recorder. Collected six menu samples and screenshots, ran two compiler settings against one V8 archive and tested row comparisons in scripts/present.cc. Added reference/02-benchmark-comparison.md and updated the vault article with the guest screenshots.

### Why

- Genode times kernel entry to GUI. Our previous endpoint included QEMU startup and two application frames. Aligning the endpoints approximately isolates the part of the delay where a V8 change could have no effect.

### What worked

- The matched reference header appeared 15.115 s after the kernel line on the control and 9.155, 10.697 and 9.977 s on experimental 8 GiB runs. The retype interval occupied 5.337 s in menu14k. Three phase tests, bash syntax checks and docmgr doctor passed.

### What didn't work

- Early attempts menu14a and menu14d missed the menu. The original reference came from a later state and two translucent rows varied. Both 4 GiB guests showed session failures. Neither establishes a usable smaller desktop. The initial script README also needed frontmatter and a numeric prefix for docmgr.

### What I learned

- Changing guest memory changes device layout as well as the RAM object count. Comparing KVM exit counts with sel4bench IPC cycles would mix unrelated events. Compiler output grew by 12,288 bytes at -O3. No guest timing improvement follows from that observation.

### What was tricky to build

- Restricted the image comparison to the stable menu interior at (874,10) through (1046,29), exclusive of the far bounds. Recorded the last negative sample start and first positive completion. This bounds observation of the header at this resolution. It does not time input dispatch.

### What warrants a second pair of eyes

- Check the padded stride, first and last changed row, unchanged data and remapping cases in present.cc. Inspect service-build.txt with the platform implementation before inferring permission changes from a successful mprotect return.

### What should be done in the future

- Time object creation separately from backing memory allocation. Exercise the capability grant under load. Compare real guest refresh cost and validate permission transitions before any service JIT work. These are separate open tasks.

### Code review instructions

- Use scripts/01-reproduction.md. Subtract kernel from menu_by in sources/menu.jsonl. Compare the two smaller runs with sources/ram-warnings.txt. Check sources/present-O2.csv and present-O3.csv for both sparse updates and all-row updates.

### Technical details

- The sparse test wrote 245,760 instead of 229,048,320 bytes across 60 frames. The comparison still reads memory. Full-change timings overlapped. No framebuffer or JavaScript execution change was deployed. Reproduction materials and public source links accompany the comparison.

## Step 6: Compare two official releases and the local kernel pair

I separated the time from QEMU launch from the time after the first instruction of the loaded kernel image. Official 21.10 on NOVA came closest to the historical report. The much larger gap between the two local builds occurs under the same virtual hardware.

### Prompt Context

**User prompts (verbatim)**

- can we reproduce the published genode results by using the official genode builds or so? see how much of it is our qemu + cpu setup?
- what does sel4 vs base-hw give us?
- does base-hw also have capabilities and isolation and stuff?

**Assistant interpretation** — Run published disks as controls. Identify the protection and resource-management differences that could explain the local results.

**Inferred user intent** — Determine whether the virtual CPU setup dominates boot time and whether using base-hw would cost application isolation.

**Commit (code)** — 3383a40 — Time unmodified Sculpt releases from QEMU launch and bootstrap entry

### What I did

- Verified both release hashes. Ran bash scripts/02-stock.sh official14 and bash scripts/04-entry.sh bootstrap14 from the lab using absolute script paths in tmux. Recorded three trials per condition. Read the per-domain capability tree and IPC lookup in repos/base-hw/src/core/kernel.

### Why

- Starting the timer at QEMU launch includes firmware. The current release is serial silent. A GDB hardware breakpoint gives a separate starting observation without patching the official release.

### What worked

- All 21 named samples produced matching menus. The lab and upstream 26.10 launch medians were 5.628 and 5.611 seconds. The local seL4 and base-hw medians were 16.814 and 5.629 seconds. NOVA’s entry interval was 3.133–3.347 seconds at the median.

### What didn't work

- timeout 25 python3 -B scripts/menu.py stock14a ../sculpt-26-10.img 8192 --sample-from-launch left QEMU in state Tl with no framebuffer sample. Disconnecting stdin and using the internal deadline let the guest run. The first archive trial entry14b ended in “menu not matched”. The release drew the same labels using different colors. Saved its own reference. A readelf -h - probe reported “readelf: Error: '-': No such file”. Parsed the decompressed 64-bit header directly and used readelf on the extracted NOVA file.

### What I learned

- The stock CPU-count difference is below the timing resolution. The local systems provide different starting RAM quotas. Both protect capabilities. Their privileged boundaries and kernel object management differ.

### What was tricky to build

- Recorded monotonic time before and after debugger detach and retained the previous negative framebuffer observation. The 21.10 GRUB module is a separate NOVA ELF, whereas 26.10 enters the base-hw bootstrap.

### What warrants a second pair of eyes

- The reported benchmark predates the archived release. Base-hw includes bootstrap in the measured interval. Inspect the paired source images and the serial quota excerpts before attributing any difference to hardware or kernel instructions alone.

### What should be done in the future

- Reconcile the initial RAM assignment difference before tuning allocations. A matched native run would be needed to isolate virtualization overhead.

### Code review instructions

- Read reference/03-official-boot-controls.md, then run python3 -B scripts/05-check.py official14 bootstrap14 from this ticket. Bash syntax checks and docmgr doctor passed. No guest remained running.

### Technical details

- The ninth headless launcher parameter selects a private Unix GDB socket and starts paused. Existing invocations omit it. The image overlays are disposable. The official controls measure only the Sculpt menu and the local pair uses the source-built Falkon profile.

