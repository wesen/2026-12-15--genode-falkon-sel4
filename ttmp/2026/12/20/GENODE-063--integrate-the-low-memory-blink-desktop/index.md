---
Title: Integrate the low memory Blink desktop
Ticket: GENODE-063
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/06-trial.py
      Note: Launch or test the retained disk
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/16-proof.sh
      Note: Verify the artifact inventory
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/20-publication.py
      Note: Validate and render the report
ExternalSources: []
Summary: Integrate the measured Blink and standalone V8 build in the Genode fork and verify the resulting Fleet image.
LastUpdated: 2026-12-20T21:43:14.001706434-05:00
WhatFor: Find the release commands, source revision, article and measurements.
WhenToUse: When reproducing the Fleet build or checking a memory regression.
---

# Integrate the low memory Blink desktop

## Overview

Move the GENODE-061 memory reductions into the Genode fork. The supported target is the trusted x86-64 Fleet desktop with Atlas or Tiles on Genode base-hw. Keep the upstream Chromium stack requests and JIT, and keep ordinary V8 workers on their existing library. Measure the first edit and repeated updates in a guest.

- [Investigation diary](reference/01-investigation-diary.md)
- [Build and evaluation report](design-doc/01-building-the-low-memory-blink-desktop-in-genode.md)
- [Published Obsidian article with screenshots](https://github.com/go-go-golems/go-go-parc/blob/bc579cbc8d5508ec2b17b1f718e08c8929990c16/Research/2026/12/20/ARTICLE%20-%20GENODE-063%20-%20Building%20a%20low-memory%20Blink%20desktop%20on%20Genode.md)

## Current build

- [Genode source and Fleet build instructions](https://github.com/wesen/genode-sculpt/blob/f74d0f7c9ca8861931f4d5f382216148bb1d1750/repos/gems/experiments/workspace/studio/fleet/README.md)
- [Artifact inventory](sources/build.txt) and [deployed files](sources/image.sha256)
- [Long run](sources/growth.json), [repeat boot](sources/repeat.json), [six applications](sources/mixed.json) and [startup comparison](sources/startup.json)
- [Tasks](tasks.md) and [changelog](changelog.md)

### Run locally

The retained image is a standalone raw disk. Start a disposable guest from a prepared Genode root on the build machine. Close QEMU to discard the overlay. The local build tools and Node dependencies must be available as described in the guide.

```bash
cd /home/manuel/code/others/sculpt-lab/source
tmux new-session -s fleet63 "python3 -B /home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/06-trial.py desktop --play gtk"
```

Use Super+W to switch between Tiles and Atlas. The test driver opens Tasks. The mixed run uses additional built application documents. Rebuild them with `tool/stage-fleet` and the Slop Computer path before replaying that workload.

## Evidence

The reference uses the retained GENODE-061 disk. The `initial` directory records the stale worker. The `default-quota` directory records the rebuilt worker with unmodified ROM budgets. The `option-only` directory records the attempt to change the initial quota without changing storage reset. The files directly under `sources` describe the integrated disk. Measurements and selected PNGs are versioned. The image, boot logs and raw reports stay in the ignored local directory.
