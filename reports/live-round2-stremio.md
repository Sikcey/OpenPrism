# Stremio desktop live round 2

- **ByeDPI: BLOCKED.** Desktop playback, progress and per-process network association not established.
- **Zapret: BLOCKED.** Desktop playback, progress and per-process network association not established.
- **WARP/WireGuard: BLOCKED.** Desktop playback, progress and per-process network association not established.

The installed desktop shell and runtime were already running in session 1. From this execution context, `OpenInputDesktop(0, false, DESKTOP_SWITCHDESKTOP)` returned null with Win32 error 5 (access denied), foreground window was 0, and PIL screen capture failed with `OSError: screen grab failed`. Win32 enumeration sees the Stremio window but that does not establish access to its input desktop or player. Consequently no player interaction or playback was attempted. There is no screenshot or progress evidence. The administrator UDP readiness was not yet signaled during this inspection; no profiles, capture, routes, sound settings or service were changed, and the existing processes and runner were left alone. Prior mute state queried as unmuted; it was not changed.

## Proxy diagnosis

Prior [HTTP result](../artifacts/admin-runner/continuation-low/stremio/result.json) and [server log](../artifacts/admin-runner/continuation-low/stremio/server.log) show `ERR_INVALID_PROTOCOL` for a local HTTP origin. Installed Stremio `server.js`, around lines 72213–72254, passes an `https.Agent` to fetch for every destination; Node rejects that agent for HTTP URLs. This is in installed third-party Stremio, not WGTun routing. An isolated local HTTPS origin with a disposable self-signed test certificate succeeded through the same installed server proxy: [result](../artifacts/live-round2/stremio-https/result.json), [log](../artifacts/live-round2/stremio-https/server.log), [diagnostic](../scripts/live-stremio-https-diagnostic.py). This is server-side decode only, not desktop playback or an engine test. The installed app was not patched. A complete upstream fix would choose an agent for the current destination protocol on each redirect; the project does not own that code.

The available network evidence in [the consolidated report](live-validation-consolidated.md) does not establish Stremio desktop playback. Revalidation requires an execution context with access to the interactive input desktop, an acquired host lock after UDP readiness, a verified temporary mute with restoration, legal media, and player progress plus per-engine network association.
