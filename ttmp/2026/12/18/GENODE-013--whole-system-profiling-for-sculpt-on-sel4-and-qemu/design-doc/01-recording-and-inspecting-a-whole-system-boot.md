---
Title: Recording and inspecting a whole-system boot
Ticket: GENODE-013
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-18T12:53:16.842613182-05:00
WhatFor: ""
WhenToUse: ""
---

# Recording and inspecting a whole-system boot

## The measurement problem

On an 8 GiB, two-vCPU Sculpt guest, a browser frame can appear two minutes after QEMU starts. Part of the delay occurs before the first Genode service starts. A JavaScript profile can only describe work after JavaScript execution begins. This system relates observations from the Linux host, QEMU/KVM, the Genode core, Sculpt components and Chromium. Each retains its own measurement scope.

## Supported inputs and interfaces

This prototype targets our x86-64 Linux host with procfs, Python 3, SQLite, QEMU 8.2 with KVM statistics, a Genode 26.10 PC guest on seL4, and the Web and Folio image set. It accepts host-stamped LF-delimited serial lines with microseconds, a tab and a message, plain serial logs with unknown time, or stdout from the running QEMU child. The supported QMP provider is kvm. Interactive runs continue until QEMU exits. A test run ends at both first-frame callbacks, or at init for a memory-size control. A first frame says nothing about a page's onload or responsiveness.

```mermaid
flowchart TD
  P[Linux procfs] --> R[profile.py]
  K[KVM per-vCPU statistics] --> Q[QMP Unix socket]
  Q --> R
  U[Genode core phase events] --> S[Serial stream]
  W[Sculpt manager and browser probes] --> S
  S --> R
  R --> DB[(One SQLite file per run)]
  DB --> API[Loopback read API]
  API --> UI[React dashboard]
  DB --> SQL[sqlite3 and inspect.sql]
```

## One clock, separate observations

The recorder samples a monotonic host clock before starting the child. The serial path timestamps lines on receipt. The sampler timestamps snapshots of cumulative counters. Subtract neighboring counter readings and divide by the actual elapsed time. Host CPU fields count CPU seconds across threads. Linux includes guest ticks within user ticks. The dashboard separates system and guest time and never adds the full user field to guest. Minor faults describe host mappings. KVM faults describe virtualized address translation. The two counters cannot be added. Global memory compaction and scanning describe the entire host.

A console-only parser is the simplest recorder. It cannot distinguish a blocked guest from unlogged work. The separate sampler observes these silent intervals. A one-second cadence resolves the multi-second stalls seen here. It cannot separate adjacent short IPC calls. The first preallocation trial blocked on the QMP greeting until QEMU had allocated its memory. The sampler now waits for readable data before entering the greeting exchange. QOM paths identify vCPUs in a recording. Their ordinal in a response is not a stable key.

## Data model and boundaries

The capture code is in GENODE-010/scripts/10-serial next to the existing launcher. The dashboard and the optional core build live in this ticket's scripts directory. Keep the database local under GENODE-010/sources/local/serial. It can contain application log messages. Do not publish raw sessions by default.

- events(id, us, line, component, seq, action, bytes, mark) stores a normalized line and its original order. Only an unprefixed RDS line matches the existing GENODE-006 accounting regex. Use its stricter lifecycle checker to validate live bytes before interpreting a partial trace.
- metrics(event_id, key, value) stores the individual numeric or symbolic fields of non-RDS records. The timing view joins them to the clock. The gaps view measures adjacent observations. The allocations view aggregates the recorded deltas.
- host contains cumulative CPU, process faults, RSS, I/O and system-wide paging counters. kvm contains one row per QOM path per sample. run describes the configuration. Historical serial-only imports have no host data.
- GET /api/runs lists known local databases. GET /api/run?name=NAME returns a timeline, the largest pauses, marked events and resource summaries. GET /api/events?name=NAME supports literal text search, component selection, time cutoff and pagination by event ID. The server maps names to discovered files, binds to loopback and has no write or arbitrary query endpoint.

SQLite keeps related observations together and supports independent readers through WAL. An append-only text file would require rescanning to correlate samples. Two writer connections caused a lock failure in demand01. Serial and host collection now serialize writes on one connection. The UI polls once per host sample and stops refreshing historical detail. A streaming protocol would add reconnect and replay state for no gain at this cadence.

## Semantic instrumentation

In scripts/core/phases.patch the function turn_into_untyped_object emits begin and end records. Successful seL4_Untyped_Retype calls increment a batch counter and the number of produced RAM or device objects. The end record includes the object size in bits. The ROM phase brackets _init_rom_modules. Logging every retype would add thousands of synchronous serial operations. Two lines per phase bound that disturbance. Use the same deployment manifest when exchanging core images. This is instrumentation at the Genode call boundary. It does not sample instructions inside the seL4 kernel.

For paired comparisons use the same disk, CPU count, RAM, KVM configuration and stopping condition. Change only the memory backend. Compare launch to loader, user-space entry, each span, init, disk discovery, browser start and both frames. Include time before the first log line. A missing end event is an incomplete span. Keep failed trials visible. The sum of overlapping activity across processes is not a wall-clock decomposition.

## Later

- Add correlated request and response IDs at the Genode service boundaries to quantify waiting and execution separately. The existing component counters measure pressure and activity only.
- Add symbolized instruction sampling and seL4 scheduling traces when interval data localizes a CPU-heavy phase that requires it.
- Add an input-to-present identifier to Chromium so a frame can be matched to the specific input that caused it.
