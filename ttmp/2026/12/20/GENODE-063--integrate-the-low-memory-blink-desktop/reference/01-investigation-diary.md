---
Title: Investigation diary
Ticket: GENODE-063
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/04-bootstrap.sh
      Note: Bootstrap of the isolated working depot
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/07-evidence.py
      Note: RGB comparison and per-child RAM records
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/09-profiles.sh
      Note: Clean and mixed GN profiles
ExternalSources: []
Summary: Integration decisions, failed attempts, boot evidence, checks and publication.
LastUpdated: 2026-12-20T20:08:34.201264562-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigation diary

## Step 1: Start a clean desktop build

The last experiment used a complete source build with per-trial replacements. The desktop that a developer builds in the fork still lacked those replacements. I started from the three renderer commits that were already on the fork and made a fresh build directory. The intent is to deliver the working source in one place, while keeping experimental controls and results in the research repository.

I tested that the same guest C++ compilation produced identical object bytes locally and through the SSH compiler on uu. This test was necessary before trusting the distributed graph. The host tools use the local compiler. The source tree is isolated from the colleague's checkout and the retained GENODE-061 image.

### Prompt Context

**User prompt (verbatim)**

> Implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> After each ticket  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — Genode base e9d3b36147b8a225de9b015bdb1a540d7165bd02, renderer head 91b80bf873bac5b7e95640c324b464994a1028e9. Integration branch genode-063-desktop.

### What I did

- Created the worktree with `git worktree add -b genode-063-desktop ../g63 genode-061-startup`. Created GENODE-063, a diary, a design document and four tasks using docmgr. Prepared the worktree with the GENODE-060 `08-prepare.sh` helper against the existing checkout. Added two scripts to reuse the GENODE-010 distcc graph with the GENODE-061 SSH slot leases and a five-compiler host pool.

### Why

- A second checkout insulates both other developers and the installed depot from trial link outputs. Reusing the prior binary would hide missing GN inputs and stale patched objects.

### What worked

- The host exposed /dev/kvm. SSH to uu returned 32 processors. The pre-existing Genode compiler service on uu accepted the one-object test. The guest target probe printed “probe objects match”. The first dry run listed 21,193 Ninja actions, beginning from zero local objects in the new tree.

### What didn't work

- `ls -l /dev/kvm` inside the sandbox returned “No such file or directory”. Checking the authorized host showed the actual device. `python3 repos/gems/experiments/blink/configure.py --desktop` following a browser configuration encountered `FileExistsError: [Errno 17] File exists` at components/omnibox. Preserving the browser inputs with `--browser --desktop` restored the graph. I added a check for the existing private browser overlay and will retest the transition.

### What I learned

- Some upstream directories are symlinks in a small graph and real directories with individually linked children in a graph with browser inputs. Changing targets cannot undo that split by creating a new symlink over the directory.

### What was tricky to build

- GENODE-061 applied extra PA changes to an already patched header. An ordered desktop patch series must start at the immutable input on every configure. An empty desktop series still needs to restore the original Gin file on a control build.

### What warrants a second pair of eyes

- Review the selection of the GN profile and regeneration of individual files on a switch from browser to desktop or the reverse.

### What should be done in the future

- Verify the final program against its matching generated PAKs and a new Studio bundle. Compare the desktop and retained targets before advancing the main fork.

### Code review instructions

- Read `scripts/01-distributed.sh` and `02-limits.py`. They only change the scheduling of this lab run. Inspect the fork’s `repos/gems/experiments/blink/configure.py` for the actual engine changes.

### Technical details

- Session g63-engine2 runs `bash "$s/01-distributed.sh" "$src" 28` after configuration. The 28 dispatch slots fit the tested four groups of eight SSH leases on a 32-core host. The local preprocessing limit is five. Chromium, Blink and its V8 engine compile from the prepared Chromium sources. The SDK, OS libraries, host tools and prior deployment inputs come from the existing source depot.

## Step 2: Promote the renderer and check both compilers

I moved the selected settings into the Blink build and made the optimized desktop the default. The generated Studio script and both resource packs now derive their lengths from the build. A developer can change the UI without finding an old byte count in a ticket.

