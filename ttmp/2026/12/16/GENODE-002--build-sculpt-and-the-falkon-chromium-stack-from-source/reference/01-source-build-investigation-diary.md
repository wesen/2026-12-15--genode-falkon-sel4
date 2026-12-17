---
Title: Source build investigation diary
Ticket: GENODE-002
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Source build commands, evidence and recovery steps."
LastUpdated: 2026-12-16T10:30:50.883076442-05:00
WhatFor: ""
WhenToUse: ""
---

# Source build investigation diary

## Step 1: Separate the build from the installed browser

GENODE-001 showed that the packaged browser ran. Its binary depot would invalidate a source experiment. I kept it as a control and started a new worktree.

At 15:35 UTC the first thirteen non-Qt archives had completed and the Qt host source was extracting. These are intermediate results.

### Prompt Context

**User prompt (verbatim)**

> /goal build the entire thing from source, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill). at the end,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Compile the guest executables and libraries, including Chromium inside QtWebEngine.

**Inferred user intent** — Determine which parts of a working browser system we can reproduce from source.

**Commit (code)** — `c0cc72e` is the starting revision.

### What I did

- Ran `git worktree add -b sculpt-source ../source HEAD`. Linked only source, API, package and raw data trees from the existing depot. Saved `build/roots` and the missing binary list in `sources/`.

### Why

- A successful image build can silently reuse a published binary. Starting with separate empty bin directories excludes that path.

### What worked

- `xargs ./tool/depot/dependencies <build/roots` identified 113 unique required target paths for the two images.

### What didn't work

- The installed `moc -v` printed 6.6.2. Started `./tool/tool_chain_qt6 build MAKE_JOBS=5` for 6.8.3.

### What I learned

- Each source archive declares API dependencies separately. This lets us compile the system while preparing Qt.

### What was tricky to build

- Kept the dated local seL4 source recipe and the upstream base-hw version separate. The toolchain and build utilities are host inputs.

### What warrants a second pair of eyes

- Check both publishers and the versions in `sources/closure`. Audit raw package contents separately.

### What should be done in the future

- Compare finished archives against this list before launching either guest.

### Code review instructions

- Inspect `tool/depot/mk/build_bin_archive` for staging and cleanup rules. Review local logs `system-source.log` and `qt-host.log`.

### Technical details

- `grep -vE "/(qt6_|falkon_qt6)" build/closure | xargs ./tool/depot/build -k -j6 CROSS_DEV_PREFIX=/home/manuel/code/others/sculpt-lab/source/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-` selected 105 archives.

## Step 2: host configuration and archive retries

The Qt 6.8.3 configure step located a partially installed Clang package. The Clang-based translation parser is optional in this host build. Disabling its discovery let CMake generate the build and start compiling.

I also tested the recovery path in a disposable depot before trusting it with Chromium objects. The bootloader experiment proceeded separately.

### Prompt Context

**User prompt (verbatim)**

> (same as Step 1, continuing the source build)

**Assistant interpretation** — Continue the full source build and verify the intermediate output.

**Inferred user intent** — Make the experiment repeatable and document failed attempts.

**Commit (code)** — `9797219` in sculpt-source

### What I did

- Ran `cmake -S contrib/qt6-host-*/src/lib/qt6 -B build/tool/qt6.8.3/25.05 -DCMAKE_DISABLE_FIND_PACKAGE_WrapLibClang=ON` followed by `./tool/tool_chain_qt6 build MAKE_JOBS=5`.

### Why

- ClangTargets.cmake reported missing `/usr/lib/llvm-15/lib/libclangBasic.a`. The cross compiler is independent of this host feature.

### What worked

- The second configuration reached compilation. A direct make retry of the pipe plugin preserved a marker and reported zero COMPILE steps.

### What didn't work

- `vfs_pipe/2026-10-22` gave `Error: source-archive hash file missing`. Corrected to 2026-10-27. A loop with a combined option string compiled plugin.o twice. Passing `-o wiped_build_dir` as two arguments worked.

