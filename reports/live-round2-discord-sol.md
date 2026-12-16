# Native Discord and local desktop control

2026-11-15, approximately 19:31 Europe/Istanbul.

Implemented `scripts/local-desktop.py`: local screenshot, session status, window enumeration, focus, cursor movement/click and keyboard commands using normal Windows APIs. No network listener, remote transport or credential access. Input commands require a matching `artifacts/live-round2/host.lock/owner`. Actual screenshot capture succeeded in session 1. Native Discord window focus succeeded through the same pywinauto API. Click and keyboard commands were not exercised.

Archived the hours-old `stremio-sol` lock after confirming no live Python test process remained. The current broker was already connected, unlike the earlier handoff baseline. Its connection was preserved; no engine/profile/service changes were performed. Elevated maintenance `Ping` now returned `success:true,elevated:true`; the earlier elevation blocker is no longer current. The runner was not stopped.

Ran `scripts/live-discord-sol.py` against the installed `app-1.0.9268/Discord.exe`. Default audio endpoint was already muted, verified muted during observation and restored to muted afterward. Five Discord processes were observed, all under the versioned installation directory. The native window was titled `Discord Updater` and visibly displayed “Update failed — retrying in 5 sec...”. No Discord TCP connection was present in the single post-launch sample. This does not exclude earlier or later transient connections.

Evidence: `artifacts/live-round2/discord-sol/observation.json` and local screenshot `native.png`. The full desktop screenshot includes unrelated open windows; do not publish it. No messages, calls, voice joins, login or account changes were performed. No tokens or application logs were read. The newly launched Discord process was left open; unrelated processes were untouched.

Validation: both new Python scripts passed `py_compile`; real session status, screenshot capture, endpoint mute verification and native window focus succeeded. Network baseline remained connected afterward. The owned host lock was released in `finally`.

ByeDPI, zapret and WARP were not independently selected in this continuation. Authenticated gateway connectivity, per-engine child-process capture attribution, voice/UDP and fresh-service lifecycle remain unverified. Updater failure is not a gateway or capture-rule diagnosis; no product capture change was justified by this evidence.
