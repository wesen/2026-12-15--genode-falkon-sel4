---
Title: Guest results for NSS and direct ROM resource access
Ticket: GENODE-062
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/14-variant.py
      Note: Builds independent variants for the target link and native resource delivery
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/29-assess.py
      Note: Checks the full guest images and updated UI
    - Path: repo://ttmp/2026/12/20/GENODE-062--removing-libc-from-blink-on-genode/sources/guest-libraries.txt
      Note: Direct dynamic dependencies and tested program hashes
ExternalSources: []
Summary: Boot evidence for the first two steps proposed in the dependency guide.
LastUpdated: 2026-12-20T17:17:19.573950484-05:00
WhatFor: Decide which local window dependencies to remove first.
WhenToUse: Before changing the packaged renderer, its resource routes or its link target.
---

# Guest results for NSS and direct ROM resource access

The first two experiments from the [intern guide](../design-doc/01-how-to-run-blink-on-genode-primitives-without-libc.md) have now run in the guest. Both produced a working Tasks window. Only the first reduced private RAM in this comparison. The tests leave the primary desktop unchanged.

## Scope and method

The subject is the trusted local Studio document rendered by `blink_window` under Atlas. The environment is an x86-64 Sculpt image on Genode base-hw under two-vCPU QEMU/KVM. Each experiment starts a fresh VM from the same parent image. The guest uses our source-built Blink and V8, the existing Sculpt packages and the same instrumented libc in all three measurements. The routed Tasks worker runs in a different protection domain (PD).

The user-visible operation starts at generation zero, adds the item “First light” through Fleet, expands the window, and restores it. The worker returns 1. The test compares the package digest, resource inputs, screen and tile bytes against the rebuilt control. At the edited state the guest's Fleet report gives us the private memory charge and capability count for `tasks_ui`. We report KiB, where a unit is 1,024 bytes. The 1920 × 1080 screen comparison includes Atlas. It does not test arbitrary websites, additional locales, remote certificate handling or long-running allocation pressure.

| Source build | Entry KiB | After edit KiB | After zoom KiB | Caps after edit | Full displays equal |
|---|---:|---:|---:|---:|---:|
| stock61 | 6,428 | 40,676 | 43,280 | 205 | 4 of 4 |
| nonss61 | 6,080 | 40,320 | 42,928 | 201 | 4 of 4 |
| packs61 | 6,432 | 40,680 | 43,272 | 206 | 4 of 4 |

See the [saved library lists and executable digests](../sources/guest-libraries.txt) and [guest comparison](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/startup/trials-first.txt).

## Remove one link dependency

In `repos/gems/experiments/blink/src/app/blink_window/target.mk` the experimental link omits `nss3`. Inspecting the dynamic section of the linked executable confirms the change. The direct dependency list falls from six names to five. It still includes `expat.lib.so`, `ld.lib.so`, `libc.lib.so`, `libm.lib.so` and `stdcxx.lib.so`.

The simplest alternative is to remove the package declaration alone. That would leave the dynamic linker asking for the module. The build changes the actual target first. The tested local renderer starts and saves 348 KiB at entry and 356 KiB after editing. This experiment supports separating the packaged document target from the network browser. It leaves the latter's dependencies in place.

## Replace two file opens with Genode ROM attachments

The original path uses Chromium file objects to open data packs. The new path uses `Genode::Attached_rom_dataspace` in the Genode owner, passes checked spans into the renderer and calls `ui::ResourceBundle::InitSharedInstanceWithBuffer` and `AddDataPackFromBuffer`. The owner must keep the bytes attached and unchanged throughout bundle use. Both Atlas and the UI child receive the expected sizes. The resource data is 231,280 bytes and the English strings occupy 4,279 bytes. The code verifies the expected English reset label for resource 38965.

The existing VFS path is simpler to retain if the objective is only to save RAM. The ROM change is useful for deleting two file-opening paths. It costs one additional capability and one page at the edited checkpoint. That difference is too small to support a broader performance claim. In the negative test the declared length was 233,473, one byte above the page-rounded resources attachment. The child logged `local document: invalid resources ROM length` before its first frame. Atlas, with the correct configuration, initialized successfully.

- [Final pack patch](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/packs.patch) and [fixture lengths and hashes](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/startup/packs-inputs.txt)
- [Guest rejection log](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/startup/bad-pack-rejection.txt) and [run inputs](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/startup/bad-pack-inputs.json)
- [Build transformations](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/14-variant.py) and [guest setup](../../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/02-run.py)

## Replay

From the GENODE-061 ticket root use the following commands. They consume committed evidence. No build tree or guest disk is needed.

```sh
python3 -B scripts/26-results.py trials stockapp nonssapp packsapp
python3 -B scripts/29-assess.py visual stockapp nonssapp packsapp
```

The second check asserts equality of the four entire screens and the four interiors. The time column describes a single short frame, so it cannot establish comparative speed.

## Later

- Carry the dependency cut to a separate local-document build target after more applications pass the same smoke test.
- Review font and ICU ownership independently. Their consumers still depend on the rest of the runtime.
- Repeat the binary dependency audit before claiming a libc-free process. Both tested builds still link libc.
