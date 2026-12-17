# Sources for the Folio study

The article uses [the application at 98beac9](https://github.com/wesen/genode-sculpt/tree/98beac9cbc377ec15dd0071020ff947dff474e76/repos/gems/experiments/workspace), [the restart callback](https://github.com/wesen/genode-sculpt/blob/98beac9cbc377ec15dd0071020ff947dff474e76/repos/os/src/lib/sandbox/child.h#L778) and [the original guest evidence](https://github.com/wesen/2026-12-15--genode-falkon-sel4/tree/0caf95740d874824a8b9918d97d6707a0396a579/ttmp/2026/12/17/GENODE-008--the-javascript-desktop-on-sculpt/sources). The native serial trace, replay code, disk inspection and original full frames supply the measurements.

I consulted the following primary references on 17 December 2026. The digests identify the Markdown reading copies extracted with `defuddle parse` in the ignored `sources/local` directory. They are separate from the pinned guest sources.

- [The init component](https://genode.org/documentation/genode-foundations/26.05/system_configuration/The_init_component.html) explains routing, service requests and the role of the parent.
- [V8 embedding](https://v8.dev/docs/embed) defines scopes, contexts and handles. The retained Blink objects are specific to this application.
- [Preserving and resetting state](https://react.dev/learn/preserving-and-resetting-state) documents the lifetime of component state by tree position and type.
- [Customizing RTK Query](https://redux.js.org/toolkit/rtk-query/usage/customizing-queries) describes the `queryFn` extension point and `fakeBaseQuery`.
- [Sculpt 26.10](https://genode.org/documentation/articles/sculpt-26-10) documents the operating system controls used for the replacement.

```text
12c7e53a1700eaa87177885bec46e7f2c88bcf003f3a7b2b59068d27217df221  init.md
08ff835de12b1f0917034fd14189744ab5945e7a5d1aa201651e7e184e6b8a6a  v8.md
d06ae8f3290e38fda593c0b90d0fd6e5fcc7d72cca05bd9f8dc7a455a929d33b  react.md
4be465f0db533380302b4547f98d7aebd2576ea274e6fee64c274cd5142f5c90  rtk-query.md
910b5968bff9bbe5fc82eda88fa139ca81cb96fec287fa0c2372d692c8939c79  sculpt.md
```
