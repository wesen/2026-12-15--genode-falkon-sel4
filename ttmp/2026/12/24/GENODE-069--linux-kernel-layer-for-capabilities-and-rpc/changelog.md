# Changelog

## 2026-12-24

- Initial workspace created

## 2026-12-24

Imported CapRPC, ran it in a guest and corrected its scheduler flag. Binder does not fit Genode, because a thread gets no new call while one is open. New module gcap covers what Genode needs, tested on a debug kernel with planted faults.

## 2026-12-24

Repeated the measurements, corrected two conclusions of diary step 4. Waiting callers of gcap no longer count as load.

## 2026-12-24

gcap: calls can be interrupted by any signal and continued, no allocation for each accepted call (see GENODE-070)

### Related Files

- /home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/24/GENODE-069--linux-kernel-layer-for-capabilities-and-rpc/sources/gcap/gcap.c — Module
