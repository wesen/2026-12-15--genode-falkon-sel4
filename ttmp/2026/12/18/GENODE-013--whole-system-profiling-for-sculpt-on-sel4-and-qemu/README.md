# Whole-system profiling for Sculpt on seL4 and QEMU

Start with the [ticket](index.md) and [diary](reference/01-implementation-diary.md). The [core probes](scripts/core/) modify selected private builds. The [console](scripts/console/) consumes the data. The [launcher checks](scripts/check-launch.sh) verify desktop defaults without starting a guest.
