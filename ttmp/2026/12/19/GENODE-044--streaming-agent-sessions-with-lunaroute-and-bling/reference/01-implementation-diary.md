---
Title: Implementation diary
Ticket: GENODE-044
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Investigating the provider, session, event and tool paths of the Relay guest."
LastUpdated: 2026-12-19T13:36:01.581910689-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary


## Step 1: Model a single Relay run through its browser callbacks

I read the existing Relay consumer and the matching Slop implementation. A run can request a guest callback and then wait for a human. That led to an early acknowledgement, bounded polling and a separate result operation on the same Report route.

I prepared and delivered the intern guide before changing application code. The host backend decision uses the configured Pi SDK directly, with Relay's tool descriptions and callbacks. It keeps provider access outside the guest.

### Prompt Context

**User prompts (verbatim)**

> What would be some pretyt "chunky" tickets. Also, I want the first major app to be ported to be relay, carrying over the lunaroute + qwen4 on bling.local LLM settings.
>
> Study and answer concisely
>
> Ok, create the tickets, or each ticket, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, impement the tickets, in parallel if you want, with each agent commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> After each ticket,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Deliver GENODE-044 as part of the Relay port, with a guide, working inference path, tests and full report.

**Inferred user intent** — Carry existing LunaRoute and Bling choices into a real Sculpt application, with measurable evidence at the guest boundary.

**Commit (code)** — Design step. The source baseline is c78bd53 and the Slop checkout is 76482d46.

### What I did

- Read apps/relay/js/{agent,core,tools}.js, web/runtime/src/agent.ts, pkg/llm/gepp/backend.go, the model configuration guide, and the GENODE-036 Fleet channel implementation. Confirmed the operator contract with the desktop coordinator.

### Why

- The page already defines tools, conversation identity, UI modes, event reduction and fresh-session context seeding. Replacing these would hide the real integration issues.

### What worked

- The Node probe imported RelayCore and measured 16 tools. The open envelope measured 11,522 bytes. The upload completed with “OK: uploaded GENODE-044 Streaming agent sessions with LunaRoute and Bling.pdf -> /ai/2026/12/19/GENODE-044”.

### What didn't work

- The initial probe used two dirname calls on the Pi executable. `head -21 "$root/package.json"` failed with “No such file or directory” under dist. Three levels from dist/bundle/cli.js found @earendil-works/pi-coding-agent version 1.8.0.

### What I learned

- Relay identifies related segments by run name before a colon and considers new branch choices distinct conversations. Its tools can keep the parent waiting during a child session.

### What was tricky to build

- The same control connection must carry events, results and Stop. A request that waits for a provider round before replying would obstruct cancellations.

### What warrants a second pair of eyes

- Check the approved provider scope before exercising the installed SDK. No environment variables, provider credentials or model settings files were inspected in the design step.

### What should be done in the future

- Probe the host and guest with a deterministic fixture before claiming live provider behavior. Compare the number of completed tool calls with the number sent to the page.

### Code review instructions

- Read the guide in design-doc/01-* and compare its event names with RunReducer.apply. The full operation starts in sessionFor in apps/relay/js/agent.js.

### Technical details

- A synthetic 60,000-byte history plus open metadata measured 71,535 bytes. Base64 encoding 16,384 raw bytes requires 21,848 ASCII bytes, below the agreed 24 KiB outer framing budget.

## Step 2: Resolve the exact provider catalog and revise the credential route

The configured Pi CLI could discover the requested LunaRoute models. A direct ModelRuntime initialization could not. This distinction affects both reproducibility and the authorization design. Testing only one of those APIs would have led to an incomplete model picker.

The operator subsequently approved a trusted transfer to a separate Sculpt vault. The design section added after the initial tablet delivery explains how that decision changes the first request. The earlier PDF remains the historical pre-vault plan. The new section lives in the repository alongside the updated architecture.

### Prompt Context

See Step 1 for the two user prompts.

**Assistant interpretation** — Deliver GENODE-044 as part of the Relay port, with a guide, working inference path, tests and full report.

**Inferred user intent** — Carry existing LunaRoute and Bling choices into a real Sculpt application, with measurable evidence at the guest boundary.

