---
Title: How Atlas and Tiles run as a Linux desktop
Ticket: GENODE-068
Status: active
Topics:
    - linux
    - blink
    - x11
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/src/app/blink_window/atlas.cc
      Note: The same task in the guest
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host/shell.js
      Note: The same task in a browser
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/desktop_shell/ui/tiles/main.tsx
      Note: Where scenes come from
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/linux/display.cc
      Note: The program to extend
ExternalSources: []
Summary: "Explains the scene protocol of Atlas and Tiles and designs a desktop mode of the window program that combines shell and applications."
LastUpdated: 2026-12-23T23:33:06.880491545-05:00
WhatFor: "Onboarding an engineer who will build, debug or extend the Fleet desktop on Linux."
WhenToUse: "Before changing blink/linux/display.cc, the shells or the scene format."
---

# How Atlas and Tiles run as a Linux desktop

Fleet applications already run on Linux as separate X11 windows, and the window manager of the host arranges them. Fleet also has two window managers of its own, named **Atlas** and **Tiles**. They are written in JavaScript and were made for the Genode operating system. This guide explains how to run them on Linux, so that one X11 window contains the complete Fleet desktop with all applications inside.

After reading it you should be able to explain who draws which pixel, follow a key press and a change of size through all programs, and implement the plan in section 9.

The guide describes code at revision `f423fca` of the branch `genode-066-native`. Paths without a leading slash are relative to `repos/gems/experiments`. **Today** marks what the code does now, **measured** marks results of a script, and **proposed** marks what the work in section 9 has to make true.

The companion ticket GENODE-067 moves the JavaScript workers of the applications into processes of their own. The two changes are independent. This guide needs from it only the fact that `native.mjs` starts all programs.

## 1. The goal

```text
cd repos/gems/experiments/host
node native.mjs --desktop
```

This should open one window. Inside, Tiles arranges Files, Monitor, Tasks and the developer console without gaps between them, and Alt+W switches to Atlas with overlapping windows. Without `--desktop`, every application keeps its own X11 window as before.

| | Separate windows (today) | Desktop (proposed) |
|---|---|---|
| X11 windows | one per application | one |
| Arranged by | the window manager of the host, for example i3 | Atlas or Tiles |
| Title bars, menus | drawn by the host | drawn by Atlas or Tiles |
| Keyboard focus | decided by the host | decided by Atlas or Tiles |
| Shortcuts | those of the host | Alt with a letter |
| Applications | unchanged | unchanged |

## 2. The parts

### 2.1 Applications draw into shared memory

Each application window is a process named `blink_app`. It contains Blink, the part of Chromium that lays out and draws HTML. It runs in a sandbox and has no connection to the screen. A trusted program named `display` creates a block of shared memory for it, the **picture**. `blink_app` draws into the picture and reports which rows have changed. `display` copies these rows into an X11 window.

```text
 blink_app                              display
 ---------                              -------
                 BUFFER w, h, serial + descriptor
            <----------------------------------
 draw into the picture
                 DAMAGE first row, last row, serial
            ---------------------------------->
                                        copy rows to the X11 window
                 KEY, BUTTON, MOTION, FOCUS …
            <----------------------------------
```

The messages are defined in `blink/linux/wire.h`. They travel over a socket pair that keeps the boundaries between messages. `display` does not trust `blink_app` and checks every value.

An important property for this guide: **an application knows only its size.** It never learns where its picture appears, whether it is covered, or whether other windows exist. This is why it can move into another desktop without a change.

### 2.2 The shell

A **shell** is the program that arranges windows and draws everything around them. Atlas and Tiles are two shells.

- **Tiles** (`desktop_shell/ui/tiles`) divides the screen into columns without overlap. It is controlled mostly by the keyboard.
- **Atlas** (`desktop_shell/ui/main.tsx`) has overlapping windows with title bars that can be moved with the mouse, a menu and a bar.

Both are React programs, and both are built into one document, `desktop_shell/ui/dist/desktop.html`. The script `desktop_shell/ui/switch/switch.js` starts one of them and exchanges it when the person asks for the other. For the programs around it, there is only one shell.

### 2.3 What the shell says and hears

