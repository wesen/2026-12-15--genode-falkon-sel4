---
Title: Implementation diary
Ticket: GENODE-021
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Native request and reply sessions for V8 applications"
LastUpdated: 2026-12-18T18:34:45.689834129-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Define the experiment and the evidence

A save leaves a JavaScript isolate and must come back to the Promise that initiated it. A second caller may be waiting for the same provider. We need to retain the operating system's knowledge of which session owns each response while keeping JavaScript execution on the entrypoint that created the isolate. This is the common transport for the storage service in 022 and the application endpoint used by 023.

### Prompt Context

**User prompt (verbatim)**

> Ok, create all 5 tickets + Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then implement them, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill). When done with each ticket,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

> also, create a github repo and push it (public) under wesen/

> no i mean for all our work, in general

> like i guess sculpt-lab is the one? all the code we wrote on top of the upstream

> make a nice README saying this is all an exploratory lab / experiment for me testing out some novel OS ideas

**Assistant interpretation** — Native request and reply sessions for V8 applications

**Inferred user intent** — Extend the independently replaceable Notes components with tested, observable native services.

**Commit (code)** — Planning checkpoint before implementation.

### What I did

- Reviewed `repos/os/include/report_session/report_session.h`. Reviewed `repos/os/include/report_session/connection.h`.

### Why

- A second ROM is simpler for snapshots. Report already has directed notifications, which preserve reply ownership without a new session type.

### What worked

- The Report API includes submit, response_sigh and obtain_response.

### What didn't work

- report_rom ignores responses. The direct provider must implement that part of Report.

### What I learned

- Separate request and response dataspaces allow pipelining. One outstanding operation makes reusing the existing mapping sufficient.

### What was tricky to build

- Use a 64 KiB ceiling for the initial native path. This covers a page of sixteen legacy 4 KiB records. Limit the serialized page including its envelope and bound each endpoint's allocations.

### What warrants a second pair of eyes

- Send a request larger than the original 4 KiB envelope. Exercise an oversized attempt and a second outstanding call. Check that a later valid request still completes.

### What should be done in the future

- Verify notification ordering and inspect the stage where a promise resumes. Remove a client with work outstanding and ensure no saved raw session pointer is dereferenced.

### Code review instructions

- Start two standalone clients with distinct payloads. Verify each observes its own response and a subsequent operation works.

### Technical details

- Packaged scripts in independent V8 isolates exchange one bounded UTF-8 JSON value in each direction. A client may have one operation in flight on each native session. Separate clients can submit concurrently. A provider may serialize its work on its entrypoint. The test deploys two independent clients. The application and database constitute the next two real users.

## Step 2: Following a JavaScript promise through a Genode Report session

Two independent client isolates completed two calls each in a headless base-hw guest.

### Prompt Context

See the [original request](../../GENODE-021--asynchronous-genode-services-for-standalone-v8/reference/01-implementation-diary.md#step-1-define-the-experiment-and-the-evidence).

**Assistant interpretation** — Native request and reply sessions for V8 applications

**Inferred user intent** — Connect a V8 promise to native session data and test overlapping clients and rejection

**Commit (code)** — Public Sculpt Lab 22bc2d88a8a3fc19292ece2c7c8fe38e7fcb17eb

### What I did

- Built the shared Report provider and client, a JavaScript Promise binding and a channel profile. Ran bash scripts/01-build.sh channel and bash scripts/02-boot.sh channel rpc21a in tmux.

### Why

- Report already supports directed replies. A new service type would duplicate its dataspace and notification operations.

### What worked

- The provider saw lengths 12317, 12318, 19 and 20. Both clients rejected overlap and an oversized value and completed another request.

### What didn't work

- The first make failed with -Werror=non-virtual-dtor and -Werror=effc++. Added a virtual handler destructor, made the list link a member and initialized payload explicitly. GitHub returned Internal Server Error on the public push. Retried git push origin main and compared ls-remote with HEAD.

### What I learned

- The host must copy the request at submit time. Delaying the copy would permit mutation through the client mapping.

### What was tricky to build

- The completion list stores only live sessions. A token lookup removes the need for a retained native pointer.

### What warrants a second pair of eyes

- A forced session loss and counter wrap were not measured. The launcher uses trusted clients only.

### What should be done in the future

- Bind the next workload to an actual SQLite connection.

### Code review instructions

- Read channel.h then runtime.js. Compare the two pass markers in sources/channel.txt.

### Technical details

- Source development commit af24f7d, V8 12.2.281.28, 65536-byte buffers. Uploaded the guide bundle to /ai/2026/12/18/GENODE-021. Auto-review declined a broad publication with host-specific paths. Published the reviewed overlay separately and included the historical scripts after explicit approval for local paths.

## Step 3: Publish the milestone

Committed the full article in go-go-parc as 3460d44 and pushed main. The public implementation is 22bc2d88a8a3fc19292ece2c7c8fe38e7fcb17eb. The implementation report and evidence remain in this ticket.
