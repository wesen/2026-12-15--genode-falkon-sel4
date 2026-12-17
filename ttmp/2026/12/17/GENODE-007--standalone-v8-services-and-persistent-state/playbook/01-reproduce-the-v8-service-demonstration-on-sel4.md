---
Title: Reproduce the V8 service demonstration on seL4
Ticket: GENODE-007
Status: active
Topics:
    - genode
DocType: playbook
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/scripts/01-build.sh
      Note: Build an independent service image
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/scripts/02-boot.sh
      Note: Run KVM with a private writable overlay
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/scripts/03-monitor.py
      Note: Operate the standard Sculpt graph
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/scripts/05-readback.py
      Note: Compare deployed files and saved collection
    - Path: repo://ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/scripts/06-check.py
      Note: Verify acknowledgments and cold restoration
ExternalSources: []
Summary: Cross-build a standalone JavaScript host and verify five Genode components in a persistent QEMU guest.
LastUpdated: 2026-12-17T14:27:37.466652175-05:00
WhatFor: Repeat the local service experiment independently of Blink.
WhenToUse: Before changing the wire protocol, V8 host, storage route or desktop consumers.
---

# Reproduce the V8 service demonstration on seL4

## Scope and preparation

This procedure exercises a controlled collection fixture in five Genode protection domains. Four roles provide storage, notifications, resource summaries and local JavaScript evaluation. The fifth role, `panel`, is a deterministic test editor. Sculpt supplies the interactive Components view for replacement. The test does not need a browser, external website, user account or credentials.

Start in the prepared Genode source checkout at revision `432e01ac10c730d394e329bfc1e25637b84b1f47` or its descendant. The [GENODE-004 standalone V8 report](../../GENODE-004--two-html-applications-on-sculpt-without-qt/reference/02-from-the-first-allocator-fault-to-a-standalone-genode-v8-build.md) explains the cross compiler, source depot, bootloader and standalone archive. The new target reuses these generated files. It does not fetch a JavaScript engine.

```bash
cd /home/manuel/code/others/sculpt-lab/source
ticket=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state
test -s build/native-v8/out/obj/v8/libv8_monolith.a
test -s build/native-v8/out/icudtl.dat
test -x build/utils/usr/bin/mcopy
test -s build/boot/disk/boot/bender
test -r /dev/kvm && test -w /dev/kvm
node "$ticket/scripts/04-model-check.cjs"
```

The Node fixture checks the scripts in independent VM contexts on the host. It covers replay, an evaluation that precedes state delivery, a note containing Unicode, removal, oversized text and exception recovery. Only the subsequent guest test exercises Genode's Report, ROM and File_system sessions.

## Build an isolated disk

Run the build and any long disk reads in their own tmux sessions. Paths below assume the prepared source tree. Set a new label when retaining a previous run. The build keeps its package, run and image directories in `build/js-services`. It leaves the existing GN directory and counter disks in place.

```bash
tmux -L sculpt-lab new-session -d -s svc-build -c "$PWD" \
    "set -o pipefail; '$ticket/scripts/01-build.sh' 2>&1 | tee '$ticket/sources/build.log'"
tmux -L sculpt-lab capture-pane -p -t svc-build
```

Wait for `No problems found` and the two SHA-256 lines at the end of the build log. A Genode build success line appears before disk assembly. Verify the delivered disk independently.

```bash
image=build/js-services/x86_64/var/run/sculpt_image.img
tmux -L sculpt-lab new-session -d -s svc-base-read -c "$PWD" \
    "set -o pipefail; python3 '$ticket/scripts/05-readback.py' '$image' 2>&1 | tee '$ticket/sources/base-read.log'"
```

The readback script locates GPT partition 3, extracts the depot, compares role scripts to source and checks dependencies of every deployed ELF. On this run it verified 42 staged files and inspected 14 ELF objects. Verify that the final log says `Verified staged files`, and that the only four direct dependencies of `js_service` are the loader, libc, libm and stdcxx. A new build can change the image hash. The readback must match the image and the outputs of the same build.

## Verify live edits and process replacement

Choose an unused disk name for the first boot. The second argument identifies the guest log and HMP socket. The first boot copies the image sparsely and uses a private qcow2 overlay. The script starts KVM with q35, one virtual CPU, 2048 MiB and a 1024 by 768 display.

```bash
"$ticket/scripts/02-boot.sh" trial trial-live
tmux -L sculpt-lab capture-pane -p -t svc-trial-live
grep -E 'js_|panel\]' "$ticket/sources/svc-trial-live.log"
```

The first boot should have an empty collection and exactly two writes. Saving produces revision 1. The editor resends the first request and receives revision 1 again. The console receives three evaluations. It stores an item's title in a global variable, reads it from the next expression and proposes a note edit. The test editor forwards the edit. The store validates the item, replaces the file and rereads it before publishing revision 2. Wait for `PASS save replay console isolation edit exact Unicode notification revision=2`.

Use the Components graph for the next actions. Selecting a label reveals a circular restart control in the lower left of the component panel. Click that control and wait for the corresponding startup line. The graph changes its geometry when each selection expands. The screenshots show the [notifier](../sources/screenshots/observer-restart.png), the [store backed by AHCI partition 3](../sources/screenshots/store-live.png) and [the monitor](../sources/screenshots/monitor-live.png).