The document finds an object named `genode` in its environment. It has three functions, and the document assigns a fourth.

```ts
genode.publish(scene: string)         // this is how the screen should look
genode.request(text: string)          // please do something
genode.log(message: string)
genode.onstate(topic, text)           // assigned by the document, called from outside
```

`publish` and `request` use a small text format from Genode, in which `|` separates fields, `+` begins a child, and `-` ends the text.

**A scene** describes the complete screen, from the back to the front:

```text
scene | serial: 12 | focus: 3
+ layer | id: 0 | x: 0 | y: 0 | w: 1600 | h: 24
+ layer | id: 0 | x: 0 | y: 24 | w: 800 | h: 976
+ layer | id: 3 | x: 1 | y: 48 | w: 798 | h: 951
+ layer | id: 0 | x: 400 | y: 120 | w: 640 | h: 420
-
```

A layer with an `id` other than 0 is the window of an application. A layer with `id: 0` is a rectangle of the shell's own picture, shown at the place where it was drawn. In this example, the last layer is a menu that covers a part of window 3.

**Requests** have four forms:

| Text begins with | Meaning | Who answers |
|---|---|---|
| `{"op":"desktop", …}` | list, start or stop an application, store a setting | the manager |
| `request`, with a width and a height above 0 | give this window another size | `display` |
| `request`, with width and height 0 | close this window | `display` |
| `inspect`, with `open: yes` | list all running programs | the launcher |

**Topics** that arrive through `onstate`:

| Topic | Content |
|---|---|
| `windows` | all windows with `id`, `app`, `w`, `h`, a `serial`, and `activate` |
| `fleet` | answer of the manager to a request in JSON |
| `catalog` | the list of applications has changed, ask again |
| `components` | list of programs with their memory |
| `menu` | Super was pressed and released alone |

### 2.4 How Genode connects the shell

In the guest, three programs share the work around the shell. It is useful to know them, because we have to supply the same behaviour.

- **nitpicker** owns the screen and all input. It combines the pictures of its clients into views and sends each event to one client.
- **wm** offers each application the interface of nitpicker and shows it only its own window.
- **blink_window** runs Blink. Its file `blink/src/app/blink_window/atlas.cc` (337 lines) contains the additional code for the shell. It turns a scene into commands for nitpicker.

```text
        guest                                    Linux, proposed

  shell document                            shell document
        | publish, request                        | publish, request
  blink_window, atlas.cc                     blink_app --shell       sandbox
        | views, focus, resize                    | SCENE, COMMAND
  wm                                         display, desktop mode   trusted
        |                                         |
  nitpicker                                  X server
        |
  graphics driver
```

On Linux, `display` takes over the parts of nitpicker, wm and `atlas.cc` that we need. The development host has done the same in a browser: `host/shell.js` implements a scene with 40 lines of JavaScript, in which applications are `iframe` elements. It is the shortest description of the rules.

## 3. Drawing the desktop

### 3.1 Who owns which pixels

There is one picture for the shell, as large as the X11 window, and one picture for each application. No program sees a picture of another one. Only `display` can read all of them, and it writes the result into one **image** that the X server shows.

```text
 picture of the shell       picture of Tasks     picture of Files
 +--------------------+     +----------+         +----------+
 |bar                 |     |          |         |          |
 |+-title--++-title--+|     | [ ] Buy  |         | Ideas    |
 ||        ||        ||     | [x] Call |         | Letter   |
 ||(unused)||(unused)||     |          |         |          |
 |+--------++--------+|     +----------+         +----------+
 +--------------------+           |                    |
            \                     |                    /
             \                    v                   /
              ------>  display, following the scene <-
                                  |
                       +--------------------+
                       |bar                 |
                       |+-title--++-title--+|
                       || [ ] Buy|| Ideas  ||
                       || [x]Call|| Letter ||
                       |+--------++--------+|
                       +--------------------+
```

The shell gives away nothing by this. It knows the name and the size of each window, and it decides about positions. It could cover a window with a picture of its own. It cannot read what a window shows.

### 3.2 Visible parts

