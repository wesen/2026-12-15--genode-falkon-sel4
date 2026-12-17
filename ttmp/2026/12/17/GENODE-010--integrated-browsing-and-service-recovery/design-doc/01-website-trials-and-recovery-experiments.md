---
Title: Website trials and recovery experiments
Ticket: GENODE-010
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md
      Note: Shared intern guide and roadmap
ExternalSources: []
Summary: Website trials and recovery experiments
LastUpdated: 2026-12-17T13:55:34.796832595-05:00
WhatFor: Save a real public page through trusted browser controls and verify the collection
WhenToUse: Before implementing or reviewing this milestone.
---

# Website trials and recovery experiments

Part 5 of the [GENODE-005](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md) roadmap. The [intern guide](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md) introduces the shared system, build and test environment.

## Follow one item across component lifetimes

The acceptance run combines the actual browser, collection, console, notifications and process display. The user selects a public page, issues an explicit Save action in trusted UI, edits its note, interrupts the browser and returns to the collection. A working result preserves the correct entry and leaves the independent clients responsive. Run it on the seL4 deployment whose image and component hashes were captured. A build using earlier Qt clients or a local screenshot in place of a web page cannot establish this result.

The input consists of public catalog pages, a manually entered note, local console commands and a controlled test account on a test origin. External account access is a distinct qualification. Never store private URLs, login input, cookies, authentication factors or payment details in the evidence. The public trial includes a normal Amazon landing page, search, results, an item and the sign-in entry point when the site provides them. Stop at any site restriction and report it as observed. No purchase or change to a personal account belongs in this experiment.

## Save deliberately

The simplest alternative is a JavaScript function installed in the remote document. That would let an arbitrary site invoke the storage operation. Instead, the trusted browser control obtains the last committed top-level URL and display title at the time of the user action. Display the origin for review. Remove sensitive URL material before it leaves the browser. Carry only explicit selected public metadata across the route. The receiving service accepts bounded text and a supported public URL, then publishes its authoritative state. Render the title and note as text.

```text
observe current top-level commit and trusted user selection
derive the public item for review
submit one request to the collection
wait for a matching acknowledgment and revision
observe the independent notification and selected item
edit the note and keep a separate console value alive
record identity and resource use for each child
restart the browser, then inspect the surviving children
reboot the same writable overlay and read the saved record
```

Record the child version transition or replacement evidence separately from page navigation. A refresh is not a process restart. Use the existing Sculpt restart action in `repos/gems/src/app/sculpt_manager/main.cc` and compare the subsequent runtime state. Disconnect networking for the browser, retain the collection display and make an ordinary local edit. Reconnect and issue a distinct request. Capture the key transition frames in the guest and cross-check the reported revision and data.

## Account and site results

Use a controlled HTTPS application with a publicly documented, disposable demonstration identity. Check signed-out state, form submission, visible signed-in state, a second page, refresh, the selected profile's restart behavior and sign-out. Start a separate clean profile to check separation. Verify the UI and server's non-sensitive outcome without extracting or transferring session data. A sign-in screen on an unrelated site cannot certify these steps. Keep the origin, profile type and observable milestone with each observation.

Use a separate table in the report for public Amazon. Record each of landing, search, results, item details, sign-in screen and authenticated result as observed, failed or not attempted, with the reason. The pinned Chromium version and actual process boundaries must be reviewed before personal account use. A maintained, isolated browser and direct user participation are needed to confirm a real account. If those requirements are absent, say so explicitly. A successful controlled test demonstrates only the controlled flow.

## Evidence and publication

Use the prior QEMU monitor script and a dedicated disk overlay. Keep plaintext interaction logs limited to public input. Save full-frame PNG captures with meaningful action names. Include selected images, a timing table, component resource samples, the exact browser revision, archive verification and the failure observations in the ticket and the full vault article. Review headings and links, inspect each included capture, commit the article and its assets together and verify the pushed revision. Keep unreached items open in the parent roadmap.

## Integration decisions after the first guest measurements

### Supported input and display

The domain of this experiment is one manually selected public HTTP or HTTPS main-frame address, a display title and an optional plain-text note. The document must have committed successfully and painted. The browser must be showing that document when the operator acts. The native code removes query and fragment before publishing and declines URLs containing credentials. Paths and titles can also contain personal data. This demonstration uses only known public pages. A query-dependent search result can therefore be viewed but its stored URL does not reconstruct the search. Local start pages, failed navigations, remote HTML, cookies, script state and form contents never belong in the record.

