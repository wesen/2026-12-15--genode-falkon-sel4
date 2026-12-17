# Two HTML applications on Sculpt without Qt

GENODE-004 runs Alpha and Beta as separate Genode components on x86-64 Sculpt. Both use V8 12.2.281.28 built from Chromium sources. Gumbo parses the markup, litehtml computes layout, and the application paints through a Genode GUI session. The original inline JavaScript performs the addition. The documents share a template with the previous Qt demonstration and receive additional CSS for the native painter.

![Two submissions on the independently built seL4 client](sources/screenshots/sel4-final-04-ret.png)

**Scope.** These are two trusted, fixed-size, local forms. The host implements the selectors and events they use. The guest retains Genode libc. It has no general browser, Blink renderer, Chromium compositor, Qt runtime or website navigation in this deployment. The [separate Blink investigation](sources/blink-core-dry-run.txt) checked generation and source paths only. The earlier [WebEngine desktop](../GENODE-003--two-independent-html-applications-on-sculpt/index.md) remains available.

## Reading order

1. Start with the [intern guide](design-doc/01-building-a-qt-free-html-runtime-on-genode-and-sel4.md) for the design and interfaces. The updated version corrects six shell-quoted paths in the initial Headless source count.
2. Use the [implementation chapter](reference/02-from-the-first-allocator-fault-to-a-standalone-genode-v8-build.md) for the tested recipe and the changes since the original design.
3. Read [Running HTML applications on seL4 with V8 and litehtml](design-doc/02-running-html-applications-on-sel4-with-v8-and-litehtml.md) for the rendering, input and memory study.
4. Read [Building standalone V8 for Genode without compiling Qt](design-doc/03-building-standalone-v8-for-genode-without-compiling-qt.md) for the cross compilation, mapping fault, build comparison and Blink study.
5. Consult the [investigation diary](reference/01-qt-free-runtime-investigation-diary.md) for actual commands, mistakes, revisions, limitations and screenshots.

## Replay the measurements without a build

From this ticket directory, in a checkout containing the preceding GENODE-003 ticket, run this command. The checks use Bash, Python 3 with assertions enabled, ImageMagick's `convert` and `compare`, and GNU coreutils. No VM or engine installation is needed.

```sh
bash scripts/14-replay.sh
```

The [expected report](sources/replay.txt) covers both original native guests, both independently built native guests, the fresh seL4 run, two sets of pointer and edited-input checks and both 90-submission sequences. It compares the recorded on-disk application digests with their build records, then checks frame identities. It cannot reconstruct or authenticate a lost disk image. The disk checks below operated directly on the images at build time.

| Run | Evidence |
|---|---|
| First native build with selected WebEngine objects | [Two disks](sources/reused-v8/disks.txt), [seL4](sources/reused-v8/sel4-replay.txt), [base-hw](sources/reused-v8/hw-replay.txt) |
| Standalone build with dedicated GN root | [Build and link](sources/standalone-audit.txt), [disks](sources/disks.txt), [seL4](sources/sel4-replay.txt), [base-hw](sources/hw-replay.txt) |
| Edited amount and pointer | [Guest records](sources/edited-events.txt), [click](sources/screenshots/click-alpha-01-frame.png), [surviving Beta](sources/screenshots/edited-close-02-ret.png) |
| Long seL4 trace | [Values and samples](sources/series-events.txt), [summary](sources/series-summary.txt), [1,000](sources/screenshots/native-series-90-ret.png) |
| Independent second build | [Audit](sources/clean-audit.txt), [snapshot comparison](sources/clean-comparison.txt), [separate disk](sources/clean-disk.txt), [seL4 replay](sources/clean/sel4-replay.txt) |

The ordinary seL4 client was charged 37,896,192 bytes and 418 capabilities at the last sample before the first close. Each base-hw client was charged 36,360,192 bytes and 59 capabilities. The same kernel and same focus order gave sixteen identical complete captures across the first and subsequent native pairs. The fresh program has a different V8 startup snapshot. All eight of its seL4 captures matched the ordinary build.