**Commit (code)** — Design revision, before implementation.

### What I did

- Probed the installed Pi 1.8.0 SDK using Node 24.18.0. Checked only the two provider names, the three requested IDs, supported levels, image support, stream types and presence of configured credentials.

### Why

- The intended Deep tier depends on local provider configuration. Defaulting to another backend would invalidate the port even if the UI appeared to work.

### What worked

- Loading createAgentSessionServices with MCP, context files, themes, skills and prompt templates disabled registered both LunaRoute models and Bling. A separate normalizeContext probe created a system message followed by a user message.

### What didn't work

- ModelRuntime.create alone yielded no available LunaRoute entries. The process could see five Bling models. The configured Pi CLI and SDK service path did see LunaRoute. An initial require.resolve on the ESM package also failed because its exports did not provide the requested CommonJS entry.

### What I learned

- Pi provider.streamSimple expects the normalized system transcript. The registered model identifier, image mode and supported reasoning levels can be obtained without exposing endpoints or credentials to the page.

### What was tricky to build

- Separating the trusted first-line authorization from page requests matters even with a trusted guest UI. Sending a fragmented message must not enable an indirect second authorization. The owner of the privileged route is outside of Relay.

### What warrants a second pair of eyes

- Review startup and lock together. Authorization must be the first physical line on a fresh process. Only the trusted operator may send it. The guest vault must cause the old process to be destroyed when access changes.

### What should be done in the future

- Compile the model catalog from the three approved identities. Exercise live requests only through the explicitly authorized path. Record provider outcomes and counts without recording sensitive material.

### Code review instructions

- Read section 5 of the intern guide, the installed SDK dist/core/agent-session-services.js provider registration loops, and dist/core/model-runtime.js prepareRequest. Check pi-ai dist/types.d.ts for TranscriptContext before using the provider directly.

### Technical details

- Bling q4 reported a 32,768-token context window and 8,192 maximum output tokens. GLM reported 524,288 and 163,840. DeepSeek reported 1,048,576 and 262,144. These are local catalog declarations. They do not measure model performance or availability over the network.

## Step 3: Build the live provider and the original Relay session contract

I kept the model entry point in the installed Pi SDK. The trusted operator reads only the registered provider keys through the SDK. The streaming process accepts a grant on its private first line, then connects directly to each configured provider with a key supplied by that grant.

I exercised the actual browser script and Slop's unmodified RunReducer through a host subprocess. Each live model called the same test tool and recovered the returned code. The tool ran in a Node callback for this test. It did not perform a guest operation.

### Prompt Context

See Step 1 for the two user prompts.

**Assistant interpretation** — Deliver GENODE-044 as part of the Relay port, with a guide, working inference path, tests and full report.

**Inferred user intent** — Carry existing LunaRoute and Bling choices into a real Sculpt application, with measurable evidence at the guest boundary.

**Commit (code)** — Sculpt source 43824ad, a3e9d85.

### What I did

- Added host/providers.mjs, host/import.mjs, host/fixture.mjs, host/sessions.mjs, host/agent.mjs and agent.js. Added scripts/check-agent.mjs in this ticket. Uploaded the revised guide as a distinct PDF named “GENODE-044 Streaming agent sessions with LunaRoute and Bling - Sculpt vault revision” in the same directory. The uploader confirmed success.

### Why

- An ordinary coding agent has different tools. Using the provider API preserves the exact set registered by this Relay session. An asynchronous run can release its transport during a human decision, a subagent call or a provider response.

### What worked

- The SDK normalized a system message and accepted the supplied tool schemas. All three live models called lookup_code once, consumed the string GARDEN-482 and returned it. A 66,000-byte Unicode prompt, a 60,000-byte context, a 66,000-byte tool result, two nested child sessions and a pair of cancellations passed. The largest observed physical frame was 21,889 bytes.

### What didn't work

- The first statistics helper kept a listener alive on a reused session and merged two distinct runs. I captured the nested-call snapshot immediately when the first send resolved. This changed the reported round count from four to the intended two for the measurement. It did not change the event loop.

### What I learned

- Fast completed in 2,077 ms, Balanced in 5,845 ms and Deep in 1,132 ms. The combined cold operator import and agent authorization took 9,355 ms. These are single host observations including polling and a synthetic local callback. The measurements do not compare throughput.

