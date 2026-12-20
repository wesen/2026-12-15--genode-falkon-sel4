---
Title: How memory grows with HTML, CSS and simultaneous Genode views
Ticket: GENODE-061
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/renderer/document.cc
      Note: Main-world requirement and single-document initialization
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/src/app/blink_window/atlas.cc
      Note: Chrome view creation and client mounting
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/05-atlas.ts
      Note: Scene generation and component inspection
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/08-growth.py
      Note: Offline checks and comparison arithmetic
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/multiview.py
      Note: Four live view arrangements
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/static.json
      Note: Document complexity and CSS experiment
    - Path: repo://ttmp/2026/12/20/GENODE-061--investigate-a-10-mib-budget-per-blink-window/sources/views.json
      Note: Raw reports, geometry and screenshot identities
ExternalSources: []
Summary: Seven static documents and four scaling tests with up to six simultaneous Genode views.
LastUpdated: 2026-12-20T14:48:12.971834328-05:00
WhatFor: Separate document growth from the cost of additional GUI views and process isolation.
WhenToUse: When choosing the display boundary for trusted local applications.
---

# HTML complexity and the price of an additional view

## 1. What we can share today

**One Blink process displayed six Genode views from one HTML document.** The six shared panels cost 30.97 MiB in the shell's RAM account. The same six panels in separate Blink processes plus the shell cost 155.03 MiB in the corresponding UI accounts. The RGB screenshots at 0, 1, 2, 4 and 6 panels matched pixel for pixel. The figures sum the RAM charged to the graphical protection domains (PDs). They exclude the separate Fleet `js_service` workers and RAM charged to the display servers.

A view here is a Genode GUI object placed on the display. In the shared experiment, each view displays a region of one Blink document. The renderer owns one full-screen drawing surface, one document tree and one JavaScript environment. All the panels belong to the same trusted application. In the independent experiment each panel has its own renderer process and its own document. The appearance is identical. The protection domains, document boundaries and failure modes differ.

The original target was 10 MiB per independent graphical process. The six panels contain identical static cards, without independent scripts or input handlers. The cheaper result concerns the **additional** cost of a view inside an already running process. The empty test shell alone cost 25.69 MiB. The five panels added after the first increased that shell's account by 3.77 MiB in total, about **0.754 MiB per additional panel** in this sequence.

### What the three rendering arrangements mean

```text
Flat          one Blink page with N article elements
              one background view

Shared        one Blink page with N article elements
              one background plus N Genode views
              each samples a rectangle in the same buffer

Separate      N Blink processes and N documents
              each supplies its own GUI view
              Atlas mounts them above the background
```

Genode permits several top-level views per session. Read `Gui::Connection::view` and `Gui::Top_level_view` in `repos/os/include/gui_session/connection.h`. The window manager tracks a list of top-level objects in `repos/gems/src/server/wm/gui.h`. For this study the shared case uses the Atlas decorator's view API. It does not register the six cards as six independent Fleet applications.

The regular port in `repos/gems/experiments/blink/src/app/blink_window/main.cc` constructs one `Gui::Top_level_view`. The neighboring `atlas.cc` already implements `Desktop::present`, which supports multiple views. A layer with ID zero obtains a chrome view through `decor.view`. A nonzero ID selects an existing client's view. The native code always creates a background view. Six shared panels therefore use seven native views including that background. It applies geometry and source offsets, executes commands and refreshes the screen. Each additional shared rectangle can therefore use the pixels already present in the shell surface.

The renderer in `repos/gems/experiments/blink/renderer/document.cc` has a single global application. `blink_start` refuses a second instance. Its frame client derives from `EmptyLocalFrameClient`, whose default `CreateFrame` returns null in `third_party/blink/renderer/core/loader/empty_clients.cc` of the prepared Blink tree. We measured the existing multi-view path. Independent Blink pages, nested frames and separate V8 isolates in one process remain unmeasured.

