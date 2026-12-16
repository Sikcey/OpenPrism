# Stremio desktop fallback — 2026-11-15

Actual desktop playback is **not verified** for ByeDPI, zapret, or WARP. Engine startup and a reachable media origin do not establish playback.

## Evidence

- The earlier OS/session barrier was disproven: session 1, WinSta0, Default desktop; OpenInputDesktop succeeded with access masks 0x1, 0x40, 0x100 and 0x101. Stremio PID 217820 had a visible window. A fresh read-only probe at approximately 18:30 UTC confirmed this again (`artifacts/live-round2/stremio-sol/session.json`). SetForegroundWindow had separately failed with error 0; that failure alone does not prove desktop automation unavailable.
- `artifacts/live-round2/stremio-sol/engines.json` records successful connect/disconnect responses for all three engines, with the explicit service qualification that internet access was not verified. The legal Sintel trailer HTTPS origin returned HTTP 200 and video/mp4.
- ByeDPI and zapret trials recorded endpoint mute as true and took screenshots at 5 and 15 seconds. Inspection of `byedpi-15s.png` shows the Stremio logo and unset time counters, not decoded video or advancing player progress. The attempted JSON player deep link therefore did not establish playback. Connection snapshots show Stremio runtime listening on local server ports; they do not establish a remote media flow through the selected engine.
- Capture logs include application association for stremio-shell-ng and stremio-runtime. Association is configuration evidence, not proof that media packets traversed the engine.
- WARP has connect/disconnect responses only, without playback snapshots or mute-verification evidence. It must not receive a playback pass.
- The prior HTTP proxy ERR_INVALID_PROTOCOL diagnosis and isolated HTTPS proxy success remain diagnostic evidence only; see `reports/live-round2-stremio.md`. No third-party install was modified.

## Restoration and current constraint

The saved engine report records settingsRestored=true and statusAfter.connected=false. Coordination records host release after those trials. The original audio backup was mute=0; the fresh read-only audio check also returned 0. No audio, input, focus, profile, route, or DNS changes were made during this continuation. An admin-runner PowerShell process exists in session 1 (PID 5492); process presence alone does not prove runner responsiveness. A host lock currently exists and was left untouched.

The latest user instruction in the parent conversation at 18:29:33 UTC cancels focus control and asks not to disturb gaming. Desktop playback retries and shared-network mutations were therefore stopped. The remaining work is a working Stremio media-open path followed by muted, bounded player-progress and routing verification for each engine when interactive testing is authorized again. The current blocker is this user constraint plus unverified media loading, not an OS desktop-access barrier.
