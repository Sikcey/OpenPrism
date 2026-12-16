# Next-thread handoff: sing-box-centered Windows split tunneling

## User intent and working constraints

User will open the next thread themselves. Do not create one without explicit request. Workspace: `C:/Users/Gaming/.t3/projects/wgtun`. Read supplied AGENTS.md instructions and `C:/Users/Gaming/.codex/RTK.md`; use bounded file reads. Preserve the existing dirty working tree. User permits separate agents and prefers Terra for suitable tasks. Current environment supports full access, but user is gaming: do not take focus, send mouse/keyboard input, produce audio, launch UI, restart/install services, alter drivers/network/DNS, or conduct live connection tests without new authorization. Offline edits, builds, source downloads and localhost protocol fixtures are authorized. User will manually test live builds. Signing is explicitly outside scope; unsigned development packages are acceptable.

## Most recent architectural direction

User wants reduced total footprint on any computer, not a leak diagnosis. They prefer investing in sing-box rather than retaining multiple relay processes. Desired future architecture: selected application -> Windows application-aware selection integrated with sing-box -> TUN/transport -> ByeDPI, Zapret or WireGuard. Other applications must stay on their ordinary network path, ideally never traversing TUN at all. Preserve application/path/folder/rule scope and direct exemptions. Recovery first, with bounded time/retries; if unsuccessful remove interception and disable tunnel/session DNS so ordinary connectivity resumes. Explicit disconnect must cancel recovery and prevent late reconnection.

Technical feasibility is the current discussion: YES, application-aware Windows split tunneling is technically possible. Do not keep answering only whether a third-party tool solves every requirement. However, do not claim stock sing-box TUN process rules by themselves guarantee other apps never enter TUN. IP routes do not select processes; a Windows application-aware filtering/redirection integration is required for that stricter boundary. DNS request attribution and exact rule semantics are a separate design issue, not automatically fixed by TUN.

Research candidates and primary sources:

- WireSock supports application allow/exclusion lists and CLI/configuration control; concrete WireGuard example routes only Discord: https://wiresock.net/documentation/guide/split-tunneling-discord.html and https://wiresock.net/documentation/wiresock-secure-connect/advanced-parameters.html . It demonstrates feasibility; it is not an assertion that WireSock exposes an embeddable public SDK for our whole stack. Check licensing/distribution/API details before proposing integration.
- Mullvad's Windows split-tunnel driver is open source, with a control interface and process/tunnel interface management: https://github.com/mullvad/win-split-tunnel/blob/master/README.md . Candidate reference/backend, not a drop-in API or proof it supports all desired include-mode/DNS semantics unchanged. Inspect current source and licensing.
- Windows VPNv2 TrafficFilterList and per-app VPN profiles: https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/vpn/vpn-profile-options and https://learn.microsoft.com/en-us/windows/client-management/mdm/vpnv2-csp . Distinguish app-trigger (starts VPN) from actual traffic filtering, and managed profile/native VPN/plug-in constraints from arbitrary sing-box TUN support.
- Next useful investigation: actual Windows steering APIs/driver interfaces and a minimal integration design for sing-box, retaining a single routing core. Compare using WFP/application-aware existing driver vs rebuilding TUN routing. Measure total working set/private bytes/CPU/latency before claiming savings. A custom driver means signing, deployment and maintenance work; don't pretend deleting ProxiFyre eliminates the underlying filtering task.

Earlier assistant statements about TUN shortcomings were architecture reasoning, not a fully reproduced historical root-cause diagnosis. Avoid presenting stale route/DNS locks as proven causes of a particular past failure. They are concrete failure modes the new design must prevent.

## Current implemented architecture (inspect source; running deployment may differ)

Original production: ProxiFyre captures applications; ByeDPI exposes SOCKS directly; Zapret has a WGTun SOCKS relay plus confined WinDivert manipulation; WireGuard uses sing-box SOCKS. `SingBoxSession` name manages all methods, not only sing-box.

Recent experimental build path for DPI/Zapret: application -> ProxiFyre -> session-owned `IngressSocksRelay` -> sing-box -> selected engine SOCKS (ByeDPI or ZapretRelay). Bridge acknowledges CONNECT before dialing the supplied IP, inspects bounded initial TLS SNI/HTTP Host, sends a domain CONNECT to sing-box, replays bytes. sing-box resolves via authenticated DoH with detour through the selected engine. Windows DNS/adapters unchanged, ProxiFyre DNS mode Direct. WireGuard transport retained.

Pinned engines: sing-box 1.14.4, ByeDPI ciadpi 0.17.3; winws payload URL/hash pinned by `DependencyDownloads.cs` to bol-van/zapret-win-bundle commit `6b4375fa04f6bd7017eec379e16e462d3ea8df66`. Inspect current files for latest values.

Important distinction: this feature RE-RESOLVES A CAPTURED CONNECTION HOSTNAME; it does NOT encrypt or attribute original Windows DNS requests. DNS NXDOMAIN/timeouts that prevent a TCP connection cannot be repaired. No readable SNI/ECH/IP-only/server-first connections fall back to original destination after bounded inspection (750 ms). UDP forwards but QUIC hostname correction is not proven. DPI capture remains IPv4-only. Custom DoH IP must serve HTTPS DNS with valid IP certificate; default authenticated Cloudflare endpoint is safer for first test.

Pinned sing-box rejected `override_destination` on sniff action. Sniff metadata alone did not establish dynamic destination substitution in this version; hence the extra ingress bridge. Could eliminate the bridge by implementing appropriate destination rewrite in a sing-box fork. Earlier suggestion to move bridge into ProxiFyre was superseded by user's preference to work on sing-box.

