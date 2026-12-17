# Genode, Falkon and seL4

[GENODE-001](ttmp/2026/12/16/GENODE-001--run-falkon-on-sculpt-os-and-sel4/index.md) tracks a Chromium-based browser on Sculpt OS under QEMU/KVM.

- [Design and acceptance tests](ttmp/2026/12/16/GENODE-001--run-falkon-on-sculpt-os-and-sel4/design-doc/01-booting-sculpt-with-falkon-on-sel4.md)
- [Investigation diary](ttmp/2026/12/16/GENODE-001--run-falkon-on-sculpt-os-and-sel4/reference/01-investigation-diary.md)
- [Open work](ttmp/2026/12/16/GENODE-001--run-falkon-on-sculpt-os-and-sel4/tasks.md)

Run `docmgr status --summary-only` here to inspect both tickets.

## Source build

[GENODE-002](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/index.md) follows the x86_64 source build for seL4 and base-hw. See the [investigation diary](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/reference/01-source-build-investigation-diary.md), [package roots](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/sources/roots) and [target archive list](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/sources/closure).

Clone with SSH access to both private repositories.

```sh
git clone --recurse-submodules git@github.com:wesen/2026-12-15--genode-falkon-sel4.git
cd 2026-12-15--genode-falkon-sel4
git submodule status
```

The [Genode submodule](genode) pins the source revision. The branch `sculpt-source` descends from the Codeberg tag `sculpt-26.10`. The earlier `sculpt-falkon` branch records the packaged-browser experiment. Push code changes to the Genode repository before committing a new submodule pointer here.

The checkout includes the local changes and build scripts. The Genode cross toolchain, versioned depot sources, host Qt build, disk images and transient logs live outside Git. The GRUB, gnulib and Morbo revisions are pinned by [the boot preparation script](genode/tool/prepare-sculpt-boot). The optional [HTML host](genode/repos/gems/experiments/html_window) uses a separate Sculpt deployment.

[Building Chromium from source for Genode and seL4](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/17/ARTICLE%20-%20Building%20Chromium%20from%20source%20for%20Genode%20and%20seL4.md) covers the build, disk verification and guest tests. See the [project copy](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/design-doc/01-building-chromium-from-source-for-genode-and-sel4.md) and [screenshots](ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/sources/screenshots).

[GENODE-003](ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/index.md) runs two HTML counters in separate Sculpt components. Read the [intern guide](ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/design-doc/01-two-html-applications-on-sculpt-from-source-to-input-and-memory.md) and [tested results](ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/reference/02-lab-results-and-corrections-to-the-two-window-design.md) together.