## 2. Establish the smallest working document

We used the same Qt-free base-hw image, two-vCPU KVM configuration and x86-64 renderer recorded in the main guide's `sources/image.txt`. For each static case a temporary copy replaced the Fleet HTML ROM. One Tasks worker and one 952 × 1023 UI tile started on a fresh overlay. A parent report and screenshot followed 12 seconds after the tile was ready and the Sculpt overlay was dismissed. No task mutation occurred in these cases.

The first input was a document with an empty body and no script. The same launch produced two failed UI startups. In `InstallPage`, the frame installs the HTML, then tests `app->api.IsEmpty()`. The serial trace contained `Blink document did not create a script context` followed by `local document: renderer startup`. This is a restriction of our embedding code. A failed process cannot supply a valid idle measurement.

Every successful input contained `<script>0</script>` to create the main-world context. This expression performs no DOM mutation, sets no timer and contacts no service. The static results include the initial V8 environment. They do not measure a build with JavaScript disabled.

| Workload | HTML bytes | UI MiB | Caps | PA MiB |
|---|---:|---:|---:|---:|
| Empty body | 66 | 21.293 | 122 | 1.500 |
| Plain text | 77 | 22.035 | 123 | 1.500 |
| One cell | 260 | 22.035 | 123 | 1.500 |
| 32 cells | 840 | 22.285 | 125 | 1.625 |
| 1,024 cells | 20,636 | 30.156 | 181 | 2.500 |
| Grid + 32 rules | 21,234 | 30.156 | 181 | 2.500 |
| Grid + 1,024 rules | 41,030 | 31.398 | 194 | 2.875 |

HTML bytes count the complete document, including CSS and the constant script. UI MiB and caps come from the later `tasks_ui` report. PA MiB is PartitionAlloc backing at first paint. It is a separate, earlier observation. Do not add it to the PD charge or use it to infer an exact residual at the later checkpoint.

In `scripts/documents.py`, the grid holds 32 cells across and 32 down. Each is 28 pixels square. The resulting 896-pixel square fits in the actual tile, so every cell participates in visible layout. Thirty-two is the largest power of two that fits across this tile at that cell width. Comparing one cell, one row and the entire square keeps the CSS constant. Each cell adds a div, an ID and a text node. The 8.121 MiB increase from one cell to the square includes parsing, style, layout, painting and retained capacity. A universal byte cost per element cannot be inferred.

The last three inputs hold all 1,024 cells fixed. Each additional CSS ID selector assigns the same color the element already has. The measured client interior produced the same pixel digest in all three cases. Thirty-two more selectors produced no detectable change in the late charge. With 1,024 extra selectors the late charge increased by 1.242 MiB. The CSS result includes the longer source and parse structures. It does not isolate selector matching time.

## 3. Measure simultaneous views

The test shell is a small TypeScript client of the existing Atlas API. It replaces the desktop document only on a disposable disk. This separates rendering cost from the normal desktop's menus, workspace state and application catalog. The zero-panel number belongs to that test shell.

A 1920 × 1080 screen divides into three columns and two rows of 640 × 540. An eight-pixel margin on each side leaves a 624 × 524 card. Six is also the maximum number of 704 MiB views plus 64 MiB workers within the Fleet policy's 5,120 MiB budget less its 64 MiB reserve. The same heading and eight rows appear on every card. Sharing repeated strings, fonts and styles is possible in the shared configuration.

- **Shared** appends a card and publishes an additional ID-zero GUI layer for each visible card.
- **Flat** makes the same DOM changes without publishing any additional GUI layers. The background already displays the full document.
- **Separate** installs independently named copies of Tasks and starts a worker and a window for each. The renderer draws the same diagnostic card. A request resizes each client from 800 × 768 to 624 × 524. The original larger private canvas remains allocated.
- **Studio** runs the standard Tasks document in each independent window at that geometry. It measures a more complete application. Its screenshots have different content and are excluded from the pixel-equivalence test.