### What I learned

- `KEEP_BUILD_DIR=1` only controls cleanup. The initial wipe is a separate make prerequisite.

### What was tricky to build

- The first GRUB bootstrap got HTTP 502 from Savannah. It removed its temporary clone. Reinitialized gnulib and fetched the same commit from coreutils/gnulib. Bootstrap completed.

### What warrants a second pair of eyes

- Bender directly addresses the BIOS data area. GCC 13 diagnosed array bounds. I retained the warnings and demoted only that diagnostic in Morbo. Review them before testing physical machines.

### What should be done in the future

- Test the loader in QEMU. Validate Qt target output after the local GN installation appears.

### Code review instructions

- Check the arrays in `tool/build-sculpt-qt` and compare `tool/prepare-sculpt-boot` with `tool/boot/README` and GRUB's source script.

### Technical details

- `make -o wiped_build_dir -f tool/depot/mk/build_bin_archive vfs_pipe/2026-10-27 USER=cproc SPEC=x86_64 DEPOT_DIR="$PWD/build/probe" KEEP_BUILD_DIR=1 CROSS_DEV_PREFIX=/home/manuel/code/others/sculpt-lab/source/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-`. The probe used its own bin directory.

## Step 3: GRUB disk placement and serial checks

The two kernel archives now contain local builds. I tested the PC boot path independently while the desktop and host Qt continued. The BIOS test used a 32 MiB temporary disk containing a minimal ext2 filesystem. No guest operating system ran in this check.

The local loader printed SOURCE-GRUB-GPT3 on both TCG and KVM. This established that it read the intended filesystem and executed its configuration.

### Prompt Context

**User prompt (verbatim)**

> (same as Step 1, continuing the source build)

**Assistant interpretation** — Continue the full source build and verify the intermediate output.

**Inferred user intent** — Make the experiment repeatable and document failed attempts.

**Commit (code)** — `ee8fae1` in sculpt-source

### What I did

- Built GRUB for i386-pc. Created an ordinary GPT file using `sgdisk` and an 8 MiB FAT volume with `mformat`. Used `mke2fs -q -F -t ext2 -E offset=12582912 -d root probe.img 16384` for the test payload.

### Why

- The original port uses mounted loop devices to run grub-install. For a contiguous core image the two sector references are sufficient. Keeping this operation inside a file avoids privileged device access.

### What worked

- The 189 KiB core fit in the MiB-aligned BIOS partition. The generated Vera Mono font matched the distributed font at SHA-256 `01627dee20f310b878792fb119e53b9b9d67cd31e924ab444f2fcc3e46989b90`.

### What didn't work

- A 15-second serial-stdio probe timed out. On TCG with serial output redirected to a file GRUB reported `can't find command 'echo'`. Embedded the echo module and repeated on each accelerator.

### What I learned

- The configuration requires an explicit root. `(hd0,gpt3)/boot/grub` selects the partition populated by Genode.

### What was tricky to build

- Used the offsets in GRUB boot.h and diskboot.S. Verified that grub-mkimage set the sector count before moving the first continuation sector from 2 to 2049.

### What warrants a second pair of eyes

- The test covers the BIOS path. Both EFI builds must still finish. Firmware data and typefaces remain data inputs.

### What should be done in the future

- Check the final assembled images, including the Bender handoff and the real guest kernel.

### Code review instructions

- Review `tool/pack-sculpt-boot` and the optional image arguments in `tool/run/image/disk`. The assembly script halted on the still-incomplete manifest as expected.

### Technical details

- `qemu-system-x86_64 -machine q35,accel=kvm -cpu host -m 256 -nic none -display none -serial file:kvm.txt -monitor stdio -drive file=probe.img,format=raw,snapshot=on`. The test config directed terminal output to serial and echoed the marker.

## Step 4: system archive reconciliation and EFI verification

The first batch finished at approximately 16:32 UTC. Genode recorded 9,697 COMPILE lines and 105 distinct created paths. I checked output markers and dependency resolution independently.

