---
Title: Lab results and corrections to the two-window design
Ticket: GENODE-003
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/scripts/01-boot-duo.sh
      Note: Tested QEMU settings
    - Path: repo://ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/sources/hw-events.txt
      Note: Base-hw PD samples and exits
    - Path: repo://ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/sources/sel4-events.txt
      Note: seL4 PD samples and exits
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-17T08:18:25.603797891-05:00
WhatFor: ""
WhenToUse: ""
---

# Lab results and corrections to the two-window design

## What changed during implementation

Use this note with the intern guide. The implementation is in Genode commit `fbd6d925b86900954e22a923b847aeef0bde3afd`. The two run profiles still use the Chromium build from GENODE-002. Only the small application, its packaging and the Sculpt manager required new compilation or configuration.

### Placement belongs to the layouter

The initial guest had two 464 by 480 documents, one partially covering the other. Both Qt windows had requested different coordinates through `setGeometry`. The two widths and heights were honored. The chosen origins differed from the requests.

The deployed layouter had a generic rule accepting any position. In the final version, `repos/gems/sculpt/option/duo_wm` selects a separate local package for the standard layouter. The experiment installer reuses its runtime and adds specific rules before the generic rule. The alpha label matches the left region at (24, 140). The beta label matches the right region at (536, 140). The rest of the desktop configuration retains the ordinary placement policy. This keeps the default option intact at the expense of repeating its connection list in the duo option.

### Closing a window and exiting a component are separate events

The first Ctrl+Q test left Beta alive. Enter advanced its counter from 110 to 120. The host now installs `CounterKeys` as a Qt application event filter. It intercepts Ctrl+Q before the focused control processes the key. The timer call with zero delay queues a close operation on the window, allowing the current event dispatch to finish first.

The second test produced a stronger failure. Beta disappeared and the application printed an event loop result of zero. Alpha still worked. The serial stream then reported dangling allocations and an illegal read in Beta. The supervisor continued to report 1,268,994,048 bytes in use by Beta. A screenshot of Alpha alone would have missed that failure.

Genode's libc runs registered handlers on the `_exit` path. The loader also runs destructors before notifying the parent. For these disposable counters we need a way to reach the parent without traversing this path. We used an extension point in the Qt build integration, `QT6_COMPONENT_LIB_SO`. Giving it an empty value suppresses the standard Qt entry library in the executable's link. The local entry defined in `src/app/html_window/entry.cc` performs the startup duties the application still needs.

```text
Libc::Component::construct(env)
    enter the libc context
    initialize the Genode Qt platform plugin
    populate argv and environ from component config
    run_window(argc, argv, env.parent())
        construct QApplication and QWebEngineView
        show the document and run the event loop
        on return in a duo client
            tell the parent the return code
            wait for destruction
```

Runtime init handles the parent call in `repos/os/src/lib/sandbox/child.h`. It marks the child exited, closes its sessions and requests an immediate report. This prototype deliberately skips application destructors in the duo profile. Use it only for the disposable documents in this exercise. The exact faulting destructor in the previous version remains unknown. An application with durable state would need an explicit save protocol and a separate teardown investigation.

### Proving which code ran

The two final image manifests contain identical sets of 174 binary files. The image checker also compares the lab role configurations, HTML files, layout rules and Bender loader with the build inputs. The local QtWebEngine core hash starts with `4979cc94`. The final application hash starts with `48b3274c`. Full hashes are recorded in `sources/disk-checks.txt` and `sources/duo-binaries.sha256`.

## Reading the tests

Use `scripts/03-check-lifecycle.py` to check the load and exit records. It rejects the faulting base-hw trace at the illegal read. It requires each event loop to return and the matching component to report exit zero. Use `scripts/04-check-frames.py` to check the image pairs. It compares every pixel in the two client rectangles, excluding the title bars. A switch should change the title decoration and leave both client contents intact. A successful Enter should change one client's contents. A visual reading of the numbers tests the arithmetic.

### Base-hw

Alpha began at 41 and advanced to 42. Beta remained at 100 until the first Meta+Tab and Enter advanced it to 110. A second switch returned to Alpha. Closing Alpha removed the left window. Beta retained 110 and advanced to 120. Both exits reached runtime init with status zero. The network report counted two default NIC sessions, then one, then zero.

The first Enter changed 1,500 pixels in Alpha and zero in Beta. The second changed zero in Alpha and 2,169 in Beta. The final Enter changed 915 in the surviving Beta. Both switches changed zero pixels in either client area.

