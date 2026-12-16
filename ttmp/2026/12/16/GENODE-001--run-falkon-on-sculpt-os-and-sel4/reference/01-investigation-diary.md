---
Title: Investigation diary
Ticket: GENODE-001
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/genode-26.10/repos/pc/src/app/pc_discover/boot_fb.h
      Note: Framebuffer quota calculation
    - Path: abs:///home/manuel/code/others/sculpt-lab/genode-26.10/repos/pc/src/app/pc_discover/main.cc
      Note: Discovery rewrites the framebuffer quota
    - Path: abs:///home/manuel/code/others/sculpt-lab/genode-26.10/tool/depot/mk/pgp.inc
      Note: Parallel GPG verification change
ExternalSources: []
Summary: Investigation history and evidence for the KVM, depot, seL4 and Falkon experiments.
LastUpdated: 2026-12-16T09:02:17.101371536-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigation diary

The first three entries reconstruct the December 16 experiments from observed commands and output. The fourth records the documentation handoff. No implementation commit was made in the Genode checkout.

## Step 1: Establish a KVM baseline

I wanted to see a working Chromium derivative on an existing microkernel before designing a new runtime. I first ran the official Sculpt image to separate host virtualization problems from changes to the OS.

### Prompt Context

**User prompts (verbatim)**

> I want to build chromium from source and ultimately run it on baremetal without posix. How would you approach this?

> are there microkernel ports of chromium already?

> ok, so actually we should first try running and building sculpt os / falkon / sel4 running i guess on qemu or so?

> how can i configure kvm?

**Assistant interpretation** — Check available ports and boot an existing system.

**Inferred user intent** — Establish a reference for a future native runtime.

### What I did

- Ran `v8src/v8/out/x64.release/d8 --jitless -e 'print(6*7)'` on Linux. Downloaded `sculpt-26-10.img` from Genode and tried TCG, then KVM. Captured the guest screen using the QEMU monitor.

### Why

- Genode has a documented Falkon deployment. Fuchsia provides a second relevant codebase, but the Sculpt demonstration targets seL4 directly.

### What worked

- V8 printed `42`. Both QEMU runs reached the stock desktop. The host monitor returned `kvm support: enabled`. The saved baseline is `sculpt-desktop.png` in the lab.

### What didn't work

- `ls -l /dev/kvm` returned `ls: cannot access '/dev/kvm': No such file or directory` inside the sandbox. On the host the device existed and the paused QEMU probe succeeded. No group or firmware change was needed.

### What I learned

- Device visibility depends on where the command runs. The original claim that the host lacked KVM was incorrect.

### What was tricky to build

- `/proc/misc` listed `232 kvm` even when the device was hidden. Running the same test on the host resolved the discrepancy.

### What warrants a second pair of eyes

- The official image is base-hw. Its successful boot says nothing yet about a seL4 build or browser rendering.

### What should be done in the future

- Keep the baseline image separate from custom disks.

### Code review instructions

- Compare `sculpt-desktop.png` with a fresh stock boot in a disposable snapshot. Inspect `info kvm` in the monitor.

### Technical details

- Intel Core i7-1165G7, QEMU 8.2.2, Q35, 4096 MiB, `-cpu host` and `-nic none` for the stock KVM run.

## Step 2: Compile the seL4 base and resolve package dependencies

I assembled a pinned Sculpt tree and used the upstream Falkon package. The seL4 base was unavailable in the public depot, so I compiled it locally. This stage produced the core and kernel independently of browser startup.

### Prompt Context

**User prompt (verbatim)**

> /goal build genode with falkon chromium

**Assistant interpretation** — Build a browser-equipped Genode image.

**Inferred user intent** — Exercise the Chromium engine in an existing microkernel stack.

### What I did

- Used `git clone --depth 1 --branch sculpt-26.10 https://codeberg.org/genodelabs/genode.git genode-26.10`. Ran `./tool/create_builddir x86_64`, enabled the required repositories and disk image backend, then prepared `grub2` and `sel4` with `./tool/ports/prepare_port`. Unpacked mtools, e2tools and the Genode 25.05 Ubuntu toolchain locally. Installed future, ply, pyfdt and CMake below 4 in a local Python environment.

