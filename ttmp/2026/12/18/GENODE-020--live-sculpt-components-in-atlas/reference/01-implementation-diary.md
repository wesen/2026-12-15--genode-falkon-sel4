---
Title: Implementation diary
Ticket: GENODE-020
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/experiments/desktop_shell/src/app/desktop_shell/main.cc
      Note: ROM delivery to Blink
    - Path: repo://genode/repos/gems/experiments/desktop_shell/ui/components.tsx
      Note: Inspector controls and graph
    - Path: repo://genode/repos/gems/src/app/sculpt_manager/main.cc
      Note: Sculpt projection
    - Path: repo://ttmp/2026/12/18/GENODE-020--live-sculpt-components-in-atlas/sources/view20-wm.png
      Note: Guest evidence
ExternalSources: []
Summary: Inspecting Sculpt routes and counters inside the Atlas desktop.
LastUpdated: 2026-12-18T17:33:11.513830711-05:00
WhatFor: Review component inspection and the USB boot trials.
WhenToUse: When extending or reproducing the component view.
---

# Implementation diary

## Step 1: Use Sculpt's own dependency model in a read-only Atlas view

I added a Components control to the desktop while keeping the original system manager reachable with F12. The normal guest reported 42 children. I selected the window manager, visited Web through a client link, filtered on Atlas and verified Escape returned focus to the previous application.

The original graph remains especially useful as a recovery surface if the shell disappears. Atlas has no controls for reconfiguration. It projects only dependency names and per-child resource usage into the desktop document.

### Prompt Context

**User prompt (verbatim)**

> what is it good for? can we have atlas render that in html with a nice UI?

**Follow-ups (verbatim)**

> is draw one of our apps?

> do we have HTML + JS v8 apps?

> ok, I get some weird UI blits when moving windows around, I guess none of this has opengl or so, right?

> so the next step to running this on baremetal would be what?

**Assistant interpretation** — Make the system inspectable from the desktop and explain the ownership of graphics, applications and the physical boot path.

**Inferred user intent** — Give the user a practical way to read component connections and RAM accounting while running the desktop.

**Commit (code)** — Genode `dd382ac` exposes the report and `0ebdac6` implements the document and tests.

### What I did

- Read the manager's `Runtime_config::for_each_dependency` and original PD accounting fields and used both in `_report_components`. Only the filtered projection is published via `model_fs_report` as `child/atlas_components`. The shell consumes a read-only ROM. Its callback enters Blink only while the view is open. Added a searchable, paged two-sided inspector to the existing React/Redux document.

### Why

- Routing the full boot configuration to the desktop would disclose payloads unrelated to component inspection. A separate topology parser could disagree with Sculpt's route filtering. The built-in model covers direct child dependencies and hardware while omitting selected ambient services.

### What worked

- `node` resolved all requested lucide icons. `pnpm run check` passed. `node test.mjs` exercised search, paging, changing counters, duplicate destinations, opening, closing and restoration of client focus. GENODE-019's `04-build.sh relink`, `04-build.sh ui` and `05-pack.sh` produced the current native shell, local document and base-hw image. The preexisting lab Blink archive and Web, Folio and service packages were reused. The separate clean GENODE-016 compile had stopped at `lock_unsafe.h:31:3: error: uninitialized const member` and was not used.
- `bash scripts/01-refresh.sh view20` installed the final asset in a private copy. `bash scripts/02-replay.sh view20` captured the four guest states from the same 2-vCPU, 8 GiB, 1920 × 1080 KVM profile. Browser PD usage of 735,465,472 bytes rounds to 701.4 MiB. Frame 15 restored focus 3. The installed `atlas-hw.img` matches the tested image and the previous file survives as `atlas-hw-019.img`.

### What didn't work

- The first `bash 05-pack.sh` in the 019 scripts directory reported `Sculpt::Main::_components_report’ should be initialized in the member initialization list` under `-Werror=effc++`. Explicit `{ }` initialization fixed the build. The native report and UI worked together on the first guest. I changed the opening selection from Web to wm after comparing their visible connections.

### What I learned