```text
for each requested count in the growth sequence
    add cards, or install and start independent workers
    wait for the registry and the native frame
    hold the layout for 12 seconds
    save the shell and wm component samples
    if there are independent clients
        read every child from the Fleet report
    capture the entire display
    verify layer count and rendered pixels
```

In the shared and flat sequences, the Super key advances the test through 0, 1, 2, 4, 6, 1 and 0 visible cards. The two decreasing counts test retention. The separate clients grow through 0, 1, 2, 4 and 6. Each configuration starts from a new guest. Each checkpoint is one observation in an accumulating process, not an independent cold launch.

### Where the numbers come from

The Sculpt manager in `repos/gems/src/app/sculpt_manager/main.cc::_report_components` copies the runtime's child RAM and capability usage. Atlas subscribes to this report in `Desktop::component_update`. The diagnostic shell requests inspection and records the component values through `genode.log`. We use the final available report after the scene change. Serial records preserve earlier reports that may still describe the previous layout.

The nested Fleet report supplies the UI children and workers. `scripts/08-growth.py` reads these with `fleet_db.children`, checks that existing children retain their IDs and versions, and excludes workers from the graphical comparison. The two reporters run independently. These samples describe the last reports available at each checkpoint. They need not come from the exact same instant.

```text
UI(n) = shell.used + sum(blink_window children.used)
growth(n) = UI(n) - UI(0)
mean after first = (UI(6) - UI(1)) / 5
```

The outer window manager, GUI service donations, nested init, other services and QEMU are outside this expression. The recorded `wm` value is available separately. The worker totals use the worker accounts alone. Retaining those distinctions avoids billing each view for the entire desktop.

### Measured growth

The figures below are UI charges in MiB. Each entry includes the shell. Separate rows also include the sum of the external window processes at that checkpoint.

| UI arrangement | 0 | 1 | 2 | 4 | 6 |
|---|---:|---:|---:|---:|---:|
| Shared GUI views | 25.69 | 27.20 | 27.20 | 28.83 | 30.97 |
| Flat DOM | 25.69 | 27.20 | 27.20 | 28.83 | 30.97 |
| Separate cards | 25.69 | 46.60 | 69.25 | 113.22 | 155.03 |
| Stock Tasks | 25.69 | 63.90 | 103.86 | 181.13 | 256.50 |

For a direct comparison of marginal costs, subtract the one-panel charge from the six-panel charge and divide by five. This gives **0.754 MiB** for shared panels, **21.687 MiB** for separate cards and **38.520 MiB** for stock Tasks. These averages include changes in the shell's own storage. They are estimates from one growth sequence per configuration. The per-process assignment limit does not measure the incremental cost.

The flat and shared charges agree at every listed checkpoint, and so do the shell's capability counts of 112, 118, 118, 123 and 131. One to two cards produced no additional measured charge. That can happen when existing storage satisfies the new requests. Additional views may still cost resources at the GUI server. The equality of these accounts cannot establish zero system cost.

At six independent cards, the shell used 29.594 MiB and the six views used 125.438 MiB. Each independent UI accounted for 20.906 MiB. Adding these gives 155.031 MiB before rounding the terms. Subtract the 30.969 MiB shared configuration to get **124.06 MiB** of avoided UI charge. The six separate workers also used 34.523 MiB. The shared diagnostic does not execute six worker applications. Keeping workers in a future implementation would preserve their cost.

The common card content is static. For the more complete Tasks workload, the six window processes alone cost **226.90 MiB**. They retain Studio and the app view, running with empty task lists. These are separate installations with different package IDs. The result differs from the original study's single larger tile after a task was added.

