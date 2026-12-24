# Changelog

## 2026-12-23

- Initial workspace created

## 2026-12-24

Atlas and Tiles run on Linux as one X11 window with Alt as Super. Commits 6c9cc5f, 85e6c55, 4ffe0b7, 5783930. A crash on Alt+W led to MMX registers without emms in Skia, compiled by GCC 13.

### Related Files

- /home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/linux-patches/skia/BUILD.gn.patch — No MMX registers in Skia
- /home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/linux/desktop.h — Scenes, focus, input and list of windows

## 2026-12-24

Report about the whole Linux port and cleanup. Snapshot of processes and memory.

## 2026-12-24

Pull request 2 in wesen/genode-sculpt. The attack tests also run in strict mode now (6169fc3).

Review of pull request 2: malformed database requests and titles with line breaks (GENODE-068, step 7 of the diary).
