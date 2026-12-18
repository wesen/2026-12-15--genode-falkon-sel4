---
Title: Rebuilding the desktop from pinned sources
Ticket: GENODE-016
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/experiments/blink/configure.py
      Note: Shared GN configuration
    - Path: repo://genode/repos/gems/experiments/web_browser/build
      Note: Independent browser build
    - Path: repo://genode/repos/gems/experiments/workspace/build
      Note: Application build ordering
    - Path: repo://genode/tool/build-sculpt-source
      Note: Existing manifest and closure checks
    - Path: repo://ttmp/2026/12/18/GENODE-016--reproducible-genode-and-chromium-builds/scripts/01-inputs.py
      Note: Expand the inventory by input type
ExternalSources: []
Summary: Recover the desktop from a fresh checkout and make incremental builds inspectable.
LastUpdated: 2026-12-18T16:11:59.38220407-05:00
WhatFor: ""
WhenToUse: ""
---

# Rebuilding the desktop from pinned sources

A working desktop proves that a particular set of binaries can run together. A clean build answers a different question. If the machine containing those binaries disappeared, could a developer make another set from the repositories and named inputs? The first exercise in this ticket is to make that question testable without touching the existing installation.

A successful build starts with an empty output directory, produces a bootable image, and records the origin of every input used for the final browser link. The next build should be able to change one application without rebuilding the engine. Both outcomes matter. A procedure that always deletes its output directory would prove little about the daily development workflow.

## Scope and the baseline

The supported host is the current x86-64 Linux development environment with KVM, the Genode 25.05 x86 tools and the PC board configuration. Target the Qt-free Web, Folio and standalone JavaScript service desktop on base-hw. Keep the existing two-vCPU, 8 GiB memfd launcher configuration for comparison. The seL4 image is a separate control. Record the compiler, linker, Python, Node, pnpm, Ninja, QEMU and guest package versions actually used. The source baseline is the Genode submodule at `d5a3460`. A new build change must pin its own revision.

Here “from source” covers Chromium, the Blink document host, standalone V8, the local applications, the changed Genode components and the image assembly. The prepared compiler and explicitly selected framework packages are external inputs. The ledger must distinguish downloaded source, locally compiled outputs and prebuilt target packages. It must identify any target package left prebuilt in the result. Rebuilding the entire host distribution is outside this ticket.

Three different things have been called “QtWebEngine” in this project. The package under `depot/cproc/src/qt6_webengine/2026-10-27-a` supplies a particular Chromium source tree. The directory under `depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build` contains outputs of the older Qt-oriented build. A runtime dependency would be a Qt library or plugin loaded in the guest. The clean experiment allows the pinned source archive and excludes the latter two dependencies. Changing Chromium versions at the same time would make port failures harder to diagnose.

## Follow one input through the build

GN describes targets and writes Ninja rules. Ninja compiles objects and builds archives. A thin archive stores references to object files in another location. Copying that archive alone can leave a perfectly plausible file with missing link inputs. Genode's depot builder then links a guest program and stages versioned packages. Finally the Sculpt image builder selects packages and builds the boot image.

```text
pinned Chromium source + private Genode changes
    ├─ native_html/build-v8.py → native-v8/out → js_service
    └─ blink/configure.py --browser → build/blink/tree → build/blink/out
         ├─ local document + ICU + resources → blink_window → Folio
         └─ genode_browser:browser → libbrowser.a + objects → web_browser
depot packages + deployment configuration + base-hw → image → KVM test
```

The [link inventory probe](../scripts/01-inputs.py) groups the earlier measured link by origin. Its [output](../sources/probe.csv) shows 4,345 direct objects and 1,104 archives. An additional 8,372 object paths, representing 9,739,081,232 bytes, appeared only after archive expansion. An audit that inspected direct object arguments alone would have missed most of the object paths. The inventory describes the old link. It does not prove the current independent target uses that same graph.

To reproduce this check from the ticket directory, run `python3 -B scripts/01-inputs.py` and compare the output with `sources/probe.csv`. The old file list records the selected archive and object paths. It has no producer identities, so the new build must collect those before discarding the GN output.

The existing project has already done important work. In the Genode checkout, inspect the following paths in order.

