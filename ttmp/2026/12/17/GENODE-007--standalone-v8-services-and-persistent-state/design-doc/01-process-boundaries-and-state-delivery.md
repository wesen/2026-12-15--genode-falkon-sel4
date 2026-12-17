---
Title: Process boundaries and state delivery
Ticket: GENODE-007
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/js_services/raw/console.js
      Note: Local JS evaluation and edit proposal
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/js_services/raw/store.js
      Note: Collection updates and acknowledgments
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/js_services/src/app/js_service/main.cc
      Note: Standalone V8 and Report/ROM integration
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/sculpt/option/js_services
      Note: Private broker and disk route
    - Path: repo://ttmp/2026/12/17/GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md
      Note: Shared intern guide and roadmap
ExternalSources: []
Summary: Process boundaries and state delivery
LastUpdated: 2026-12-17T13:55:29.979374029-05:00
WhatFor: Build one reusable standalone V8 host with role-specific routes
WhenToUse: Before implementing or reviewing this milestone.
---

# Process boundaries and state delivery

Part 2 of the [GENODE-005](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md) roadmap. The [intern guide](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md) introduces the shared system, build and test environment.

## A process is the unit of replacement

A collection must survive the loss of the visible browser. The smallest alternative is to store its records in the page. That makes the data and the page share a lifetime. Run a standalone V8 program as a separate Genode child instead. Reuse this executable for independent notification and monitor children. Each has its own heap, script ROM, resource account and routes. The supported domain is a small personal collection of titles, public page URLs and plain-text notes. One trusted local editor submits one complete action at a time. Add a second editor only with a distinct request slot and per-writer acknowledgments.

Start with `repos/gems/experiments/native_html/src/app/native_html/main.cc`, `pkg/runtime` and `raw/native.config`. Keep the proven V8 platform, ICU, entropy, libc and mapping configuration. Omit the previous layout library, font and GUI code. Reuse the same monolith for all headless roles. Check the ELF dependencies and deployment so that a child asking only for collection state cannot also open arbitrary files. Compare actual usage with the previous seL4 counter before setting resource budgets.

## The protocol follows the Genode services

Read `repos/gems/recipes/pkg/file_vault/runtime` for a two-way Report and ROM example. In `repos/os/src/test/report_rom/main.cc` find the writer, reader, signal and subsequent update. The local broker should have only explicit label mappings. The reader's name selects the writer through the parent's policy. A publisher cannot impersonate a different client merely by changing a field in a record.

```text
editor -- request ----> report_rom ----> collection
editor <-- state ------ report_rom <---- collection
notifier <- collection- report_rom
desktop <-- notice ---- report_rom <---- notifier
monitor <-- state ----- Sculpt parent
desktop <-- metrics --- report_rom <---- monitor
```

Use an initial read after subscribing. While a request is pending, the editor may still read state. It completes an edit only on the matching acknowledgment. The collection owns the revision and deduplicates requests by client generation and sequence. A reader must recover the newest complete snapshot even if earlier signals were combined. The notification process publishes the most recent observed transition. It cannot promise a history of every signal. The monitor must distinguish retained state from a live writer.

```text
on command snapshot for an allowed writer
    copy the current bytes and decode the complete record
    check the writer generation and requested operation
    apply a new command once
    store the new record using the private filesystem
    publish current revision, items and acknowledgment
on state change
    update the ROM attachment and read its current extent
    enter the existing JS context on the component entrypoint
    compute the role-specific output and publish it
```

Keep script execution on the owning entrypoint inside `Libc::with_libc`. Use `Attached_rom_dataspace`, `Expanding_reporter` and the existing XML rules for text encoding. If arbitrary text is carried as JSON, serialize it with the runtime and escape it with the XML writer. Bound input to the actual dataspace extent before parsing. Compare strings containing punctuation and Unicode to catch accidental double encoding. Do not use source evaluation to parse a message.

## Filesystem and measurement

Mount a writable `recall` route only in the store. Follow `repos/os/recipes/pkg/recall_fs/runtime` and the `recall -> /` label convention. Use a private directory and test complete-file replacement with a real write, close, rename and readback. Confirm the physical filesystem that serves the session. A restart with a RAM filesystem tests process lifetime only. Give QEMU a dedicated writable overlay on the test image and reuse it for the cold-boot test. Do not use the historical transient snapshot option for this result.

For the monitor use `+ rom runtime_state | + parent | label: state`, as in `repos/gems/sculpt/option/sculpt`. Inspect `repos/gems/run/sculpt.run` for child RAM and capability reporting. Derive display names, units, usage, assignments and replacement evidence from the actual report. A reporting delay of two seconds in that configuration explains why a restart need not appear immediately. Do not use the signal frequency as a CPU metric.

## Experiment

Deploy a small test editor alongside the services before the Blink host is ready. Observe the initial empty collection. Submit one save and one edit. Replay the same request, then restart the observer and verify its first read. Replace the writer via Sculpt and check the revision and record content. Shut down the VM and boot the same disk again. Verify the saved record and collect the component labels, revisions, RAM and capability samples. Preserve the actual route configuration and representative sanitized records. A later visual application consumes this protocol directly.

## Later

- A historical notification log needs a separate delivery and retention contract.
- General SQL queries and arbitrary filesystem browsing exceed the collection operations.