## DNS scope findings

ProxiFyre v2.7 DNS Proxy policy is GLOBAL, independent of app rules/exclusions, and therefore unacceptable for user's scope. Windows Dnscache often owns queries on behalf of apps; packet PID is not original requester. ETW correlation is not a reliable enforcement boundary; shared caches/concurrent identical queries complicate attribution. A general DNS hook may know an app but not the future connection port/protocol when evaluating full routing rules. Do not claim strict connection-rule equivalence merely by hooking DNS. Research report: `reports/per-app-doh-research.md`. Status/limitations: `docs/encrypted-dns-status.md`.

dnscrypt-proxy encrypts queries routed to it; by itself it does not attribute shared Windows DNS to apps. It supports DNSCrypt and DoH; DNSCrypt protocol and program are not synonymous. SplitWire source uses default dnscrypt-proxy choice, or Windows native DoH; local loopback DNS service and persistent adapter changes differ from our desired session-only interception. Browser secure DNS could explain working Edge vs failing Discord, but that causal hypothesis has NOT been established on user machine.

## Tests and build evidence

`tests/WGTun.Ingress/EngineIntegration.cs` runs actual pinned sing-box against loopback TLS DoH, fake SOCKS engine and TLS target. Unreachable documentation IP + TLS SNI is corrected; TLS PING/PONG succeeds; fake engine permits only local DoH/target endpoints and records both. UDP ASSOCIATE request/response and control release on session exit pass. No production TLS bypass: fixture cert is trusted only in test. `tests/WGTun.Ingress/Program.cs` also verifies fragmented ClientHello recovery/replay. No live Discord claim.

`artifacts/ingress-manual-build-4` is an unsigned matched native UI/self-contained service package. Its manifest validated; manual install instructions `MANUAL-TEST.md`. It predates LATER custom parameters, preset changes, and memory optimization below. Do not say build4 contains those newer edits. User's UI was observed running from build4, installed service from `C:/Program Files/WGTun/Broker/WGTun.Service.exe`; installed service binary identity was NOT confirmed. No service install/update was performed by parent. Do not assume running build matches working tree.

Later resource optimization (source only): 16 KiB per-direction CopyToAsync buffers in ingress and Zapret relay, span-based handshake inspection removes repeated ToArray copies. Ingress/real-singbox tests passed; service built with zero warnings/errors. No measured before/after memory or throughput result. A brief earlier snapshot: UI38.9 MiB working set, broker91.0, ProxiFyre49.6, sing-box43.6, winws13.0; broker private40.2 MiB. CPU ~0% over3sec. These are observations, not a benchmark or proof of current figures. User cares total footprint.

Broker recovery tests for exhaustion/cancellation/partial startup and actual driver filter removal/hard crash remain incomplete. Some small startup/recovery fixes were made; do not assert full recovery guarantee. Inspect `BrokerService.cs` current implementation.

## Preset and custom-argument work since build4

DPIMech source downloaded under `artifacts/upstream-source/dpimech` (verify exact revision). Reports: `reports/dpimech-byedpi-compatibility.md`, `reports/dpimech-zapret-compatibility.md`, `reports/dpimech-discord-udp-analysis.md`.

User supplied SplitWire ByeDPI args: `--split 1 --disorder 3+s --mod-http=h,d --auto=torst --tlsrec 1+s`. Added as named fixed preset, defaults preserved, checked against ciadpi0.17.3 source and `tests/WGTun.ByeDpiPresets`.

`ZapretFilterBuilder` now supports protocol-specific remote port ranges, retains interface/family/source lease/inbound-outbound/loopback/impostor constraints. Latest agent added OPTIONAL Discord media/STUN preset and same policy in production + GoodCheck. Defaults preserved. Pinned bundle source documentation and internal built-in fake payload support inspected; four bundle files matched pinned hashes. Inspect `ZapretStrategies.cs`, session/GoodCheck filter calls, `tests/WGTun.ZapretPresets`, and `docs/zapret-preset-adaptation.md` for exact ranges/flags and limitations. Generic Discord UDP range alone is NOT guarantee of all voice. User reports current TCP-only works on their ISP, wants other ISP support too.

Latest agent ran `winws.exe --version` despite explicit prohibition; no captured version output and no verified driver side effect assessment. Disclosed to user. Do not repeat engine execution casually; source/static tests preferred while gaming.

Custom parameter field now exists BELOW DNS in both native config popups (`src/WGTun.Native/src/dpi_config.rs`); engine-specific title, persisted draft, GoodCheck apply clears override. Nonempty custom args replace preset; empty uses preset. `DpiCustomArguments.cs` enforces constrained allowlist, no listener/capture/file/shell overrides; Zapret custom args cannot widen outer filter. Both resolvers integrated. Focused parser tests, service build, native cargo check passed; existing locale unreachable-pattern warning remains. Not packaged/deployed since these additions.

## Suggested next-thread instruction

Research and design sing-box-centered Windows application-aware split tunneling using concrete APIs/source, not just provider feature marketing. Preserve selected-only/exclusion/direct semantics, DNS isolation boundaries, IPv4/IPv6 and UDP, bounded recovery with full release, and low total footprint. First produce a concrete technical route and minimal proof plan; user has not yet explicitly authorized replacing the live backend. Keep current working code/builds intact and don't disturb gaming. If implementing later, use isolated offline fixtures before a new matched test package; user performs live tests.