- Graph edges describe configured dependencies, not a record of IPC traffic. A child can have multiple routes to one provider. Display each destination once. Sketch is native. Folio and Atlas use separate Blink documents, and the service components have their own V8 heaps.

### What was tricky to build

- Publish the projection without forwarding service labels or deployment content. Input focus needs to return to the active window when the inspector closes. Asynchronous reports must not reopen it. A late update is ignored when the inspector is absent.

### What warrants a second pair of eyes

- Check publication overhead and update frequency. The shell still paints into a shared front buffer. `blink/renderer/document.cc` wraps pixels with Skia, clears and plays back the paint record. Web disables GL and GPU compositing. The user-reported drag artifacts were not reproduced or attributed to one confirmed cause.

### What should be done in the future

- Instrument window moves at paint, placement and display refresh to distinguish partial frames, latency and dirty rectangles. Use a separate test for physical PC compatibility.

### Code review instructions

- Compare `view20-wm.png` and `view20-web.png` with the labels in `sculpt/deploy/atlas`. Inspect the projection in `sculpt_manager/main.cc`, its routing in `leitzentrale/default` and `option/atlas_wm`, and `desktop_shell/ui/components.tsx`. Run `node test.mjs` after building the UI.

### Technical details

- Each graph column holds eight 80-pixel rows in the 640-pixel body. The directory holds thirteen 60-pixel rows. Four pages covered the 42 runtime children. Full raw build output and VM serial logs are in the ignored ticket directory `sources/local`.

## Step 2: Boot the inspector from a USB device through both firmware paths

I tested the next physical boot step without writing a physical drive. SeaBIOS reached the desktop with an emulated USB stick. OVMF loaded GRUB but Bender rejected the default link location. I linked the bootstrap above the observed reservation in a separate build. This UEFI guest reached the desktop and repeated the inspector replay.

The tested UEFI image is `~/code/others/sculpt-lab/atlas-usb-uefi.img`. The existing `try-atlas` shortcut stays on the disk profile. The firmware-specific build is a candidate for a separate physical test.

### Prompt Context

See Step 1, especially the question about running on bare metal.

**Assistant interpretation** — Check whether the assembled disk can boot through a removable USB path before asking the user to try a spare PC.

**Inferred user intent** — Identify issues caused by the bootloader or firmware separately from hardware support.

**Commit (code)** — Research `a9f7142` and Genode `0ebdac6` plus the firmware scripts in this step.

### What I did

- Checked `sgdisk -p`, the EFI filesystem's boot names, the OVMF files and `qemu-system-x86_64 -device usb-storage,help`. Probed Tcl procedure replacement, which returned 10 for the second definition. Ran the sequence recorded in the ticket index. The new optional pack include uses a separate staging tree.

### Why

- Booting through a USB controller exercises discovery of the depot after firmware exits. Comparing BIOS and UEFI independently isolates a different part of the boot sequence.

### What worked

- `bios20` displayed both application views. `high20` using the relocated ELF under OVMF reached kernel initialization, boot framebuffer 1920 × 1080, the third USB partition, DHCP and a Web content frame. `bash scripts/02-replay.sh high20` captured the inspector with 44 children. Escape restored focus 3 on frame 16. Verified the separate file with `sha256sum -c` and shut down the guests.

### What didn't work

- `bash scripts/03-usb-preflight.sh usb20 uefi` stopped after the GRUB line. The monitor showed EIP 0x1836ef inside Bender's wait routine with a return to its exit countdown. A diagnostic build using `serial_fallback` produced `Reserved memory 800000+8000 type=4 overlaps with phdr 444000+5e4d000` and `Exit with status 2.`

### What I learned

- A disk with working EFI boot entries can still fail before the kernel takes control. The ELF headers and the Bender diagnostic independently identify the conflict. USB discovery on SeaBIOS already worked.

### What was tricky to build

- The generic disk and dedicated UEFI paths use different Bender options in `tool/run/boot_dir/hw`. The separate include uses the existing bootstrap linker hook and adds the serial fallback without changing the board file or the original packaged image.

### What warrants a second pair of eyes

