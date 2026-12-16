# DPIMech ByeDPI compatibility ? offline assessment

Source snapshot: DPIMech commit `fb608859df7cc93dadf9928576ccd9afc85434c4` (2026-11-15 03:21:54 +03:00); `strategies/default.json` SHA-256 `EB803A0A453D47B3A8A96E3C4233FEF35EF05BF55BB7C8ABBFE73B381FEC81AF`. The checked-out file has **12** `bye_dpi` entries. Upstream entries have **name and args only, no IDs**; row numbers below are catalog order, not upstream IDs. This is a pinned checkout, not proof of current remote main or runtime-fetched catalog. No scripts were executed and no connection or driver was opened.

WGTun pins Windows x64 ByeDPI 0.17.3, release archive SHA-256 `70d2c94147193cb915f9c6eb5144b8d404dacbcfa90bda2383b6b211afafa456`, and executable SHA-256 `EB53CEEEB981CC6735AC24BB1E51E725280B86630E80FDF19DDC4EE4A5B54EF4`. The local executable hash matches; its `--help` was inspected without a listener. [Version-tagged upstream parser](https://github.com/hufrea/byedpi/blob/v0.17.3/main.c) and [documentation](https://github.com/hufrea/byedpi/blob/v0.17.3/README.md) are primary sources. These are **ciadpi** arguments, not winws arguments.

## Catalog and parser assessment

All 12 use options present in the pinned Windows help and documented position/flag formats; no unsupported option was identified. This is source/help-based syntactic assessment, not a per-preset executable startup test. All require explicit broker-owned entries before WGTun can select them; none of these exact argument lists is an existing WGTun preset. The two `{sni}` entries require substitution: DPIMech replaces it with `www.google.com`; it is a fake-packet SNI, not the real destination. No external fake files or hostlists are required. Entries are applicable to TCP through the existing SOCKS chain, subject to behavioral verification; UDP manipulation is separately conditional on end-to-end UDP routing.

| # | Exact upstream name | Exact upstream args | Assessment and relative overhead |
|---|---|---|---|
| 1 | TLS record split | `-r 1+s` | Light; distinct from current TLS record position 1. |
| 2 | Disorder SNI | `-d1 -s1+s` | Two TCP operations; compare existing disorder and split. |
| 3 | OOB + disorder | `-o1 -d1` | Two TCP operations; OOB behavior is network-dependent. |
| 4 | Split + TLS record | `-s1 -r1+s` | Two TCP operations. |
| 5 | Split SNI + OOB | `-s1+s -o1+s` | Two TCP operations including OOB. |
| 6 | Fake + TTL | `-f1 -t6 -n {sni}` | Fake packet and TTL 6; substitute SNI; Windows fake reliability and TTL depend on path. |
| 7 | Fake modified CH | `-f-1 -Qr -n {sni} -t8` | Fake plus randomized ClientHello; substitute SNI; TTL 8 is path-dependent. |
| 8 | Disorder multi | `-d1 -d3+s -s6+s -d9+s -s12+s` | Five split/disorder positions; greater packet and processing overhead. |
| 9 | Auto: disorder → split | `-d1 -a1 -At,r,s -s1+s -r1+s` | Two auto groups plus UDP fake count 1; fallback can add retries/latency. |
| 10 | Auto: TLS rec → fake | `-r1+s -a1 -At,r,s -f-1 -n {sni} -t6` | Two auto groups plus UDP fake count 1; substitute SNI; fallback and fake add overhead. |
| 11 | HTTP host mixcase + split | `-Mh,d,r -s1 -r1+s` | HTTP modifications plus TCP split and TLS record; HTTP changes do not apply to HTTPS headers. |
| 12 | OOB SNI + TLS rec | `-q1+s -r1+s` | Disorder+OOB plus TLS record; more operations than a single split. |

Critical parser distinction: lowercase `-a1` is **`--udp-fake 1`**, not auto retry; uppercase `-At,r,s` is `--auto` with reset/timeout, redirect and SSL-error triggers and begins the subsequent strategy group. Thus both ?Auto? entries add one UDP fake where UDP reaches ciadpi; their fallback does not mean a general preset rotation. `-Qr` means fake TLS modification `rand`, `-Mh,d,r` modifies HTTP, and `-q` is disoob, not ordinary `-o` OOB. `-f-1` is an attached negative position, not another flag. Preserve ordering and grouping when converting to argument arrays. No preset contains unsupported Linux-only `--md5sig`; Windows fake behavior is documented upstream as potentially unstable.

## WGTun integration and priorities

`src/WGTun.Core/ByeDpiStrategies.cs` has 15 fixed entries, including two identical `--tlsrec 1` entries. `Resolve` rejects custom arguments and unknown IDs. Add individually reviewed fixed IDs/argument arrays, including fixed fake SNI, to that list and expose them through the existing preset model; do not accept raw upstream strings, placeholders, file arguments, listener overrides, or client-supplied executable paths at the privileged boundary. `SingBoxSession` supplies the loopback address and port itself. Bundled engine and its pinned hash suffice for the flags above; do not assume arbitrary external assets or newer engine semantics.

For a small first set, evaluate TLS record split (#1), Split + TLS record (#4), and HTTP host mixcase + split (#11) as distinct low/medium-cost TCP combinations. #2 and #3 are additional moderate-cost alternatives. Try fake/TTL (#6?7), five-position disorder (#8), and auto fallback (#9?10) only when simpler choices fail: fake and OOB depend on path/stack; multiple split positions and retry can cost latency and packets. This is a complexity ordering, not measured performance or ISP effectiveness. #12 is `--disoob`, distinct from existing ordinary OOB. No claim of bypass success is established.

GoodCheck enumerates the fixed list, explores each candidate, and confirms up to four successful candidates, with a 12-minute overall limit. Adding all 12 increases scan work and may hit that limit; avoid replacing the existing list blindly. It uses certificate-validated HTTP/1.1 HTTPS GET over a direct local engine SOCKS session and accepts status 200?399; it does not exercise the complete application ingress/sing-box chain or certify UDP, QUIC, voice, DNS behavior, games, or ISP-wide success. The old log parser also expects exactly the current fixed list count.

## DNS and UDP boundaries

In the stated selected-app path, ProxiFyre enters `IngressSocksRelay`, then sing-box and ciadpi. Ingress handles SOCKS CONNECT and forwards UDP ASSOCIATE control traffic; this alone does not prove all application datagrams traverse the complete chain or that return traffic works. ByeDPI enables UDP association by default, but only #9?10 request `--udp-fake 1`; the other ten have the default zero. This does not establish Discord voice/STUN/media or QUIC effectiveness, nor does it cover traffic outside selected application capture. No separate Discord investigation or live test was performed.

The current sing-box DPI configuration uses authenticated DoH and routes the upstream through the active outbound; Windows system DNS remains Direct in the stated architecture. Ingress may recover HTTP Host or TLS SNI from an IP-targeted TCP CONNECT and pass the domain onward; encrypted or absent names cannot be assumed recoverable, and UDP lacks that TCP sniffing. A preset does not change Windows DNS and does not prove DNS privacy or correctness end-to-end.

Evidence: `src/WGTun.Core/DependencyDownloads.cs`, `SingBoxDependencies.cs`, `ByeDpiStrategies.cs`, `SingBoxSession.cs`, `GoodCheck.cs`, `GoodCheckSession.cs`, `IngressSocksRelay.cs`, and `SingBoxConfiguration.cs`; DPIMech `strategies/default.json`, `crates/core/src/catalog.rs`, and `crates/service/src/launch.rs`. No production files were modified.
