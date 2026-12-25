# Changelog

## 2026-12-24

- Initial workspace created

## 2026-12-24

Kernel patch reduced to one exported function, tests and measurements done. 6.0 to 2.4 us in the virtual machine, most of it caused by the virtual machine. The preference for the next task was dropped, it made calls 10 % slower

### Related Files

- /home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/24/GENODE-070--hand-the-processor-from-caller-to-server-in-a-patched-linux-kernel/scripts/02-handover.c — Measurement
- /home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/24/GENODE-070--hand-the-processor-from-caller-to-server-in-a-patched-linux-kernel/sources/kernel-patches/01-wake-on-this-processor.patch — The change to Linux