I also booted a second copy of the loader test payload using 64-bit OVMF. Serial output contained the same SOURCE-GRUB-GPT3 marker.

### Prompt Context

**User prompt (verbatim)**

> (same as Step 1, continuing the source build)

**Assistant interpretation** — Continue the full source build and verify the intermediate output.

**Inferred user intent** — Make the experiment repeatable and document failed attempts.

**Commit (code)** — `ee8fae1` tested without further code changes

### What I did

- Compared `grep created system-source.log` results against the filesystem and reran `xargs ./tool/depot/dependencies <build/roots`.

### Why

- A successful parallel build with keep-going enabled needs a completeness check.

### What worked

- The two bin trees contained 105 .hash files. Only the eight expected cproc browser and Qt paths remained unresolved.

### What didn't work

- The first EFI launch request timed out at automatic review. Retrying the same offline disk test succeeded.

### What I learned

- The 576 KiB and 860 KiB EFI files fit the new FAT volume. The latter ran with the host's 4M OVMF code and a private variables file.

### What was tricky to build

- Used `mcopy -i efi.img@@2097152 ../disk/boot/grub2/grub2_64.efi ::efi/boot/bootx64.efi` before expanding the disk and recreating partition three.

### What warrants a second pair of eyes

- Booting the 64-bit firmware establishes nothing about the 32-bit loader. The older BIOS test also only exercised GRUB.

### What should be done in the future

- Finish the local Qt tools. Then check target Qt and Chromium compilation and image contents.

### Code review instructions

- Inspect the three serial files `build/boot/test/{marker,kvm,efi}.txt`. Each contains the same string from the payload.

### Technical details

- `du -sh depot/*/bin` reported 45 MiB for cproc and 103 MiB for genodelabs at this stage. A .hash file records depot ingredients and cannot substitute for hashing the payload bytes.

## Step 5: host tool completion and target linkage

The local installation reported moc 6.8.3 and GN 6.8.3.qtwebengine.qt.io. At 16:54:42 UTC the driver started Falkon. It reached QtWebEngine at 18:06:49 with 112 of 113 target archives built.

The executable cannot run until the matching libraries are present. At 18:09 Ninja reported step 2288 of 32085. I saw the Genode cross compiler producing Skia objects.

### Prompt Context

**User prompt (verbatim)**

> (same as Step 1, continuing the source build)

**Assistant interpretation** — Continue the full source build and verify the intermediate output.

**Inferred user intent** — Make the experiment repeatable and document failed attempts.

**Commit (code)** — `9797219` executed in sculpt-source, ticket update `c437c6c`

### What I did

- Launched `./tool/build-sculpt-qt 8` from tmux after `install/libexec/gn` appeared. Inspected Falkon's CMakeCache and dynamic section.

### Why

- The cross compiler and DT_NEEDED entries identify the target and runtime dependencies.

### What worked

- Falkon took 179 seconds to reach the next archive. Qt Base ran from 16:57:41 through 17:20:44. The Genode component, Declarative, Qt5Compat, SVG and WebChannel followed.

### What didn't work

- CMake warned about the missing Designer plugin dependency. Its configuration summary still enabled WebEngine Core, Widgets and Quick.

### What I learned

- `readelf -d` showed dependencies on libFalkonPrivate and libQt6WebEngineWidgets. The latter uses an ABI description at build time.

### What was tricky to build

- The CMake percentage includes unrelated targets. Chromium is a separate Ninja graph within that build.

### What warrants a second pair of eyes

- The QtWebEngine port sets GN target_os to freebsd. Verify the generated toolchain and platform changes.

### What should be done in the future

- Measure Ninja progress directly and inspect the final engine library.

### Code review instructions

- Read `depot/cproc/src/falkon_qt6/2026-10-27/used_apis` and `tool/depot/mk/build_bin_archive` alongside the target CMakeCache.

### Technical details