The simplest method copies all layers from the back to the front, so that later ones cover earlier ones. This writes covered pixels for nothing. It also makes small changes expensive: if a covered window changes, everything in front of it would have to be copied again.

The design computes the **visible part** of each layer once per scene. All pictures are opaque, so a pixel belongs to exactly one layer, the last one in the list that contains it.

```text
visible(layer i):
    parts = [ rectangle of layer i, cut at the edge of the screen ]
    for each later layer k:
        parts = subtract rectangle of layer k from every part
    return parts
```

Subtracting one rectangle from another leaves at most four:

```text
 +-----------------+        +-----------------+
 |                 |        |       top       |
 |    +------+     |        +----+------+-----+
 |    |  k   |     |  --->  |left|      |right|
 |    +------+     |        +----+------+-----+
 |                 |        |     bottom      |
 +-----------------+        +-----------------+
```

`host/shell.js` contains this function under the name `subtract`. With the visible parts at hand, a change in an application needs little work:

```text
application reports rows first … past:
    for each visible part of its layer:
        area = part ∩ rows first … past
        copy area from the picture to the image
        ask the X server to show area
```

If a window is fully covered, its list is empty and nothing is copied.

### 3.3 A new scene

A scene usually arrives together with new pixels of the shell. When a menu opens, the shell draws it into its picture and publishes a scene with one more layer. Both changes must become visible at the same moment. If the pixels came first, the menu would be missing where an application covers it. If the scene came first, old pixels of the shell would appear in front of the application.

For this reason `blink_app` sends both in one message:

```text
SCENE first row, last row, serial of the picture + text of the scene
```

`display` handles it as one step:

1. Check the scene (section 4).
2. Compute the visible parts.
3. If the layers are the same as before, copy only the changed rows of the shell.
4. Otherwise copy all visible parts into the image.
5. Ask the X server once to show the changed area.

Step 3 is the common case while a person types into a menu. Step 4 happens when a window moves. It copies each pixel of the screen once, 6 MB at 1600 × 1000.

### 3.4 Costs

**Measured** in GENODE-066: drawing Tasks at 1600 × 1000 takes 3.7 ms, and comparing and copying the rows takes 1.0 ms. The desktop adds no further copy for an application that changes. It copies from the picture to the image as today, but in several rectangles instead of full rows.

The memory per application falls slightly. Today each window has a picture and an image. In the desktop all applications share one image.

## 4. Checking a scene

The shell runs in a sandbox, and its document could contain a mistake. A wrong scene must not make `display` read outside of a picture. The rules are those of `atlas.cc`:

- `serial` equals the serial of the last window list that `display` sent. Otherwise the shell has not seen the current list yet. The scene is dropped without a message, because the shell is about to publish another one.
- Each `id` other than 0 belongs to an existing window and appears only once.
- The size of such a layer equals the current size of the window. The shell cannot stretch a window.
- Every layer has a positive size, is not larger than the screen, and touches it.
- `focus` is 0 or the `id` of a window in this scene.
- There are at most 512 layers.

If one rule is violated, the complete scene is refused and the previous one stays.

Reading the text deserves the same care. The parser accepts only known words followed by whole numbers with at most six digits, and it never uses a number before all rules have been checked.

## 5. Windows: the list and the serial

`display` keeps the list of windows, because it creates and removes them. Each window gets a number that is never used again. Whenever a window appears, disappears or has a new size, `display` increases the serial and sends the complete list to the shell:

```json
{"serial":12,"windows":[
  {"id":2,"app":"fleet/files","w":798,"h":951},
  {"id":3,"app":"fleet/tasks","w":798,"h":951}],
 "activate":0}
```

`activate` is the number of a window that wants the focus, for example after a click into it. It is not a command. The shell decides whether to follow, and then publishes a scene with a new `focus`.

### 5.1 Changing a size

A change of size involves three programs that work at the same time. The sequence keeps the old state on the screen until the new one is complete.

```text
 shell                     display                      Tasks
   | request id 3, 520x951    |                           |
   |------------------------->| new picture, serial 5     |
   |                          |-------------------------->|
   |                          |                           | layout, draw
   |     old scene stays      |     DAMAGE, serial 5      |
   |                          |<--------------------------|
   | windows, serial 13       |                           |
   |<-------------------------|                           |
   | draw frames for 520x951  |                           |
   | SCENE, serial 13         |                           |
   |------------------------->| show the new state        |
```

