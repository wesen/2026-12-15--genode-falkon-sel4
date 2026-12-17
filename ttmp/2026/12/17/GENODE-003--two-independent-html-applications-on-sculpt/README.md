# GENODE-003 lab instructions

Read the [intern guide](design-doc/01-two-html-applications-on-sculpt-from-source-to-input-and-memory.md) and [investigation diary](reference/01-two-window-investigation-diary.md) together. The first describes the design and its implementation amendments. The second records the guest trials, including failed approaches. The tested Genode revision is `fbd6d92`.

## Build and boot

Use a source depot prepared as described in GENODE-002. These commands assume this machine's worktree layout. Run the build inside tmux. The launcher creates the guest session itself.

```sh
cd ~/code/others/sculpt-lab/source
ticket=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt
./tool/build-sculpt-source build duo
bash "$ticket/scripts/02-check-duo.sh"
bash "$ticket/scripts/01-boot-duo.sh" hw
socat - UNIX-CONNECT:../duo-hw.sock
```

The launcher selects two vCPUs for base-hw and one for seL4 at 8192 MiB. The final seL4 run used an explicit 20 ms key hold, for example `sendkey ret 20`, `sendkey meta_l-tab 20` and `sendkey ctrl-q 20`. The first focus cycle with default holds had one extra addition. See the [implementation results](reference/02-lab-results-and-corrections-to-the-two-window-design.md) before interpreting the traces.

Replace `hw` with `sel4` in the last two commands for the other kernel. The monitor socket and guest-relative screendumps live one level above the checkout. The launch script records the serial stream in this ticket under `sources/duo-hw.log` or `sources/duo-sel4.log`. It replaces that local run's log on the next launch. The tracked event excerpts and frames are separate.

### Keyboard trace

Wait for Sculpt's Components tab, then issue `sendkey f12` once. Wait for two fully painted Ready states. The first focus can vary. Use the bright title bar and the first addition to establish the order. Save a screendump after each state has settled.

| Frame | Monitor action | Check |
|---|---|---|
| 01 | `screendump 01.ppm` | Both initial values are visible. |
| 02 | `sendkey ret` | Only one counter advances. |
| 03 | `sendkey meta_l-tab` | The active title changes. |
| 04 | `sendkey ret` | Both values have now advanced once. |
| 05 | `sendkey meta_l-tab` | Focus returns to the first window. |
| 06 | `sendkey ctrl-q` | The first child exits. Check the serial stream. |
| 07 | `sendkey ret` | The survivor advances from its existing value. |
| 08 | `sendkey ctrl-q` | The second child exits. Check the serial stream again. |

Use `quit` after collecting the final evidence. The test programs below consume the recorded run. For another run invoke the serial check on the new log. The frame check expects the existing ticket naming convention, so use a separate copy of the ticket to compare a new sequence. Convert each PPM to PNG without resizing, using the same two-digit frame numbers.

## Replay the checks

Run these commands in the ticket directory. Python 3 and ImageMagick's `compare` are required.

```sh
python3 scripts/03-check-lifecycle.py sources/hw-events.txt
python3 scripts/04-check-frames.py hw
python3 scripts/03-check-lifecycle.py sources/sel4-events.txt
python3 scripts/04-check-frames.py sel4
```

The event files retain the original line numbers from the guest stream. The checker prints positions within its input file. It requires a successful load for each role before an application returns, then a matching manager exit before the next close. The complete local serial log supplies stronger negative evidence about the absence of faults than an excerpt.

The image check compares pixels at (24, 140) and (536, 140), each covering 464 by 480 pixels. The title bars sit above these rectangles. A Meta+Tab action should leave both document areas unchanged. Compute absolute pixel differences between consecutive frames to check which client changed. Read the numerals directly in the frames to check the actual arithmetic.

## Evidence

- [Disk and package checks](sources/disk-checks.txt) identify the image hashes, binary hashes, arguments and starting values.
- [Binary inventory](sources/duo-binaries.sha256) lists all 174 files. The two inventories compared equal.
- [Guest captures](sources/screenshots/) use `initial-` for the initial trial and `-final-` for the new entry point. Plain `hw-01` through `hw-07` show the intermediate build with the teardown fault.
- [Base-hw events](sources/hw-events.txt) include the retained depot quota warnings. All resource amounts below are PD accounting samples. A decrease in the number of displayed windows cannot establish how much physical memory was reclaimed.
