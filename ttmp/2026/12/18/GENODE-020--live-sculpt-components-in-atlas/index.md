---
Title: Live Sculpt components in Atlas
Ticket: GENODE-020
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Inspecting Sculpt routes and counters inside the Atlas desktop.
LastUpdated: 2026-12-18T17:45:22.298131184-05:00
WhatFor: Review component inspection and the USB boot trials.
WhenToUse: When extending or reproducing the component view.
---

# Live Sculpt components in Atlas

Read the two full chapters on [the Atlas window manager and Components view](../GENODE-019--html-window-manager-for-independent-genode-applications/design-doc/02-atlas-in-sculpt-window-management-with-blink-and-independent-genode-views.md) and [the UEFI loader conflict](design-doc/01-booting-atlas-from-usb-diagnosing-a-uefi-memory-conflict-in-sculpt.md).

Run `~/code/others/sculpt-lab/try-atlas`, press F12 and choose **Components** in the taskbar. The selected component uses the providers on its left and serves clients on its right. Click a neighbor to follow a route or type a name and press Enter. Escape restores application focus. F12 still reaches the original Sculpt administrative surface.

![The component inspector centered on wm](sources/view20-wm.png)

The panel shows direct dependencies from Sculpt's filtered runtime configuration. Edges indicate configured routes, not IPC activity. The displayed RAM and capabilities come from the protection domain's reported usage, which includes more than JavaScript. The inspector has no configuration controls.

## Evidence

- [Implementation diary](reference/01-implementation-diary.md) and [tasks](tasks.md).
- [Web](sources/view20-web.png), [Atlas](sources/view20-shell.png) and [desktop after Escape](sources/view20-closed.png).
- [Focus and application trace](sources/view20.serial) and [host checks and release hash](sources/verification.txt).

## Reproduce in the prepared lab

From `~/code/others/sculpt-lab/source`, use tmux for builds and guests. Use GENODE-019's `scripts/04-build.sh relink`, then `04-build.sh ui`, then `05-pack.sh`. Use `host` instead of `relink` if the desktop host build directory does not yet exist. Run this ticket's `scripts/01-refresh.sh` with a fresh monitor name. Once both applications are mounted, run `scripts/02-replay.sh` with the same name from a second terminal in the same directory. Send `quit` to the named guest via GENODE-006's `scripts/04-monitor.py` after inspection. Script arguments and captures appear in the diary.

## USB boot preflight

The next experiment is a removable-media boot of stock Sculpt and the Atlas profile on the same spare x86-64 PC. The current fixed layout calls for 1920 × 1080. The PC profile imports the PC drivers, selects Intel graphics and expects the package depot on disk. Confirm graphics output, keyboard, pointer, USB storage and wired networking independently before measuring the browser. Use an expendable USB device and keep internal storage outside the test. No physical media were written here.

I first used QEMU's xHCI controller and a removable USB mass storage device as the only system disk. The firmware variables and disk writes were private to each test. The normal image booted through SeaBIOS. Sculpt rediscovered the third partition on USB and the browser and Folio rendered. [BIOS log](sources/bios20.serial) and [capture](sources/bios20-desktop.png).

OVMF loaded GRUB from the same stick and then stopped. The ordinary disk build passes `serial` to Bender. Genode's dedicated UEFI build also passes `serial_fallback`. Adding that flag in a disposable filesystem copy exposed the [loader diagnostic](sources/efi20.serial). The [default ELF headers](sources/default-segments.txt) confirm that the read-only load segment starting at 0x444000 overlaps the UEFI-reserved interval [0x800000, 0x808000). There was no Genode kernel or desktop running at this point.

The `05-ovmf.inc` file overrides only the bootstrap link address and serial output for a dedicated pack. The first 2 MiB boundary after 0x808000 is 0xa00000. This is a workaround for the measured virtual machine memory map. A different machine can have different reserved regions. Do not assume this address fits every PC.

From the source checkout, set `here` to this ticket's scripts directory and `prior` to GENODE-019's scripts directory. Run the guest commands sequentially in tmux, shutting down each named VM with GENODE-006's monitor script before the next one.

```sh
bash "$here/03-usb-preflight.sh" bios20 bios
bash "$here/03-usb-preflight.sh" usb20 uefi
bash "$here/04-efi-serial.sh"
bash "$here/03-usb-preflight.sh" efi20 uefi /dev/shm/desk19/atlas-efi.img
bash "$prior/05-pack.sh" "$here/05-ovmf.inc"
bash "$here/03-usb-preflight.sh" high20 uefi /dev/shm/desk19/variant/atlas.img
```

The [relocated headers](sources/relocated-segments.txt) show the read-only segment at 0xc44000. The [UEFI log](sources/high20.serial), [component inspector](sources/high20-wm.png) and [desktop](sources/high20-closed.png) record a successful boot and interaction. The tested UEFI variant is `~/code/others/sculpt-lab/atlas-usb-uefi.img` with SHA-256 `5853315214582997ca356bac7aa6b63486a4b16e9880f95f7db0e59af9845de9`. This path is separate from the normal disk launcher.