- `depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build/qt6/webengine/spec/x86_64/src/core/RelWithDebInfo/x86_64/args.gn` uses jumbo builds with a merge limit of eight. The Chromium VERSION file reports 122.0.6261.171.

## Step 6: Compile a native host for an HTML application

The research question changed from booting a browser to understanding which layers we could remove. I tried the smallest change that keeps a separate top-level window, keyboard focus and the existing view implementation.

The local host linked without Falkon. It still has 22 DT_NEEDED entries including Qt Quick and QML. That distinction matters when assessing the result.

### Prompt Context

**User prompt (verbatim)**

> ok, how would you do this in our repository / hacking / modifying all these components (you sohuld feel free to really hack and slash at anything you need to, this is purely prototype/research work, nothiing is sacred)

**Assistant interpretation** — Try an HTML app without application QML, keeping the browser source build available.

**Inferred user intent** — Identify the real porting work needed for an all-JS desktop.

**Commit (code)** — `9a4e7fa` in sculpt-source

### What I did

- Created `repos/gems/experiments/html_window` and `html-pc.sculpt`. The native host reads /index.html from a ROM supplied via VFS and calls QWebEngineView::setHtml. JS handles click, input and resize.

### Why

- The existing deployment already wires a Gui session to wm. Each native window can use that path while Chromium handles DOM events.

### What worked

- `repos/gems/experiments/html_window/build` produced a 24 KiB stripped executable. Node 24.18.0 accepted the inline script with --check.

### What didn't work

- Initially copying the binary alone left `lab/src/html_window/local` unresolved. Registered the experiment under lab and linked the cproc API tree. The only missing dependency is now the building QtWebEngine.

### What I learned

- Application code has no QML. The current Widgets implementation still links Quick and QML. Chromium uses a Qt Ozone backend and Qt supplies the Genode platform plugin.

### What was tricky to build

- Keep the shared src, raw and pkg symlinks immutable. The prototype uses its own publisher, separate deployment and a NIC routed to black_hole.

### What warrants a second pair of eyes

- The code has been compiled only. Test whether a keyboard event updates 41 to 42. Do not infer a total memory footprint from the executable size.

### What should be done in the future

- Boot beside the working baseline. Compare startup and quota demand with two views before attempting an independent Chromium embedder.

### Code review instructions

- Review the new component and package runtime against `repos/gems/sculpt/deploy/falkon_web_browser`. Follow Qt's `qgenodeplatformwindow.cpp` and Chromium integration in `src/core/ozone`.

### Technical details

- `readelf -d depot/lab/bin/x86_64/html_window/local/html_window` shows Qt6WebEngineWidgets and Qt6WebEngineCore with no libFalkonPrivate. The lab uses linked Git worktrees and depot source snapshots.

## Step 7: Pin the code and enable the prototype network

The project now has two private repositories under wesen. The project repository pins the source repository as genode. The working build remained in its original directory throughout the transfer.

I corrected an earlier inventory mistake after a deeper scan found nested Git histories for seL4, Qt Base, Declarative, Qt5Compat and QtWebEngine. The latter has 96 commits ending at 31acd03df2.

### Prompt Context

**User prompt (verbatim)**

> ok then create github repo, no need to fork on codeberg

> so what's the current HTML experiment at? and also you are totally allowed to use the network, this is super super sandboxed qemu sel4 and all, it's all just a prototype. You can write that down in the 2026-12-15--xxx AGENTS.md to remember

**Assistant interpretation** — Create private GitHub repositories and persist guest network authorization.

**Inferred user intent** — Support repeatable research without moving running builds.

**Commit (code)** — `00ea86b` and `4013596` in the project, `b7761b2` in genode-sculpt

### What I did

- Cloned the Codeberg release as a bare repository and imported `git bundle create build/checkouts/genode.bundle sculpt-26.10..sculpt-source`. Pushed both branches and the base tag. Added the genode submodule and AGENTS.md.

### Why

- GitHub's archived Genode mirror lacked sculpt-26.10. The original local checkout was shallow.

