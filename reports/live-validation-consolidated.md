# Live validation, 2026-11-15

LOW reasoning; no delegation, new UAC, publishing, reboot, sleep or physical network disruption. Prior CI fixes and 14 accepted sing-box configurations were not repeated. No additional Sol continuation evidence was found in the repository. Historical reports retained.

## Fresh artifact / cleanup

**PASS:** fresh `artifacts/live-validation-build/WGTun.exe` (5,030,912 bytes), SHA-256 `3c7b9dc006e3bc68d65893895fbf1d58535a718c48606cc507f35e2eaeebf001`. Hidden `--background --inspect-only` launch survived three seconds with foreground unchanged; PID 220876 left running. Original UI preserved. Package validation and actual fresh-payload fixture install/uninstall passed, including identical EXE and preservation of a foreign file. Fixture mode skips services/registry/UI.

**PASS:** removed **482,312,291 bytes / 2,895 files** of inactive debug incremental compiler cache. Fixed literal workspace target, resolved paths, reparse ancestors/entries and absence of compilers were checked. Distributables, binaries, release target, source, data and evidence preserved. Initial cleanup command was automatically rejected; narrower guarded script succeeded.

## Live network outcomes

Fresh backend client commands used the **old installed privileged broker**, not a fresh service deployment. Real non-DNS UDP STUN responses matched random transactions; capture logs associate the probe process with the engine SOCKS endpoint. These are engine/application checks, not independent packet-capture proof.

| Test | Pass | Fail |
| --- | --- | --- |
| Baseline | example.com HTTPS, STUN, Cloudflare HTTP/3 | Discord HTTPS reset; Discord HTTP/3 timeout |
| ByeDPI selected | example.com + Discord HTTPS, STUN, Cloudflare HTTP/3 | Discord HTTP/3 timeout |
| Zapret selected | example.com HTTPS, STUN, **Discord HTTP/3 200** | Discord TCP + Cloudflare HTTP/3 timeout |
| Existing WARP/WireGuard | example.com HTTPS, STUN | Cloudflare + Discord HTTP/3 timeout |
| Native ByeDPI | SOCKS5 UDP DNS response, HTTPS, muted isolated Edge Discord TCP landing page | Login/voice not tested |

HTTP/3 used aioquic 1.3.0, IPv4 UDP/443, verified certificates and response headers, with **no TCP fallback**. Initial bounded shutdown did not flush event logs; fixed and checked separately on baseline only, with original engine response evidence retained in JSON. STUN success alone does not prove QUIC success. Older selected HTTPS failure did not recur with explicit `curl --noproxy '*'`; its original cause remains inconclusive because the prior harness omitted stderr and depended on the discontinued maintenance pipe.

**PASS, limited:** actual Stremio server HLS decoded a generated legal silent clip, with audio disabled and null output; loopback listeners and isolated settings. Hardware autodetection interfered initially; isolated software transcoding resolved HLS playback. Its HTTP proxy endpoint still failed HTTP 500 / `ERR_INVALID_PROTOCOL`. Desktop playback, external/provider stream and capture routing remain unverified. User Stremio processes subsequently observed were preserved.

**PASS:** installed-broker owned-child crash and synthetic network-rebind recovery simulations. Final routes, DNS, service state/path/PID match the initial snapshot; disconnected. Simulations are not real reboot/sleep/link-loss tests.

## UDP support and scoped changes

All project engines already implement UDP: native ByeDPI SOCKS5 UDP ASSOCIATE, Zapret reserved-port relay, sing-box SOCKS UDP into WireGuard. No fake support or new direct fallback was added. Supported platform is Windows. Extended capture checks passed **82 assertions**, covering all four profiles and three scopes: UDP stays on selected SOCKS transport; UDP-only rules exclude TCP; IPv6 declarations match engine capabilities. Added bounded harnesses, guarded cleanup and muted isolated Edge SOCKS testing. Python syntax and diff checks passed; unrelated edits preserved. Baseline qlog smoke check retained 84 actual QUIC events after the flush fix.

ByeDPI/Zapret capture is IPv4-only; matched IPv6 is blocked by the dependency. DNS/53 and LAN bypass remain explicit existing policy. Fragmented IPv6 and existing/unattributed flows prevent a kill-switch guarantee. Dependency enforcement and packet verification remain outstanding; see `docs/capture-boundary.md`. Successful STUN/QUIC does not imply every provider, datagram size or destination works.

## Residual blockers / caveats

- Current token is non-admin; maintenance Ping timed out. Broker IPC works, but cannot deploy a fresh privileged binary. Installed path: `C:\Program Files\WGTun\Broker\WGTun.Service.exe`. Fresh service behavior, packet capture and actual Settings install/uninstall remain unverified; no new UAC attempted.
- No global IPv6/default route; IPv6 UDP/QUIC unverified. Only existing WARP profile available; custom WireGuard peer/provider presets not validated.
- Existing Edge sessions precluded new process-name capture tests. Isolated explicit SOCKS TCP test passed. Native Discord/UI/login/voice were not launched because no-focus/no-audio behavior was not established.
- All/exclude modes have new UDP contract coverage, not new whole-host live interception, which could affect existing sessions. Sustained playback, fragments and MTU boundaries remain unverified.
- The first harness omitted a pre-connect settings backup. Exact original saved-settings/last-profile restoration cannot be claimed, although network/service runtime baseline is restored. Later harnesses preserve settings bytes; retained test settings disable auto-connect. No credential contents printed or replaced.
- CI fixes were not pushed or remotely rerun. No real disruptive recovery scenario claimed.

Evidence: `artifacts/admin-runner/continuation-low/`: `results.json`, `extra-results.json`, `quic-results.json`, `fresh-launch.json`, `cleanup.json`, `staging-edge.json`, `stremio/result.json`, `udp-contract.txt`, `final-baseline.json`.

Primary references: [ByeDPI native UDP](https://github.com/hufrea/byedpi/blob/main/proxy.c), [aioquic API](https://aioquic.readthedocs.io/en/latest/asyncio.html), [capture behavior](https://github.com/wiresock/proxifyre/blob/v2.7.0/docs/configuration.md).