The first full-screen Folio run used all 1024 × 768 pixels. Putting an Internet browser over that surface would hide the collection at the time of review. With the same boot disk, a QEMU VGA request for 1920 × 1080 produced an actual 32-bit boot framebuffer with 7,680 bytes per row. The layout uses three 32-pixel horizontal gaps, a 1,024-pixel browser and an 800-pixel Folio surface. These widths add to 1,920, retain the original width of a full guest for the browser and keep both applications visible. The vertical coordinates reserve 20 pixels above each surface for the observed title decoration and 34 pixels of outer space on each side. Both surfaces therefore have 992 pixels in height, beginning at y = 54. Use the standard window manager with initial assignments in its layouter. The single-panel image still uses direct focus.

### Deliver a proposal without granting write authority

A second writer connected to `js_store` would require another request slot and independent replay bookkeeping. The existing trusted editor already handles ordering, note edits, duplicate URLs, size checks, acknowledgements and durable commits. Keep this single writer. The browser can only supply the current proposal. The user can browse without activating the route. A proposal arriving while the user edits a note or types a command must not change focus or submit anything.

```text
Chromium WebContents                   Folio main world                 js_store
  committed address and title                                           |
  operator chooses Save                |                                 |
  sanitize --> Report offer ---------> ROM offer                         |
                                       parse as untrusted data           |
                                       show Review action               |
                                       operator checks address and title |
                                       operator chooses Save page        |
                                       Report request -----------------> validate
                                       |                                 persist
                                       ROM state <---------------------- revision
```

Use the browser's trusted toolbar and the Ctrl+D accelerator. Read `WebContents::GetLastCommittedURL()` and `GetTitle()` at the command, canonicalize with `GURL::ReplaceComponents`, then serialize with `base::WriteJson`. A cross-compiler syntax probe accepted these operations on the port. The single-process diagnostic puts Content and browser control code in one protection domain. For this reason the receiving editor treats the entire offer as untrusted and presents the address before confirming. The ROM route, the review screen and the independent editor remain necessary even when testing a separate renderer.

The native interface delivers the fixed session label and the bounded payload as separate V8 strings. A payload cannot select the label. The local JS code parses one value, reads only the two documented fields, validates and canonicalizes the address again and renders all strings as text. Input outside the accepted public address policy never becomes an executable action. An offer must fit the existing 4,096-byte Report including the terminator. The complete request must independently fit that same limit after adding its acknowledgement identity and note.

```text
on offer data
    parse the proposal and check both fields
    expose a Review action, leaving open documents and drafts intact
on Review
    snapshot the selected proposal into the existing add form
on user confirmation
    send the same request used by a locally entered page
    display the revision published by the store
```

Sculpt's `report_rom` can coalesce consecutive updates. A direct event queue would add a second transport semantics for a latest-value preview. Treat only the newest unreviewed proposal as available, preserve any open review as a snapshot, and never count receipt as success. Save is successful when the state ROM acknowledges the matching request. The first test must include a title containing markup, a discarded review, query and fragment removal, and a replacement while editing.

### Files and evidence

- `repos/gems/experiments/web_browser/gn/{browser.cc,toolbar.cc,browser_api.h}` own navigation, command handling and the native boundary.
- `repos/gems/experiments/blink/{renderer/document.cc,src/app/blink_window/main.cc}` supply the trusted label and the ROM value to the original document context.
- `repos/gems/experiments/workspace/{library.tsx,services.ts,test.mjs}` implement review, submission and the local visual test.
- `repos/gems/sculpt/option/js_services` is the report policy. The desktop deployment must give only the browser a NIC and only the store access to the collection directory.
- The [controlled loopback origin](../../GENODE-009--a-qt-free-chromium-browser-for-genode/scripts/08-local-origin/README.txt) supplies a public, fixed demo visitor for POST, redirect, refresh, logout and connectivity checks. Its success says nothing about Amazon account acceptance.

## Later

- Broad site compatibility needs a maintained suite and ongoing engine updates.
- Payments and account changes fall outside this research demonstration.