| Order | Restart | Verification |
| --- | --- | --- |
| 1 | js notices | New role prints `Collection restored`. The editor verifies initial revision 2. |
| 2 | js store | New role restores revision 2. The current request reappears as a replay and the original editor verifies the unchanged note. |
| 3 | js monitor | New monitor receives the parent snapshot. The editor sees store and notifier version 1 and unchanged console and editor versions. |

For a headless guest, use [03-monitor.py](../scripts/03-monitor.py) to send relative mouse motions and inspect screenshots. The exact movements below worked with the centered pointer, the built-in PS/2 acceleration profile and the captured geometry. Confirm the highlighted widget before each restart. The 1.2 second settling interval came from the earlier counter traces. Expanding the storage graph needed more time on this host. The helper accepts multiple HMP actions and `wait:SECONDS`, and will not overwrite a named PNG.

```bash
python3 "$ticket/scripts/03-monitor.py" trial-live \
    'mouse_move -10 8' wait:1.2 'mouse_button 1' wait:0.2 'mouse_button 0' \
    wait:1.2 'mouse_move -2 21' wait:1.2 shot:trial-notifier
# Check the hover. Press and release to replace the selected component.
python3 "$ticket/scripts/03-monitor.py" trial-live \
    'mouse_button 1' wait:0.2 'mouse_button 0'
```

With the pointer on that restart control, `mouse_move 0 -66` moved to the store label. After selecting it, I moved `0 21`, `75 0` and `74 0` to its restart control. After replacing the store, `-95 62`, `-95 0` and `-87 0` moved to the monitor label. With the monitor selected, `40 -6` then `40 0` moved to its restart control. Recheck the coordinates on a different guest.

## Verify disk state and cold boot

Close QEMU, wait for HMP EOF and verify the image without a writer. A lock warning means QEMU still owns the overlay. Do not disable locking. The checker flattens a temporary copy and reads the fixture file from partition 3 with debugfs. It verifies every JSON field.

```bash
python3 "$ticket/scripts/03-monitor.py" trial-live quit
tmux -L sculpt-lab new-session -d -s svc-overlay-read -c "$PWD" \
    "set -o pipefail; python3 '$ticket/scripts/05-readback.py' build/js-services/trial.qcow2 2>&1 | tee '$ticket/sources/overlay-read.log'"
```

Wait for `Verified persisted fixture`. Boot the **same disk name** in a fresh QEMU process. The test's early restore path verifies the record without writing. After `PASS restored revision=2 title and note exact`, collect the screenshot and stop the guest. The cold boot must have no save or edit submissions.

```bash
"$ticket/scripts/02-boot.sh" trial trial-cold
grep -E 'js_|panel\]' "$ticket/sources/svc-trial-cold.log"
python3 "$ticket/scripts/03-monitor.py" trial-cold shot:trial-cold quit
python3 "$ticket/scripts/06-check.py" trial-live trial-cold
```

The reference output is in [serial-evidence.txt](../sources/serial-evidence.txt). Run the offline overlay read once more to confirm the file digest is unchanged. Its path is `/recall/js_store/recall/collection.json`. Shutdown here terminates the VM after completed writes. These observations establish readback and survival across this restart sequence. No abrupt-power-loss guarantee is inferred.

## Integrate the desktop

Use `+ option recall_fs`, `+ option system_clock`, `+ option js_services` and a single child named `panel`. Copy the named ROM and Report connections in `repos/gems/sculpt/deploy/services`, replacing its test package with the graphical package. The panel must keep just one unacknowledged edit and one pending evaluation. Service routing authenticates the writer. The generation identifies an editor instance and sequence advances within it.

| Direction | UTF-8 JSON fields |
| --- | --- |
| Report `request` | `generation, seq, action, url` with `title` on save, `note` on edit. Actions are `save`, `edit` and `remove`. |
| ROM `state` | `revision, items, ack`. An item holds `url, title, note`. The first empty snapshot has a null acknowledgment. Subsequent acknowledgments hold `generation, seq` and optional `error`. |
| Report `evaluate` | `generation, seq, source` and optional `atRevision` to wait for the latest acknowledged collection. |
| ROM `result` | Matching `generation, seq` and textual `text`. An optional `request` is an edit proposal that needs the editor's own request identity. |
| ROM `notice` | Latest `revision, text`. Intermediate updates can coalesce. |
| ROM `metrics` | `children` entries with `name, version, status, ram, ramAssigned, caps, capsAssigned`. RAM is bytes, caps are counts. Unavailable resource values are null. |

Each serialized report must fit the native 4096-byte Report buffer including one trailing NUL. The identifier contains 1 to 32 ASCII letters, digits, hyphens or underscores. The maximum fits a 128-bit hexadecimal value. Sequences are positive JavaScript safe integers. Use a fresh generation on each editor start. `globalThis.pick = items[0]` retains a reference across expressions in the same console. Each evaluation receives a fresh snapshot as `collection` and `items`. `edit(items[0].url, "Read chapter 2")` returns a proposed edit. Treat titles, notes and console output as plain text.
