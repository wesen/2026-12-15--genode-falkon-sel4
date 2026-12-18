---
Title: Published benchmarks and local measurements
Ticket: GENODE-014
Status: active
Topics: [genode]
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Compiler, boot and framebuffer experiments with the Chromium desktop."
LastUpdated: 2026-12-18T14:27:00-05:00
WhatFor: "Local lab experiments"
WhenToUse: "Reproducing GENODE-014"
---

# Published benchmarks and local measurements

These experiments use QEMU with KVM, two virtual CPUs and 8 GiB of RAM unless specified. This is the experimental section of the [full project report](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/18/ARTICLE%20-%20What%20optimization%20means%20for%20a%20Chromium%20desktop%20on%20seL4.md). Reproduction instructions are in [scripts/01-reproduction.md](../scripts/01-reproduction.md).

## Following the measurement into the kernel

The experiment that changed the result was a change to utilization accounting. Genode’s PC kernel recipe enables `CONFIG_BENCHMARK_TRACK_UTILISATION`. In the seL4 source, `include/kernel/traps.h` calls `timestamp()` on kernel entry. The original x86 implementation in `include/arch/x86/arch/benchmark.h` executes CPUID, reads the time-stamp counter, saves the result and executes CPUID again. On this virtual machine a frequent kernel path therefore invokes a pair of expensive virtualized instructions.

For an experimental clock I changed the sequence to LFENCE, RDTSC, LFENCE and rebuilt an isolated copy of the port. The generated kernel configuration matched the original. I verified each replacement range against the backing image and read back the new kernel from the overlay. The host clock continued to supply all elapsed times. LFENCE does not provide all the serialization properties of CPUID. The experiment measures the cost of this substitution for our workload. A change to the semantics of the utilization clock would require separate qualification for other uses.

| Run on the same desktop payload | Scan to browser | KVM exits in sampled interval | Both frames |
|---|---:|---:|---:|
| Original clock, first control | 28.263 s | 13,977,135 | 51.544 s |
| Experimental clock, first trial | 10.255 s | 704,155 | 20.670 s |
| Experimental clock, second trial | Incomplete | — | Stalled |
| Original clock, second control | 30.906 s | 13,834,101 | 56.456 s |

The first comparison reduces exits by about 95%. The phase also became shorter. Dividing by the respective sample windows gives approximately 498,000 and 78,000 exits per second. The controls include an empty qcow2 layer to match the changed image. We did not capture a host trace of individual exit reasons. These data support a substantial cost from the original timestamp sequence without establishing a complete breakdown of VM exits.

The failed attempt is important. After four capability-related mapping flushes, the cached file server asked for four more capabilities. The deployment assigned 464 and specified 464 as the managed maximum. The manager computes the amount wanted by adding the request to the assignment. It cannot approve a request above the maximum. A second interactive attempt showed the same state with 361,717,760 bytes and 583 capabilities reported for the domain. The domain’s resource accounting and the configured assignment describe different quantities.

I retained the initial budget and doubled only the upper bound, allowing at most one extra starting allocation. Four fresh boots with this configuration and the experimental clock took 21.780, 21.487, 19.311 and 20.829 seconds. None of those four attempts issued the additional request. They establish that the combination can boot repeatedly. They do not show that a request was granted or that the stall has been eliminated.

### Measuring actual executable delivery

The private cache probe records a start after packet allocation and an end after sealing. The measured packet capacity was 2,095,584 bytes. The browser executable required 97 replies. During two runs with the original clock, its fill took 4.958 and 6.701 seconds. With the experimental clock, the same file took 1.892 and 2.064 seconds. These are end-to-end transfer intervals including service scheduling, memory handling, disk operations and copying. The storage device did not change.

In one completed control, the union of all multi-packet fills covered 14.395 seconds of a 29.558-second phase. In one completed clock experiment it covered 4.534 seconds of a 9.024-second phase. Those measurements explain why changing only the block device would leave a substantial amount of work. Two original-clock probe runs stopped before both frames, one with a transfer still open. The evidence files preserve the partial observations.

![Guest browser](../sources/screenshots/growweb14-page.png)

*Figure 1. A guest running the experimental clock and enlarged managed limit loaded example.org. The browser reported HTTP 200 and a second content frame. Several writing systems display missing glyphs. Successful navigation does not establish complete text rendering.*

### Compiler and presentation controls