Between the third and the last step, the window has a new picture, but the visible scene still belongs to the old size. `display` therefore keeps the old picture of the window until a scene with the new size arrives. It is no longer updated, but it remains correct as a picture.

### 5.2 A race that the guest does not have

In the guest, the shell's code and `atlas.cc` run in one thread. The serial cannot change between the moment the shell receives a list and the moment it sends a request. On Linux it can. Assume that Tiles asks for new sizes of two windows, and the first one answers before the second request is read:

```text
 shell:    request(serial 12, id 2, …)   request(serial 12, id 3, …)
 display:  … window 2 has its new size, serial is now 13 …
           request with serial 12 for window 3: too old?
```

`atlas.cc` refuses a request with an old serial. If `display` did the same, window 3 would never change, because Tiles remembers that it has already asked. The design therefore accepts a request with an older serial. This is safe: the number of a window is never reused, so the request can only refer to the window that the shell meant.

## 6. Input

### 6.1 Three rules of nitpicker

1. **The pointer decides for the pointer.** Movement and buttons go to the window at the position of the pointer, more exactly to the last layer that contains it. The position is converted to the window's own coordinates.
2. **A pressed button holds the receiver.** While any button is down, all pointer events go to the window where the first one was pressed. Otherwise a selection would stop at the edge of a window, and Atlas could not move a window that follows the pointer.
3. **The focus decides for the keyboard**, with one exception for shortcuts.

If the receiver changes, the previous window gets one movement to the position −1, −1. Blink then removes the effects of hovering.

A click into a window without focus is delivered to it as usual. In addition, `display` sends a window list with `activate`, and the shell gives it the focus.

### 6.2 Alt in the place of Super

All shortcuts of the desktop use the key Super. On a Linux host, the window manager often reserves this key, and i3 does so on the development machine. The decision for this ticket is that **Alt takes its place**. The development host in the browser has the same rule.

`display` implements it as a translation. The shell and the applications do not know about it:

- While Alt is held, every key press goes to the shell, with the modifier `META` instead of `ALT`.
- A key goes up where it went down. If a letter is pressed before Alt, its release still reaches the application.
- Alt pressed and released without another key produces the message `MENU`, which opens the menu of Atlas.
- AltGr is a different key and still produces special characters.

The consequence is that applications cannot receive Alt with a letter. No Fleet application uses such a shortcut. The option `--super` selects the real key for a session without another window manager.

`switch.js` receives these keys as ordinary `keydown` events with `metaKey`, and finds the shortcut by the position of the key on the keyboard, not by its letter.

### 6.3 Focus of the outer window

The desktop window itself has or loses the focus of the X server. If it loses the focus, the application with the inner focus receives `FOCUS 0`, and all pressed keys are forgotten. If the window gets it back, the same application receives `FOCUS 1`. The scene does not change.

### 6.4 The clipboard

The rule stays the same: only the window that has the focus reaches the clipboard. In the desktop this means the inner focus. The shell counts as a window for this purpose.

## 7. The structure of `display`

Today `display.cc` is one struct of about 400 lines in which an application and an X11 window are the same thing. The desktop separates them. The program is divided into a common part and two modes:

```text
 desk.h         processes, sockets, pictures, clipboard, keys, commands
   |            struct Client  one blink_app: process, socket, pictures
   |            struct Desk    main loop; calls the functions below
   |
   +-- windows.h   one X11 window per client            (as today)
   +-- desktop.h   one X11 window, scene, shell, input  (new)
        |
        +-- scene.h   parser and visible parts, without X11, testable alone
```

The common part calls the mode at a few points:

| Function | When | Windows | Desktop |
|---|---|---|---|
| `opened(client)` | a process was started | create an X11 window | add to the list, send it |
| `resized(client)` | first frame in a new size | new image, show it | send the list |
| `changed(client, first, past)` | rows are new | copy rows | copy visible parts |
| `closed(client)` | the process ended | remove the X11 window | remove from the list, send it |
| `message(client, m, text)` | another message | none | `SCENE`, `COMMAND` |
| `event(e)` | an X11 event | find the window | find the layer |
| `focused(client)` | question about the clipboard | X11 focus | focus of the scene |

