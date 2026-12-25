# Boot and test in QEMU

The target is a disposable x86-64 Linux 6.18.x guest on an x86-64 Linux host. All BPF loading and optional module operations happen inside the guest. The QEMU runner attaches no disk, host directory or network device. You do not need root on the host to run TCG.

## 1. Install build tools

For Debian 13 with the normal repositories, the following is a starting set. Use comparable packages on other distributions. Use a current libbpf 1.x with struct_ops link support, preferably at least 1.5. The default build links the shared `libbpf.so.1`. Prefer the system development headers. When they are absent the loader declares the small subset of the public ABI it needs.

```sh
sudo apt-get update
sudo apt-get install build-essential linux-libc-dev python3 clang llvm libbpf-dev \
    libelf-dev zlib1g-dev libssl-dev dwarves flex bison bc perl rsync cpio \
    kmod pkg-config xz-utils zstd qemu-system-x86 git
clang --print-targets | grep bpf
pahole --version
qemu-system-x86_64 --version
make check-scx
make guest
```

Use `make CLANG=clang-19 check-scx guest` to select a specific LLVM version. The C compiler and the BPF compiler can differ. The build uses a compact CO-RE definition of the accessed kernel fields and pinned enum values. No host vmlinux or bpftool dump is required for building. The running guest supplies the real BTF. `make check-scx` parses the ELF object locally without loading any kernel program.

`make guest` packages the native dynamically linked binaries, their runtime dependencies found with `ldd` and the BPF object into `build/guest.cpio.gz`. The Python writer and independent reader check the newc records and payloads. Only build the archive from trusted local binaries. Use a normal glibc runtime in its default library paths. Custom loader search paths from the host are not exported into the VM.

## 2. Get the right kernel

If you have a suitably configured `bzImage`, skip straight to step 3. Otherwise start from a clean, trusted 6.18.y release. A branch checkout follows stable updates. Record the commit to reproduce it exactly. Keep the source tree separate from the output directory.

```sh
git clone --depth 1 --branch linux-6.18.y \
    https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git ../linux-6.18
git -C ../linux-6.18 rev-parse HEAD
JOBS=4 make kernel LINUX="$(realpath ../linux-6.18)"
```

Allow substantial disk space for a kernel with debug information. Set `KBUILD=/absolute/empty/output` if needed and pass it consistently to subsequent Make invocations. The [build script](../qemu/kernel.sh) runs `x86_64_defconfig` in that output directory and resets its `.config`. Do not point it at a build you want to preserve. It enables debug info with BTF, the BPF JIT and syscall, BPF events, sched_ext, devtmpfs, serial console, Unix sockets, futexes and compressed initramfs support. It checks required options **after** Kconfig resolution.

The normal path produces `build/linux/arch/x86/boot/bzImage`. No host kernel is installed or modified. Keep the version string and `build/linux/.config` with any published results.

## 3. Run the automatic suite

```sh
# For a kernel built by make kernel
make qemu

# Or supply your own kernel
make qemu KERNEL=/absolute/path/to/bzImage

# Optional hardware acceleration, requires access to /dev/kvm
ACCEL=kvm make qemu KERNEL=/absolute/path/to/bzImage
```

The [QEMU command](../qemu/run.sh) uses two virtual CPUs, 1 GiB RAM, a serial console and `rdinit=/init`. The cooperating threads run on guest CPU 0. The parent is free to use the other CPU. `QEMU_TIMEOUT=600s` extends the default five-minute host watchdog. It does not disable the independent per-call and run deadlines.

The guest runs 16 warmups and 96 measured calls in each short case. The matrix covers both transports, a nested chain, FIFO, head, shadow, a positive budget, zero budget, a physical-switch trace, scheduler detachment, a killed server, a stalled server and a clean restart. The fault cases are expected to return nonzero. They appear in the log without timing rows.

Look for **both** `CAPRPC_GUEST_PASS` and the host’s `PASS: live scheduler` message. A zero QEMU exit code alone is insufficient. `qemu/verify.py` also requires real scheduler callbacks, eligible wakeups, capped slices, a debit for every participant in the nested case and zero added preference on the depleted root. It checks physical switch opportunities separately. The final files are `build/guest.log` and `build/guest.json`. Replay the checks with `python3 qemu/verify.py build/guest.log`.

## 4. Customize the guest

For a quick change, edit the cases and common counts in [init.c](../qemu/init.c) and update the matching expectations in [verify.py](../qemu/verify.py). The next `make qemu` rebuilds the initramfs. This VM is deliberately noninteractive. For longer investigations use a conventional Linux 6.18.x development VM, copy the repo into it and run the following **inside** that VM.

```sh
make check-scx
cat /sys/kernel/sched_ext/state
sudo ./build/caprpc-scx --policy donate --depth 2 --samples 500 \
     --warmup 50 --probe --work-ns 5000 --quota-us 200 --period-us 2000
sudo ./build/caprpc-scx --policy head --trace --samples 500 --warmup 50
sudo ./build/caprpc-scx --policy donate --detach --samples 500 --warmup 50
sudo python3 tools/bench.py --scx --probe --samples 200 --warmup 20 --runs 5
cat /sys/kernel/sched_ext/state
```

Do not run another scheduler concurrently. Test from the initial PID namespace. Tasks are registered by the PID visible to the kernel. The loader holds the link and checks `/sys/kernel/sched_ext/root/ops`. Ctrl-C initiates cleanup, and workers use a parent-death signal. The guest can always be discarded. Never treat a detached or failed run as a latency result.

For the additional device and handle tests see [device.md](device.md).

## 5. Troubleshooting

| Symptom | Investigation |
|---|---|
| Clang has no BPF backend | Select a distribution LLVM build with `bpfel` support. Run `make clean` before switching compilers. |
| Missing BTF or sched_ext sysfs node | Verify the guest kernel and `.config`. Confirm BTF generation succeeded and that the guest mounted sysfs. |
| Kernel refuses a callback or kfunc | Capture the first verifier or libbpf error. Check the v6.18 task fields, sched_ext enums and `scx_bpf_dsq_insert` signature. Do not bypass verifier checks. |
| ELF interpreter or shared object missing | Rebuild on a glibc x86-64 host. Check `ldd build/caprpc-scx` and the printed archive manifest. |
| Zero opportunities | Inspect `wakes`, `candidates` and `expired`. Verify the tasks blocked, shared CPU affinity and entered the class. Early running or preemption can eliminate opportunities. |
| A long contended benchmark exceeds its timeout | Reduce samples and warmup together or increase `--run-seconds`. A competing task may take an entire slice per wakeup. |
| Guest does not complete | Keep `build/guest.log`. Remove `loglevel=4` in the launcher to see early boot diagnostics. Check `CONFIG_SERIAL_8250_CONSOLE` and `CONFIG_RD_GZIP`. |

QEMU TCG is for correctness testing. Virtual CPU timing reflects emulation and host load. Use a controlled machine for latency claims. See [direct Linux boot](https://www.qemu.org/docs/master/system/linuxboot.html) and the [6.18 scheduler reference](https://docs.kernel.org/6.18/scheduler/sched-ext.html).
