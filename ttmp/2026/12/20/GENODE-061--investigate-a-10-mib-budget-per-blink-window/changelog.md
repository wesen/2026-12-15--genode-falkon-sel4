# Changelog

## 2026-12-20

- Initial workspace created

## 2026-12-20

Set the target per displayed Blink child. Verify the deployed slab build and survey writable ELF segments.

## 2026-12-20

Measured two reversed four-case passes plus zoom and restore. Preserved per-child reports, checksums, screenshots and the offline budget calculation.

## 2026-12-20

Completed the 10 MiB feasibility study with ten measured boots, a reviewed implementation guide and reproducible evidence. Uploaded GENODE-061 - A 10 MiB Blink window.pdf to /ai/2026/12/20/GENODE-061. Production changes remain proposed.

## 2026-12-20

Added follow-up HTML, CSS and multi-view work. Strictly script-free HTML fails InstallPage. Eight HTML probes include the failed control plus seven fixed-size renders.

## 2026-12-20

Measured 0, 1, 2, 4 and 6 panels. One shared document used 30.97 MiB at six, versus 155.03 MiB with six separately rendered identical cards including the test shell. Updated documentation, diary, replay checks and screenshots. Uploaded GENODE-061 - HTML CSS and multiple views.pdf alongside the original guide.

## 2026-12-20

Recorded five diagnostic starts and three font controls. The native ROM and Timer control in GENODE-062 cost 412 KiB. Of the 6016 KiB difference from Blink at entry, 5760 KiB matches the difference in writable segment lengths. Published an offline replay and a design for the remaining renderer trials. The local build is paused.

## 2026-12-20

Uploaded the measured startup study as `GENODE-061 - Blink startup and the native control.pdf` to `/ai/2026/12/20/GENODE-061`. The rebuild and guest tests of the new renderer remain open.

## 2026-12-20

Resumed compilation, verified the Linux V8 compiler on uu and finished the source build. Matched every loadable byte before attributing the new Blink program’s writable memory to symbols. Preserved the compiler probe, hashes and section breakdown.

## 2026-12-20

Captured five instrumented renderer starts with eleven parent checkpoints. The blank view used 21,804 KiB including 1,238 KiB of live JavaScript. A first link with read-only local tables saved 1,412 KiB in Tasks.

## 2026-12-20

Measured the first combined independent renderer. The edited Tasks UI used 30,804 KiB and the empty document used 13,448 KiB. All four Tasks displays matched the stock screenshot bytes in RGB. Added the startup dashboard to sculpt-mem and quantified the extra allocations and capability demand of Sliced_heap.

## 2026-12-20

Measured the same Tasks edit at 25,544 KiB using the script directly from ROM. Separated mapped bytes from 128 KiB backing and observed a 2,944 KiB backing reduction with paired decommit and recommit operations. Preserved the four matching displays and published per-engine statistics on Tap.

## 2026-12-20

Verified all six Tasks tiles at each count. Aggregate client charge fell from 226.902 to 143.484 MiB. Repeated a sample that spanned an allocator change and published the stable observation. Checked 13 Tap panels.

## 2026-12-20

Compared five variants of the UI malloc backing store, exercised the automatic V8 pressure request, and verified small live JavaScript documents against the original RGB frames. The candidate uses the 32 KiB return threshold and the 128 KiB expansion ceiling.

## 2026-12-20

Matched all four screen states on two clean stock boots and two using the selected changes. The mean edited Tasks charge fell from 39.85 to 20.51 MiB. Six separately edited clients used 118.24 MiB, down from 224.13 MiB. Measured another 2,608 KiB of private font backing in a diagnostic build and tested read-only ROM mappings. Added the clean and edited measurements to Tap.

## 2026-12-20

Measured one and two starting V8 pages per semispace. The text control reached 9.73 MiB with no main-world binding and 11.69 MiB when it displayed a worker update. Added a clean repeat sequence, offline replay checks, two figures and the young-generation comparison on Tap.

## 2026-12-20

Replicated the full Tasks comparison and the six edited clients. Preserved the first evidence that band clipping changes up to ten individual pixels in the longer list. Verified a full-height control. Added the per-list measurements to Tap and prepared the fixed-count and pressure controls.

## 2026-12-20

Fixed band-edge antialiasing and scheduled animation frames in the experimental Genode branch. Matched full displays at ten and 100 tasks and after 100 toggles. Measured a 12.74 MiB settled release following 91.4 ms of pressure work. Audited the routed UI's remaining libc imports. Kept Chromium's 1,008 KiB thread requests as the default in the build and launcher. The earlier experiment is opt-in via `--small-stacks`.

## 2026-12-20

Verified the retained 1,008 KiB stack configuration at 18.92 MiB per edited window on average and 114.07 MiB for six independently edited clients. Recorded 44.15 to 60.31 MiB across 100 checkbox changes at fixed list length. Replayed the first edit on the retained launcher, reconciled the diagnostic sample and updated the Tap measurements and figures.

## 2026-12-20

Published the Blink RAM investigation and reproducible 1,008 KiB stack default with measurements for one and six independent windows and repeated updates.