### 7.1 New messages in `wire.h`

| Message | Direction | Content |
|---|---|---|
| `SCENE` | shell → `display` | rows, serial of the picture, text of the scene |
| `COMMAND` | shell → `display` | text of a request for a window |
| `WINDOWS` | `display` → shell | the list in JSON |
| `MENU` | `display` → shell | Alt was pressed alone |

`display` accepts `SCENE` and `COMMAND` from exactly one client, the one it started with the command `shell`. An application that sends them is ignored. The role must not depend on a name, because a package could be called `shell`.

### 7.2 `blink_app --shell`

The program for the shell is the same as for applications. The option changes four things:

- `publish` stores the text of the scene. After the next frame has been drawn, it is sent together with the changed rows. In normal mode, `publish` does nothing.
- `request` goes to `/service` if it begins with `{` or `inspect`, and to `display` otherwise.
- Answers of the service arrive under the topic `fleet` instead of `state`, and changes under `catalog`.
- Ctrl+Q does not end the program.

Applications could use the option too without gaining anything, since the rules are enforced on the other side.

### 7.3 The launcher

`native.mjs` receives the option `--desktop` and does the following in addition:

- It builds the shell document with `builds.shell()`.
- It sends `shell SOCKET DOCUMENT` to `display` before the first application.
- It answers requests of the shell with `fleet.desktop(text)`, the same function that `dev.mjs` uses.
- It sends `catalog` whenever the manager reports a change.
- It starts the shell again if it crashes. The applications continue to run, and the new shell receives the current list.

Applications run on when their window is closed only if they are stopped by the manager. Alt+Q in Tiles sends `stop` to the manager. The manager then removes the application from its list, and the launcher closes the process.

## 8. Reference

### 8.1 Functions of the renderer used by the shell mode

| Function (`blink/renderer/document.h`) | Purpose |
|---|---|
| `Blink_callbacks::publish` | receives the text of `genode.publish` |
| `Blink_callbacks::request` | receives the text of `genode.request` |
| `blink_state(topic, text, length)` | calls `genode.onstate` |
| `blink_paint(raster)` | draws the document into memory |
| `blink_resize(w, h)` | changes the size of the document |

### 8.2 X11 functions

| Function | Purpose |
|---|---|
| `XShmCreateImage`, `XShmPutImage` | image in memory that the X server reads |
| `XSync` | wait until the X server has read it |
| `XCheckTypedWindowEvent` | skip outdated pointer movements |
| `XkbSetDetectableAutoRepeat` | distinguish a repeated key from a new press |

### 8.3 Files

| File | Role | Change |
|---|---|---|
| `desktop_shell/ui/main.tsx` | Atlas | none expected |
| `desktop_shell/ui/tiles/main.tsx` | Tiles | none expected |
| `desktop_shell/ui/switch/switch.js` | both shells in one document | none expected |
| `blink/src/app/blink_window/atlas.cc` | the same task in the guest | none, for comparison |
| `host/shell.js` | the same task in a browser | none, for comparison |
| `blink/linux/scene.h` | parser, visible parts | new |
| `blink/linux/desk.h` | common part of `display` | moved from `display.cc` |
| `blink/linux/windows.h` | one X11 window per application | moved from `display.cc` |
| `blink/linux/desktop.h` | the desktop | new |
| `blink/linux/app.cc`, `wire.h` | shell mode, messages | extended |
| `host/native.mjs` | launcher | option `--desktop` |

## 9. Implementation plan

**Phase 1: scene without X11.** Write `scene.h` with the parser and the visible parts, and a test program for it. The test compares the result with a second, simple method: it paints numbers into a small grid from the back to the front. For thousands of random scenes, both methods must agree about the owner of every cell.

**Phase 2: divide `display`.** Move the code into `desk.h` and `windows.h` without changing its behaviour. All tests of GENODE-066 must pass, including the hostile application.

