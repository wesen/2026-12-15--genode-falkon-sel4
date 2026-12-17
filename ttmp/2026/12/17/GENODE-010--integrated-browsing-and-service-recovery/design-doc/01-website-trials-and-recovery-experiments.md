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

## Later

- Broad site compatibility needs a maintained suite and ongoing engine updates.
- Payments and account changes fall outside this research demonstration.
