---
Title: Source changes and patch recovery guide
Ticket: GENODE-015
Status: complete
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/scripts/08-patch-archive.py
      Note: Replay the patch sets in disposable Git indexes
    - Path: repo://ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/sources/patches/SHA256SUMS
      Note: Patch and manifest digests
    - Path: repo://ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/sources/patches/changed-files.tsv
      Note: Complete changed file list against Sculpt 26.10
    - Path: repo://ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/sources/patches/series.tsv
      Note: Ordered Genode commits and resulting trees
    - Path: repo://ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/sources/patches/variants.tsv
      Note: Independent control and dependency preimages
ExternalSources: []
Summary: "Genode worktrees, 55 changes, eight control variants, vendor patches and tested source recovery."
LastUpdated: 2026-12-18T15:43:20.742846355-05:00
WhatFor: ""
WhenToUse: ""
---

# Source changes and patch recovery guide

The research repository pins [wesen/genode-sculpt](https://github.com/wesen/genode-sculpt/tree/d5a346015442c0ef6f351ff1077543fd8022639b) at `d5a346015442c0ef6f351ff1077543fd8022639b`. That branch contains 55 commits after the Sculpt 26.10 release at `04b91c7ceea7d36290453a13e980454950d7ec70`. Git reports 216 changed files, 12,298 additions and 21 deletions between those two trees. These numbers include new programs, build recipes, scripts and embedded patches.

**A normal recursive clone already has the changes.** Use the [patch archive](../sources/patches/) to audit an edit, recover from an upstream checkout, or reconstruct a particular experiment. Applying the full series on top of the submodule would apply the work twice.

## Start with the right inventory

| Question | Authoritative record |
|---|---|
| Which files in Genode differ from the release? | [changed-files.tsv](../sources/patches/changed-files.tsv) gives one path per row with added and removed lines. Paths are relative to Genode. |
| Which change introduced it? | [series.tsv](../sources/patches/series.tsv) lists the exact parent, commit, result tree and subject of every numbered [diff](../sources/patches/genode/). Each diff contains the paths and hunks for that revision. |
| Where are the actual Chromium, V8 and seL4 patch files? | [raw/repos](../sources/patches/raw/repos/) mirrors the pinned files byte for byte, including their original paths. |
| Which work happened in other checkouts? | [variants.tsv](../sources/patches/variants.tsv) lists eight separate [diffs](../sources/patches/variants/) with their base commits and resulting Git trees. |
| Which files were already patched when downloaded? | [Qt vendor series](../sources/patches/vendor/patches-issue440/series), [depot comparison](../sources/depot-compare.txt) and the port verification below. |
| How do I check integrity? | [SHA256SUMS](../sources/patches/SHA256SUMS) covers 222 entries. The verifier resolves `project/` against the research repository and every other path against the archive. |

The [original source audit](../sources/source-audit.txt) and [performance report](02-experimental-results-and-reproducibility.md) describe the earlier state at `70c179b`. Their six outstanding edits and 16 untracked files now have committed versions. The earlier records remain useful for comparing the checkout at measurement time with the recovered one.

## Existing clones and worktrees

The lab root is `~/code/others/sculpt-lab`. The documentation repository is `~/code/wesen/2026-12-15--genode-falkon-sel4`. Git worktrees share an object database but have separate indexes and files. Running status in just one of them missed the HTML control edits.

| Location | Revision or purpose |
|---|---|
| Research repository, `genode/` | Registered submodule of the private fork. The gitlink selects the exact commit. The configured branch is `sculpt-source`. |
| Lab `source/` | Linked working tree on `sculpt-source`, tracking `github/sculpt-source`. This is where the prepared compiler inputs and builds live. |
| Lab `genode-26.10/` | Main working tree on `sculpt-falkon` at `c0cc72e`, an ancestor of the source branch. It owns the vendor source depot and prepared kernel port. |
| Lab `html-control/` | Detached at `b7761b2`. The seven local edits are preserved separately in `variants/html-control.patch`. The worktree was left intact. |
| Lab `genode/` | Separate, clean checkout at `9698374`. This is a different base. |
| Lab `source/build/checkouts/verify/` | Clean one-commit checkout at `04b91c7`. This supplied the release objects for the independent replay. The older `build/checkouts/project` and its submodule are historical test clones. |
| Lab `source/build/boot/` | GRUB `c4cf2c1`, gnulib `9f48fb9` and Morbo `77a6918`. Full pins and preparation commands are in `tool/prepare-sculpt-boot`. |
| Lab `source/build/litehtml` and `~/code/others/v8src/v8` | Clean at `9bc84b8` and `03ef05c9`. The latter is a separate V8 checkout. The Genode V8 build actually reads the Chromium source in the prepared QtWebEngine package. |

The source branch and submodule are sufficient for the Genode history. Adding a submodule for each worktree would duplicate an existing repository. Port recipes, package versions and the variants below identify the other inputs. The archive contains our changes and the relevant vendor patches. It does not contain a complete cross toolchain, upstream tarballs, GN object directories, boot images, VM overlays or profile databases.

## What changed in Genode

All paths in this section are relative to the pinned Genode checkout. The numbers are the order in `series.tsv`. The [experiment patch mirror](../sources/patches/raw/repos/gems/experiments/) has 44 files. The experiment directories themselves account for 170 of the 216 changed paths. The other 46 are in Genode core, Sculpt, support libraries and tools.

### Boot, packaging and resource policy

- **001–004 and 008.** `tool/build-sculpt-source`, `build-sculpt-qt`, `build-sculpt-grub`, `prepare-sculpt-boot`, `pack-sculpt-boot`, `pack-sculpt-image` and `check-sculpt-image` prepare and verify disk-backed deployments. `tool/run/boot_dir/sel4` accepts the board-specific kernel name. `tool/run/grub2.inc` and `tool/run/image/disk` select local GRUB and Bender inputs. `tool/depot/mk/pgp.inc` gives concurrent signature checks distinct temporary keyrings.
- **002, 007 and 039.** `repos/pc/src/app/pc_discover/main.cc` preserves the configured framebuffer memory floor when computing mode requirements. The Sculpt manager sources under `repos/gems/src/app/sculpt_manager/` include `main.cc`, `model/partition.h`, `storage.cc`, `runtime.h` and `runtime/file_system.cc`. The older control reacted to requested capability upgrades. The final selected volume starts with 800 capabilities, twice the ordinary 400, so loading can proceed before an upgrade request.
- **035 and 043.** `repos/os/src/lib/sandbox/child.h` reports the transition from RAM_INITIALIZED to ALIVE when asynchronous environment startup completes. `repos/base-sel4/src/core/include/vm_space.h` increases third-level mapping branches on x86-64 from eight to sixteen. The base-seL4 source recipe hash accompanies the change. This is separate from both the kernel clock experiment and the physical selector ceiling.
- **044 and 053.** `repos/gems/sculpt/option/` contains compositor and device budgets. The PC PS/2 component receives 2 MiB instead of 1 MiB. The deployment and network profiles live under `repos/gems/sculpt/{deploy,option}` and the board-specific `*.sculpt` files. Development now selects base-hw through the research launchers. The seL4 profile remains available.

### HTML, V8, Blink and the desktop

The following paths start under `repos/gems/experiments/`.

| Series | Directory | Implementation |
|---|---|---|
| 005–012 | `html_window/` | Qt host and two separate HTML counter instances. The corresponding profiles add networking, quota and exit reports, window placement and teardown. |
| 013–017 | `native_html/` | Native GUI and litehtml experiment, standalone GN build in `build-v8.py` and one `v8-genode.patch`. V8 allocates whole mappings, checks alignment and clears retained memory on decommit. |
| 018, 020, 023, 025, 030, 034, 036, 040, 048–052, 055 | `blink/` | `configure.py` builds a private Chromium source overlay. `gn/`, `renderer/`, `src/app/blink_window/` and nine patches supply the host, platform changes, build selection and generated inputs. `pool/pool.cc` and `pool/pool.h` implement sparse backing. The build limits Ninja concurrency to five. |
| 019, 021, 022, 031 | `js_services/` | `src/app/js_service/main.cc`, role scripts and ROM packaging run independent V8 components. Acknowledgments account for UTF-8 size. |
| 024–026, 028, 037–038, 041–042, 045–046, 050, 055 | `web_browser/` | `gn/`, `src/app/web_browser/`, `prepare.py`, `publisher` and `stage` integrate Headless Content, GUI input, wheel events, RAM profile, assets, current frame sink, NSS roots and reviewable page offers. |
| 029, 031–032, 038, 042, 045 | `workspace/` | Folio's TypeScript UI, saved pages, service console, keyboard focus, resource graph and explicit link acceptance. Entry points include `main.tsx`, `services.ts`, `workspace.css` and `stage-desktop`. |
| 027, 033, 047 | `mojo_transport/`, `mojo_renderer/` | Ordered transport, capability and shared-memory transfer, invitations, launch, rendering and input. Nine transport and sixteen renderer patches accompany the native sources. |
| 054–055 | `split_browser/` | Four driver patches and five UI patches, native GN targets, `build.py`, `generate.py`, `pack.py`, `proof.py` and the component target. Browser and renderer run in different protection domains. |

### The final two commits

[Genode d1b6aaa](https://github.com/wesen/genode-sculpt/commit/d1b6aaaea21f45959a4065a23b927278ef1b51dd) preserves the original 16 split-browser files. [Genode d5a3460](https://github.com/wesen/genode-sculpt/commit/d5a346015442c0ef6f351ff1077543fd8022639b) records the six pending Blink and browser edits plus the change needed to keep the split window correct.

The six edits add a `genode_pool` source link, replace the aligned allocation patch with reserve, set, release and zero hooks in `page_allocator_internals_posix.h.patch`, and update `main.cc` and `target.mk` in each of the two host applications. Both ordinary hosts build `pool.cc` and initialize the pool with the component environment.

The split overlay replaces the ordinary host's component constructor with `browser_view()`. The previous patch still applied with zero fuzz but left `init_chromium_pool(env)` ahead of the local definition of `env`. The updated window patch removes that call and the pool include. The split GN entry initializes the pool under `GENODE_SPARSE_POOL`. The regenerated window matched the earlier tested source byte for byte. Both allocator object builds imported all four hooks. These checks do not establish a fresh full Chromium link or a new guest boot.

## Other patches and the depot

Each [variant](../sources/patches/variants/) is a complete diff against the commit in [variants.tsv](../sources/patches/variants.tsv). **Choose one kernel variant per clean kernel checkout.** Each already includes the Genode port changes.

| File | Interpretation |
|---|---|
| `html-control.patch` | Seven historical GUI, storage and profile edits on `b7761b2`. The resulting tree differs from `06ebda6` only in `repos/gems/sculpt/falkon-pc.sculpt`. |
| `morbo.patch` | Suppresses promotion of array-bounds diagnostics to errors in the 16-bit and 32-bit flags of `standalone/SConscript`. The normal preparation script already does this. |
| `qt6-webengine.patch` | The vendor distribution adds `sys/types.h` before `sys/sysctl.h` in Chromium's `base/posix/sysctl.cc` relative to the package's nested Git HEAD. The archived package already includes this change. |
| `sel4-port.patch` | The prepared port changes eleven tracked paths at upstream `cd6d3b8c2`. Applying the twelve [original port patches](../sources/patches/raw/repos/base-sel4/patches/) in sorted order with GNU patch at strip level three from the kernel root reproduced this tree. |
| `sel4-clock.patch` | The GENODE-014 clock variant changes `include/arch/x86/arch/benchmark.h`. |
| `sel4-pilot.patch` | Earlier GENODE-015 counter implementation retained for investigation. Use the final two builds for the reported measurements. |
| `sel4-reset8.patch`, `sel4-reset12.patch` | Final retype probes in `src/api/syscall.c` and `src/object/untyped.c`. The latter variant also changes `config.cmake` for 4 KiB reset chunks. The former uses 256 B. |

`source/depot/cproc/src` is a link to `genode-26.10/depot/cproc/src`. All 25 received source archives matched their unpacked members at the initial audit. Inspecting the embedded Qt repository subsequently refreshed its Git index. A second comparison of the 1.54 GB archive found differences only in that index. Excluding `*/.git/index` reproduced a full match. The 95 files under [vendor/patches-issue440](../sources/patches/vendor/patches-issue440/) include a series list, 92 patch files and two diffs supplied in the package. They are preserved as received. Do not apply them again to the unpacked archive.

`source/depot/lab/src/web_browser/local` links to the working Genode repository. Editing that path can modify a tracked file. The large `depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build` directory contains generated linker inputs. The [object inventory](../sources/browser-inputs.tsv) identifies the files used by the existing link. A source replay does not recreate those objects.

## Changes in the research repository

The five existing research patches are already independent of the submodule. The archive hashes them in place. They have different target trees and should be applied by their associated ticket scripts.

| Ticket | Location relative to that ticket | Purpose |
|---|---|---|
| GENODE-001 | `sources/sculpt-falkon.patch` | Original Falkon profile bring-up. The subsequent source branch already contains the project history. |
| GENODE-006 | `scripts/10-ram-dataspaces/trace.patch` and `scripts/06-allocator.py` | RAM dataspace tracing and an allocator object check in the two compiler configurations. `--sparse` checks for all four pool imports. |
| GENODE-010 | `scripts/08-net-probe/`, `scripts/03-boot.sh`, `scripts/10-serial/profile.py` | Private UDP diagnostic, QEMU memory options, timestamped console capture, host samples and QMP statistics. |
| GENODE-011 | `reference/01-implementation-diary.md`, `sources/split-public.txt`, `sources/split-gn.txt`, `sources/screenshots/` | Restored the second diary entry, GN dry-run evidence and images of navigation, scrolling and smaller quotas. A GN dry run establishes source selection only. |
| GENODE-012 | `scripts/02-region-map/`, `scripts/03-pool-probes/`, `sources/sparse-pa01.txt` | Measured region-map test, earlier calibration and smoke sources, allocator invocation and the checked symbol list. |
| GENODE-013 | `scripts/core/{mapping,phases,reset}.patch`, `scripts/console/` | Private core instrumentation, boot-phase markers, temporary deployment changes and inspection UI. |
| GENODE-014 | `scripts/build-clock.sh`, `instrument.py`, `06-pack-hw.sh`, `damage.h` under `scripts/` | Make the clock and ROM variants, stage base-hw, and compare framebuffer rows. |
| GENODE-015 | [scripts](../scripts/) and [results](02-experimental-results-and-reproducibility.md) | Six controlled experiments. The numbered directories hold source transforms and probes for retype, IPC, RPC, ROM, V8 and pixels. The exporter reads local databases. The archive verifier handles recovery. |

The research commits are `d91c2c9` for the gitlink, allocator and UDP probes, `a16ae1a` for the archive and `4ee434a` for the recovered experiment evidence. The latter includes 37 screenshots across GENODE-008 through GENODE-011. The respective screenshot directories list 233 exact intermediate filenames in their local ignore rules. Later captures with new names remain visible. The local logs, object files and VM products in GENODE-011 and GENODE-012 stay under ignored scratch paths. The existing GENODE-012 diary already contained the pool notes.

## Reproduce the recovery checks

The commands use Bash, Git and Python 3 on the lab's Linux host. Use a new directory for a clone. The first check only needs read access to the two private repositories. Run a long clone in tmux.

```bash
git clone --recurse-submodules git@github.com:wesen/2026-12-15--genode-falkon-sel4.git
cd 2026-12-15--genode-falkon-sel4
h=$(realpath ttmp/2026/12/18/GENODE-015--*)
git submodule status
git -C genode fetch --depth=1 origin tag sculpt-26.10
git -C genode rev-parse 'sculpt-26.10^{commit}'
python3 -B "$h/scripts/08-patch-archive.py" genode
git -C genode rev-parse 'd5a346015442c0ef6f351ff1077543fd8022639b^{tree}'
```

The explicit tag fetch supplies the release object even in a shallow clone. The verifier reads source objects from the specified repository and uses a disposable Git object directory and index. It checks all 222 SHA-256 entries, every intermediate tree, the parent chain and the 56 raw patch copies. The final tree must equal `ea801fa2f1e18e1b547ac905d6179a259adf44fa`. Tree identity covers paths, contents, file modes and symlink targets. It excludes untracked build outputs.

To exercise the **eight independent variants** on this machine, run the following from the research root after setting `h` as above. The prepared lab supplies the Git objects for each base revision. Verification needs no private kernel builds. The optional export mode is only for the original lab layout with the experimental worktrees and an unused output directory.

```bash
lab=~/code/others/sculpt-lab/source
python3 -B "$h/scripts/08-patch-archive.py" "$lab/build/checkouts/verify" --lab "$lab"
```

To **recover the source without using the fork**, start with a clean Genode checkout containing the release commit. The example uses the lab's upstream-only clone. Substitute another checkout containing the same commit if needed. Use a new destination. This sequence leaves a staged source tree for inspection.

```bash
set -eu
release=04b91c7ceea7d36290453a13e980454950d7ec70
replay=$(mktemp -d)/genode
git clone --no-hardlinks --no-checkout "$lab/build/checkouts/verify" "$replay"
git -C "$replay" switch --detach "$release"
for change in "$h"/sources/patches/genode/*.patch
do
    git -C "$replay" apply --index --whitespace=nowarn "$change"
done
test "$(git -C "$replay" write-tree)" = ea801fa2f1e18e1b547ac905d6179a259adf44fa
git -C "$replay" diff --quiet
git -C "$replay" diff --cached --stat
```

The archive preserves literal diff context and whitespace. Altering whitespace during application can change a nested patch. Each numbered file is a Git diff, so this procedure recreates the source tree. The fork preserves original commit identities, authorship and history.

## Verification record and limits

A fresh GitHub clone of the research repository at `4ee434a` fetched the pinned submodule and the release tag. All 55 tree comparisons passed. A second replay with a real working tree based on the independent one-commit release clone returned the same final tree. The variant test reproduced eight trees against their recorded bases. The archive export also compared each variant's changed blobs with the original working files.

The checks establish recoverability of the recorded source changes. They do not establish that all upstream package servers remain reachable or that a new build would yield bit-identical executables. Keep the prepared depot and large build directories until a replacement build is tested. For future changes, publish the source commit first, advance the gitlink, and record any additional patch series against an explicit base. Preserve this dated archive as the record of GENODE-015.
