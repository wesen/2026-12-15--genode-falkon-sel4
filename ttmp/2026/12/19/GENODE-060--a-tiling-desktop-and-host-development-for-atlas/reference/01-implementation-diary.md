---
Title: Implementation diary
Ticket: GENODE-060
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/atlas-tiling/repos/gems/experiments/desktop_shell/ui/tiles/layout.ts
      Note: Tiling policy
    - Path: abs:///home/manuel/code/others/sculpt-lab/atlas-tiling/repos/gems/experiments/host/README.md
      Note: Use, fidelity and the native messages the shell needs
    - Path: abs:///home/manuel/code/others/sculpt-lab/atlas-tiling/repos/gems/experiments/host/fleet.mjs
      Note: Host runtime for the Fleet manager and workers
    - Path: abs:///home/manuel/code/others/sculpt-lab/atlas-tiling/repos/gems/experiments/host/shots/verbs/index.js
      Note: Publishing verb
    - Path: abs:///home/manuel/code/others/sculpt-lab/atlas-tiling/repos/gems/experiments/workspace/ui/kit.tsx
      Note: Widgets for application views
ExternalSources: []
Summary: A tiling shell, a widget kit and a way to run the desktop on the development host
LastUpdated: 2026-12-19T20:08:06.799485062-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