The last shared checkpoint returned to an empty screen. The screenshot matched the original empty frame, but shell usage was still 30.973 MiB and 131 caps. The flat control also retained this much. The shared run returned to zero extra layers. The native code explicitly removed the excess GUI views in `Desktop::present`. Recovery of private memory is a separate event. One cycle cannot distinguish cache retention, reusable allocator capacity and a leak.

## 4. Consequences for an implementation

For trusted panels belonging to one application, the existing Atlas path is the simplest way to demonstrate a low marginal cost. Keep independent workers and give each trusted view a separate subtree in the shared document. The renderer can receive snapshots and direct actions to the corresponding worker. The test shell currently renders repeated content without that data path. An implementation would have to establish the routing explicitly.

1. Establish view identity and worker routes in the trusted manager. Do not accept a caller-supplied service name as authority.
2. Render one subtree per authorized view. Keep focus, selection, scroll state and geometry per view. Publish rectangles from the layout results. Moving a slice independently requires updating its source offset and input coordinates.
3. Record the worker epoch and view identity on each operation. Detach subscriptions and discard references on close. Exercise worker restarts and simultaneous edits.
4. Compare the same worker population under both display arrangements. Repeat opening and closing the six views and measure whether later cycles reach a plateau. Keep the worker accounts separate and include GUI server usage in the system comparison.

The simplest alternative is to keep all views in the background document. Its client RAM was identical here. Use separate GUI views when independent native placement or stacking is needed. For applications requiring independent memory protection or failure recovery, use separate PDs. Multiple page objects in one process would add another choice, with a different memory cost that these measurements cannot predict.

The experiment does not establish CPU savings. Atlas paints a fixed 1920 × 1080 surface, which contains 8,294,400 bytes at four bytes per pixel. `Desktop::present` refreshes its bounds. Repainting that surface for frequent small updates may matter even if the incremental RAM cost is small. Test input latency and refresh traffic before making this the default.

## 5. Replay and audit

Use the same image and checkout instructions as the first guide. All new scripts live under GENODE-061. The archived results can be checked without QEMU from the ticket directory.

```sh
python3 -B scripts/08-growth.py | cmp - sources/growth.txt
```

For a new run, use a clean replay directory with the original image available. The runner expects unused trial names. Start in the ticket root in tmux. Execute the commands sequentially because the guest shares a lock and forwarded port.

```sh
s=$PWD/scripts
cd /home/manuel/code/others/sculpt-lab/source
python3 -B -u "$s/02-run.py" --static noscript
python3 -B -u "$s/02-run.py" --static \
  empty plain one row grid rules32 rules1024
python3 -B "$s/06-static.py"
python3 -B -u "$s/02-run.py" --views \
  shared1 split1 flat1 studio1
python3 -B "$s/07-collect.py"
python3 -B "$s/08-growth.py"
```

- `documents.py` generates the fixed inputs. `06-static.py` checks the deployed input hashes and the interior of the three grid frames. The no-script case is a negative control. The replay recognizes the startup rejection directly.
- `05-atlas.ts` implements the diagnostic scene using the existing Genode bindings. `multiview.py` builds the temporary documents, starts independent package instances and coordinates the samples.
- `07-collect.py` records frame markers, raw component samples and whole-screen and tile fingerprints. Its sample arrays contain step, shell bytes and caps, wm bytes and caps, and outer Fleet bytes and caps, in that order. The outer report is distinct from the nested child report.
- `08-growth.py` checks the ordered workloads, child identities, layer events, scene equivalence and retained PNG identities, then calculates the totals. `sources/static.json`, `sources/views.json` and `sources/growth.txt` retain the evidence.
- `sources/screenshots/shared-4.png` and `split-4.png` show six simultaneous cards. The suffix is the checkpoint index. `studio-4.png` shows six independent Tasks windows.

### Later

- Test six independently editable panels with private workers connected to a trusted shared renderer.
- Measure native GUI server allocations and compositor traffic during moving and resizing.
- Measure independent Blink pages only after introducing explicit page ownership and lifecycle management.
