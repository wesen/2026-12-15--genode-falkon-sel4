---
Title: Investigate a 10 MiB budget per Blink window
Ticket: GENODE-061
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: RAM per Tasks window, HTML and CSS complexity, growth through six GUI views and a comparison of Blink and native process startup.
LastUpdated: 2026-12-20T19:04:47.850682198-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigate a 10 MiB budget per Blink window

## Overview

Start with the [final report and implementation guide](design-doc/04-reducing-private-memory-in-independent-blink-windows-on-genode.md). The retained configuration uses 1,008 KiB Chromium thread stacks. The first visible Tasks edit cost **18.92 MiB on average** in two boots, down from 39.72 MiB. Six edited clients together cost 114.07 MiB. A worker with one task costs another 5.75 MiB. Only the static tests reached 10 MiB.

Changing one checkbox 100 times at fixed list length raised the UI charge from 44.15 to 60.31 MiB. The guest produced the same final frame. The [complete results](sources/startup/default-toggles.txt), [offline check](scripts/30-check.py), [build recipe](scripts/31-reproduce.sh) and [Tap dashboard](https://apps.slop.f.scapegoat.dev/sculpt-mem/#/b/blink-startup) distinguish this experiment from the earlier small-stack trials. Section 13 of the report gives the command for trying the saved desktop.

## Earlier studies

Ten boots measured an average 39.85 MiB for the stock Tasks view and 21.29 MiB for a color-only control. A separate worker consumed 5.75 MiB. The guide explains what prevents a 10 MiB independent view in this configuration, the distinct effect of zoom on client quota, and the next experiments. No production code changed.

The follow-up measured one Blink document presenting six Genode views. It used 30.97 MiB in the shell, versus 155.03 MiB for the same pixels in six independent renderers plus the shell. The panels share one document and do not provide application isolation. The first three reMarkable uploads were acknowledged in `/ai/2026/12/20/GENODE-061`.

The startup study measured 6,428 KiB on entering the Blink process’s libc component and 412 KiB in the [native ROM and Timer control](../GENODE-062--removing-libc-from-blink-on-genode/index.md). Page-rounded writable program and library segments explain 5,760 KiB of the 6,016 KiB gap in the model. The native component has no renderer. The reduced-font trial saved 8 KiB on the empty page and about 0.59 MiB on text. The [phase measurements](sources/startup/profiles.txt) now cover five workloads through the first displayed tile and two zoom cycles. The [experimental source branch](https://github.com/wesen/genode-sculpt/tree/genode-061-startup/repos/gems/experiments/blink) contains the bounded raster test.

- [Analysis and implementation guide](design-doc/01-how-close-can-an-independent-blink-window-get-to-10-mib.md)
- [HTML, CSS and simultaneous views](design-doc/02-how-memory-grows-with-html-css-and-simultaneous-genode-views.md)
- [Startup and first paint](design-doc/03-where-the-first-blink-window-spends-ram-and-how-to-reduce-it.md)
- [Entry comparison](sources/startup/difference.txt), [measurements](sources/startup/entry.txt) and [offline replay](scripts/19-entry.py)
- [Growth measurements](sources/growth.txt) and [six-panel screenshot](sources/screenshots/shared-4.png)
- [Investigation diary](reference/01-investigation-diary.md)
- [Experiments](scripts/) and [evidence](sources/)

## Key Links

- **Related Files**: See frontmatter RelatedFiles field
- **External Sources**: See frontmatter ExternalSources field

## Status

Current status: **complete**

## Topics

- genode

## Tasks

See [tasks.md](./tasks.md) for the current task list.

## Changelog

See [changelog.md](./changelog.md) for recent changes and decisions.

## Structure

- design-doc/ - Architecture and design documents
- reference/ - Prompt packs, API contracts, context summaries
- playbooks/ - Command sequences and test procedures
- scripts/ - Reproducible image survey, guest harness and offline accounting
- sources/ - Trial records, arithmetic and selected screenshots
- various/ - Working notes and research
- archive/ - Deprecated or reference-only artifacts