| File or directory | What to check |
|---|---|
| `tool/build-sculpt-source` | Resolution of the root manifest, comparison with the dependency closure and target hashes. Extend its deployment inputs for the desktop. |
| `tool/prepare-sculpt-boot`, `tool/pack-sculpt-image`, `tool/check-sculpt-image` | Boot inputs, disk packaging and readback. Identify uses of files outside the new workspace before invoking a packer. |
| `repos/gems/experiments/native_html/build-v8.py` | GN bootstrap and the private copy of the V8 platform source. Preparation alone does not build the standalone archive. |
| `blink/configure.py` and `web_browser/prepare.py` under the experiments directory | Private overlay, locked WebUI tools, versioned Chromium omissions, content digests and generated GN arguments. |
| `web_browser/build`, `web_browser/src/app/web_browser/target.mk` | Existing independent build target, Qt flag checks and thin archive under `BROWSER_OUT`. Preserve its original object directory. |
| `workspace/build`, `js_services/build` | Folio's frozen pnpm install and the service's requirement for `libv8_monolith.a` and ICU data. |
| `mojo_renderer/compile.py`, `split_browser/build.py` | Earlier experimental path explicitly reading a legacy Ninja tree and response file. Exclude it from the clean baseline. Qualify the separate renderer through its independent GN target later. |

A significant ordering hazard is that the current `workspace/build` invokes `blink/build`, which invokes the configurator without the browser option. The browser and document targets share an output directory. Running the wrappers in succession can regenerate different graphs in that directory. Teach the wrappers to consume one prepared browser-enabled graph in the desktop build. Verify that both targets remain available after Folio is staged. A second full GN output directory would also keep arguments separate but would duplicate substantial compilation.

## Implementation sequence

### 89ca — identify and isolate inputs

Start with the [source recovery guide](../../GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/reference/03-source-changes-and-patch-recovery-guide.md). Check the release and submodule trees. Inventory the existing package roots, compiler distribution, host tools, loader pins, Chromium additions, lockfiles, patches, deployment files and fonts. Store a versioned input list under this ticket's `sources/`. Use content digests where an upstream archive is regenerated. Reuse the existing canonicalization in `web_browser/prepare.py` for those inputs.

Use a new checkout with its own conventional `build/` and `depot/` paths. Make the prepared lab and old binary depot inaccessible to the build job. Permit a read-only download store containing verified inputs. Resolve symlinks before classifying paths. This is stronger evidence than temporarily renaming an output folder on a running lab. Preserve the working lab for comparison.

### 2rii — generate and link independently

Add a small `lab` entry point at the research root. Its implementation should live with this ticket's scripts and invoke Genode's existing tools. The interface below is proposed. It does not exist in the current checkout.

```text
./lab bootstrap          verify source identities and fetch named inputs
./lab build desktop      build shared dependencies, applications and image
./lab build browser      update browser target, executable and resources
./lab deploy browser     repack a disposable image with the new package
./lab run                use the existing KVM launcher
./lab profile            start the existing recorder against that image
```

Use the user's five-job limit as the combined compiler budget. Do not start several independent five-worker Ninja processes. An interactive launcher runs in tmux. Make the runner pass explicit checkout, manifest and output paths instead of discovering another developer's directory.

Proposed build algorithm, omitting routine progress output:

```text
verify lock, release tree, patch digests and the chosen profile
prepare SDK, framework inputs and boot loaders
build standalone V8 and ICU, then the service
generate the browser-enabled GN graph once
build Blink document, browser and their declared resource targets
build Folio, link both native hosts and stage the packages
for each input in the final link, including nested response files:
    resolve location in the linker's working directory
    expand thin archives relative to the archive, preserving member order
    record digest, producer and owning input root
verify dynamic dependencies and resource manifests
package, extract the selected files again and compare digests
```

Classify system libraries and guest sysroot inputs explicitly. Resolve paths from the actual linker invocation, including library search directories. An ELF dependency check alone cannot expose a reused static object. Save the actual link map, command, GN arguments, resolved inputs and loaded guest libraries. Treat the absence of the legacy tree during the build as an independent control.

### 4u8j — prove both recovery and iteration

Boot the disposable image through the existing GENODE-010 launcher. Record init, Folio and browser content markers and a visible local page. Verify keyboard input and a service round trip. A deterministic local page separates startup from external network availability. Repeat with a populated download cache and network disabled during compilation. Record artifact hashes and explain any differences such as timestamps in filesystem metadata. Do not claim bit-identical images from matching screenshots.

Run a no-change build, an edit to Folio CSS, an edit to a native browser host file and an edit to a patched Chromium source. Save the actual commands Ninja scheduled, elapsed time and allocated disk deltas. The no-change case should schedule no engine compilation. A CSS edit should update the bundle and package without compiling Chromium. A native edit must reach the extracted executable. Changing the patched source must invalidate its affected objects. These cases distinguish successful caching from a stale build.

## Acceptance and later work

A reviewer can reproduce the build using the committed instructions, locate each external input, inspect the independent link, boot the new image and demonstrate the four incremental cases. Keep the known-good desktop as the default until this evidence exists. The next ticket consumes the image digest and manifest so timing runs do not accidentally compare different browsers.

**Later**

- Qualify the separate renderer in the same clean graph after the single-browser baseline is independently reproducible.
- Replace the packaged Chromium source distribution only when its Genode adaptations have a separately tested replacement.
- Add distributed compilation after local invalidation and source identity are reliable.
