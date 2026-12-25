# Changelog

## 2026-12-24

- Initial workspace created

## 2026-12-24

Imported CapRPC, ran it in a guest and corrected its scheduler flag. Binder does not fit Genode, because a thread gets no new call while one is open. New module gcap covers what Genode needs, tested on a debug kernel with planted faults.

## 2026-12-24

Repeated the measurements, corrected two conclusions of diary step 4. Waiting callers of gcap no longer count as load.
