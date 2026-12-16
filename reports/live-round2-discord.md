# Native Discord live validation

Status: incomplete. At 2026-11-15 13:32 Europe/Istanbul, the installed Discord application was present at `%LOCALAPPDATA%\Discord\app-1.0.9268\Discord.exe` and no Discord process was running. The shared host lock was held by `udp-root` for initial readiness (see `artifacts/live-round2/coordination.md`). No Discord launch, capture or profile mutation was attempted while that lock was held.

| Engine | Native Discord result |
| --- | --- |
| ByeDPI | Not tested in this round; native gateway, authentication and UDP are unverified. |
| zapret | Not tested in this round; native gateway, authentication and UDP are unverified. |
| WARP/WireGuard | Not tested in this round; native gateway, authentication and UDP are unverified. |

The prior muted Edge landing-page result in `reports/live-validation-consolidated.md` is not evidence of native Discord login or gateway connectivity. Actual authenticated voice/UDP remains unverified; joining a voice channel was not authorized. Provider-specific behavior and available authentication remain unverified. No credentials or application logs were copied.

Code inspection: `src/WGTun.Core/ApplicationDiscovery.cs` canonicalizes Discord version directories to the installation root, and `src/WGTun.Core/ProxiFyreConfiguration.cs` supports folder-based application capture. Neither inspection establishes that Discord child processes or traffic are captured correctly. No code change was justified without native evidence.
