# Genode and the Chromium desktop

This repository records how we run JavaScript applications with V8, Blink and SQLite as separate programs: first on
[Sculpt OS](https://genode.org) with the small kernels base-hw and seL4, then on Linux. Each application has a V8 worker and a Blink window, each in
a protection domain of its own, and the window managers Atlas and Tiles arrange the windows.

Here are the tickets: design guides, diaries, measurements and scripts. The code is in the private repository
[wesen/genode-sculpt](https://github.com/wesen/genode-sculpt), branch `sculpt-source`, under `repos/gems/experiments`.

## Where to start

| You want to | Read |
|---|---|
| **run V8 and Blink on a kernel of your own** | **[Running V8 and Blink on a kernel of your own](ttmp/2026/12/25/GENODE-071--porting-v8-and-blink-to-another-kernel/design-doc/01-running-v8-and-blink-on-a-kernel-of-your-own.md)** (GENODE-071): what both ask of a system, two small programs to begin with, the order of work, known traps |
| see the desktop on Linux | `blink/linux/README.md` and `host/README.md` in the code repository, then [how Atlas and Tiles run on Linux](ttmp/2026/12/23/GENODE-068--atlas-and-tiles-as-a-linux-desktop/design-doc/01-how-atlas-and-tiles-run-as-a-linux-desktop.md) (GENODE-068) and [how the workers run](ttmp/2026/12/23/GENODE-067--one-v8-process-per-fleet-worker-on-linux/design-doc/01-how-fleet-workers-run-as-separate-v8-processes-on-linux.md) (GENODE-067) |
| build the desktop image for Sculpt | `workspace/studio/fleet/README.md` in the code repository, then [the low-memory Blink desktop](ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/design-doc/01-building-the-low-memory-blink-desktop-in-genode.md) (GENODE-063) |
| write an application | [Building a task board on the Studio JavaScript SDK](ttmp/2026/12/18/GENODE-026--javascript-service-sdk-and-application-packaging/design-doc/02-building-a-task-board-on-the-studio-javascript-sdk.md) (GENODE-026) |
| understand the storage | [A private SQLite database for Genode components](ttmp/2026/12/18/GENODE-022--sqlite-as-a-genode-service/design-doc/02-a-private-sqlite-database-for-genode-components.md) (GENODE-022) |
| remove the C library from Blink | [How to run Blink on Genode primitives without libc](ttmp/2026/12/20/GENODE-062--removing-libc-from-blink-on-genode/design-doc/01-how-to-run-blink-on-genode-primitives-without-libc.md) (GENODE-062), a design |
| know how the kernel does its part | the vault report [How Genode runs a browser on base-hw](https://github.com/go-go-golems/go-go-parc/tree/main/Research/2026/12/23) |

## Running it

On the prepared machine, the desktop starts as a Linux window, without a virtual machine:

```sh
cd ~/code/others/sculpt-lab/g66/repos/gems/experiments/host
node native.mjs --desktop --demo
```

`node dev.mjs` in the same directory shows it in Chrome. For Sculpt in QEMU there are two older launchers, `~/code/others/sculpt-lab/try-web` for
Chromium and Folio and `~/code/others/sculpt-lab/try-atlas` for the first version of Atlas. Both discard their changes at the end.

## Building it

Build the engine on `uu.local`, which has 32 processors. The full Linux build of Blink has 18,835 steps, and the first round took 12 minutes there. Its objects are
kept, so a change to our own code takes half a minute. The [porting guide](ttmp/2026/12/25/GENODE-071--porting-v8-and-blink-to-another-kernel/design-doc/01-running-v8-and-blink-on-a-kernel-of-your-own.md#10-building-on-uulocal) has the commands. The
Genode build uses the same machine through [distcc](ttmp/2026/12/18/GENODE-016--reproducible-genode-and-chromium-builds/reference/02-building-chromium-with-distcc-on-uu-local.md).

**A build from an empty directory has never been completed as a whole.** [GENODE-016](ttmp/2026/12/18/GENODE-016--reproducible-genode-and-chromium-builds/index.md) is open. The build needs a
prepared depot, the Genode toolchain in `build/utils` and a Python environment in `build/venv`, and these are only on our machines.

The engine is Chromium 122 without the security fixes that came later. Use it for documents of your own.

# How the work began

The sections below are from 16 to 18 December 2026. They describe the first steps with a packaged browser and are kept as a record.

## Original Falkon work

[GENODE-001](ttmp/2026/12/16/GENODE-001--run-falkon-on-sculpt-os-and-sel4/index.md) tracks a Chromium-based browser on Sculpt OS under QEMU/KVM.

- [Design and acceptance tests](ttmp/2026/12/16/GENODE-001--run-falkon-on-sculpt-os-and-sel4/design-doc/01-booting-sculpt-with-falkon-on-sel4.md)
- [Investigation diary](ttmp/2026/12/16/GENODE-001--run-falkon-on-sculpt-os-and-sel4/reference/01-investigation-diary.md)
- [Open work](ttmp/2026/12/16/GENODE-001--run-falkon-on-sculpt-os-and-sel4/tasks.md)

Run `docmgr status --summary-only` here to inspect the project tickets.

## Source build

[GENODE-002](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/index.md) follows the x86_64 source build for seL4 and base-hw. See the [investigation diary](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/reference/01-source-build-investigation-diary.md), [package roots](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/sources/roots) and [target archive list](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/sources/closure).

Clone with SSH access to both private repositories.

```sh
git clone --recurse-submodules git@github.com:wesen/2026-12-15--genode-falkon-sel4.git
cd 2026-12-15--genode-falkon-sel4
git submodule status
```

The [source changes and recovery guide](ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/reference/03-source-changes-and-patch-recovery-guide.md) maps the 55 Genode changes and eight separate variants to their source files. The [patch archive](ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/sources/patches/) can reproduce the GENODE-015 tree from Sculpt 26.10. A recursive clone already includes the changes.

The [Genode submodule](genode) pins the source revision. The branch `sculpt-source` descends from the Codeberg tag `sculpt-26.10`. The earlier `sculpt-falkon` branch records the packaged-browser experiment. Push code changes to the Genode repository before committing a new submodule pointer here.

The checkout includes the local changes and build scripts. The Genode cross toolchain, versioned depot sources, host Qt build, disk images and transient logs live outside Git. The GRUB, gnulib and Morbo revisions are pinned by [the boot preparation script](genode/tool/prepare-sculpt-boot). The optional [HTML host](genode/repos/gems/experiments/html_window) uses a separate Sculpt deployment.

[Building Chromium from source for Genode and seL4](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/17/ARTICLE%20-%20Building%20Chromium%20from%20source%20for%20Genode%20and%20seL4.md) covers the build, disk verification and guest tests. See the [project copy](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/design-doc/01-building-chromium-from-source-for-genode-and-sel4.md) and [screenshots](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/sources/screenshots).

[GENODE-003](ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/index.md) runs two HTML counters in separate Sculpt components. Read the [intern guide](ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/design-doc/01-two-html-applications-on-sculpt-from-source-to-input-and-memory.md) and [tested results](ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/reference/02-lab-results-and-corrections-to-the-two-window-design.md) together.

## Two HTML applications without Qt

[GENODE-004](ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/README.md) runs the original page programs with a separately compiled V8, Gumbo, litehtml and native GUI sessions. The [implementation](genode/repos/gems/experiments/native_html) uses Genode libc and a small form host. The earlier Qt WebEngine profile is still available. Only the earlier profile supplies a full browser rendering stack.

- Read the [intern guide](ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/design-doc/01-building-a-qt-free-html-runtime-on-genode-and-sel4.md) and [implementation chapter](ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/reference/02-from-the-first-allocator-fault-to-a-standalone-genode-v8-build.md) together for deployment, build commands and known limits.
- Inspect the [diary](ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/reference/01-qt-free-runtime-investigation-diary.md), [seL4 capture](ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/screenshots/sel4-final-04-ret.png), [independent startup snapshot comparison](ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/clean-comparison.txt) and [Blink core dry run](ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/sources/blink-core-dry-run.txt).
- The two full vault reports are [Running HTML applications on seL4 with V8 and litehtml](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/17/ARTICLE%20-%20Running%20HTML%20applications%20on%20seL4%20with%20V8%20and%20litehtml.md) and [Building standalone V8 for Genode without compiling Qt](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/17/ARTICLE%20-%20Building%20standalone%20V8%20for%20Genode%20without%20compiling%20Qt.md).

Replay the committed measurements with Bash, Python 3, ImageMagick and GNU coreutils.

```sh
bash ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/scripts/14-replay.sh
```