- The 10 MiB placement is derived from the measured OVMF reservation and the existing 2 MiB alignment. Verify the firmware map on any physical system. No physical graphics, USB HID, NIC, firmware policy or storage compatibility is implied by the emulation.

### What should be done in the future

- On a spare machine, establish stock Sculpt support from removable media and compare with the Atlas build. Leave internal storage out of the experiment.

### Code review instructions

- Compare `sources/default-segments.txt`, `sources/efi20.serial`, `sources/relocated-segments.txt` and `sources/high20.serial`. The resource and application screenshots are independent of the boot markers.

### Technical details

- Source and desktop inputs were the same as Step 1. The OVMF run used q35, two KVM vCPUs, 8192 MiB, e1000, xHCI with removable USB storage, disposable firmware variables and monitor-driven PS/2 input. No USB passthrough was used.

## Step 3: Reinspect the disks and publish two linked textbook chapters

I updated the original Atlas chapter in place and added a separate UEFI chapter. I extracted the two installed inspector images again for the report. This made it possible to attribute each measurement to the tested revision, compare the exact application payloads and compute the intersection from the installed ELF files.

The articles are full copies of the project chapters with vault-relative figures and reciprocal Obsidian links. I verified the remote main branch after pushing.

### Prompt Context

**User prompt (verbatim)**

> write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).
>
> (one about the HTML window manager, one abut the UEFI boot disk)

**Assistant interpretation** — Publish separate chapters covering the desktop architecture and the removable-media boot investigation.

**Inferred user intent** — Readers should be able to repeat the diagnostic calculations and identify which images, renderer and firmware paths the results describe.

**Commit (code)** — Research `ea27ab4`, `f11b21c`, `82d4737`. Vault `e451218fcc48849078f675d5ece0db14344a4576`.

### What I did

- Ran `python3 -B scripts/06-inspect-images.py ../atlas-hw.img ../atlas-usb-uefi.img` using the ticket script's absolute path from the prepared Genode tree. Collected hashes, menu contents and segment ranges in `sources/installed-images.txt`. Retained the early observations from all four firmware runs in `sources/firmware-comparison.txt`. Consulted the UEFI removable-media rules, Multiboot2 specification, ELF ABI and QEMU invocation reference.

### Why

- An earlier report described the original image as installed. The launcher now selects the GENODE-020 inspector disk. The comparison must distinguish the archived GENODE-019 trial from the ordinary inspector and relocated inspector.

### What worked

- The installer images share EFI executables, Bender, five checked desktop binaries and the HTML document. The measured overlap is 32,768 bytes in the ordinary disk and zero in the candidate. The old trial hash still matched the archived copy. Both successful boots printed resource and descriptor warnings after the kernel marker.

### What didn't work

- The original UEFI run supplied no loader diagnostic. Its symptom remains documented alongside the diagnostic variant's error and the working relink. No new boot failure occurred during offline inspection.

### What I learned

- The same framebuffer format and pitch were obtained at different physical addresses. The two successful boots provide no basis for attributing a 6 MiB difference in printed init RAM to the single reserved interval.

### What was tricky to build

- The two articles have different ticket roots and a shared vault asset directory. Normalized Markdown bodies match after translating cross-links and asset paths. The original vault article was updated in place to retain existing links.

### What warrants a second pair of eyes

- Draw artifacts remain an observation without a confirmed cause. The memory-map calculation checks one reservation, and the actual firmware on a physical test PC remains unknown.

### What should be done in the future

- Keep the ordinary and variant artifacts distinct during the first physical boot tests. Preserve the exact memory map and serial observations from that machine.

### Code review instructions

- Review `Research/2026/12/18/ARTICLE - Atlas in Sculpt - Window management with Blink and independent Genode views.md` and `ARTICLE - Booting Atlas from USB - Diagnosing a UEFI memory conflict in Sculpt.md` at vault revision `e451218`. The application data route and boot evidence use pinned source links.

### Technical details

- Verified 63 pinned Git targets, 13 byte-identical PNG figures, YAML frontmatter, reciprocal vault links, three Python examples and one Tcl example. Ten shell blocks passed `bash -n`. Both docmgr doctor checks passed. Only the requested vault paths were staged and published.