**Phase 3: the shell on the screen.** Add the new messages, `blink_app --shell`, `desktop.h` with drawing, and `--desktop` in the launcher. Tiles should show its frames with applications inside.

**Phase 4: input.** Pointer, focus, Alt and clipboard.

**Phase 5: sizes and failures.** Change of size from the shell and of the outer window, crash of the shell and of an application.

**Phase 6: measure and attack.** Frame times while typing and while moving a window. A hostile shell and an application that pretends to be the shell.

## 10. Tests

| Test | Method |
|---|---|
| Visible parts | random scenes against the grid, without X11 |
| Refused scenes | one text for each rule in section 4 |
| Tiles with four applications | invisible X server, picture compared by eye and stored |
| Alt+W | Atlas appears, and the applications keep their state |
| Move a window in Atlas over another | the picture shows the correct order, and nothing remains at the old place |
| Type into Tasks after a click | the text arrives in Tasks and nowhere else |
| Change the size of the outer window | all windows fit again |
| Hold a button and leave the window | the events continue to arrive in the first window |
| End the shell by force | it returns, and the applications keep their process numbers |
| Hostile shell | wrong scenes change nothing, and `display` continues |

An invisible X server is enough for all of them, except for the question of how it feels. A real screen remains a task for a person.

## 11. Risks and open questions

- **Moving a window copies the whole screen.** At 3840 × 2160 this is 32 MB for each step, and Blink draws the shell in addition. If it is too slow, only the difference between two scenes needs to be copied.
- **The shell draws the complete document.** This was measured for applications in GENODE-066 and takes about 13 ms at 3840 × 2160.
- **A picture can change while it is copied.** Shell and applications draw into the same picture that `display` reads. A torn frame lasts until the next message. A second picture per window would prevent it at the price of memory.
- **Text cursors.** The pointer keeps the shape of the X server. Blink does not report the shape it wants today.
- **Web and Sketch.** The guest has two more programs with windows. They are Genode components and are missing here.

## 12. Where to start reading

1. `host/shell.js`, functions `present` and `subtract`. The whole idea in 40 lines.
2. `blink/src/app/blink_window/atlas.cc`, functions `present`, `command` and `changed`. The rules for scenes and lists.
3. `desktop_shell/ui/tiles/main.tsx`, functions `render` and `fit`. Where scenes and requests come from.
4. `blink/linux/display.cc`, functions `buffer`, `damage` and `events`. What has to be divided.
5. `blink/linux/app.cc`, functions `paint` and `handle`.

## 13. What the implementation changed

This guide was written before the code. The design held, with these differences and results.

- **The number of a window is never used again.** `display` therefore accepts a size request with an older serial. It still means the same window.
- **A stale scene is ignored without a message.** The shell already has the newer list on its way and will answer it.
- **The outer window has a first size of 1600 × 1000.** `--size` changes it. Atlas listens to `resize` now, because the screen of the guest never changes its size.
- **Fonts need more system calls.** The shell uses a font that the applications do not use. fontconfig then calls `fstatfs` and `fcntl`, and it tries to write a cache, which is refused.
- **Atlas draws its background into a canvas once.** Two gradients over the whole screen took ten times as long as the rest of a frame. Only the Linux launcher asks for the canvas so far.
- **Skia is compiled with `-mno-mmx`.** Without it, `%` in JavaScript sometimes returned `NaN` after text had been drawn. The diary, Step 3, has the analysis.

| Measured on a machine with a load of about 7 on 8 cores | Median | 9 of 10 below |
|---|---|---|
| Key to pixel, separate window, 1600 × 1000 | 9.0 ms | 13.0 ms |
| Key to pixel, Tiles, one application over the whole window | 6.7 ms | 8.0 ms |
| Key to pixel, Atlas, application with 800 × 768 | 4.8 ms | 9.1 ms |
| Pointer to pixel, moving that window in Atlas | 8.9 ms | 11.8 ms |

The rows differ in size and in the load at that moment. They show that the desktop adds no large cost, and not that it is faster.

Open points: a run on a real display, the shape of the pointer, the canvas in the guest, and an automatic comparison of pictures with the guest.