The last samples before closing Alpha reported 1,279,610,880 bytes and 238 capabilities for each counter. The shared depot service reported 519,864,320 bytes and 253 capabilities. After Alpha exited, Beta still used 1,279,610,880 bytes in the last sample before its own close. The shared service still accounted for 519,864,320 bytes and used 205 capabilities. The serial stream also included warnings about the return of session RAM quota. Exit status alone gives no guarantee about full reclamation.

### seL4 boot behavior

The first two tests of the final disk at 8192 MiB and two virtual CPUs stopped at 330,863,616 and 330,851,328 cumulative bytes read. In both cases the console reported `_alloc_and_map failed, seL4_*_Page*_Map()` near repeated filesystem mapping-cache flush warnings. The diagnostic is emitted in `repos/base-sel4/src/core/include/vm_space.h` after the mapping function returns a failure. Its text does not identify the root cause. The repeated error warrants investigation independently of the counter test.

We used the same disk in two further snapshots. One changed guest RAM to 6144 MiB. The other retained 8192 MiB and changed the processor count to one. Both passed the previous read count. These individual runs provide evidence about specific configurations. They cannot establish a general relationship between guest memory, scheduling and mapping failures.

The 6144 MiB run gave a partial result. Alpha reported dangling allocations and illegal reads during startup. Beta displayed 100, processed Enter to reach 110 and exited successfully. This demonstrates that one sibling could continue in the observed failure. It does not establish isolation for arbitrary faults.

### seL4 with one virtual CPU

Use `-smp 1 -m 8192` with the seL4 image for the demonstrated run. The launcher now selects these arguments for seL4 and keeps two virtual CPUs for base-hw. Both applications rendered on the one-vCPU guest. Beta had initial focus and changed from 100 to 110. After a focus change, one monitor command advanced Alpha from 41 to 43. The trace does not identify the source of the extra increment.

We repeated the input sequence in the same session, starting at 43 and 110. We specified a short 20 ms hold in QEMU to test whether the extra increment persisted. The following sequence produced one addition per Enter in this run. Wait for each frame to settle, particularly after closing a client.

```text
sendkey ret 20
sendkey meta_l-tab 20
sendkey ret 20
sendkey meta_l-tab 20
sendkey ctrl-q 20
sendkey ret 20
sendkey ctrl-q 20
```

The first addition changed Beta to 120, leaving Alpha at 43. The second changed Alpha to 44. After switching back and closing Beta we observed the parent's exit record. The next Enter changed Alpha to 45. Closing Alpha produced another successful parent exit. The two focus switches left both client rectangles unchanged. The additions changed 915, 1,406 and 1,439 pixels respectively in the targeted document. The inactive document remained identical each time it was present.

### Comparing component charges

The table uses the latest sample for each child before the first close. One MiB is 1,048,576 bytes.

| Guest | Component | MiB used | Capabilities used |
|---|---|---:|---:|
| base-hw | Alpha | 1220.33 | 238 |
| base-hw | Beta | 1220.33 | 238 |
| base-hw | Depot ROM | 495.78 | 253 |
| seL4 | Alpha | 1198.46 | 761 |
| seL4 | Beta | 1198.60 | 798 |
| seL4 | Depot ROM | 495.85 | 300 |

The surviving Alpha on seL4 used 1,198.47 MiB and 765 capabilities before its own close. Depot ROM still used 495.85 MiB and 252 capabilities. The final guest also reported an invalid signal-context capability and warnings about returning some session RAM quota. Both child exits were confirmed. Whether all resources returned to the original accounts remains open.

The differences between kernels include different CPU counts, allocation histories and sample times. These observations characterize the two runs. They do not establish a performance ranking. The two clients each accounted for more than a GiB even though their HTML documents were small. Both logs reported a request for 536,870,912 bytes expanded to 1,073,737,728 for alignment. This warrants tracing the allocator before attributing a fixed cost to each window.

## Replaying the evidence

From the GENODE-003 ticket directory run the following commands. The original seL4 sequence is preserved under `sel4-default-` and the repeated sequence under `sel4-final-`. The first frame of the repeated sequence is the final frame of the original focus cycle.

```sh
for kernel in hw sel4; do
    python3 scripts/03-check-lifecycle.py \
        "sources/$kernel-events.txt"
    python3 scripts/04-check-frames.py "$kernel"
done
```

The [ticket README](../README.md) describes the build and launcher. The [diary](01-two-window-investigation-diary.md) includes the failed tests. The next investigation should reproduce the mapping failure with additional diagnostics in the seL4 backend before changing the filesystem quota policy.