### What worked

- A fresh `git clone --recurse-submodules git@github.com:wesen/2026-12-15--genode-falkon-sel4.git` checked out 9a4e7fa with 15,876 reachable commits. Then I pushed the network route and advanced the pin.

### What didn't work

- A shallow path search missed real Git histories under the depot. The deeper inventory is local-only and ignored by Git.

### What I learned

- The root project needs a stable remote for each source commit it pins. It does not need a copy of each downloaded port.

### What was tricky to build

- A separate html-control worktree linked to the earlier packaged engine while the source depot continued building Chromium. I used the newly built disk loaders and local app in this control.

### What warrants a second pair of eyes

- Do not count the control as a source-engine pass. The user explicitly approved ordinary guest networking. The deployment now routes NIC to network.

### What should be done in the future

- Test keyboard input, capture the window and repeat the browser tests with the source engine.

### Code review instructions

- Compare `repos/gems/sculpt/deploy/html_window` at 9a4e7fa and b7761b2. The only change is the NIC route.

### Technical details

- The control ran `make -C build/x86_64 run/sculpt_image KERNEL=sel4 BOARD=pc SCULPT=html DEPOT=tar LOG=core` with the source boot directory, the 1024 MiB disk option and the pinned cross prefix. KVM reported enabled and seL4 reached user space.

## Step 8: Verify the HTML host against the packaged engine

The first working native HTML window came from the base-hw control guest. It used the host we compiled and the earlier CPROC QtWebEngine. The source Chromium build was still running.

![HTML app showing 41 on base-hw](../sources/screenshots/01-html-hw-packaged-41.png)

![The same window after pressing Enter](../sources/screenshots/02-html-hw-packaged-42.png)

The seL4 control reached the desktop but stopped making disk progress before the application appeared.

![Sculpt reporting the disk filesystem in red](../sources/screenshots/03-html-sel4-packaged-filesystem.png)

### Prompt Context

**User prompt (verbatim)**

> do you have a screenshot of the HTML app open?

> ok once you have the shots, open them with `open` so I can see them

> is this with our own built qtwebengine?

**Assistant interpretation** — Show the real UI and distinguish the package control from the source engine.

**Inferred user intent** — Verify DOM event handling before the larger build finishes.

**Commit (code)** — `b7761b2` in the Genode repository

### What I did

- Booted both control images with q35, KVM, two vCPUs, 6144 MiB, E1000 and snapshot storage. Pressed F12 and used QEMU screendump. Ran `open` on both base-hw PNGs.

### Why

- The app had linked against ABI stubs. Only the guest run could establish that the view worked with the runtime libraries.

### What worked

- The 640 by 480 viewport reported Ready. `sendkey ret` changed the counter from 41 to 42 and the status to Input received. Both PNGs are 1024 by 768.

### What didn't work

- seL4 reported a 4-cap request from ahci-0.3.fs. Three monitor checks showed the same 217437184 bytes read. The component view marked the filesystem red.

### What I learned

- The control separates host code and JS event delivery from the Chromium rebuild. The base-hw observation cannot validate seL4.

### What was tricky to build

- The filesystem component is generated by the Sculpt manager. Changing a package's top-level quota does not alter this generated child.

### What warrants a second pair of eyes

- Review whether a cap change addresses the problem. The original seL4 run had 15 filesystem mapping cache warnings.

### What should be done in the future

- Test exactly the requested four additional caps. Repeat with the locally built engine.

### Code review instructions

- Inspect `repos/gems/src/app/sculpt_manager/runtime/file_system.cc` and the HTML deployment. Compare the paired captures.

### Technical details

- The host source reads a ROM file through the VFS. The guest received 10.0.2.15 from QEMU. The HTML file made no network requests.

## Step 9: Isolate pending capability requests in two services

The failed control stopped after the storage server asked for four capabilities. I tried two different initial quotas, rebuilding the manager as an explicit scenario component in the detached html-control worktree. Both tests used the packaged browser engine.

