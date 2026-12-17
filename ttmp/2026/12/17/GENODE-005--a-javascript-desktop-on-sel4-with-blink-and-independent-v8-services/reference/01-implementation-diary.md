---
Title: Implementation diary
Ticket: GENODE-005
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Design decisions, delivery receipts and integration results."
LastUpdated: 2026-12-17T13:46:50.073679469-05:00
WhatFor: "Reconstruct the experiments and resume from the latest checkpoint."
WhenToUse: "During implementation and verification."
---

# Implementation diary

## Step 1: Separate graphical JavaScript, services and web content

The preceding standalone V8 demonstration exercised two local counters with a small DOM implementation. I examined the source and the recorded guest configuration to separate the part we could retain from the part that must now run in Chromium. I created the roadmap before starting new implementation work.

The first build constraint appeared in the host filesystem. I recovered space from zero-filled areas of the earlier raw guest images, verifying every image against its own previous SHA-256 digest. All previous guests remain available for comparisons.

### Prompt Context

**User prompt (verbatim)**

> perfect, Create a roadmap / toplevel docmgr ticket, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, create the necessary subtickets (and you can update / create new ones as you go) that represent significant milestones (don't make it too granular), and each ticket has a docmgr design doc too.
>
> Then, implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> After reach milestone,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).
>
> You can use subagents appropriately.

**Additional user prompts (verbatim)**

> also, make shit look gooood.

> clean elegant functional design

**Assistant interpretation** — Design, deliver and implement a real Chromium-based local desktop on top of the previous Genode research, retaining independent V8 services.

**Inferred user intent** — Give an intern an executable plan and the user a legible, functional desktop, real browser trials and publication-quality evidence.

**Commit (code)** — Planning only. Source baseline `e0f1fc43202885fb2348217676490a0f2725f8fd`. Research baseline `f579fd888061c54beee7fd87d29f8382ebb86d67`.

### What I did

- Created GENODE-005 using docmgr, read the native deployment, GN presets and the previous probe. Requested parallel read-only audits of the embedding, services and browser source trees. Confirmed the Chromium and V8 versions directly from the headers.

### Why

- The graphical process needs Blink to allocate the document context. A separately initialized V8 engine can still serve a non-graphical child. The remote renderer must not receive the local binding.

### What worked

- `ninja -t inputs` on the earlier core graph found no missing named source path. The browser graph audit counted 301 missing paths for headless_lib and 44 for content:content. `fallocate -d` on a 16,384 byte zero-file probe reduced blocks from 32 to 0 with identical SHA-256. All 21 inactive image hashes passed the same check. Available bytes increased from 6,083,440,640 to 16,460,636,160.

### What didn't work

- The initial tmux probe used `pgrep -x -f` with a pattern present in its own command text and printed `active` even though `ps -C qemu-system-x86_64 -o pid,comm` produced only the header. With `set -e` that empty result ended the first run. I used the executable name directly for the next check. No image was changed on that first run.

### What I learned

- The simple main-thread Blink scheduler cannot supply the requested agent group in this revision. A local document needs explicit scheduler setup, installed resources and a running task loop. The old GUI host does not supply those.

### What was tricky to build

- Archived GN outputs contain thin archives. Their referenced object files must remain accessible. I left the earlier 15 GiB object directory intact and changed only the physical allocation of zero-filled image regions.

### What warrants a second pair of eyes

- Check the distinction between the graphs and executed code, the lifetime of the document bindings and the browser privilege boundary.

### What should be done in the future

- Upload the guide, create five linked milestone tickets with designs, then begin the engine and service builds. Keep the design and implementation results separate.

### Code review instructions

- Read `design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md` sections 3, 4 and 7. Compare `GENODE-004/scripts/10-blink-core.py` to `third_party/blink/renderer/controller/BUILD.gn` and `content/README.md` in the pinned source.

### Technical details

- Sessions `jsdisk` and `jsdisk2` used `tmux -L sculpt-lab`. The command paired `sha256sum` before `fallocate --dig-holes` with `sha256sum -c -` after it. The active workspace uses the private github remote on sculpt-source. The research repository uses origin/main.

## Step 2: Deliver the guide and complete the independent service milestone

The roadmap now has a design and implementation workspace for each of GENODE-006 through GENODE-010. The standalone services were the first to finish guest qualification while the independent Blink build progressed. The delivery receipt below belongs to the original roadmap.

### Prompt Context