### Why

- Reusing signed Qt and Falkon packages keeps the initial result attributable to integration work. Rebuilding the missing base makes the seL4 test possible.

### What worked

- `genode-x86-gcc --version` reported GCC 14.2.0. The local `base-sel4-x86/2026-12-16` directory contained `core-sel4.a`, `sel4-pc`, `ld.lib.so` and `timer`. The browser dependency query returned 96 entries.

### What didn't work

- `git clone --depth 1 --branch 26.10 https://github.com/genodelabs/genode.git` failed with `fatal: Remote branch 26.10 not found in upstream origin`. The Codeberg tag worked.
- `xargs ./tool/depot/download -j8 < build/archives` reported `Error: failed to download 'https://depot.genode.org/genodelabs/bin/x86_64/base-sel4-x86/2026-10-22.tar.xz'`. The depot directory returned HTTP 404.
- `xargs ./tool/depot/download -j8 < build/hw-archives` reported `Error: could not verify 'genodelabs/pkg/bsd_audio/2026-10-22', signature does not match`. Serial verification of that cached package succeeded.
- `./tool/depot/extract genodelabs/src/base-sel4-x86` failed at `_check_hash`. I ran `./tool/depot/extract genodelabs/src/base-sel4-x86 UPDATE_VERSIONS=1` to give the local revision its own identity. The reason for the hash difference remains unresolved.

### What I learned

- The GPG fallback shared one temporary dearmored keyring per publisher. Concurrent verification could remove another operation's keyring. Using a per-process suffix preserved verification and allowed parallel downloads.

### What was tricky to build

- Two API downloads failed transiently. HTTP HEAD returned 200 for both. Retrying missing archives through `tool/depot/mk/downloader -k -j6` completed the set. I checked completeness with `./tool/depot/dependencies cproc/pkg/x86_64/falkon_qt6-jemalloc/2026-10-27`.

### What warrants a second pair of eyes

- Review the local hash change and verify the exact inputs before relying on reproducibility. The upstream seL4 source revision was `cd6d3b8c25d49be2b100b0608cf0613483a6fffa` plus Genode patches.

### What should be done in the future

- Determine why the local source recipe differs from the published hash. Keep the local identity distinct.

### Code review instructions

- From `genode-26.10` inspect `git diff -- tool/depot/mk/pgp.inc repos/base-sel4/recipes/src/base-sel4-x86/hash`. Compare the port revision against `repos/base-sel4/ports/sel4.port`.

### Technical details

- Source checkout `04b91c7`. New recipe digest `7ca53b61e52f1cf68c1999f49108edc7b373bb08`. The browser and QtWebEngine source archives were fetched as dependencies. Their binaries came from the signed depot.

## Step 3: Test the disk deployment and isolate the black screen

I built two disks with the same deployment. seL4 reached Genode user space but the framebuffer did not produce a desktop. The comparison guest progressed as far as a Falkon extension log.

### Prompt Context

**User prompts (verbatim)**

> guest can go onine, it's fine

> it's fine, you can test bigger, it's all super mega sandboxed anyway, sel4 withiin qemu

**Assistant interpretation** — Allow network access and broader browser tests.

**Inferred user intent** — Check real browsing after verifying the display.

### What I did

- Selected `deploy: falkon_web_browser`, enabled the PC NIC, and moved the 576 MiB depot out of the boot module into the disk filesystem. Renamed the imported `sel4-pc` to the boot tool's expected `sel4`. Built with `./build-falkon.sh` and `./build-falkon.sh hw` from the lab.

### Why

- Embedding the full depot would exceed the requested 256 MiB Bender relocation window. The disk layout keeps the package set accessible through the existing Sculpt storage mechanism.

### What worked

- `sgdisk --verify ../sculpt-falkon-sel4.img` reported `No problems found.` The seL4 console reached `Booting all finished, dropped to user space` and detected AHCI. Base-hw logged `Falkon: 1 extensions loaded`.

### What didn't work

