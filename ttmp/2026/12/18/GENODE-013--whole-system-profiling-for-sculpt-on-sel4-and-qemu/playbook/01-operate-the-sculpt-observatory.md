---
Title: Operate the Sculpt observatory
Ticket: GENODE-013
Status: active
Topics:
    - genode
DocType: playbook
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-18T13:14:30.61230882-05:00
WhatFor: ""
WhenToUse: ""
---

# Operate the Sculpt observatory

## Running the dashboard

Use the Linux lab checkout with KVM, the prepared x86-64 Genode tree and the December ticket layout. The recorder stores local SQLite databases under GENODE-010. Keep the HTTP server on loopback. Console output can contain URLs and application data.

```bash
cd ~/code/wesen/2026-12-15--genode-falkon-sel4
p=$(realpath ttmp/2026/12/18/GENODE-013--*)
dir=$(realpath ttmp/2026/12/17/GENODE-010--*/scripts/10-serial)
cd "$p/scripts/console"
pnpm install --frozen-lockfile
pnpm run build
tmux -L sculpt-lab new-session -d -s observatory 'python3 -B server.py'
```

Open http://127.0.0.1:8713. Start a guest from the lab with `./try-web`. The default selection follows a live recorder. Select a run to pin it. Pause updates freezes the display while capture continues. Compare lists attempts including incomplete boots. In Overview select a long silence to inspect adjacent events. Search Events for `PERF map=` to distinguish a kernel error from a registry error. A blank metric indicates unavailable data. In particular, backup accounting can be missing even if a backup was running.

The browser integration test uses the local captures phases01 and host02, Google Chrome and the running server. Run `pnpm test` to refresh the screenshots. Raw captures are excluded from version control. The CSV is a portable summary.

## Repeating the experiment

Keep the shell variables above. Run the following in a tmux shell in the prepared tree with the original observed image, manifest and matching staged depot. Use an idle checkout. The reserve packer temporarily patches the manager reset budget and restores its source on exit. Choose unused image and run names. Run one guest at a time.

```bash
cd ~/code/others/sculpt-lab/source
bash "$p/scripts/core/build.sh"
bash "$dir/pack-quiet.sh" "$p/scripts/core/phase-core.inc" ../control.img
bash "$p/scripts/core/pack-reserve.sh" ../reserve.img
python3 -B "$dir/profile.py" control --image ../control.img --memfd
python3 -B "$dir/profile.py" reserve --image ../reserve.img --memfd
```

The control and reserve images share a private core. Verify the reserve build prints `Reserved 416M`. Omit `--memfd` to test ordinary demand allocation. Use `--early` to stop at init. Full captures wait for both application frame markers. Interactive runs write timestamped databases accessible through the lab's web.sqlite link. For example, use `sqlite3 -readonly ../web.sqlite 'SELECT * FROM milestones'` from the source directory.

Host monotonic timestamps include serial transport and scheduling delay. The KVM counters are cumulative. Host PSI and memory compaction cover all workloads. Compare the same interval and workload before drawing conclusions about a guest. The recorder samples the backup service separately. Do not treat a simultaneous stall as proof that this service caused it.

## Using the desktop budget

For the interactive image use the same build shell and run
`bash "$p/scripts/core/pack-reserve.sh" ../desk-budget.img --caps`.
This sets the service budget to 416 MiB and 464 initial capabilities. The latter is the managed maximum in the original option. Run `./try-web` in the lab directory for two CPUs and memfd, or `./try-web --trace` for the earlier RDS image with its original service quotas. The two images differ in more than logging. For a fair comparison use the control and intervention pairs in the CSV. Run `bash scripts/evidence.sh` from GENODE-013 to regenerate the extracts when all named recordings are available.