**User prompt** — See [Step 1](#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Keep the guide, the working ticket tree, the implementation and the reports traceable as their milestones finish.

**Inferred user intent** — Allow a new intern to start from a system-level account and follow it into running code, observed output and measured limits.

**Commit (code)** — `7d0c7a1` and `0583825` record the roadmap and milestone documents. Source `432e01ac10c730d394e329bfc1e25637b84b1f47` and evidence `071b0d215a1cbcb2e335b8cbefdede28ffccbc78` establish the service result.

### What I did

- Uploaded the original roadmap PDF through remarquee, created all five implementation tickets with design documents and diaries, then used concurrent source investigations for the browser, embedding and services. Checked and published the service report in go-go-parc commit `4cfbbd383a156b60dd754179cce541758fba191d`.

### Why

- The service lifecycle tests can run independently of a full engine compilation. They also define a precise interface for the graphical panel.

### What worked

- The five instances completed the save, retry, local evaluation and edit. Three individual replacements and a cold boot recovered the expected collection. The first report has six guest images and two parsed diagrams, with exact links to tested source.

### What didn't work

- Binary ROM defaults passed zero padding to V8. A visually unchanged Sculpt graph concealed the initial failure. The service ticket records the fix, source trace and replay.

### What I learned

- Use an injected fixture client to establish a protocol before introducing a GUI. The first graphical client is replacing a measured participant in the existing topology.

### What was tricky to build

- Kept the code, research and vault commits separate. Verified the private source branch before pinning the submodule. Checked the vault against the ticket and each figure before publishing.

### What warrants a second pair of eyes

- Do not infer an available browser or working retail site from a saved example URL. This milestone executed only the local test client.

### What should be done in the future

- Qualify the source-independent Blink build separately from the diagnostic object link. Complete the interactive editor, browser and combined workload, with a report at each boundary.

### Code review instructions

- Read [the service report](../../GENODE-007--standalone-v8-services-and-persistent-state/design-doc/02-running-independent-javascript-services-on-sel4-with-genode-and-v8.md) and compare it to the linked tests before changing the protocol.

### Technical details

- The upload tool reported `OK: uploaded GENODE-005 - Building a Qt-free Chromium desktop for Genode.pdf -> /ai/2026/12/17/GENODE-005`. This is a cloud receipt. Physical tablet synchronization was not observed. The verified article file is `Research/2026/12/17/ARTICLE - Running independent JavaScript services on seL4 with Genode and V8.md`.

## Step 3: Specify the final demonstration and include physical memory in the measurements

The existing milestones describe real progress in separate images. I wrote down which tests must pass in one image for us to call the desktop demonstration complete. The measurements also justify a separate memory milestone.

### Prompt Context

**User prompt (verbatim)**

> ok, do you have enough tickets and design docs to cover the work ahead of you? what would you call a "done" state / what's your goal?

> what's the posix facing code that's left / who's doing the posix layer?

**Assistant interpretation** — Make completion independently checkable and identify the remaining interfaces.

**Inferred user intent** — Keep the modular desktop and substantial browsing as the main result. Avoid confusing a successful laboratory control with a final deployment.

**Commit (code)** — `34684a5` in genode-sculpt begins GENODE-012.

### What I did

- Extended the [roadmap](../index.md) with an integrated test and [GENODE-012](../../GENODE-012--sparse-backing-for-chromium-memory-pools-on-genode/index.md).

### Why

- Early Chromium objects, a new GN configuration and a separate renderer have different assurance levels. They must be labeled on every result.

### What worked

- The independent service and workspace milestones have tested recovery cases and published reports. A native browser can already offer a public document to the workspace.

### What didn't work

- A collection of partial runs cannot certify the independent final GN closure. A successful disposable sign-in does not certify an authenticated Amazon session.

### What I learned

- Matching the binary exports to the routed Genode libc makes the POSIX dependency inventory concrete.

### What was tricky to build

- The browser can exercise a complete catalog sequence on a second site even if a particular Amazon response has a continuation step. The two outcomes must be reported separately.

### What warrants a second pair of eyes

- Verify the independent build identity, shared disk and network routes on the final machine.

### What should be done in the future

- Keep sign-in to the controlled origin. Track landing, search, product, sign-in and authenticated pages individually.

### Code review instructions

- Follow the [acceptance run](../index.md#one-integrated-acceptance-run) against the evidence in each milestone.

### Technical details

- The reference display is 1920 × 1080. The paired desktop currently gives Web a 1024 × 932 content viewport.