## Start from the checkout

The project pins Genode [e0f1fc4](https://github.com/wesen/genode-sculpt/commit/e0f1fc43202885fb2348217676490a0f2725f8fd). The source worktree in the lab is `/home/manuel/code/others/sculpt-lab/source`. Its build products, the cross compiler and the disk images are outside Git. For a new clone, enter the research repository and use the submodule as the source root. Both repositories require access.

```sh
git submodule update --init genode
ticket="$PWD/ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt"
inputs="$ticket/sources"
base="$PWD/ttmp/2026/12/16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/sources"
cd genode
git rev-parse HEAD
```

For the prepared lab substitute `cd /home/manuel/code/others/sculpt-lab/source` for `cd genode`. Keep the absolute ticket path. The following commands assume development tools on the command search path. The recorded setup uses Linux x86-64, the Genode 25.05 x86 toolchain at `build/utils/usr/local/genode/tool/25.05`, host GCC and G++, Python 3 with `hashlib.file_digest`, Ninja, patch, Git, Node 24.18, GNU Make, Tcl and Expect, disk tools including `sgdisk` and `debugfs`, tmux, QEMU with KVM and socat. See the [original PC build chapter](../../16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/design-doc/01-building-chromium-from-source-for-genode-and-sel4.md) for the build directory and host dependencies.

### Preparing a new source depot

Skip this section for the prepared checkout. These consolidated steps describe the source inventory and earlier preparation commands. I did not repeat every download on a newly installed Linux machine. The clean application experiment below starts with the pinned sources and toolchain. Keep publisher API and source trees separate from the locally built binary directories.

```sh
./tool/create_builddir x86_64
./tool/create_builddir x86_64 BUILD_DIR=build/hw
for dir in build/x86_64 build/hw; do
    sed "1cGENODE_DIR := $PWD" "$base/build.conf" >"$dir/etc/build.conf"
done

./tool/ports/prepare_port sel4
./tool/depot/extract genodelabs/src/base-sel4-x86
grep -v '^genodelabs/src/base-sel4-x86/' "$inputs/source-archives" |
    xargs ./tool/depot/mk/downloader

./tool/prepare-sculpt-boot
./tool/build-sculpt-grub
cross="$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
grep -v '^lab/' "$inputs/closure" |
    xargs ./tool/depot/build -k -j6 CROSS_DEV_PREFIX="$cross"
```

The local seL4 recipe is versioned with Genode. The remaining [source manifest](sources/source-archives) names 95 source archives including the local seL4 entry, 76 API archives, 15 package descriptions and 11 raw archives. The entry `cproc/src/qt6_webengine/2026-10-27-a` supplies the GN and Chromium source directories. The build does not require the earlier host Qt SDK or Qt binary packages. It obtains litehtml from its pinned Git revision. The included build entry point creates the local binary archive and two role packages.

### Building and auditing the ordinary disks

Use a dedicated tmux session for the build. The following invocation runs from the Genode root after setting `ticket`. The build's standard output includes both readback summaries. Use a fresh log name for subsequent runs.

```sh
tmux -L sculpt-lab new-session -d -s native-build \
    "set -o pipefail; ./tool/build-sculpt-source '$ticket/sources' native 2>&1 | tee '$ticket/sources/local-build.log'"
tmux -L sculpt-lab capture-pane -pt native-build
```

The manifest argument is significant. The earlier browser's `build/closure` lists 113 binaries. This profile resolves [15 roots](sources/roots) to [95 binaries](sources/closure) including the local executable. Wait for the builder to finish successfully before the next steps. The two outputs are `../source-native-sel4.img` and `../source-native-hw.img`. Each has an adjacent `.sha256` inventory of the files in its deployed binary directories.

```sh
node "$ticket/scripts/02-page.mjs"
python3 "$ticket/scripts/06-audit-v8.py"
cmp ../source-native-sel4.img.sha256 ../source-native-hw.img.sha256
```

The first command compares the packaged page scripts with the original and tests them in Node. The second checks GN and ELF records, the target platform object, compiler dependencies, the archive and linker map. Both disks passed a separate inspection of the read-only inputs, depot paths, ELF dependencies and file contents. Each disk contained 28 depot ELFs and 32 binary-directory entries. The engine in the native link was compiled locally. The link does not use any Qt library.

### Booting and collecting a new trace

Use a fresh capture directory. The script refuses to overwrite an existing PNG. The launcher uses `sources/native-<kernel>.log`, so archive a previous uncommitted log before starting a new guest of the same kind. Run these commands from the Genode root in an interactive tmux pane. The launcher creates a separate QEMU session.

```sh
kernel=sel4
mkdir -p "$ticket/sources/local"
frames=$(mktemp -d "$ticket/sources/local/frames.XXXXXXXX")
bash "$ticket/scripts/01-boot-native.sh" "$kernel"
tmux -L sculpt-lab capture-pane -pt "native-$kernel"
grep 'native loaded' "$ticket/sources/native-$kernel.log"
```

Wait for both `native loaded alpha` and `native loaded beta`. On these images F12 switches from the initial Sculpt control view to the desktop. If the initial focus differs from the desired test order, send Meta+Tab before the first numbered observation. The ordinary sequence accepts either client first. Use Alpha first on seL4 and Beta first on base-hw to compare directly with the numbered captures.

```sh
python3 "$ticket/scripts/03-capture.py" "$kernel" desktop \
    --frames "$frames" --settle 1.2 --sequence f12
python3 "$ticket/scripts/03-capture.py" "$kernel" "$kernel-final" \
    --frames "$frames" --settle 1.2 \
    --sequence frame ret meta_l-tab ret meta_l-tab ctrl-q ret ctrl-q
python3 "$ticket/scripts/04-check-native.py" "$kernel" \
    "$ticket/sources/native-$kernel.log" --frames "$frames"
printf 'quit\n' | socat - "UNIX-CONNECT:../native-$kernel.sock"
```

Use `kernel=hw` for the other kernel. The scripts use 20 ms key holds after a longer default hold previously caused a duplicate input. A 1.2 s interval produced distinct settled captures here. It is adjustable for another host. The checker verifies input order, the two parent exit values, the last usage samples, and the changed pixels inside each 464 by 480 client. The complete logs are inspected before extracting numbered events with `scripts/05-events.py`.

### Repeating the independent build

The second build starts in a new `build/native-clean` directory. The disk stage also expects a new `build/native-clean-guest` and a free output path at `build/source-native-sel4.img`. These checks prevent a supposedly fresh result from inheriting an earlier application. Use an interactive tmux session and the same prepared Genode root.

```sh
bash "$ticket/scripts/07-clean-build.sh"
python3 "$ticket/scripts/13-compare-v8.py"
bash "$ticket/scripts/12-clean-image.sh"
cd build/native-clean-guest
bash "$ticket/scripts/01-boot-native.sh" sel4
```

The working directory in the last two lines determines the boot image and monitor path. Repeat the capture and exit checks there with a fresh `frames` directory and `kernel=sel4`. The alternate image uses Genode's `--depot-dir` option. The only changed binary in the two inventories was `native_html`. Neither the original V8 archive nor its ELF was used as input to the clean client build.

## Which work remains separate

- The [Headless inventory](sources/headless-inputs.txt) describes the old WebEngine graph. Its [measurement script](scripts/09-headless-inputs.py) requires that old build and is optional.
- The [Blink probe](scripts/10-blink-core.py) takes the absolute path to Node and runs from the Genode root after the native GN build. It creates its own GN tree. The dry run resolved all 19,704 declared source paths. Compilation, linking, an embedder and native presentation are separate work.
- Nothing in these tests removes libc or supplies isolation and web services for untrusted network pages. The [Falkon results](../../16/GENODE-002--build-sculpt-and-the-falkon-chromium-stack-from-source/index.md) cover the earlier browser experiments.