I also split the build workload across the local machine and uu. This graph has two compilers. A matching Genode object tells us nothing about the Linux executables that generate snapshot data during the build.

### Prompt Context

**User prompt** — See [Step 1](#step-1-start-a-clean-desktop-build).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — `wesen/genode-sculpt` 522abc6c76727824e13778a3ac5fe88ba0794ce0

### What I did

- Integrated the GN patches, pack ROMs, external one-byte Studio source, executable layout check and stack policy. Built the Studio and desktop UI with offline pnpm and ran their checks.

### Why

- The earlier proof consumed a prebuilt executable, patched a private overlay and knew exact sizes from one build. Each of those assumptions could silently invalidate a later build.

### What worked

- Both UI checks passed. The extracted 341,251-byte script has SHA-256 `1504a15095724f0a6179bdcd498250bda9e305d28a4632e49f08d11ea00a515a`. The two 7,752-byte Linux ICU objects from `03-host.sh check` both hashed to `0f3015b285028567e13b358cb2ba6e23c8a585fb695730837b78ee2bf487ba9c`. The target compiler probe passed too.

### What didn't work

- `python3 repos/gems/experiments/blink/configure.py --desktop` after the browser configuration raised `FileExistsError` on `components/omnibox`. I retained the existing browser overlay on reconfiguration. The first `git diff --cached --check` flagged a blank line at the end of `desktop.ld.patch`. I expanded the hunk context. The host graph edit then hit `01-distributed.sh: line 20: unexpected EOF while looking for matching \`'` before launching Ninja. I removed the stray quote and reran `bash -n`.

### What I learned

- The initial host compile used five local jobs. The new graph preserved 1,382 host objects with their original commands. The remote rule is eligible for 3,202 C++ outputs across the full graph.

### What was tricky to build

- I stopped the first writer at 9,732 of 21,193 steps and verified that the next Ninja invocation requested the remaining 11,461. The new script changes commands only for unfinished host objects.

### What warrants a second pair of eyes

- Review the ELF checks around relocations and fixed tables. Check that mappings for read-only ROMs outlive all V8 references to those bytes.

### What should be done in the future

- Verify the actual linked binary, switch profiles in both directions and run a real desktop workload. Remove the temporary Linux toolchain on uu after the last compile.

### Code review instructions

- Read `git show 522abc6` in the Genode worktree, particularly `blink/link`, `blink/verify-layout.py`, `blink/configure.py` and `workspace/studio/build.mjs`. See the ticket scripts 01 through 03 for optional distcc steps.

### Technical details

- The worktree uses the prepared checkout's immutable package inputs. The private GN overlay and all generated objects live under `build/`. The optional distributed harness stays in this ticket. The fork builds with ordinary Ninja.

## Step 3: Stage the new Fleet packages and replay the reference guest

I separated the installation of service assets from the build of the standalone V8 service. This let the fork assemble a new desktop while using the existing service binary. I compiled the native window manager from this branch and built the UI and worker libraries from separate private copies of the same depot archive. No code in the fork imports a research script.

The first test of the workload ran against the previous retained disk. I could therefore check the pixel comparison independently of the new link. The image did not change. The memory sample did.

### Prompt Context

**User prompt** — See [Step 1](#step-1-start-a-clean-desktop-build).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — `wesen/genode-sculpt` a946ff730d38463562d72d54c847cb728d33ec36

### What I did

- Added `tool/stage-fleet`, split `js_services/stage` out of the build, and taught the graph to select `ui_libc.lib.so` for views. The package includes the two versions of the Studio document for their respective consumers. Recorded the exact inputs and probe in scripts 04–07.

### Why

- Copying the whole lab depot would pull in other experiments and stale build directories. `04-bootstrap.sh` imports only the required service inputs, boot material, UART source and the example Sketch binary used in dependency checks. The engine build remains in its own output tree.

### What worked

- Both staging modes passed `05-packages.sh`. The static manager graph routed the two child types to distinct libraries. Only the UI library exports `Genode::Ui_heap` methods. The reference run’s edit and expansion had zero RGB differences from the corresponding archived frames.

### What didn't work

- `cp` reported a missing `sketch/local.hash` so the bootstrap now checks for this optional side file and hashes every imported binary directly. `tool/depot/dependencies lab/pkg/x86_64/notes/local` initially reported missing `lab/src/blink_window/local`. The bootstrap now provides its source. `stage.py` caught an extra opening brace at line 67 in an early version. Editing the libc shell script while a test was executing it also left the old reader with an unmatched quote. I verified the finished script with `bash -n` and restarted staging after the builds exited.

### What I learned

- The old disk’s first edit charged 20,987,904 bytes and 172 caps in this execution. Its earlier saved executions reported 19.027 and 18.820 MiB. The expansion and restore both charged 20,262,912 bytes this time. The same image can render identical pixels with a different RAM charge.

### What was tricky to build

- The libc cache used the output of `sha256sum` including the path. The relative and absolute script paths created two build directories with identical inputs. I changed the key to use only content hashes, then compared both products using both spellings.

### What warrants a second pair of eyes

- Review the UI specialization in `ui_heap.py`. It relies on the existing non-forking service contract and on whole, read-only font files with exactly the checked immutable VFS subtree. The shell and manager keep their existing library routes.

### What should be done in the future

- Pack and verify a fresh base-hw disk after the engine link passes. The packaging preflight uses the earlier window binary only as a file input, and must never be used for the new desktop measurements.

### Code review instructions

- Read `git show a946ff7`. Compare the stages with `bash scripts/05-packages.sh` and `bash scripts/05-packages.sh documents` from the checkout using the ticket’s absolute script paths. `sources/reference.json` contains the guest reports and image hashes.

### Technical details

- The reference uses two virtual CPUs, a 12,288 MiB demand-backed guest and a temporary qcow2 overlay. A smoke run takes four samples. A growth run adds two list lengths and three update checkpoints. Measurements use the same 12-second settling interval as GENODE-061.

## Step 4: Check package freshness, profile selection and UI behavior

A rehearsal of the whole image build caught a gap in the existing disk audit. The old executable listed nss3.lib.so, while the new package had dropped NSS. The audit permitted that library name for a Blink executable, so it accepted this deliberate mix. I made the new Fleet stage check the renderer first, tightened the disk check and repeated the failure against the very same preview disk.

There was also an avoidable dependency on copied programs from an older worktree. The fork now builds its serial provider, the SQLite records service and the native window manager from source. I moved the entire preflight depot out of the way and populated a new lab directory with only the unchanged standalone service, its ICU data and source/API links.

### Prompt Context

**User prompt** — See [Step 1](#step-1-start-a-clean-desktop-build).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — `wesen/genode-sculpt` 7616f2d4ccaa2b4a39000aa5bb06b7da9e51610c, pushed on `genode-063-desktop`

### What I did

- Added `fleet/build-serial` using the existing `pc_uart` sources and the UART1 policy from GENODE-028. The service build now accepts the Fleet composition and stages the existing JS engine. Added a short build guide next to the Fleet code.

### Why

- Tests of a clean stage must cover the host toolchain, the active GN policy, the program actually selected by the depot, and the package after it has been copied to a disk.

### What worked

- Fresh desktop, stock, browser and desktop again produced the expected profile selections. The final two source hashes agreed with the initially generated desktop. The controlled script edit added 31 bytes. Only `studio.js` and `notes.config` changed in Fleet. Replacing the final byte stream with a zero-padded one produced `invalid one-byte Studio bundle`. Restaging restored all initial hashes.

### What didn't work

- `tool/check-sculpt-image` initially passed the preview image. After the change the exact diagnostic starts with `Unexpected blink_window dependencies` and includes `nss3.lib.so`. Running `node test.mjs` on the Fleet menu expected `/focus: 9/` and received `focus: 0`. That fixture needs the standalone Desktop build with Sketch. Fleet uses a manager-supplied catalog. A separate `browserType.launch: Target page, context or browser has been closed` reproduced with the long temporary profile path. Switching only the temporary path in the launch probe worked.

### What I learned

- The reference guest served the first Tasks mutation, started six actual UI clients and seven workers and kept the task across two changes of shell. The last window is the separate Desktop Notes document. Four checkpoints let us compare the forthcoming image under the same workloads.

### What was tricky to build

- Both UI variants build into the shell output directory. Run standalone tests before the final Fleet stage. `10-ui.sh` now uses its own short temporary home and profile tree. Both TypeScript checks, the legacy workspace and desktop tests, and all 37 Fleet host tests passed.

### What warrants a second pair of eyes

- The mixed workload deliberately avoids credentials and models. Its worker test checks the visible task count and client roster. It cannot establish anything about external provider connectivity or durability across reboot.

### What should be done in the future

- Check the real linker output and both production package modes. Repeat the guest tests on an image produced without any of the preflight application files.

### Code review instructions

- Read the fork's `tool/stage-fleet` and the exact loader assumptions in `blink/verify-layout.py`. The ticket's `08-edit.py` measures the effects of a changed UI. `09-profiles.sh` runs the configure matrix separately from the active Ninja writer. `11-desktop.py` uses the real catalog and shell.

### Technical details

- `12-fresh.sh` operates only in the integration worktree. The unchanged worker has SHA-256 `e92051a6ad98a6b427fb7548149b4e3180af399d3fa354fcba95caf210191ee7`. The packaged worker ICU input has SHA-256 `7bf96c193befbf23514401f8f6568076450ade52dd1595b85e4dfcf3de5f6fb9`. The final link and production pack sequence is `13-link.sh`.

## Step 5: Boot a source-built Blink and identify the older worker

The first linked Blink client passed the ELF checks. Booting a clean image exposed two dependencies that a working depot had concealed. The first was the native drawing component. The second was more expensive. The worker executable in the original prepared depot came from an earlier build than the worker in the GENODE-061 disk. I retained the first measurements as a separate comparison and started a new standalone V8 build.

I also removed the unconditional diagnostic mmap wrappers from the desktop link. They used a mutex and a live mapping table even when the heap sampler was absent. The allocation code in the pool and the code range is independent of those switches.

### Prompt Context

**User prompt** — See [Step 1](#step-1-start-a-clean-desktop-build).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — `wesen/genode-sculpt` 6dcddce51da53b2b6c2f6cfd5b71b2f16418c466

### What I did

- Finished the 21,193-action Blink build. The thin document archive referenced 696,182 symbols. Linked the window, staged both document modes and audited all 25 deployed ELF files. The disk verifier then checked 26 binary file hashes against the staging tree.

### Why

- One measurement must include a worker and its graphical child. A UI that looks correct can coexist with a worker that has lost a memory optimization. A benchmark that only totals application memory could misattribute that change to the renderer.

### What worked

- The first edited window used 19.012 MiB, then 19.016 MiB in the repeat. All available RGB comparisons passed, including the final frame after the hundredth toggle. The six real UI children used 128.176 MiB in Tiles. The worker total in this run was 117.770 MiB compared with 40.141 MiB in the previous disk.

### What didn't work

- `tool/depot/dependencies lab/pkg/x86_64/sketch/local` identified `lab/bin/x86_64/sketch/local` as missing. I initially believed Sketch was limited to the earlier standalone profile. Skipping its stage let the image builder reach the same error. `repos/gems/sculpt/option/atlas_wm` explicitly starts the pad child. I corrected the common shell stage to build it from source. An initial queue also waited on its own session because tmux accepted a prefix match. I renamed the waiting session and used exact targets on subsequent runs.

### What I learned

- The guest reported 17,248 KiB for the first worker, compared with 5,892 KiB in the reference. `18-worker.sh` compared the on-disk ELFs. In the original depot binary the unwind tables were in a writable load interval. Only the retained build carried the ICU mapping diagnostics. The worker source now uses a read-only shared mapping of the ROM.

### What was tricky to build

- Removing the tracer requires checking the final link map. The existence of `mapping_probe.h` in the source tree is not evidence that the current program wraps mmap. The 135,369,904-byte executable had no such wrapper in its map.

### What warrants a second pair of eyes

- Review the initial logs and the later corrected runs separately. The earlier guest consumed more worker RAM. No controlled trial isolated the allocator changes from the other worker binary differences.

### What should be done in the future

- Move the common unwind layout into the fork, build the dedicated V8 monolith from source and rerun the full application tests. Keep the private scripts for reproducing the older inputs separate from the final build guide.

### Code review instructions

- Inspect `git show 6dcddce`, the [worker comparison](../sources/worker-comparison.txt) and the first source-build checkpoint data. The finished production recipe follows the worker correction.

### Technical details

- The original disk hash starts with `bf601c21`. It reached a stable service state after the same Sculpt preparation warnings about unsupported file descriptor operations as the earlier reference. Both logs contained 17 lines with `Error: unknown fd` in the prepare shell. I did not change this upstream issue.

## Step 6: Build the standalone worker and check both binaries before staging

I traced the worker regression back to the executable in the prepared depot. Its writable segment was larger and it lacked the strings for the current shared ICU path. I removed that binary as an input to the release by building V8 and linking js_service from source. A check at staging now catches the earlier executable even when its path and package name look right.

The first edit on the rebuilt disk charged 6,033,408 bytes to the worker again. That is consistent with the retained reference. The new executable has its own hash. Matching behavior and a matching layout provide more useful evidence here than expecting two different builds to have identical digests.

### Prompt Context

**User prompt** — See [Step 1](#step-1-start-a-clean-desktop-build).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — `wesen/genode-sculpt` `b80d4f7` — Share the read-only unwind layout and reject stale V8 workers before staging

### What I did

- Compared the two workers with `scripts/18-worker.sh`. Built the standalone monolith with `scripts/17-v8.sh`, relinked the UI with the common script and ran `scripts/19-release.sh /home/manuel/code/wesen/slop-computer`. Saved both sets of on-disk evidence under `sources/initial` and `sources`.

### Why

- Pixel checks had already passed on the first build. Only an independent observation of the worker made the stale binary visible.

### What worked

- The standalone build completed all 2,115 actions. The Blink link still produced `93cdf312…`. The worker now uses `79e805ef…`, with `.eh_frame` and `.gcc_except_table` in the read-only interval. The staging and on-disk checks passed. I removed the 42 MiB host compiler bundle on uu after the build.

### What didn't work

- The old worker fails the new verifier with `.eh_frame must reside entirely in ROM`. The old executable's writable load size was `0x12e644`. The current one is `0x05e644`.

### What I learned

- Only 832 KiB of writable segment length separates those binaries. The 11,356 KiB difference in first-edit charges also involves runtime behavior. The shared mapping of ICU data is a plausible large contributor. A one-variable experiment would be needed for a quantitative attribution.

### What was tricky to build

- Both links need common unwind placement. Keeping a single copy of that patch required applying the Blink-only section changes second. I compared the composed linker scripts and relinked the full UI to check the result.

### What warrants a second pair of eyes

- The verifier can reject the old layout. It cannot prove that a future worker maps ICU correctly. The guest measurement remains part of acceptance.

### What should be done in the future

- Keep the worker and UI measurements side by side on subsequent builds. Exercise a separate ICU-only comparison if the worker grows again.

### Code review instructions

- Review `repos/gems/experiments/ro-unwind.ld.patch`, `verify-layout.py`, `js_services/build`, `blink/link` and `tool/stage-fleet` together. Compare `sources/worker-comparison.txt` against `sources/build.txt`.

### Technical details

- Disk SHA-256 `82df364974836d48d3857e0964cd8c7bbefc30ed765a06683b6e4bbdff53f7d3`. The 26-entry deployment manifest passed `sha256sum -c`. The running guest reached generation 200. I reserved final acceptance for the independent repeat and mixed workload.

## Step 7: Restore the initial ROM budget across storage selection

The first release guest was functionally correct. Reading its serial trace before declaring it final revealed a recurring resource warning that the reference disk did not emit. The service was depot_rom, which supplies files to many consumers, so its costs are outside the Tasks PD.

The first fix was insufficient. I confirmed 192M in the boot module and still saw 37, 47 and 46 RAM requests during the three runs. The storage selection path rewrote the running option. The second fix changed the reset to read the initial RAM values from the immutable model. The next guest had no ROM request through the first edit.

### Prompt Context

**User prompt** — See [Step 1](#step-1-start-a-clean-desktop-build).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — `wesen/genode-sculpt` `f74d0f7` — Restore the configured ROM budgets at storage selection and size Fleet for its deployed files

### What I did

- Started with `repos/base-hw/src/core/platform_pd.cc`, followed the managed child through `repos/gems/run/sculpt.run`, then inspected `sculpt_manager/main.cc` and `deploy.h`. Recorded the three original reports in `sources/default-quota/` and the intermediate experiment in `sources/option-only/`.

### Why

- A request for 135,374,000 bytes appeared just before the PD RAM warning. The desktop executable occupied 135,369,904 bytes. The warning was in the shared provider, so changing the application allocator would have addressed the wrong account.

### What worked

- `tool/hid` read 24M from a temporary copy, set 192M and read that value back. Checking `build/hw/var/run/sculpt_image.boot_modules.o` found the updated child. The release disk and both controls passed a byte-for-byte comparison of the 26-item manifest.

### What didn't work

- With only the image option changed, base-hw still printed `No more ram available in PD session of init -> runtime -> depot_rom to resolve page-faults.` The earlier `Deploy::reset` overwrote the boot model's choice with a literal 24 MiB.

### What I learned

- The upper bound of the observed request sums is 167.0734 MiB. I rounded 24 + 167.0734 upward to 192 MiB. There may be retries in this sum. It sizes an experiment. It cannot estimate the live memory of the cache.

### What was tricky to build

- Resetting with the running option would keep earlier upgrades. Reading `/model/orig/option/sculpt` restores the scenario's original static and dynamic ROM quotas while preserving the existing version bumps. The default option itself is unchanged.

### What warrants a second pair of eyes

- Check other storage target changes and smaller machines. Only Fleet sets the new ingredient. The reset logic is common to other profiles, where the original model supplies their expected budgets.

### What should be done in the future

- Compare startup timing independently. A warning is printed at most once per PD, so a count of one cannot reveal the number or cost of flushes.

### Code review instructions

- Review `repos/gems/sculpt/fleet-pc.sculpt`, `repos/gems/run/sculpt.run` and `repos/gems/src/app/sculpt_manager/deploy.h` with `scripts/21-quota.sh`, `22-acceptance.py` and `23-reset-trial.sh`. The manager build ran via `tool/pack-sculpt-image fleet hw` with the same staged assets.

### Technical details

- Release disk SHA-256 `c1a09d00e7ce4a288be422c63e00056cf7babe47efecdabff7672be3dd633cb9`. The 192 MiB assignment adds 168 MiB to the initial shared quota for Fleet. The existing managed ceiling remains 2 GiB.

## Step 8: Verify a fresh desktop, fast-forward the fork and reclaim the build space

I ran the same applications with the corrected shared provider budget. All three guests reached their last checkpoints without additional depot_rom RAM requests, failed filesystem upgrades or the PD warning. The image was then exercised from the main source checkout as a fourth independent guest.

The Tasks window grew by 15.520 MiB and 123 used capabilities while toggling a single row 100 times. The result is worth preserving alongside the successful startup reduction. At the two endpoints the list length, content and the rendered RGB triples matched. These checkpoints do not establish whether the retained pages would be reused.

### Prompt Context

**User prompt** — See [Step 1](#step-1-start-a-clean-desktop-build).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — `wesen/genode-sculpt` `f74d0f7` on `sculpt-source`, pinned by lab `396da0f`

### What I did

- Used `scripts/15-guests.sh` and `22-acceptance.py` for the release comparison. Checked the actual PNGs and tested the retained image with `python3 -B "$s/06-trial.py" retained --quick` from the merged source checkout. Wrote the report and checked the paths before publication.

### Why

- The desktop is useful only if it runs from the primary checkout without the research worktree. Both the package hashes and the child state need to agree.

### What worked

- The first edits measured 19.016 and 20.004 MiB, plus 5.754 MiB for the worker. All reference comparisons passed. Tiles used 124.809 MiB in six views and 40.141 MiB in seven services. Super+W switched twice without losing the task. `docmgr doctor` passed.

### What didn't work

- The 100-row UI reached 44.109 MiB before toggles and 59.629 MiB after. Each final boot retained 17 unknown-fd reports from preparation. `readelf -Ws` confirmed weak undefined allocation hooks. Failed munmap lookups and nested signal warnings remain visible in `sources/startup.json`.

### What I learned

- Deferring the ROM provider's upgrades introduced avoidable requests. Restoring the configured quota eliminated those requests in all three samples. That observation says nothing quantitative about elapsed time or host RSS.

### What was tricky to build

- The original stock option, intermediate 192M option and corrected reset needed separate directories. The common artifact manifest makes it possible to see that the same staged binaries participated in all three trials.

### What warrants a second pair of eyes

- Mixed results exclude Sketch, shell, manager and other system PDs. The monitor rounds the sum and the live sample can move. Neither a child total nor a parent quota is a physical memory measurement for the machine.

### What should be done in the future

- Study retained memory after repeated edits and idle intervals. Consider smaller-host tests of the initial ROM assignment before extending it to other profiles.

### Code review instructions

- Compare `sources/default-quota`, `sources/option-only`, `sources/startup.json` and `sources/retained.json`. The report links to exact source objects in the fork. Recheck the pin with `git ls-tree HEAD genode`.

### Technical details

- Cleanup via `scripts/24-clean.sh` removed 9.38 GiB of allocated files by du. Free space rose from 131 to 141 GiB. The pre-label image and its boot tree matched the copied outputs byte for byte. I removed the isolated g63 worktree, those copies, four superseded disks, temporary worker and test profile. `sources/local/desktop.img` remains a 227 MiB allocated standalone raw image. It needs no backing file. The post-cleanup launcher check and evidence replay passed. Engine objects, application document builds and link maps need rebuilding for new images.

## Step 9: Publish the report and verify the source pins

The [vault article](https://github.com/go-go-golems/go-go-parc/blob/bc579cbc8d5508ec2b17b1f718e08c8929990c16/Research/2026/12/20/ARTICLE%20-%20GENODE-063%20-%20Building%20a%20low-memory%20Blink%20desktop%20on%20Genode.md) and its five embedded screenshots are on go-go-parc main. The article follows one Tasks operation through the source, the loader, the graphics path and the guest reports. It also records the failed worker and ROM experiments so that the successful boot is interpretable.

### Prompt Context

**User prompt** — See [Step 1](#step-1-start-a-clean-desktop-build).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — `wesen/2026-12-15--genode-falkon-sel4` `23e0ee4`, `go-go-golems/go-go-parc` `bc579cb`

### What I did

- Ran `python3 -B "$s/20-publication.py" --vault "$vault" --commit 23e0ee48ab536739891e7f6baf793555328d712a` from the merged Genode root. Checked the frontmatter, committed exactly six files and pushed vault main.

### Why

- Keep the report and its inputs synchronized. Pinned links allow readers to check the source and measurements even after the branches move.

### What worked

- The verification covered 50 distinct source paths, 39 local references and five embedded PNGs. The vault remote returned `bc579cbc8d5508ec2b17b1f718e08c8929990c16` for main.

### What didn't work

- The broader goal of a constant ten MiB per independent view remains open. The report does not claim that boot-time accounting establishes working-set size or that the final screen proves the absence of retained memory.

### What I learned

- Comparing child charges, program manifests, serial observations and decoded pixels identifies different changes. A screen capture alone failed to reveal the older worker.

### What was tricky to build

- The vault and research checkouts have different relative paths. The publishing script resolves every local reference in the committed research tree and copies images beside the article.

### What warrants a second pair of eyes

- Verify the boundaries of the 13-child total. The native Sketch window is outside Fleet and the indexer lacks a visible window.

### What should be done in the future

- Use the retained disk for comparison before changing the allocation policy again. Keep subsequent captures under a fresh run name.

### Code review instructions

- Start at the report's sections 10 and 11 for the controls and measurements. Section 12 and the ticket index have build and launch instructions.

### Technical details

- The measured source pin is `f74d0f7c9ca8861931f4d5f382216148bb1d1750`. The repository excludes build objects and bootable disks. The local raw disk is the launch target.