- `./run-falkon.sh -display none -monitor unix:falkon.sock,server=on,wait=off` produced a black display. The console repeated `Warning: flush page table entries - mapping cache full - PD: init -> runtime -> boot_fb out of RAM`. Reducing 1280×800 to 1024×768 did not clear the warning. Increasing the static framebuffer allocation to 16 MiB and adjusting other quotas still left the display black.
- The base-hw comparison logged `Cannot create directory //.local/share/falkon/QtWebEngine/Default. Error: FILE_ERROR_ACCESS_DENIED.` and `Warning: __sys_statfs: statfs not implemented`. I did not establish their impact on rendering.

### What I learned

- `pc_discover` writes the active quota after display detection. The calculation ignores the static value. This is a testable hypothesis for why the edit had no visible effect.

### What was tricky to build

- At 1024×768 the console reported pitch 4096. The source computes `4096 × 768 + 1048576 = 4194304` bytes. The actual live value still needs measurement. A second change added two vCPUs for the GUI affinity, so the last run varied more than one input.

### What warrants a second pair of eyes

- Check profile permissions and guest networking separately. The package uses `--single-process` and `--no-sandbox`. QEMU isolation does not restore Chromium process separation.

### What should be done in the future

- Capture the live board option and the base-hw display. Verify rendering, JavaScript and network access independently. No browsing result has been established.

### Code review instructions

- Inspect `repos/pc/src/app/pc_discover/main.cc` around line 113 and `boot_fb.h` around line 41. Compare `tmux -L sculpt-lab capture-pane -pt quota -J -S -300` with the same command targeting `hw`.

### Technical details

- Final test disks measured about 689 MiB on seL4 and 626 MiB on base-hw. Q35, KVM, 6144 MiB, two vCPUs, E1000 user networking, disk snapshots. The launchers and dirty source tree remain in the lab.

## Step 4: Pause implementation and establish the documentation repository

I stopped changing the guests and collected their console state for the handoff. I created a separate Git repository for docmgr so the work remains reviewable without committing large binaries.

### Prompt Context

**User prompts (verbatim)**

> commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill) don't forget the diary

> actually holkd on.

> create a small repo to keep the docmgr ticket and design doc and the diary.

> in ~/code/wesen/2026-12-15--xxx

**Assistant interpretation** — Pause engineering and preserve a detailed record.

**Inferred user intent** — Resume from evidence without conflating documentation with a completed port.

### What I did

- Initialized `main`, configured `.ttmp.yaml`, created GENODE-001 and added a design document and this diary. Used `docmgr task add`, `task check` and `doc relate` to record progress and link the lab.

### Why

- The date prefix identifies the requested repository. Docmgr used the actual work date for the ticket.

### What worked

- `docmgr status --summary-only` resolved the new repository's own root. The first checkpoint was `413ad01`, “Document the Sculpt and Falkon experiment in GENODE-001”.

### What didn't work

- No repository creation failure. The write boundary required approval outside the original workspace.

### What I learned

- Reading the already-running comparison console supplied stronger evidence than the existence of the disk alone.

### What was tricky to build

- The source directory and launchers are external. This documentation commit cannot reconstruct those uncommitted changes by itself.

### What warrants a second pair of eyes

- Keep the distinction between guest startup, extension loading and verified rendering in later updates.

### What should be done in the future

- On resumption, check guest state and the current source diff before starting new builds. Keep the implementation paused until requested.

### Code review instructions

- Run `docmgr doctor --ticket GENODE-001`, `docmgr task list --ticket GENODE-001` and `git status --short` from this repository.

### Technical details

- Lab root `/home/manuel/code/others/sculpt-lab`. The last inspected tmux sessions were `quota` and `hw` under server `sculpt-lab`. I issued no stop or restart during the documentation handoff.

## Step 5: Restore graphics and leave space for the window manager

I resumed both guests. A discovery change restored the seL4 desktop. The browser window was still absent on base-hw until I fixed a separate storage failure.

### Prompt Context

**User prompts (verbatim)**

> /goal continue building genode and sculpt and falkon and booting it and hitting real websites

> did you use a prebuilt falkon?

> continue