The fixed changes moved the failure. I then traced how the manager handles resource requests and found two independent conditions.

### Prompt Context

**User prompt (verbatim)**

> read what? what are the 341 MB of?

**Assistant interpretation** — Identify the measurement and make clear which evidence supports each claim.

**Inferred user intent** — Resolve the seL4 loading problem without confusing I/O, file size and RAM.

**Commit (code)** — Experimental changes in html-control based on `b7761b2`.

### What I did

- Queried `info blockstats` through QEMU. Rebuilt with `build: app/pc_discover app/sculpt_manager`. Tested Cap_quota values 404 and 588 in runtime/file_system.cc.

### Why

- At 400 the filesystem requested four more. At 404 it emitted 46 mapping warnings and requested another four. I tried 404 plus 46 times four as a stress test. The warnings do not represent measured individual allocations.

### What worked

- The 404 run passed the earlier stall and reached DHCP in the HTML process. QEMU's cumulative rd_bytes advanced through 221631488, 246801408, 341193728, 381051904 and 470066176.

### What didn't work

- At 470066176 it stopped and the request remained. The 588 run stopped earlier. Changing the starting quota alone failed to make loading reliable.

### What I learned

- The 341 MB figure includes all disk traffic since boot. The packaged WebEngine core file separately measures 237620128 bytes and the observed depot allocation request was 237624224.

### What was tricky to build

- The filesystem is generated by storage.cc. The normal managed-children policy edits deployment or option nodes. Those paths do not describe this generated filesystem.

### What warrants a second pair of eyes

- Experimental code retains the explicit request on the selected partition and regenerates its child quota. I limited growth to one extra original budget for this test. A separate run stalled at a depot_rom cap_quota request before any filesystem request.

### What should be done in the future

- Test both together. Set max_caps to 464 for depot_rom as a trial ceiling from its existing 200 plus one four-cap increment per 66 browser ROM declarations.

### Code review instructions

- Trace Runtime_state::Budget::wanted, Deploy::manage_resource_requests and Main::_handle_runtime_state. Compare the selected partition with the name in the runtime report.

### Technical details

- See local logs html-se404.log, html-se588.log, html-adapt.log and html-managed.log. The disk byte counter does not attribute reads to files.

## Step 10: Exercise the selected filesystem on seL4

The manager granted 416 and 456 total capabilities to ahci-0.3.fs. The same host that had run on base-hw painted a 640 by 480 document on seL4. The boot chain used the locally compiled loaders. This control still used the earlier packaged QtWebEngine.

![seL4 HTML host before input](../sources/screenshots/04-html-sel4-packaged-41.png)

![seL4 HTML host after input](../sources/screenshots/05-html-sel4-packaged-42.png)

### Prompt Context

**User prompt (verbatim)**

> this is like, raw sel4 now? what's different?

**Assistant interpretation** — Explain what changed between kernels, and verify input on seL4.

**Inferred user intent** — Separate the kernel, desktop and application dependencies.

**Commit (code)** — `06ebda6` on sculpt-source

### What I did

- Built the modified manager and deployed the revised depot_rom management option. Logged the quota transitions. Ran `sendkey f12` followed later by `sendkey ret` and captured the guest framebuffer.

### Why

- The exact owner of a configuration value determines which code can change it.

### What worked

- The manager raised the filesystem quota in place. The guest rendered 41 and Ready. Enter produced 42 and Input received. I invoked open for both PNGs.

### What didn't work

- The seL4 log still contains mapping flush and selector warnings. A working window does not establish adequate performance.

### What I learned

- The seL4 kernel is running under KVM. Genode supplies the services, Sculpt supplies the desktop and the application uses QtWebEngine. The HTML host makes no direct seL4 calls.

### What was tricky to build

- A fixed quota failed reproducibly in several tests at different points. Runtime request processing uses the actual requested total.

### What warrants a second pair of eyes

