# Sources for the service study

The role scripts and configuration in [Genode revision 432e01a](https://github.com/wesen/genode-sculpt/tree/432e01ac10c730d394e329bfc1e25637b84b1f47/repos/gems/experiments/js_services) specify the programs tested. [Evidence commit 071b0d2](https://github.com/wesen/2026-12-15--genode-falkon-sel4/tree/071b0d215a1cbcb2e335b8cbefdede28ffccbc78/ttmp/2026/12/17/GENODE-007--standalone-v8-services-and-persistent-state/sources) contains the cold disk and live measurements. These are the sources for numerical claims in the article. The material below documents the external interfaces.

I opened the public primary sources on 17 December 2026 and rendered local reading copies with `defuddle parse`. The digests identify the copies in the ignored `sources/local` directory. These are digests of extracted Markdown, so a different extraction version may produce different bytes. The public documentation describes the APIs. The local 26.10 code takes precedence for details of the actual run.

- [Common session interfaces](https://genode.org/documentation/genode-foundations/25.05/components/Common_session_interfaces.html) covers ROM updates, Report and parent routing. See `genode-sessions.md`.
- [OS session API](https://genode.org/documentation/genode-foundations/25.05/api/OS-level_session_interfaces.html) covers the Report operation and file system interface. See `genode-report.md`.
- [Resource accounts](https://genode.org/documentation/genode-foundations/25.05/architecture/Resource_trading.html) covers assigned and consumed resources. See `genode-resource-trading.md`.
- [V8 embedder guide](https://v8.dev/docs/embed) covers local handles, persistent handles and contexts. See `v8-embedding.md`.
- [QEMU image tools](https://www.qemu.org/docs/master/tools/qemu-img.html) covers the roles of check, convert, a backing image and an overlay. See `qemu-images.md`.
- [Sculpt 26.10 manual](https://genode.org/documentation/articles/sculpt-26-10) covers the Components view and lifecycle operations. See `sculpt-26-10.md`.

```text
990a596012df5aff25391542133cc58717da1cbdfc023962bd5f960fcd365417  genode-sessions.md
21ea60d48efb74cda92af9816ea3e23d5ed9da6657d43b282c14513627e9291e  genode-report.md
b097ca8a19b89aaa28ddabd478f1502a189836435ce2c11e2a7faf9045183648  genode-resource-trading.md
08ff835de12b1f0917034fd14189744ab5945e7a5d1aa201651e7e184e6b8a6a  v8-embedding.md
8916a4500977d6b5c035ba811933b525fce742532ee5842c90b32244c285ff10  qemu-images.md
910b5968bff9bbe5fc82eda88fa139ca81cb96fec287fa0c2372d692c8939c79  sculpt-26-10.md
```
