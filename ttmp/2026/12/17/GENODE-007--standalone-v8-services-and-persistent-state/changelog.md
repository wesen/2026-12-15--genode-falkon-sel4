# Changelog

## 2026-12-17

- Initial workspace created

## 2026-12-17

Defined the design and guest acceptance criteria under GENODE-005.

## 2026-12-17

Built the standalone JavaScript host and role-specific Sculpt packages from the existing source-built V8 archive (source commit 756b292). Guest qualification follows separately.

### Related Files

- /home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/js_services/build — Build and role packaging

## 2026-12-17

Verified separate seL4 V8 instances, duplicate command suppression, console state, Unicode edit, notices, monitored replacement of three workers and cold restore on the same qcow2 overlay (source 432e01a).

### Related Files

- /home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/scripts/05-readback.py — Offline binary and collection audit
- /home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/sources/serial-evidence.txt — Normalized live and cold boot checks

## 2026-12-17

Verified all live and cold checks, published the measured service architecture and six original frames in go-go-parc 4cfbbd3.
