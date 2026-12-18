# A Chromium renderer in a separate Genode process

Read the [ticket](index.md) and [implementation diary](reference/01-implementation-diary.md). Step 2 records the separate window, invitation, first frame, navigation and quota observations.

- [Public test excerpt](sources/split-public.txt) and [screenshots](sources/screenshots/) record the guest runs.
- [GN selection](sources/split-gn.txt) records the later dry run. It does not establish a clean rebuild.
- The implementation lives in [split_browser](../../../../../genode/repos/gems/experiments/split_browser/). Commit d1b6aaa captures the original experiment. The d5a3460 overlay keeps initialization in the process entry point.