I rebuilt the standalone C++ service at -O2 and -O3 against the same V8 archive. The stripped files occupied 14,411,632 and 14,423,920 bytes. Neither replacement was installed. The second setting added 12,288 bytes. A size measurement cannot establish a speed change. Inspection of the archive member and its matching object also showed that the Genode-specific permission routine calls a cache-coherency function for executable memory and returns success without changing access rights. That implementation cannot certify a transition from writable to executable storage. I kept the deployed service JITless.

A host-side row comparison experiment used 60 frames with a padded stride. With one changed row per frame, writes fell from 229,048,320 bytes to 245,760 bytes. In the -O2 run, the two full-copy trials took 17.118 and 16.253 milliseconds for the sequence. The reduced-write trials took 14.144 and 14.088 milliseconds. The cost of reading and comparing memory remains. When every row changed, the results overlapped. The desktop still uses full copies pending a guest test with actual framebuffer memory and refresh traffic.

## Comparison with published measurements

The [Genode 21.05 release notes](https://genode.org/documentation/release-notes/21.05) report 2.3 seconds from kernel entry to the Sculpt GUI. [Norman Feske’s measurement notes](https://genodians.org/nfeske/2021-04-07-performance) describe a reduction from about 3.9 seconds and show how logging itself perturbs a concurrent boot. Neither source describes our KVM configuration or includes the time to open a Chromium application.

To approximate that endpoint, a second set of boots used QMP screendumps. The detector compares the interior of the Files and Components menu against the reference pixels at 1920 by 1080. It samples after the framebuffer driver announces itself. It records the start of the last negative observation and completion of the first match. The first kernel debug-port line serves as a proxy for kernel entry. The actual entry precedes that line. The captured menu may follow earlier visible pixels and says nothing about whether input is already working.

| Guest | From QEMU launch to menu match | From first kernel line to match |
|---|---:|---:|
| Reference, 8 GiB | 16.84 s | 15.11 s |
| Experimental, 8 GiB, first trial | 10.49 s | 9.16 s |
| Experimental, 8 GiB, second trial | 12.29 s | 10.70 s |
| Experimental, 8 GiB, memory control | 11.41 s | 9.98 s |

![First visible menu](../sources/screenshots/menu14g.png)

*Figure 2. The detection criterion is visible at the top of the screen. The application nodes are already present in the graph, although their content frames have yet to arrive.*

At approximately four to five times the historical kernel-to-GUI figure, this system still has material overhead. The strongest evidence for the next investigation comes from varying the amount of guest RAM. In the 8 GiB control the 4 KiB retype pass took 5.337 seconds. The two adjacent 4 GiB runs took 2.769 and 3.808 seconds for that pass. Both smaller guests reported CPU session creation warnings and both reported that a protection domain was unavailable. These are useful measurements of the early memory phase. They do not establish a viable smaller application configuration. Changing memory size also changed the proportions of device and RAM objects.

The [seL4 benchmark table](https://sel4.systems/performance.html) reports a same-core call of 741 cycles and reply of 598 cycles on a 3.4 GHz i7-6700 with Meltdown mitigation disabled. The sum corresponds to about 394 ns for those two operations. Genode session construction includes work such as resource provisioning and routing. The number of KVM exits is a different observable again. It would be an error to multiply that count by the seL4 IPC cost. Native sel4bench and a small Genode RPC test on the same CPU would give a defensible comparison.

[Genode’s 25.08 notes](https://genode.org/documentation/release-notes/25.08) describe changes to per-domain page table allocation, per-CPU utilization tracking and the timer for seL4, along with memory-limit increases for browser workloads. Those are the same areas in which the configuration matters for our experiment. The notes provide no comparable first-frame latency.

For V8, the [2019 JITless study](https://v8.dev/blog/jitless) reported approximately 40% slower Speedometer 2.0 performance and an 80% regression on Web Tooling. These are benchmark-specific effects. Our standalone services run the JITless configuration. The browser uses another engine build, and the first several seconds of system initialization precede both. The [V8 startup snapshot example](https://v8.dev/blog/custom-startup-snapshots) describes context creation dropping from 40 ms to under 2 ms on a desktop. Context creation excludes loading an executable, opening service sessions and initializing an entire desktop. A comparable service test must time the context boundary itself.

The [GENODE-014 implementation and measurements](https://github.com/wesen/2026-12-15--genode-falkon-sel4/tree/main/ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation) include the QEMU experiment, compiler evidence, screenshot samples, counter intervals, incomplete cases and guide. The next high-value measurement is the division of the initial retype interval among kernel object creation, memory clearing and host page allocation. The experiments so far show where to look. They do not distinguish those three costs.