### What was tricky to build

- The browser must not wait for a tool while holding the only transport. Receiving a tool request, executing its callback outside the wire queue and submitting the result afterwards allowed two children to complete before their parent. Aborting a waiting callback also resolves its host wait.

### What warrants a second pair of eyes

- The live client loads the installed provider extensions. Pi belongs to the trusted host. The grant decides which of the three specific configurations may be used. Inspect the direct first-line check, including the case of a nested fragmented authorize operation.

### What should be done in the future

- Exercise this in the real guest and collect a screen capture. Consider a measured alternative to the 50 ms idle poll interval if the guest shows large IPC cost.

### Code review instructions

- From the ticket run node scripts/check-agent.mjs <absolute-relay-path> <absolute-slop-path>. The optional final argument live requires operator permission and a configured Pi client. A live run uses only a short public test prompt. The script records model IDs, tool counts and times and does not print responses or credentials.

### Technical details

- Model discovery, ingress framing and stream forwarding use exactly the same path for fixtures and live mode after startup. A pre-aborted send, cancellation while a provider waits, cancellation of a callback, a duplicate send, an unauthorized model, an undeclared tool, an excessive context and a maximum-round stop have dedicated checks. See sources/host-checks.jsonl for the run data.

## Step 4: Carry inference and administrative requests over the same operator connection

A permanent connection to QEMU displaced the one-shot administrative connections used by studio. The operator can now keep its exclusive stream and expose a private local socket for regular CLI requests. Inference frames have an identity. Ordinary operator replies have no identity. Those two message types require different scheduling.

A simulated QEMU server sent a vault request while a real studio list command waited for its reply. The test completed the model exchange first and then let the CLI receive its original reply. It also simulated an already provisioned vault that issues a lock before returning from provision.

### Prompt Context

See Step 1 for the two user prompts.

**Assistant interpretation** — Deliver GENODE-044 as part of the Relay port, with a guide, working inference path, tests and full report.

**Inferred user intent** — Carry existing LunaRoute and Bling choices into a real Sculpt application, with measurable evidence at the guest boundary.

**Commit (code)** — Sculpt source bdb27aa.

### What I did

- Added host/bridge.mjs and scripts/check-bridge.mjs. The bridge waits for vault readiness, provisions the service, listens on the socket name with .ctl appended, enforces owner-only access, and forwards lock requests by stopping the model child.

### Why

- Queued CLI requests cannot be confused with unsolicited vault traffic. Waiting for a CLI response before processing a vault request would deadlock when provisioning itself requires a lock operation.

### What worked

- The check verified socket mode 0600, rejection of three privileged operations, a real Studio list, a streamed answer, two concurrently queued inspector commands and fresh conversation state after lock. The model child emitted seven events for the synthetic exchange.

### What didn't work

- The sandbox denied a local Unix socket bind during a minimal probe. Running the authorized local test outside the sandbox permitted the socket. No network listener was required.

### What I learned

- Fleet has one pending inference ID. An ordinary CLI request cannot carry that ID and cannot be allowed to supply a reply. The bridge therefore has two independent dispatch paths over one connection.

### What was tricky to build

- The operator process may be disconnected while an inference is outstanding. The subprocess terminates on socket close. A reconnect reprovisions the running vault. The design does not promise resumption of interrupted runs.

### What warrants a second pair of eyes

- Review owner-only control permissions, blocked operator paths and credential redaction. A trusted operator still controls the virtual machine and application installation. This is an experimental single-user boundary.

### What should be done in the future

- Verify that the actual QEMU channel preserves unsolicited traffic and that a guest-initiated lock invalidates the running child.

### Code review instructions

- Run node scripts/check-bridge.mjs <absolute-relay-path>. The test creates a transient private socket in /tmp using its own process ID. It uses the real studio program, bridge and model process and closes its listener in finally.

### Technical details

- The bridge limits operator commands to 65,536 bytes, using the same deadline of 30 seconds as studio/deploy.py. Initial readiness is queried once per second. The real program runs in tmux with node <relay>/host/bridge.mjs --socket <QEMU operator path> and optionally --fixture.