- Only the selected filesystem is handled. The 800-cap upper bound is an experimental ceiling. Base-hw and seL4 must both be tested again with the source engine.

### What should be done in the future

- Build both source images and compare their packaged engine bytes to the locally compiled output.

### Code review instructions

- Read `repos/gems/src/app/sculpt_manager/main.cc` and `model/partition.h`, then follow storage.cc into runtime/file_system.cc. The two scenario files select this manager explicitly.

### Technical details

- Test image `html-managed.img`. The serial log records the application IP as 10.0.1.2. The DHCP uplink for Sculpt used 10.0.2.15.

## Step 11: Complete Chromium and audit all four disks

The first QtWebEngine build reached 32085/32085. The archive marker was written at 06:03:35 UTC on December 17, 11 h 56 min 46 s after launch. The output core measured 237819912 bytes. Both profiles include these bytes on both kernels.

The base-hw browser loaded both HTTPS test sites and completed the JavaScript fixture. The screenshots record the first source-engine browser run.

![Genode.org on base-hw](../sources/screenshots/06-source-hw-genode.png)

![Wikipedia on base-hw](../sources/screenshots/07-source-hw-wikipedia.png)

![DOM fixture ready](../sources/screenshots/08-source-hw-dom-before.png)

![DOM fixture result](../sources/screenshots/09-source-hw-dom-42.png)

### Prompt Context

**User prompt (verbatim)**

> is this with our own built qtwebengine?

**Assistant interpretation** — Prove which implementation actually reached the image.

**Inferred user intent** — Avoid confusing a source-built host or a package version with a locally compiled browser engine.

**Commit (code)** — `5ed3453` in genode-sculpt

### What I did

- Ran `./tool/build-sculpt-source`, direct `./tool/check-sculpt-image ../source-sel4.img` and its hw equivalent, then `./tool/build-sculpt-source build html` with integrated readback.

### Why

- The packaged and rebuilt archive versions are identical. Their byte hashes differ.

### What worked

- The source-only build resolved 113 paths and hashed 272 files. Both Falkon disks matched 176 binary files, both HTML disks matched 174. The two manifests in each pair compared equal. Bender matched the locally generated binary.

### What didn't work

- The old HTML control produced 169 mismatches in the negative check. The new browser shows missing Wikipedia glyphs and logs warnings about profile directories, memory mappings and symbols.

### What I learned

- The locally built library SHA-256 starts 4979cc94 versus 9eba9966 for the earlier package. The target .build directory retained about 37 GiB.

### What was tricky to build

- The manifest covers binary files under the disk depot. The boot ELF, raw data and package files are different categories of input.

### What warrants a second pair of eyes

- `readelf -Ws` classified ZSTD_trace_decompress_begin/end, __gcov_flush and OPENSSL_memory hooks as undefined weak symbols. Observed page loads continued.

### What should be done in the future

- Complete the other guest and HTML host checks.

### Code review instructions

- Review `tool/check-sculpt-image`, the four manifests in sources and `src-fixture.log`. The request for / returned 200, the optional favicon returned 404.

### Technical details

- GN started under the QtWebEngine build at 18:06 UTC. The 37 GiB figure is the retained build directory after packaging, not a peak-disk measurement.

## Step 12: Exercise the source-built browser on both kernels

Both Falkon snapshots reached genode.org and www.wikipedia.org. The controlled page changed only after a guest input event. A separate HTML window trial on seL4 required a second boot.

![Genode on seL4](../sources/screenshots/12-source-sel4-genode.png)

![Wikipedia on seL4](../sources/screenshots/13-source-sel4-wikipedia.png)

![Awaiting input](../sources/screenshots/14-source-sel4-dom-before.png)

![After Enter](../sources/screenshots/15-source-sel4-dom-42.png)

### Prompt Context

**User prompt (verbatim)**

> /goal build the entire thing from source, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill). at the end,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

> ok no ned to open screenshots anymore unless asked

**Assistant interpretation** — Keep the visual evidence in the repository without opening a desktop viewer.

