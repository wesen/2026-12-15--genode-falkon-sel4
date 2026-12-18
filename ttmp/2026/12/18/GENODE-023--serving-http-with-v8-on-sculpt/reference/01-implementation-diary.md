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
