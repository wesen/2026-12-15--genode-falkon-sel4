# Genode and the Chromium desktop

## Development desktop

The primary development target is Sculpt on base-hw. From the prepared lab, run `~/code/others/sculpt-lab/try-web` for Chromium, Folio and the standalone V8 services. Press F12 to switch between the component graph and desktop. The launcher uses QEMU/KVM, two virtual CPUs, 8 GiB of RAM, memfd and disposable writes. Closing the VM discards guest changes.

Run `~/code/others/sculpt-lab/try-atlas` for the [Atlas HTML window manager](ttmp/2026/12/18/GENODE-019--html-window-manager-for-independent-genode-applications/design-doc/02-atlas-in-sculpt-window-management-with-blink-and-independent-genode-views.md). Press F12, click Atlas, type `ske` and press Enter to draw in Sketch. Drag its striped corner to resize. The menu restores running applications. Restart the disposable guest to bring back a closed client.

Choose [Components](ttmp/2026/12/18/GENODE-020--live-sculpt-components-in-atlas/index.md) in Atlas to follow service dependencies and inspect live RAM and capability counts. Type a name and press Enter. Escape returns to the desktop.

| Invocation | Target |
|---|---|
| `try-web` | base-hw desktop |
| `try-atlas` | base-hw with Blink window management |
| `try-web --sel4` | seL4 reference |
| `try-web --fast` | seL4 experimental utilization clock and raised cap limit |
| `try-web --trace` | seL4 allocation tracing |

An optional final CPU count overrides the two-CPU default. See the [desktop build and smoke test](ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/scripts/01-reproduction.md) and [performance investigation](ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/index.md).

## Desktop roadmap

The next four tickets have design guides and open implementation tasks. Start with the clean build. The window manager can test view placement with existing apps while the JavaScript application model develops.

| Ticket | Design guide |
|---|---|
| [GENODE-016](ttmp/2026/12/18/GENODE-016--reproducible-genode-and-chromium-builds/index.md) | [Rebuilding the desktop from pinned sources](ttmp/2026/12/18/GENODE-016--reproducible-genode-and-chromium-builds/design-doc/01-rebuilding-the-desktop-from-pinned-sources.md) |
| [GENODE-017](ttmp/2026/12/18/GENODE-017--desktop-startup-and-interactive-performance/index.md) | [Tracing launch latency from file reads to visible frames](ttmp/2026/12/18/GENODE-017--desktop-startup-and-interactive-performance/design-doc/01-tracing-launch-latency-from-file-reads-to-visible-frames.md) |
| [GENODE-018](ttmp/2026/12/18/GENODE-018--javascript-applications-and-native-service-apis/index.md) | [Running a headless V8 service with optional Chromium views](ttmp/2026/12/18/GENODE-018--javascript-applications-and-native-service-apis/design-doc/01-running-a-headless-v8-service-with-optional-chromium-views.md) |
| [GENODE-019](ttmp/2026/12/18/GENODE-019--html-window-manager-for-independent-genode-applications/index.md) | [Mounting live application views inside a Chromium desktop](ttmp/2026/12/18/GENODE-019--html-window-manager-for-independent-genode-applications/design-doc/01-mounting-live-application-views-inside-a-chromium-desktop.md) |

The HTML desktop takes GENODE-019. Public browser compatibility, including the Amazon workload, remains a separate follow-up.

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
