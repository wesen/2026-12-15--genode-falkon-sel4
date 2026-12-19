---
Title: Implementation diary
Ticket: GENODE-023
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Serving bounded HTTP requests from a JavaScript component"
LastUpdated: 2026-12-18T18:34:52.621316406-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Define the experiment and the evidence

V8 evaluates JavaScript. It does not provide a web server, network loop or Node runtime. The native host must accept a TCP connection, collect enough bytes to identify a complete HTTP request and invoke the application in its original isolate. Only this component needs a Nic route. The application process in 024 serves both local and remote clients through a separate session.

### Prompt Context

See [GENODE-021, step 1](../../GENODE-021--asynchronous-genode-services-for-standalone-v8/reference/01-implementation-diary.md#step-1-define-the-experiment-and-the-evidence).

**Assistant interpretation** — Serving bounded HTTP requests from a JavaScript component

**Inferred user intent** — Extend the independently replaceable Notes components with tested, observable native services.

**Commit (code)** — Planning checkpoint before implementation.

### What I did

- Reviewed `repos/gems/sculpt/network/default`. Reviewed `repos/libports/src/test/lwip/http_srv/main.cc`.

### Why

- A new NAT configuration would duplicate the supplied forwarding rule. Keep the required child name.

### What worked

- The default Sculpt network file already contains the http policy and port 80 rule.

### What didn't work

- The lwIP demonstration assumes one recv contains a request.

### What I learned

- A Node port would add an event loop and APIs the handler does not need. Return to the Genode entrypoint while awaiting a service callback.

### What was tricky to build

- A public listener would need authentication and TLS. Restrict host forwarding to the test machine. Use the same origin for the document and JSON calls.

### What warrants a second pair of eyes

- Split the request line and a multi-byte JSON body across writes. Compare the returned octet count with Content-Length.

### What should be done in the future

- Check malformed lengths, rejected origins and a disconnected client. Send a later valid request. Verify the JavaScript handler can await an application reply.

### Code review instructions

- Use the guest serial log to verify the assigned network domain and listen address. Fetch a health response through the host forward.

### Technical details

- Use a disposable x86-64 base-hw guest, localhost forwarding and generated data. Serve the packaged document and JSON API with HTTP GET and JSON POST. Support incremental delivery of headers and a fixed-length request body, one request per connection. Bound simultaneous connections, the byte counts and waiting time. This is a loopback research service.

## Step 2: Serving HTTP from a standalone V8 component on Sculpt

A real host client created and listed SQLite documents over the Sculpt HTTP domain, with a fragmented body and a second client held open.

### Prompt Context

See the [original request](../../GENODE-021--asynchronous-genode-services-for-standalone-v8/reference/01-implementation-diary.md#step-1-define-the-experiment-and-the-evidence).

**Assistant interpretation** — Serving bounded HTTP requests from a JavaScript component

**Inferred user intent** — Reach the V8 handler through QEMU and test incremental parsing

**Commit (code)** — Public Sculpt Lab 15a969c29c08f22ec388545ece4a5df82be7f75d

### What I did

- Committed 5cad3a6. Rebuilt the window with 01-window.sh, built notebook with GENODE-021/01-build.sh, and ran 02-boot.sh notebook web23b "" notebook and 02-check.py. Added an opt-in loopback forward to the shared launcher.

### Why

- The socket host must return to the entrypoint while application and database replies are pending. The existing async Report client supplies that continuation.

### What worked

- The second guest received 10.0.80.2. Two reader slots allowed a health reply with an incomplete request pending. A split Café write returned 86 bytes and the following listing identified the same row.

### What didn't work

- web23a received 10.0.1.2 and timed out. Explicitly labeling the destination Nic session changed the DHCP domain. The script-free page failed Blink context installation. Added a tiny inline script. Rearmed a one-shot timer after poll to remove the nested signal warning.

### What I learned

- Binding successfully proves neither forwarding nor deployment policy. Record the DHCP lease, domain counters and observed response together.

### What was tricky to build

- The full page comes from trusted ROM and bypasses the Report size bound. Keep the pending peer alive until the application response.

### What warrants a second pair of eyes

- No arbitrary file or SQL endpoint. Host forwarding is loopback only. This test does not supply authentication.

### What should be done in the future

- Use the same document on both clients next. Revisit polling costs and downstream cancellation separately.

### Code review instructions

- Read sources/http.txt and compare service routes in deploy/notebook with the state transitions in Peer::parse and Http::poll.

### Technical details

- The unrelated clean Chromium rebuild required UUID comparison, stdint and download policy overlay patches. Preserved those in GENODE-016. Its progress is independent of the installed Blink archive.

## Step 3: Publish the milestone

Committed the full article in go-go-parc as ce9aca3 and pushed main. The public implementation is 15a969c29c08f22ec388545ece4a5df82be7f75d. The implementation report and evidence remain in this ticket.