> take screenshots for the diary and ultimate vualt report

**Assistant interpretation** — Test the whole path and capture the actual displays.

**Inferred user intent** — Verify working web content and preserve reproducible evidence.

**Commit (code)** — `422e426` — Build Sculpt with a disk-backed Falkon depot and local seL4 kernel. `c0cc72e` — Preserve the configured framebuffer RAM floor during PC discovery. Both are on the local Genode branch `sculpt-falkon`.

### What I did

- Added `build: app/pc_discover` to the scenario and kept the larger of the configured and computed RAM quotas. Ran `./build-falkon.sh` and `./build-falkon.sh hw`. The browser and QtWebEngine are the signed prebuilt packages in Step 2.

### Why

- The static allocation had no effect until the discovery component honored it. Building the component through the run script avoids editing the published package.

### What worked

- `[init -> runtime -> discover] boot_fb RAM: 16M (mode requires 4M)` appeared at 1024×768. F12 toggled the seL4 desktop. The browser obtained 10.0.1.2 from DHCP with nameserver 10.0.2.3.

### What didn't work

- `tmux -L sculpt-lab capture-pane -pt discover -S -2000 -J` showed `rump: uid 0 on /: file system full` and `[init -> runtime -> recall_fs] Error: Uncaught exception of type 'File_system::Lookup_failed'`. On base-hw F12 and Alt-Tab showed the backdrop alone. An initial attempt to assemble this diary entry failed before writing with `SyntaxError: missing ) after argument list`. I split the formatting and writing steps.

### What I learned

- Image creation shrinks ext2 by default. The layouter depends on a writable recall service even when the browser profile uses RAM.

### What was tricky to build

- `RUN_OPT="--image-disk_size 1024"` kept free space in the filesystem. The 672 MiB tree takes 1008 MiB with the upstream staging factor of 1.5, which fits a 1 GiB partition. Separate build directories isolate each kernel's object files.

### What warrants a second pair of eyes

- The publication slot is date-based. Keep the kernel-specific copies and serialize builds. The browser still warns about fonts and profile access.

### What should be done in the future

- Test external HTTPS and a deterministic DOM change on each kernel.

### Code review instructions

- Inspect `git show c0cc72e` in the source tree. F12 maps to KEY_DASHBOARD. The two images below were captured from the seL4 monitor with QEMU screendump.

### Technical details

- Q35, KVM, 6144 MiB, two virtual CPUs, E1000, guest screenshots at native resolution.

![seL4 components](../sources/screenshots/02-sel4-components.png)

![Falkon on seL4](../sources/screenshots/03-sel4-start.png)

## Step 6: Verify web content on both kernels

With room for the recall service, both browsers opened. I required the right page body, visible URL and a separate DOM change before checking off the browsing tests.

### Prompt Context

**User prompt** — See Step 5 for the goal and screenshot request.

**Assistant interpretation** — Exercise real sites and retain evidence.

**Inferred user intent** — Make the result independently reviewable.

**Commit (code)** — `c0cc72e` in Genode and `00fc751` in the ticket repository.

### What I did

- Loaded Example.org and Wikipedia on base-hw, then Genode.org and Wikipedia on seL4. Started `python3 -m http.server 8181 --bind 127.0.0.1 --directory scripts/03-web` from the ticket context in tmux (the actual directory argument was absolute). Used `http://10.0.2.2:8181/` from the guests. Captured QEMU framebuffers and converted the PPMs to PNG at native resolution.

### Why

- A start page is local. A network page can be static. Combining the two with a keyboard-triggered promise verifies input and repaint independently of remote page behavior.

### What worked

- Both monitors showed `Waiting for input` before `sendkey ret` and `JavaScript result = 42` afterward. Both GPTs passed `sgdisk --verify`. The test server returned HTTP 200 for each page request and was stopped after use.

### What didn't work

- On the first seL4 load, rapid `sendkey` delivery produced `https://genod/` and `ERR_NAME_NOT_RESOLVED`. Another address contained repeated characters. I slowed input, checked the rendered address and waited for the page body. The local server returned 404 for the optional favicon.

### What I learned