Screenshots are in `sources/screenshots` and in the [Atlas shots gallery](https://apps.slop.f.scapegoat.dev/atlas-shots), which is private to the owner. Code is on branch `atlas-tiling` in `~/code/others/sculpt-lab/atlas-tiling`, created from `7f7105d`. Nothing is committed yet.

## Step 1: Read the desktop and recommend a direction

The request was an analysis first. I read the Atlas shell, its native host, the Blink input bridge, the Studio applications and the GENODE-019, 036, 041 and 048 documents. Recent guest screenshots showed the practical problem: seven windows of fixed size, two of them readable.

The recommendation was to keep the native half of Atlas, replace its interface with a tiling one, and give applications a shared toolkit.

### Prompt Context

**User prompts (verbatim)**

> Check out this repo and what it's about, and make a list of suggestions around:
>
> - making a tiling iwndow manager and keybard shortcuts instead of i think atlas
> - improve the current applications / maybe developing a JS toolkit to create a coherent widget look for applications.
>
> Analyze, think, and then report back to me here in this chat

> make a new worktree and branch, btw

> I kind of want an elegant / minimalist / kind of retro (think smalltalk UI) / clean swiss look

**Assistant interpretation:** Understand the system, then propose a window manager and a toolkit in that style.

**Inferred user intent:** A desktop that is driven from the keyboard and looks like one system.

### What I did

- Created the worktree from the committed HEAD. Another session was changing `blink_window/main.cc` in `source`, so its uncommitted files stayed there.
- Traced keys from nitpicker through `wm` and `atlas.cc` to `document.cc`.

### What I learned

These come from reading the source. No guest was started.

- `blink_key` in `document.cc` sends every key with `kNoModifiers`. `ctrlKey` and `shiftKey` are never true in a guest document. Ctrl+Shift+N from GENODE-048 can therefore not work there. Its report already says that the guest run used the button.
- `sculpt/gui/default` routes Super to the label `wm -> wm -> decorator`, and labels must match exactly. The Atlas session has a different label. Super probably reaches Atlas only while the shell has the focus.
- The bridge has no code for the wheel, the right button or the clipboard.
- `blink_window` fixes its area at start. `atlas.cc` accepts a new size only for Sketch.

![Atlas in the guest before this work](../sources/screenshots/00-guest-before.png)

*Figure 1. The guest before this work, from GENODE-049.*

## Step 2: Run the real Fleet on the host

The host now runs the desktop without an image. The manager, the workers and the packages are the files the guest runs. They reach Genode through one function, `host(op, token, text)`, so that function is all `fleet.mjs` has to supply.

### Prompt Context

**User prompt (verbatim):** "it would be good to have a way to develop on the host as well."

**Assistant interpretation:** Also a go-ahead for the prototype offered in Step 1, with the host environment first.

**Inferred user intent:** Short edit cycles for the shell and the applications.

### What I did

- `host/fleet.mjs` gives each component its own V8 context and follows `services/include/agent.h`: one pending request per session, 64 KiB, labels attached by the host.
- `host/records.mjs` follows `services/include/database.h` with Node's SQLite.
- `host/shell.js` checks scenes like `present()` in `atlas.cc`. It clips each application iframe to the region the scene leaves visible.
- `host/dev.mjs` builds, serves and watches. A changed package goes through the manager's own `reload`.
- `host/guest.js` drops the input that the native bridge drops, and logs it.

### Why

- GENODE-030 already replayed the bundles in Node contexts. A mock of the interface alone would have hidden the manager's ordering and its limits.
- The shortcut in GENODE-048 passed its host test and cannot work in the guest. A host environment that accepts more than the guest would repeat that.

### What worked

- The first run started Indexer, Notebook, Files and Monitor in dependency order and returned their snapshots.
- Saving a stylesheet produced `reload version=2` in the Console's own log.

### What didn't work

- My first Atlas capture was wrong. I opened both shells against one server and the tiling shell had resized Atlas's windows. Each capture now has its own server, and the README says to open one shell at a time.

![Atlas on the host](../sources/screenshots/00-atlas-on-host.png)

*Figure 2. The unchanged Atlas shell on the host. The application content already has the new look, because all shells share the Studio document.*

## Step 3: Tile the windows and share one look

`tiles/layout.ts` is a plain module: windows in, rectangles out. Columns hold stacked or split windows. Widths snap to twelve columns of 160 px and rows to 24 px, which divide 1920 by 1080 exactly. Windows are known by application name, so a restarted one returns to its place.

Applications receive the widget kit as `UI`, next to `React`. The kit lives in the shared document, so packages stay far below the 64 KiB channel and a restyle does not redeploy them.

### What I did

- Wrote `layout.ts`, `commands.ts` and the shell in `desktop_shell/ui/tiles`. One command table feeds the keys, the palette and the list of shortcuts.
- Wrote `tokens.css`, `kit.css` and `kit.tsx` in `workspace/ui`. Ported Files, its editor and Monitor. The other applications kept their layout and lost their private colours.
- Removed the Studio header, breadcrumb and footer from independent windows. The title bar already names them.

### What worked

- 4,000 random layout commands left no overlap, no gap and no lost window.
- With `--fixed --native` the shell crops or pads windows that cannot resize. That is what today's guest would show once cropping is accepted.

![Windows that cannot resize](../sources/screenshots/06-cropped-native-windows.png)

*Figure 3. Fixed windows: Web is cropped, the others are padded with the screen pattern.*

![Three columns](../sources/screenshots/08-three-columns.png)

*Figure 4. Three columns of 640 px.*

### What didn't work

- **Typing after New file was lost.** The name field mounted while the command was still pending, so it was `disabled` and could not take the focus. It is now read-only during that time. The test had missed it because `fill()` sets a value without the focus. It types on the keyboard now. A screenshot showed the bug.
- **The selected row lost the focus** after a visit to another window. This came from the host, not the application: Chrome clears the focused element when the focus moves between iframes, and separate guest processes do not. `view.js` restores it.
- **Tests failed on a busy machine** (load average 16.8). `shell.js` returned the focus one tick late, which is now synchronous, and fixed waits became polling.

### What warrants a second pair of eyes

- `add()` in `layout.ts` decides when a returning window may take the focus.
- `present()` in `shell.js` accepts layers smaller than their window. `atlas.cc` does not yet, so the tiling shell cannot run in a guest as it is.

## Step 4: Publish screenshots and add colour

The gallery is a small slop app with its own command-line verbs. A verb cannot read files, so `add` takes base64 on stdin and stores it in parts below the 256 KiB document limit.

Colour belongs to the type and says what a word is: keys magenta, numbers teal, types violet, live states green. Inverted rows use the neon version of the same hue.

### Prompt Context

**User prompts (verbatim)**

> take screenshots for the diary and the final report

> and make a local `slop help --all` app to publish screenshots as you go with a little jsverb CLI tool.

> give me the url once published.

> you can add colors with a subtle palette elegant neonvaporwave, mostly on font color or so

**Assistant interpretation:** "Local" is the slop remote of that name, `slop.f.scapegoat.dev`, which runs on this machine. The CLI's default remote is a public server and is never used.

### What I did

- `host/shots` holds the app, `host/shoot.mjs` captures and `host/publish.mjs` pipes a PNG into the verb.
- Created the store `atlas-shots` and mounted it at `/atlas-shots` without any grant.
- A test computes the contrast of every text colour: at least 4.5 on paper and 7 on ink.

### What worked

- The page ran in a headless browser against the stored documents and rebuilt the images at 1,920 px. I did not open it in a signed-in session.

![The desktop with the palette](../sources/screenshots/10-vaporwave-desktop.png)

*Figure 5. Files has the focus. Its selected row uses the neon tones.*

![Palette](../sources/screenshots/09-vaporwave-palette.png)

*Figure 6. The palette starts applications and runs commands.*

## Step 5: Tint the titles of other windows

White titles merged with the content of neighbouring tiles. They now carry a pale tint of the stripes.

### Prompt Context

**User prompt (verbatim):** "give inactive tiles a slight color menu bar too, to better view tile boundaries"

### What didn't work

- The contrast test refused the first tints: `key on bar-a 4.42`, then `key on bar-b 4.27`. Computing the ratios gave `#fbe2f1` (4.61) and `#ece5fc` (4.59).

![Tinted titles](../sources/screenshots/11-tinted-titles.png)

*Figure 7. Five applications in three columns.*

## Step 6: Make the active tile obvious

Other windows now recede: pale titles, light borders and a dimmed interior. The active tile has a dark two-pixel frame.

### Prompt Context

**User prompt (verbatim):** "mute the menu bars / borders of inactive tiles a bit more, so there is some contrast to see the active tile. potentially dim the entire tile."

### What was tricky to build

- The shell cannot put a translucent layer over a window, because the layers of a scene are opaque. Each window therefore dims itself. `atlas.cc` already reports the focus, the native host passes it to Blink, and `client.tsx` sets a class on `focus` and `blur`.
- `blink_start` gives every document the focus. In a guest, a window that never had the keyboard may stay bright until it first loses the focus. I have not checked this.

![Active tile](../sources/screenshots/12-active-tile.png)

*Figure 8. Monitor has the keyboard.*

## Step 7: Settings

Super+, opens a small menu: gap, other tiles, active tile, ground, colour and background. The Fleet manager stores the choice and passes it to every window.

### Prompt Context

**User prompts (verbatim)**

> and maybe a slight gap (or maybe we can make it all configurable, honeslty)

> like, a little settings menu with a variety of options

> don't forget to publish, huh

### What I did

- `tokens.css` now has a base palette per ground. Every other colour derives from it with `color-mix()`, so dimming, night and plain are a few numbers each.
- `layout.tiles()` takes a gap. Stacked titles stay together.
- `manager.js` accepts `{op:'desktop',action:'look'}`, saves it with the desktop and sends `look` to each window's worker. A worker that is busy hears of it when it waits again. `worker.js` adds it to every view reply.

### Why

- The menu leaves the keyboard with the current window, so it previews active and other tiles. Super with the arrow keys works because the shell receives those chords wherever the focus is.

### What worked

- Contrast passed in all 24 combinations of ground, colour, dimming and focus. The minimum is 4.5, and 3 for windows set to Dim.

### What didn't work

- My first expected sizes and the first gap test were wrong, the layout was right.
- A screenshot showed three faults that the tests had missed: the current choice was not marked, the hint was cut off, and the Settings button took the colour of the neon frame through a shared class name. The first one has a test now.

### What warrants a second pair of eyes

- `tell()` in `manager.js` uses the worker's one command slot. A call that arrives in that moment fails with `provider unavailable`, as it does for any busy worker.

![Settings](../sources/screenshots/13-settings.png)

*Figure 9. The settings menu with the standard look.*

![Night, neon and sunset](../sources/screenshots/14-night-sunset.png)

*Figure 10. The same desktop with other settings.*

## Step 8: Mark the chosen setting with type

The inverted blocks in the settings menu were too heavy. The chosen option is now bold and magenta, the others are dim.

### Prompt Context

**User prompt (verbatim):** "I'd rather we use font color / weight to show the selected option, instead of this visually heavy select highlight"

### What didn't work

- A hidden bold copy of each label reserves its width, so that a row does not move when the choice changes. The test still measured a shift of one pixel. The first row was wider than the panel and flexbox squeezed it, which also put "None" 4 px left of the options below. The panel is now 432 px wide and its options do not shrink.

![Settings, chosen option in type](../sources/screenshots/15-settings-type.png)

*Figure 11. The chosen options in bold magenta.*

## Step 9: Mark every selection with type

Lists, tables, the palette and the Console list now use the style of the settings menu. The selected row has a bold magenta name on a faint band. A list without the keyboard shows its selection in bold only.

### Prompt Context

**User prompt (verbatim):** "can we use the same style for the selected row in the other apps?"

### What I did

- Changed `kit.css`, `shell.css` and the palette. Tables reserve the bold width of the first column, and a test checks that the columns stay in place.
- The inverted ground remains for the active title, the number of the current space and a button while it is pressed.

![Selection in type](../sources/screenshots/17-selection-in-type.png)

*Figure 12. Monitor has the keyboard. Files shows its current place in bold only.*

## Step 10: A package for the widgets, and React in applications

The widgets are a package now, `@atlas/ui`. Views use ordinary imports, and an application can live in any directory.

### Prompt Context

**User prompt (verbatim):** "ok, can we define a reusable package for the UI that can be reused across apps? can we deploy apps on sculpt-os that say, use react?"

### What I did

- `workspace/ui` has a `package.json`. `workspace` and `desktop_shell/ui` link it.
- `studio/build.mjs` maps `react`, `react-dom` and `@atlas/ui` to values that the Studio document passes to the view. Other libraries become part of the package. A misspelt widget, `react-dom/client` and a package that is too large are errors with a reason.
- `dev.mjs --app <directory>` runs an application from anywhere. `ui/example` is a complete one.

### What I learned

- React applications could be deployed before this. The document has always passed `React` to a view. A package built now, with React, React Redux, Redux Toolkit and an icon library, ran in the Studio document of `7f7105d` in Chrome. It has 33 KB of the 64 KiB that a package may have. I have not installed it in a guest.
- An application that imports `@atlas/ui` needs an image with the new document.

## Step 11: The design system, and applications that work

The widgets became atoms, molecules and organisms, and every Studio application uses them. The applications gained what they lacked for daily use.

### Prompt Context

**User prompt (verbatim):** "Ok, then create a shared "OS widget design system" (atoms/molecules/organisms) and then make the apps (todo, editor, etc...) actually work and look good, isntead of looking like nerd-hack-ui"

### What I did

- **Look:** three sizes of type, more space, faint grounds in place of outlines, and plain words in place of `epoch`, `revision` and `_ui`. The neon line means typing, done or progress.
- **Widgets:** a new application that shows every part with its states.
- **Tasks:** rename, delete, clear the done ones, undo. 100 tasks instead of 40.
- **Notebook:** delete with undo, search while typing, a reading view, notes of 8,192 characters instead of 2,048. Leaving a note saves it first.
- **Files:** saves while you type and keeps the cursor. Asks when another application changed the file.
- **Console:** coloured code with line numbers and indentation. The starter project uses the widgets.
- **Monitor and the Relay dashboard:** one row per application, and its share of the total.
- Database schemas and permissions are unchanged, so the manager can reload these packages in place.

### What didn't work

- The first automatic save of a new note removed the cursor, because the save changed the React key of the editor. Typing went nowhere.
- "New file" waited for the service. On a loaded machine the first keys were lost, in about one run of six. The window now opens it without the service. 18 runs under load passed after that.
- The runtime replaced the message of every failed action with "invalid request". `worker.js` now returns the message.
- The host served no window for projects written in Console.

### What warrants a second pair of eyes

- The order of saves in `files/editor.tsx` and `notebook/view.tsx`.
- `Code` inserts text with `document.execCommand`, to keep the undo history. I have not tried it in the guest's Blink.

![Applications on the design system](../sources/screenshots/19-apps-on-the-design-system.png)

*Figure 13. Tasks, Notebook, Monitor and Files.*

![At night](../sources/screenshots/20-apps-at-night.png)

*Figure 14. The same applications with other settings.*

![Atoms](../sources/screenshots/25-atoms.png)

*Figure 15. The Widgets application.*

![Code](../sources/screenshots/24-code.png)

*Figure 16. The code editor in Console.*

## Step 12: Tighter

The applications take about a third less height, with the same parts and colours.

### Prompt Context

**User prompt (verbatim):** "make it all a bit more tighter / condensed, without losing the elegance"

### What I did

- Text is 13 px on an 18 px line, rows are 28 px instead of 36 to 44, controls 26 px instead of 32.
- Back button, title and note of a window share one line.
- The edge of a window is 12 px, the same as that of its title in the shell. A test compares the two.
- `--edge`, `--row`, `--control` and `--field` in `tokens.css` set the density of every application.

### What didn't work

- The first full run failed in four places at a load average of about 40, caused by other programs, and my limit of 58 seconds cut it off. One test after another, all passed at a load of about 30.

![Before and after](../sources/screenshots/29-before-and-after.png)

*Figure 17. The old spacing on the left, the new one on the right.*

## Step 13: The new applications in a guest

The applications, the Studio document, the worker and the manager ran for the first time on Genode, still under Atlas. No native code was compiled. The image is the Fleet image of GENODE-055 with its JavaScript replaced.

The run also settled an earlier claim: an application with plain React and Redux installs and runs on the unmodified image.

### Prompt Context

**User prompt (verbatim):** "build and qemu run"

**Assistant interpretation:** Build an image from the worktree, boot it in QEMU and use the result.

**Inferred user intent:** See that the host work holds on the real system.

**Commit (code):** 55bc41a, 85ef38d, 07e702a, da2d42b, 82817eb (the state that ran)

### What I did

- `01-modules.sh` builds the four JavaScript and HTML modules of a checkout. `02-image.sh` copies an image and replaces files in its third partition with `debugfs`.
- Built the modules of `7f7105d` first and compared them with those in `fleet55.img`.
- Booted `atlas60a.img` as `run60a`, installed nine applications and started six.
- Clicked through Console with `05-mouse.py` and typed into its code editor.
- Booted the unmodified `fleet55.img` as `old60` and installed the plain React application there.

### Why

- A relink of `blink_window` was not possible. GENODE-059 had removed `source/build/blink/out`, and the saved `libdocument.a` files are thin archives without 10,376 of their 10,377 members. I estimated most of a night for a Blink build on this machine and did not start one.

### What worked

- All four modules of `7f7105d` were identical to the template, so the image differs only by this branch.
- The guest was up after 46 s. Six windows reached `ready`.
- The Console editor kept its indentation and highlighting in the guest.

### What didn't work

- `05-mouse.py` failed with `StopIteration`. Its path to the GENODE-019 script had one `..` too many. Until that was fixed, the keys meant for Console went to another window.

### What I learned

- `color-mix`, container queries and `execCommand` work in the ported Blink.
- Raster of an 800 × 768 window took 19 to 30 ms.

### What was tricky to build

- Proving that the host build and the packaged one agree. The byte comparison with `7f7105d` was the cheapest way.

### What warrants a second pair of eyes

- `02-image.sh` writes to a copied ext2 partition with `debugfs`. It reads every file back and prints its hash.

### What should be done in the future

- Nothing beyond the open work below.

### Code review instructions

- Run `scripts/01-modules.sh CHECKOUT OUTPUT .` on `7f7105d` and compare with `/depot/lab/raw` in `fleet55.img`.

### Technical details

- `blink_window`, Chromium and the kernel came from the packaged image. Only JavaScript, HTML and CSS came from source.
- The image boots "Genode on base-hw", Sculpt 26.10-2-gc0cc72e, with 2 vCPUs and 12,288 MiB.

![Plain React on the unmodified image](../sources/screenshots/30-react-on-the-old-image.png)

*Figure 18. React 19 and Redux on the image of GENODE-055, without any change to it.*

## Step 14: Tiles on Genode, and a switch between the window managers

One image now holds both window managers. Super+W changes between them while the windows stay open, and the choice survives a hard reset. Tiles needed no native change: the shell covers what sticks out of a tile, tells each application how much of it is visible, and receives Super through the key map.

Two mistakes about where Sculpt reads its configuration cost two boots. The tests found one old fault in the layout and one new collision in the manager.

### Prompt Context

**User prompt (verbatim):** "and we can switch between either window manager?"

**User prompt (verbatim):** "commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)"

**Assistant interpretation:** Put both shells into one image, switch while running, remember the choice. Commit in logical parts.

**Inferred user intent:** Try the tiling desktop without giving up Atlas.

**Commit (code):** 1c1f2c0, 0189eab, 081408d, 37aab70

### What I did

- `desktop_shell/ui/switch/switch.js` holds both bundles as functions. A switch removes the listeners and waiting requests of the old shell, gives React a new root, swaps the styles and replays the last list of windows.
- `sculpt/event_filter/default` makes Super count as Ctrl and AltGr together and gives the keys private characters: U+E000 plus ASCII, U+E100 with Shift.
- Tiles publishes every window at its full size. The edges of a tile and the tiles after it cover the rest.
- The new `area` action tells each window its visible part. `client.tsx` sets the size of the document from it, and the widgets use container queries.
- `host/shell.js` now refuses layers that differ from the size of their window, as `atlas.cc` does.
- Files creates the file when Enter follows its name.
- `06-desktop.sh` builds the image with both shells, the key map and Inter. `07-fill.mjs` installs the applications and the sample content.

### Why

- All of this avoids a Blink build. `atlas.cc` accepts only layers of the exact window size, and the bridge passes no modifiers.

### What worked

- The stricter host refused the first scenes of the new Tiles at once (`layer bounds 0,4,1080,635,5`): the edges had no `position`. The guest would have shown nothing.
- In the guest: Super+H, Shift+H, arrows, palette, settings, night ground, switching both ways, a click on New file, typing and saving.
- After `system_reset` with Atlas chosen, Atlas came back and `genode.txt` still read "Hi".

### What didn't work

- **Super did nothing, first boot.** The overlay was in `/config/26.08`, after the `VERSION` file of the checkout. The core image says 26.10.
- **Super did nothing, second boot.** The overlay was `event_filter/default`. The filter reads `child/event_filter`. The other file is only its source when an image is built. Super with an arrow worked in both boots, which separated the routing from the key map.
- **`missing notebook.openfile`** from `07-fill.mjs`: I had started Files without Notebook, which it imports.
- **A restarted window joined its neighbour's column** if it had had a column of its own. The old default of two columns hid this in the tests. Two new tests failed on the old layout and pass on the new one. They also cover windows that all closed, where the focus could point past the last column.
- **`provider unavailable`.** Telling a window its area occupies its service for a moment, and a call at that time was refused. My change introduced this. A new test failed before the fix in `manager.js` and passes after it.
- The Notebook test failed once with `SyntaxError: "undefined" is not valid JSON`. The manager refuses a service that is still working, which is older behaviour. The helper in `test-apps.mjs` now asks again for five seconds.
- Six browsers at once at a load of 44 ran into my limit of 50 seconds (`cancelled 1`). Two at a time passed.

### What I learned

- The decorator route of `gui/default` already reaches the desktop. It needs no new rule.
- A global key sends everything up to its release to its receiver, so characters are enough to tell chords from text.

### What was tricky to build

- Two React applications in one document that can each be started again. Every listener has to be recorded, and a reply has to reach the shell that asked.
- Held keys repeat as pairs of press and release. `switch.js` ignores repeats, so that Super+Q cannot stop several applications.

### What warrants a second pair of eyes

- `chord` handling and the 120 ms repeat rule in `switch.js`.
- `a.telling` in `manager.js`: a call waits for the window to hear of a change.
- Ctrl and AltGr pressed together also give the private characters. An application that wants that combination would receive them.

### What should be done in the future

- See the open work below.

### Code review instructions

- Read `switch/switch.js`, then `fit`, `body` and the `edge` slices in `tiles/main.tsx`, then `tell` and `invoke` in `manager.js`.
- `node --test test.mjs` and `node --test test-apps.mjs` in `host`.

### Technical details

- Host: 25 and 8 passed, 0 failed. Both `tsc --noEmit` runs were clean. The original Atlas test printed its three PASS lines.
- `desktop60.img` was built from 081408d, sha256 `cc1533d91ca3fc8081546ecd9b0ab7547db033fc9c31b8ddb3982365b012add6`. Commit 37aab70 only adds to a test.
- Boots to the first frame of the shell took 18 to 53 s, depending on the load of the machine.

![Tiles on Genode](../sources/screenshots/31-tiles-on-genode.png)

*Figure 19. Tiles in Sculpt, with the native Sketch window on the left.*

![Palette](../sources/screenshots/35-palette-on-genode.png)

*Figure 20. The palette, opened with Super+Space.*

![A new file](../sources/screenshots/32-files-on-genode.png)

*Figure 21. A file created with the mouse and the keyboard.*

![Settings](../sources/screenshots/33-night-on-genode.png)

*Figure 22. The night ground, chosen with Super and the arrow keys.*

![Atlas](../sources/screenshots/34-atlas-same-windows.png)

*Figure 23. The same windows after Super+W.*

## Step 15: Pull request and cleanup

The branch is pushed and has a pull request in the private repository. The ticket keeps one image and one guest disk.

### Prompt Context

**User prompt (verbatim):** "ok PR once done"

**Assistant interpretation:** Push the branch and open a pull request after the checks pass.

**Inferred user intent:** Review the work as one change.

**Commit (code):** 37aab70

### What I did

- Opened https://github.com/wesen/genode-sculpt/pull/1 from `atlas-tiling` to `sculpt-source`: nine commits, 90 files. `origin` is Genode's own repository and received nothing.
- `03-run.sh` takes `gtk` or `sdl` for a window and continues an existing guest disk. Tested with `gtk` on a virtual display.
- Removed `atlas60a.img`, `both60c.img`, `volume55`, the overlays `run60a`, `old60` and `both62`, the extracted modules and the frames.

### Why

- The lab rules ask for one runnable desktop and no intermediates.

### What worked

- `git merge-tree` with `sculpt-source` reported no conflicts.

### What didn't work

- `03-run.sh` said "up after 0 s" for a resumed guest, because it read the log of the run before. It clears the log now.
- A guest that was killed left its sockets, and the next boot refused to start without a message. The script removes a socket if no process listens on it.

### What I learned

- The tmux server keeps its own environment, so the script has to pass `DISPLAY`.

### What was tricky to build

- Nothing.

### What warrants a second pair of eyes

- The removal of sockets in `03-run.sh`.

### What should be done in the future

- Remove `sources/local/desktop60.img` and `final60.qcow2` together, once a later desktop replaces them. The second needs the first.

### Code review instructions

- The description of the pull request lists where to start.

### Technical details

- Run it from the checkout `atlas-tiling`: `bash scripts/03-run.sh desktop60 final60 gtk`, with the script of this ticket.
- `sources/local` went from 3.5 GiB to 1.1 GiB. Free space on the disk went from 148 to 151 GiB, other programs included.
- Retained: `desktop60.img`, its overlay `final60.qcow2`, serial logs and a link to `fleet55.img`, which belongs to GENODE-055. `06-desktop.sh` rebuilds the image from it in about 10 s.

## Step 16: A Blink build on two machines

Windows now resize, and a document receives modifiers, the wheel, all buttons and the clipboard. That needed a full Blink build. It ran with distcc on `uu` over Tailscale and took 81 minutes. Blink, `blink_window` and `wm` in this desktop are compiled from the source of this branch. The kernel, the other drivers and Sculpt's core come from the retained GENODE-055 image.

### Prompt Context

**User prompt (verbatim):** "yes"

**Assistant interpretation:** The answer to this question of mine: "Want me to run the Blink rebuild overnight to add real window resizing, the mouse wheel, right button and clipboard?"

**User prompt (verbatim):** "run it with distcc on uu on tailscale"

**Assistant interpretation:** Use the compiler that GENODE-010 staged on `uu`, through the `uu` host of the SSH configuration.

**Inferred user intent:** Applications that fill their tiles and behave like those of other desktops, without a night of waiting.

**Commit (code):** 0146381, 693dfa4

### What I did

- `document.cc`: `blink_resize`, `blink_button`, `blink_wheel`, `blink_key` with modifiers and repeats, and `AppClipboard`, a text-only `ClipboardHost`.
- `local_input.h`: modifier state, buttons, wheel and repeats from Genode's input events.
- `main.cc`: buffers that only grow, sizes from `wm`, and Genode's `clipboard` ROM and Report.
- `atlas.cc`: sizes for `fleet/*` windows. Each report repeats all sizes it asked for.
- The desktop reads Super from `metaKey`, and `Menu` and `List` open a menu on a right click.
- Scripts `08-prepare.sh`, `09-compile.sh` and `10-link.sh` build from a checkout with linked sources.

### Why

- The output tree of the earlier builds was gone, so each native change needed a full build. These changes went in together.

### What worked

- The probe object was identical on both machines. 18,260 steps ended with `COMPLETE`, `EXIT 0` and no failed step.
- Checking `document.cc` with `-fsyntax-only` as soon as the generated headers existed found its only error 50 minutes before the build ended: `layout_block.h` was missing.

### What didn't work

- `08-prepare.sh` without `--browser` stopped at a missing `components/sync/protocol/app_list_specifics.proto`. GENODE-016 keeps the archives that Genode's Chromium lacks.
- The first run used 16 jobs and left `uu` at a quarter of its load. I restarted it with `-j32 -l 40`.
- My early check reported "a step failed" for a build without failures. It tested the exit status of `cut` instead of `grep`.

### What I learned

- The two resource packs belong to one build of Blink. See the next step.
- Generators, host tools and archives run on this machine whatever the number of remote jobs. `uu` was idle during those phases.

### What was tricky to build

- `wm` only reads the last `resize_request`. Two windows that change at once need one report with both sizes.
- `event_filter` repeats a held arrow key as a character of the private area. The old code typed those characters into the text. The repeat now belongs to the last pressed key.

### What warrants a second pair of eyes

- `AppClipboard` is installed with `SetBinderForTesting`, because this port has no browser process.
- The limit of 256 KiB for the clipboard, and that `wm` only connects it to the focused window.

### What should be done in the future

- Images in the clipboard.

### Code review instructions

- Read `document.h`, then `local_input.h`, then the diff of `document.cc`.

### Technical details

- `bash scripts/08-prepare.sh ../source`, then in tmux `bash scripts/09-compile.sh ../source 32`, then `bash scripts/10-link.sh ../source DIRECTORY`.
- 22:32 start, 22:54 step 8,718, 23:13 `document.o`, 23:53 end. Linking takes 37 s.
- `blink_window` grew from 135,391,160 to about 135,444,000 bytes, with the same libraries and segments.
- Link flags as in GENODE-053: `CC_OPT_main=-DFLEET_TRIM` and the `split.ld` of its `03-unwind.py`.

## Step 17: Four faults that only a guest shows

The first boot restarted the shell in a loop, and later frames showed three faults that no text check had found. All are fixed. The last image passes every check of the two new guest scripts.

### Prompt Context

**User prompt (verbatim):** See Step 16.

**Assistant interpretation:** Test the native changes in QEMU and fix what fails.

**Inferred user intent:** A desktop that can be used, not only compiled.

**Commit (code):** 4443852, 9927680, 3d52995

### What I did

- `11-input.sh` types, copies, pastes and undoes in a guest, and compares the stored document. It reads the focus from the log of the shell.
- `12-scroll.sh` uses the wheel, a double click, the corner of a window in Atlas, Super alone and the way back to Tiles.
- `13-wm.sh` builds `wm`.
- Extended the host tests: positions and sizes across a switch, and a menu during a change of focus.

### Why

- The host has no nitpicker and no `wm`. Focus, buttons and sizes can only be wrong in a guest.

### What worked

- 26 tests of the desktop, 9 of the applications and the 3 original checks of Atlas pass.
- All 8 checks of `11-input.sh` pass. After `12-scroll.sh` the windows are where they were in both shells.
- Data was there after QEMU was killed and started again.

### What didn't work

- `Blink resource pack has no HTML stylesheet`, then `local document: shell startup`, in a loop. The image had the packs of the build before. They have the same size and other numbers. `10-link.sh` and `06-desktop.sh` now treat the program and its packs as one set.
- A click with the right or the middle button did not activate a window. nitpicker gives it the transient focus and takes it back on release, and the window that had the focus before is not told that it still has it. `wm` only reported the left button. It reports all three now.
- No menu appeared, because the test pressed the middle button. QEMU documents 4 as the right button of `mouse_button`. It is 2.
- Tiles forgot its arrangement on the way to Atlas and back. Each switch starts a new shell. `switch.js` now keeps what a shell wants to find again.
- Windows that opened behind another one stayed bright. Blink starts with the focus. They start without it now.

### What I learned

- nitpicker sends the wheel to the active window, not to the one under the pointer. On the host it is the other way round. I had told the user the opposite before I tested it.

### What was tricky to build

- After a quick switch to Atlas and back, a window still has the size of its tile. Storing that as its size in Atlas would lose the real one. A size only counts once the window has reached the size Atlas asked for.

### What warrants a second pair of eyes

- `_click_into_unfocused_view` in `wm/gui.h`. It only differs with the option `persistent_ids`.
- `Popup` waits 250 ms after a blur before it closes.

### What should be done in the future

- The arrangement of Tiles survives a switch, but not a restart.

### Code review instructions

- `switch.js` first: `memory`, `opened` and `settled`.
- Run `node --test test.mjs` and `node --test test-apps.mjs` in `host`.

### Technical details

- Guest checks: `06-desktop.sh native61 sources/local/blink61`, `03-run.sh native61 RUN`, `07-fill.mjs RUN`, `11-input.sh RUN`, `12-scroll.sh RUN`. About two minutes.
- Image `native61.img`: sha256 151122749e2dc7834d3cd2da361aaae0268518cb5d0814305dac1a70afecd885.
- `blink_window`: acebe186a10d0d516d685bd20d3c2b1529d2034c241c02b23b75756c7d9f690e. `wm`: a40f3de6ed03d4c890d4391b97028c89afa0c64d03f1388f356ff49117303452.
- Screenshots 36 to 39 in `sources/screenshots`.
- Retained: the output tree `atlas-tiling/build/blink/out`, 2.4 GiB. With it, a change to `document.cc` takes minutes instead of 81. Remove it when the branch `atlas-native-input` is merged and no further Blink change is planned.
- Retained: `native61.img` with the guest disk `desk61.qcow2`, and `blink61/` with the program, its packs and `wm`. `desktop60.img` and `final60.qcow2` belong to pull request 1. Remove them together.

## Step 18: The memory work of sculpt-source, and the report

The branch now contains the six commits that `sculpt-source` gained during this work. With the options of GENODE-056 and GENODE-059, four windows use 166 MiB instead of 223 MiB. The vault has a report on the whole ticket.

### Prompt Context

**User prompt (verbatim):** "wr write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill). Commit and push the bsidian vault when done (go-go-parc vault). (with screenshots)"

**User prompt (verbatim):** "did you merge/rebase on main which has beeter memory? why are the memory figures placeholders? we did a lot of work on sparse alocation and instrumentation and stuff on main, not sure if you already have that"

**Assistant interpretation:** Write the report. Take over the memory work and measure it in this desktop.

**Inferred user intent:** One desktop with all of the recent work, and figures that can be trusted.

**Commit (code):** 6d17c73, 3eec5f7

### What I did

- Merged `47bd578`. The only conflict was in the constructor of `Window`. The page sampler now measures the whole painting buffer, which can be larger than the window.
- `10-link.sh … memory` links with `-DFLEET_TRIM -DFLEET_NATIVE -DFLEET_PAGED_TABLES -DFLEET_RECLAIM -DFLEET_FINE_PA` and the `tables.ld` of GENODE-056.
- `policy.js` gives windows `worker_libc.lib.so`, as the candidate of GENODE-059 did.
- `14-memory.sh` boots an image on a new disk, opens the sample desktop and stores the report of the manager. Four boots: new, old, old, new.

### Why

- The figures on the development host are constants, because Node has no accounting like that of a Genode component. Only a guest can answer the question.

### What worked

- After the merge, the kept output tree needed 6 steps instead of 18,260.
- Windows: 164.20 and 168.27 MiB with the options, 222.95 and 222.38 MiB without. Workers: 29.75 MiB in all four boots.
- Capabilities of the four windows: 867 and 875 with, 636 and 641 without.
- 26 and 9 host tests and all checks of `11-input.sh` and `12-scroll.sh` pass with the new image.

### What didn't work

- Steps 16 and 17 overstate one thing. The early syntax check found its error eleven minutes before Ninja reached `document.cc`. "50 minutes before the build ended" is true and says little.

### What I learned

- The last 24 of the 81 minutes compiled V8 for `host/mksnapshot`. No target code was left after minute 57, so more remote jobs would not have shortened the build. The Ninja log has the times.

### What was tricky to build

- Nothing.

### What warrants a second pair of eyes

- The comparison changes three options at once. GENODE-059 separates them.
- Whether the options should be the default. GENODE-059 had kept the normal settings.

### What should be done in the future

- Measure the speed of the windows with and without the options.

### Code review instructions

- `git show 6d17c73 -- repos/gems/experiments/blink/src/app/blink_window/main.cc` and `git show 3eec5f7`.

### Technical details

- Report: `go-go-parc/Research/2026/12/20/PROJECT REPORT - GENODE-060 - …`.
- Image `mem62.img`: sha256 f4fb24ba9747937d0716435475d687a76964d48b0a913e1dfd0aa8c7f680cb67, with the guest disk `desk62.qcow2`. They replace `native61.img` and `desk61.qcow2`, which are removed. `memory/` holds the program, its packs and `wm`.
- `blink_window`: bc7292e6ed5ab378a75eef45c1d556ca24c97b94e3e6da02a18d48a7cb4b0a86.
- The four reports are in `sources/memory`.

## Step 19: Review findings, and one pull request for everything

Pull request 1 now has all commits. An automated review of its first version had found three faults. All three were real and are fixed.

### Prompt Context

**User prompt (verbatim):** "PR push to PR"

**Assistant interpretation:** Push the native input and the memory work into the existing pull request, instead of opening a second one.

**Inferred user intent:** Review everything in one place.

**Commit (code):** 2 commits, up to d875ffd

### What I did

- Wrote a test for each finding, saw it fail, then fixed the code.
- Pushed `atlas-tiling` from 37aab70 to d875ffd and rewrote the description.
- Built `mem62.img` again with the fixes, under the same name.

### Why

- The first finding loses text. It should not wait for another round.

### What worked

- 28 and 9 host tests. All 8 checks of `11-input.sh` in the new image.

### What didn't work

- **Files lost the text** if the last save before closing did not arrive. `close` only looked for an error of the service, and a lost connection leaves none.
- **`reconcile` skipped a column.** It changed the list of columns while it walked through it. With three windows closed at once, the middle one stayed. The test with 4,000 commands did not notice, because it opens windows again in the same step and only checks areas.
- **A returning window took the focus** if it came back to the column in use. The test for this rule only had the other case.
- `gh pr edit` failed with `Projects (classic) is being deprecated`. `gh api -X PATCH` works.

### What I learned

- A random test is as good as the property it checks. Mine said "no gap, no overlap" and not "the same windows as before".

### What was tricky to build

- Nothing.

### What warrants a second pair of eyes

- `send` and `close` in `files/editor.tsx`. They now compare with the stored text.

### What should be done in the future

- Compare the set of windows in the random test.

### Code review instructions

- `git show d875ffd` and the commit before it.

### Technical details

- `mem62.img`: sha256 8fe26c31a9e2780573a7216f41b580b75fd3d399b213d910094e754c937c2ea7, with the guest disk `desk62.qcow2`.
- The report in the vault quotes `add()` as it was before this fix.

## Step 20: Second review round

The second automated review had one finding, again about lost text. It is fixed in Notebook and in Files. Checking the fix uncovered two faults of the test environment.

### Prompt Context

**User prompt (verbatim):** "address code review https://github.com/wesen/genode-sculpt/pull/1"

**Assistant interpretation:** Fix what the review found, answer the threads and push.

**Inferred user intent:** A pull request without open findings.

**Commit (code):** 61374c4, 9fbfdd7

### What I did

- `leave` in Notebook and `close` in Files save until the stored text is the one on screen.
- Answered and resolved all four threads.
- Built `mem62.img` again under the same name.

### Why

- The writer stays editable during a save. Blocking it would lose the keys as well.

### What worked

- 37 tests with `node --test test.mjs test-apps.mjs`, and the two changed tests 18 times with six processes at once.

### What didn't work

- The new tests failed in 1 of 4 runs, later in 4 of 10, always after `page.unrouteAll()`. A trace showed a `{"op":"read"}` sent in the same millisecond that neither finished nor failed. The tests now hold requests back with a wrapper around `fetch` in the page.
- With six processes one run stopped with `Cannot read properties of null (reading '1')` in `switch/build.mjs`. Another process was writing `dist/index.html`. Builds write to a temporary file and rename it now.

### What I learned

- My instrumented test passed eight times before the fault came back. One quiet series proves little about a fault that depends on time.

### What was tricky to build

- Telling a fault of the test from a fault of the application. Both would look like a command that never returns.

### What warrants a second pair of eyes

- The loops in `leave` and `close` end only when a save fails or the typing stops.

### What should be done in the future

- Nothing beyond the open work below.

### Code review instructions

- `git show 61374c4` and `git show 9fbfdd7`.

### Technical details

- `mem62.img`: sha256 81184f930de90890cd004b695d7b6ede6141bd9e933961d173bbe9651567b360, with the guest disk `desk62.qcow2`.

## Step 21: Merged, and the worktree removed

Pull request 1 is merged into `sculpt-source` as e9d3b36. The checkout in `sculpt-lab/source` has it, and the worktree `sculpt-lab/atlas-tiling` is gone.

### Prompt Context

**User prompt (verbatim):** "merged, rebase, clean up the branch and worktree"

**Assistant interpretation:** Bring the local `sculpt-source` up to date. Remove the worktree and the branches of this ticket.

**Inferred user intent:** One checkout with everything in it.

**Commit (code):** e9d3b36 (merge)

### What I did

- Moved `sculpt-source` forward by 21 commits. It had no commits of its own, so there was nothing to rebase.
- Installed the packages of `workspace` and `desktop_shell/ui` from the lock files.
- Removed the worktree, the local branches `atlas-tiling` and `atlas-native-input`, and `atlas-tiling` on GitHub.

### Why

- Both branches were contained in the merge, and the worktree had no uncommitted files. Its development databases were empty.

### What worked

- Before the removal: 37 host tests in `source`, and a boot of `mem62.img` started from there.
- After it: no dangling links in `sources/local`, and the shared toolchains and depots have the same entries as before.

### What didn't work

- Nothing.

### What I learned

- Nothing new.

### What was tricky to build

- The worktree linked to `source/depot` and `genode-26.10/build`. `git worktree remove` deletes such links and not their targets. I compared both before and after.

### What warrants a second pair of eyes

- Nothing.

### What should be done in the future

- The next change to native Blink code needs a full build again (81 minutes). The output tree went with the worktree. Run `08-prepare.sh`, `09-compile.sh` and `10-link.sh` in a new worktree.

### Code review instructions

- `git log --first-parent -3 sculpt-source`.

### Technical details

- Free disk space: 141 GB before, 144 GB after.
- Kept in `sources/local`: `mem62.img` with `desk62.qcow2` (current), `desktop60.img` with `final60.qcow2` (first version of the pull request, can go), and `memory/` (the built programs that `06-desktop.sh` needs).

## Open work and review

### What should be done in the future

- **Documents:** native operations to delete and rename, then their use in Files.
- **Not carried over from Atlas:** package review, activity and the component inspector. Tiles keeps its arrangement across a switch, but not across a restart.
- **Not tested:** real hardware, seL4, and Relay or Desktop Notes with the new Studio document.

### Code review instructions

- Start with `host/README.md`, then `tiles/layout.ts`, `switch/switch.js`, `host/fleet.mjs` and `workspace/ui/README.md`.
- For the settings, read `look.ts`, `tokens.css` and the `look` and `area` lines in `manager.js` and `worker.js`.
- Run `node --test test.mjs` and `node --test test-apps.mjs` in `host`, and `node test.mjs` in `desktop_shell/ui` after `node ../../workspace/build.mjs Desktop`.