**Inferred user intent** — Demonstrate which code actually runs and which browser functions work.

**Commit (code)** — Genode `5ed3453`, evidence in this commit.

### What I did

- Booted each source profile under KVM with user networking and disk snapshots. Sent F12 and Ctrl+L through HMP. Served the GENODE-001 fixture on loopback port 8181 and recorded both successful GETs.

### Why

- A remote document checks connectivity. The known page additionally tests keyboard focus, asynchronous JS and painting.

### What worked

- The result was 42 on each kernel. The base-hw standalone host matched the packaged engine pixel for pixel in states 41 and 42.

### What didn't work

- Wikipedia showed missing glyphs. The first standalone seL4 run stayed at 440849408 bytes read and 7014 read operations across three observations. I started an independent snapshot and stopped the stalled one.

### What I learned

- The URL, title and page pixels updated separately. A title test alone would have passed over a blank window.

### What was tricky to build

- I paced the seL4 key sequence with 1.6 seconds between keys to allow the address bar to process input. I checked the actual field before interpreting the result.

### What warrants a second pair of eyes

- Check the font coverage and serial warnings for VFS, profile storage and mapping cache pressure.

### What should be done in the future

- Compare the retry's disk counters and capture the standalone window separately.

### Code review instructions

- Compare frames 06–09 with 12–15. Use `compare -metric AE` on 01 versus 10 and 02 versus 11.

### Technical details

- Recorded 113 src, 101 api, 16 pkg and 13 raw inputs in `sources/source-archives` plus the build configuration. The server and Falkon test VMs are stopped.

## Step 13: Verify the HTML retry and publish the illustrated report

The second seL4 snapshot rendered the HTML window. I saved the initial and final frames and checked their pixels. The [vault report](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/17/ARTICLE%20-%20Building%20Chromium%20from%20source%20for%20Genode%20and%20seL4.md) contains all 17 captures.

![Ready](../sources/screenshots/16-source-html-sel4-41.png)

![Input received](../sources/screenshots/17-source-html-sel4-42.png)

### Prompt Context

**User prompt (verbatim)**

> /goal build the entire thing from source, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill). at the end,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Publish an illustrated source-build analysis with reproducible evidence.

**Inferred user intent** — Distinguish the working prototype from remaining portability and reliability problems.

**Commit (code)** — Genode `5ed3453`, browser evidence `9a65edf` and vault `3443bb3`.

### What I did

- Retried the same disk under KVM. Recorded the capability grant from 400 to 440 and 621949952 cumulative bytes read. Sent Enter after the page displayed Ready, captured the result and stopped the VM.

### Why

- The previous attempt stopped making read progress. A fresh snapshot tested the same bytes without carrying over writes.

### What worked

- The HTML document changed from 41 to 42. Both frames matched the base-hw source captures. All four image hashes passed. The vault remote main matched `3443bb3646630c045ecc6869826d6247d984fb71`.

### What didn't work

- The earlier packaged seL4 frame had a black desktop. The full initial frame comparison reported 474110 differing pixels. The first source boot stall remains unexplained.

### What I learned

- Cropping the two initial frames to the application yielded zero differing pixels. The final full displays also matched.

### What was tricky to build

- I checked the actual document rectangle separately from the surrounding background. The README link initially hit a printf format error on URL escapes. I replaced the incomplete line and checked the final URL.

### What warrants a second pair of eyes

- The replay instructions consolidate a build that reused source inputs. A fresh machine download and startup reliability still need independent testing.

### What should be done in the future

- Trace pending requests and grants across cold boots, then try two independent HTML components.

### Code review instructions

- Compare captures 04 and 16 with `compare -metric AE` and the crop `[640x480+150+130]`. Compare 05 and 17 without cropping. Check the article's source links against the pinned submodule.

### Technical details

- Verified 17 PNG copies byte for byte, ran docmgr doctor and checked the remote submodule revision. Kept the local docmgr recovery journal out of Git.
