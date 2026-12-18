---
Title: Building Chromium with distcc on uu.local
Ticket: GENODE-016
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Resume the isolated Chromium build through the GENODE-010 SSH worker."
LastUpdated: 2026-12-18T16:39:46.712038782-05:00
WhatFor: ""
WhenToUse: ""
---

# Building Chromium with distcc on uu.local

The December 18 run uses the Genode 25.05 cross compiler on both machines. The workstation preprocesses each target translation unit. The desktop compiles it and returns an object over SSH. GN, code generation, host tools, archiving and linking run on the workstation. One Ninja invocation schedules at most five jobs. The `@uu.local/5` entry permits five remote compiles within that budget. Local retry is disabled so a worker outage is visible.

## Current run

From the prepared Genode source checkout, inspect the private run with these commands.

```bash
cd /home/manuel/code/others/sculpt-lab/source
lab=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4
ticket=( "$lab"/ttmp/2026/12/18/GENODE-016--* )
s=$ticket/scripts
logs=$ticket/sources/local
tmux has-session -t browser16c
tail -n 8 "$logs/browser16c.out"
```

The session writes directly to the log. A final `COMPLETE` records success of this invocation. Exiting tmux alone says nothing about success. The initial dry run scheduled 29,058 actions. After the first compilation attempt and the graph fix, 28,756 remained. Ninja counts stamps, generated files and large compilations equally, so the counter cannot predict elapsed time.

## How to resume

The supported starting point is the prepared lab with its staged desktop worker. Use the [GENODE-010 worker guide](../../../17/GENODE-010--integrated-browsing-and-service-recovery/scripts/09-distcc/README.md) if the desktop has rebooted and lost the temporary SDK. Stage from the source checkout in tmux. That setup records the remote directory under `build/remote/server`. Do not start a second Ninja on this output tree. With the previous invocation stopped, use a fresh log name.

```bash
tmux new-session -s resume16
# In that shell, set the working directory and paths as above.
bash "$s/05-browser.sh" > "$logs/resume16.out" 2>&1 && echo COMPLETE >> "$logs/resume16.out"
```

If mDNS stops resolving, use a previously verified SSH configuration for the same desktop over Tailscale. This run confirmed `ssh uu.local hostname` returned `uu`. It did not exercise Tailscale. The worker runs a per-job distccd through SSH. No TCP listener is needed.

The runner copies the existing GENODE-010 dispatcher and graph generator, and opens a multiplexed SSH connection. It mounts no SSH key directory inside the build. The Unix socket grants access to the desktop as the SSH user, so only use this path for trusted sources. Bubblewrap isolates the build inputs. It is not a boundary for untrusted compilation. The master normally exits when the runner exits.

## Start from pinned inputs

For a new output tree, use a prepared checkout with unused `build/clean16` and ticket-local `sources/local/work` paths. These steps belong in one tmux shell with the paths above. The bootstrap intentionally creates a fresh directory.

```bash
set -e
bash "$s/02-bootstrap.sh"
bash "$s/04-webui.sh"
bash "$s/03-isolate.sh" python3 repos/gems/experiments/blink/configure.py --browser
bash "$s/05-browser.sh"
```

1. [Bootstrap](../scripts/02-bootstrap.sh) verifies [17 digests](../scripts/inputs.sha256), extracts Genode commit `fe65bf67fd33698c336ac0d78bed4b3822261492` and installs five target API archives, the QtWebEngine **source** distribution and seven Chromium source additions. That distribution supplies Chromium, V8 and GN. No prebuilt Qt engine or prior binary depot is mounted. The private workspace lives under the lab build directory to keep Chromium out of docmgr's directory walk.
2. [WebUI](../scripts/04-webui.sh) seeds a dedicated npm cache with lifecycle scripts disabled. The vendored lock listed 234 registry entries with integrity digests. This host installed 233 packages. [Isolation](../scripts/03-isolate.sh) gives the compiler its own home and network namespace. The WebUI install performed by the existing overlay runs offline from that cache.
3. The browser-enabled configure command builds the overlay under `/work/build/blink/tree`. The [saved patch](../sources/0001-genode-headless.patch) removes the Linux Crashpad executable data dependency only for `//genode:target`. Its generic executable link demanded `crt0.o`. The browser archive instead feeds the native Genode component link. Verify the regenerated `obj/headless/headless_non_renderer.ninja` has no `chrome_crashpad_handler` dependency.
4. [The runner](../scripts/05-browser.sh) checks [tracked source contents](../scripts/06-check-source.py), the absent binary depot and the browser rule's Qt flags. It compares a small local and remote C++ object, creates the alternate Ninja graph inside the namespace and runs the resource, document and browser targets. Both probe objects produced SHA-256 `e25e9197214073da277e089ea9646c8d2bf70a7b8068eb1052cf15b735b6a65e`. The dispatcher path in `uu/tools.ninja` must start with `/work/build/remote/`.

## Scope of evidence

The first run started from `d5a3460`, added exactly the tracked headless overlay after the failing link, then compared all 8,843 tracked entries with the new pin. [Verification record](../sources/source-check.txt). A new invocation verifies archive hashes before extraction. For the existing tree the digest check ran after extraction. The script checks tracked files, executable bits and symlinks. It does not inventory generated outputs or prove final link provenance.

Host tools observed were Python 3.13.2, Node 24.18.0, npm 11.16.0, Ninja 1.11.1, GN 6.8.3.qtwebengine.qt.io, cross GCC 14.2.0 and GNU ld 2.44. The SDK and Python environment are prepared host inputs. The four compiler driver hashes do not cover every SDK file.

The earlier `mojo_renderer/compile.py` reads a legacy Ninja tree, its generated includes, objects, thin archives and an earlier browser response file. `split_browser/build.py` reads the frozen renderer response. Neither script participates here. Keep the GN output directory intact for the thin-archive members. The existing `web_browser/build` calls ordinary Ninja, which can invalidate the distributed commands. Use its publisher and native link stage with the same graph when implementing the next step. The guest executable, independent V8 services, Folio and disk still require separate build and boot evidence.