- Screenshot timing matters. The tab title changed before the old error page had repainted. The Genode.org screenshot records visible content while some resources were still loading.

### What was tricky to build

- The filtered seL4 capture contains 20 browser selector warnings. The terminal stream ran through `uniq`, so this is a retained line count only. There is no measured causal link to typing delays.

### What warrants a second pair of eyes

- Inspect missing glyphs on Wikipedia and profile errors in both serial excerpts. The prebuilt browser runs in single-process mode.

### What should be done in the future

- Keep source builds and performance experiments separate from the validated package test.

### Code review instructions

- From `sources` run `sha256sum -c screenshots.sha256`. Compare the two pairs below and the guest-specific files `hwspace.txt` and `selspace.txt`.

### Technical details

- All ten frames are 1024×768. The local monitor sockets were `hw.sock` and `falkon.sock` respectively.

![Example.org on base-hw](../sources/screenshots/01-hw-example.png)

![Wikipedia on base-hw](../sources/screenshots/04-hw-wikipedia.png)

![Genode.org on seL4](../sources/screenshots/05-sel4-genode.png)

![Wikipedia on seL4](../sources/screenshots/10-sel4-wikipedia.png)

![base-hw before Enter](../sources/screenshots/06-hw-dom-before.png)

![base-hw after Enter](../sources/screenshots/07-hw-dom-after.png)

![seL4 before Enter](../sources/screenshots/08-sel4-dom-before.png)

![seL4 after Enter](../sources/screenshots/09-sel4-dom-after.png)

## Step 7: Publish the illustrated technical analysis

I used the observed runs and pinned package sources to explain the browser port. The full article and ten captures are published together. The local ticket retains the patch, runtime excerpts and launcher commands.

### Prompt Context

**User prompt (verbatim)**

> when ready,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Write and push a self-contained technical article.

**Inferred user intent** — Explain the actual guest runs and their implications for the larger non-POSIX project.

**Commit (code)** — `a95eae1542079fd66f559e450e2d530ea8033cfe` — Explain Chromium on Genode and seL4 with verified Falkon guest captures.

### What I did

- Read the matching QtWebEngine archive, Genode shared-memory plugin, compositor configuration and seL4 frame mapping path. Compared source behavior with filtered terminal history. Archived the 10 PNGs under `sources/screenshots`. Copied the full report and images into the dated Research folder.

### Why

- The code explains how a POSIX-shaped client can run on a microkernel. Pairing each mechanism with its observed evidence avoids treating a static source branch as a runtime trace.

### What worked

- `git push origin main` advanced `4e4810a` to `a95eae1`. `git ls-remote origin refs/heads/main` returned the full local commit hash. The staged change comprised 11 files. Unrelated untracked files in the vault were untouched.

### What didn't work

- No publication failure. The article documents remaining runtime warnings and the limits of the local build.
- Local archival check: `git diff --cached --check` flagged `space before tab in indent` in the patch context. The leading space is a unified diff marker. I checked the source diff and reverse application separately and excluded only that indentation rule for this patch.

### What I learned

- The Qt source records a Chromium 122 baseline and a separate backport level. The alignment warning matches the allocator arithmetic, but physical residency was never measured.

### What was tricky to build

- Separate relative paths are necessary for the ticket and vault. Every copy was checked byte-for-byte. I stopped the local test server and both temporary guests after capturing the results.

### What warrants a second pair of eyes

- Keep the original guest logs separate from performance conclusions. The source metadata cannot certify a bit-identical rebuild.

### What should be done in the future

- Rebuild QtWebEngine from the downloaded source packages as a separate experiment. The present browser is prebuilt.

### Code review instructions

- Open the [technical report](../design-doc/02-running-chromium-on-sel4-with-genode-sculpt-os-and-falkon.md). Compare its body with the vault article after normalizing the image prefix. Check `git show --stat a95eae1` in the vault.

### Technical details

- Vault path `Research/2026/12/16/ARTICLE - Running Chromium on seL4 with Genode, Sculpt OS and Falkon.md`. Both raw disk images remain in the lab. The two guest sessions returned to their shells.
