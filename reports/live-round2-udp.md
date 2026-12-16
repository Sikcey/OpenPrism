# Round 2: admin/service readiness and UDP — 2026-11-15

**Host phase finished; host lock released in `finally`. Full privileged/packet validation remains blocked.** No other agent's untested report counts as completion.

## Admin and final service state

- Functional maintenance `Ping` repeatedly timed out (1.5-second connection timeout). Initial invocation without execution-policy bypass was rejected; subsequent functional attempts used bypass.
- Authorized hidden `Start-Process -Verb RunAs` was attempted once. Windows returned “operation canceled by user” (1223). No runner was started; no working admin runner can be kept alive. Pipe presence was never treated as readiness.
- Non-admin `pktmon status` returned access denied. Installed executable/version/hash reads also returned access denied. Installed version **unknown**, not inferred from the fresh client version.
- Existing `WGTunBroker` remains **Running**, PID **169364**, image `C:\Program Files\WGTun\Broker\WGTun.Service.exe --broker-service <existing-owner-SID>`. Final broker status: **disconnected**. Fresh service install/uninstall/reinstall **not executed**, because privileged backup/deployment was unavailable. No deletion occurred.
- Routes, DNS, service image/state/PID matched the initial baseline after baseline, WARP, ByeDPI and Zapret phases. User settings bytes restored after every phase and at final cleanup. Credentials/data were not replaced or printed. No audio-producing app was launched; no reboot, machine sleep, unrelated process termination or publication.
- Readiness and baseline handoff: `artifacts/live-round2/readiness.json`; lock release recorded in `artifacts/live-round2/coordination.md`. Later agents can change host state after this handoff.

## Fresh build and changes

Fresh self-contained Release backend published successfully to `artifacts/live-round2/fresh/backend`, version `0.2.0.0`. These binaries were clients of the **old installed broker** during the tests.

SHA-256:

- `WGTun.Service.exe`: `fee9a5b4f420379bf1d448d6754d7a8744d2e6510b76d1008912dec755c1b5d9`
- `WGTun.Service.dll`: `bfafc64c53fa016e3b6b3a177375e1f43ba9ecb7ebe3df6c77752040723c38ce`
- `WGTun.Core.dll`: `987eda49e57c379885ae9ee64932bb50b44aadba29cde9c82762b6c63948f0cb`

Added fixed maintenance operations for installed/fresh version+hash inspection, full broker/user-data backup, guarded fresh repair installation, and owned NIC packet capture/conversion. Fresh repair requires a completed backup and host lock. Capture stop refuses to stop a capture this runner did not start; starting does not replace an active capture. These privileged additions passed syntax validation but **could not be runtime-tested**. Existing fixed maintenance operations retained.

Added bounded `scripts/live-round2-udp.py`: actual transaction-validated STUN, certificate-verified HTTP/3 without TCP fallback, per-phase restoration, durable baseline/readiness, owner-checked lock release in `finally`. No production UDP bug was established by these tests; no speculative engine change or silent direct fallback was added.

Checks: **113 core assertions**, **82 capture-boundary assertions** passed. PowerShell parser, Python compilation and `git diff --check` passed. Build/check logs are in `artifacts/live-round2/`.

## Actual UDP and QUIC results

All IPv4 STUN requests to both `stun.cloudflare.com:3478` and `stun.l.google.com:3478` received valid matching random transactions, on baseline and each available engine. Individual transaction IDs, local ports, targets and response peers are retained in `udp-results.json`.

| Selected engine | IPv4 STUN: both servers | Cloudflare IPv4 HTTP/3 | Discord IPv4 HTTP/3 |
|---|---|---|---|
| Baseline | Response | Response | Timeout |
| Existing WARP / WireGuard transport | Response | Response | Response |
| ByeDPI standard | Response | Response | Timeout |
| Zapret standard | Response | Response | Response |

HTTP/3 required verified TLS and response headers over UDP/443; no TCP fallback. Qlogs retain actual QUIC events. These outcomes differ from the prior round and describe this run only; provider bypass reliability is not established.

**Routing attribution remains incomplete:** selected-process rules and engine logs were collected, but no independent NIC capture could run. Responses prove actual UDP/QUIC exchange, **not** absence of direct leakage or successful fresh-service routing. No leak-free pass is claimed. Existing native DNS/LAN bypass and capture dependency limitations remain; IPv6 fragmentation/unknown/existing-flow enforcement was not fixed.

Only an existing WARP profile was available. Custom WireGuard/provider testing was explicitly blocked by absence of an imported peer. The host snapshot contains only link-local/loopback IPv6 and no `::/0` route: IPv6 UDP/QUIC and IPv6 leak behavior are **blocked**, not passed. ByeDPI/Zapret are configured IPv4-only; their advertised fail-closed IPv6 behavior was not independently verified. No unsupported engine/provider capability is inferred from profile selection.

Evidence: `artifacts/live-round2/udp-results.json`, `readiness.json`, `warp-logs.json`, `byedpi-logs.json`, `zapret-logs.json`, `qlogs/`, `build.txt`, `core-checks.txt`, `capture-contract.txt`, `udp-run.txt`.

## Remaining work

Functional elevated runner, protected installed hash/version inspection and backup; actual fresh-service lifecycle; independent packet attribution for every available engine; direct-leak/fail-closed verification; IPv6 with usable upstream connectivity; additional WireGuard providers. Native Discord/Stremio agents must report their own actual tests separately. No privileged completion is claimed.
