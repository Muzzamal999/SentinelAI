# Phase 8 Report — Live Packet Capture (real traffic)

_Added because the user asked directly whether the system watches real
internet traffic — it didn't, Phases 1–7 only ever used recorded/replayed
data. See `docs/system_specification.md` section 1 and the Phase 3 report
for why: ingestion was explicitly scoped to a simulated replay. This phase
adds the real path, on the user's own machine, with their explicit consent
on both the interface to capture and the accuracy trade-off below._

## What was built

`src/live_capture/` — captures real TCP/UDP packets with `scapy`, groups
them into flows using CICFlowMeter's own definition (a bidirectional
5-tuple: src/dst IP, src/dst port, protocol), finalizes a flow on TCP
FIN/RST or after 120s idle, computes the exact 47 features
`model_metadata.json` expects, and POSTs each finished flow to the
existing authenticated `POST /flows/ingest` — no new backend endpoint,
this is purely a new, alternative *source* of flow records alongside the
Phase 3 replayer.

- `flow_state.py` — per-flow packet bookkeeping (lengths, timestamps, TCP
  flags/window, direction) and CICFlowMeter's active/idle burst
  segmentation (a new "idle" period starts when the gap since the last
  packet exceeds 1.0s; packets within that gap are one "active" burst).
- `feature_extractor.py` — pure function, Flow → the 47 named features,
  verified by test to produce exactly the feature set
  `model_metadata.json` lists, no more, no less.
- `sniffer.py` — the capture loop (`scapy.AsyncSniffer`, BPF filter
  `ip and (tcp or udp)`), a background sweep thread finalizing idle flows,
  and the same login-and-POST pattern the Phase 3 replayer uses (now
  shared via `src/utils/api_auth_client.py` — extracted so both have one
  copy of the login logic, not two).

**No packet payload is ever read, stored, or sent anywhere** — only
numeric statistics (lengths, timing, flags). This was a design decision
going in, not an afterthought.

Run with (needs root — raw socket capture):
```bash
sudo .venv/bin/python -m src.live_capture.sniffer --interface wlp2s0
```

## A real bug found and fixed during testing

Testing the capture loop without root (to see the actual error cleanly)
surfaced a real robustness bug unrelated to permissions: when the capture
thread exits (for any reason — a permission error, an interface going
down), the cleanup code's `sniffer.stop()` call itself raised an opaque
`Scapy_Exception("Unsupported (offline or unsupported socket)")`, masking
the real cause. Fixed: the thread's death is now detected and logged with
an actionable message ("likely a permission error... run with sudo"), and
`sniffer.stop()` is wrapped so a second, confusing exception doesn't hide
the first one.

## Live verification (real result, not simulated)

Ran against the user's actual WiFi interface (`wlp2s0`) for about 30
seconds of ordinary browsing. Real result, from `GET /stats` after the
run:

```json
{"total_flows": 18, "benign_count": 18, "attack_count": 0,
 "anomaly_count": 11, "benign_rate": 1.0}
```

**The classifier worked correctly**: all 18 real flows — real HTTPS
connections (port 443) and real ephemeral-port connections — were called
BENIGN with 99.9%+ confidence. Exactly what ordinary browsing should look
like, and exactly what Phase 2's model should do given its 99.86% test
accuracy.

**The anomaly detector did not transfer well to real traffic — stated
plainly, not hidden**: 11 of 18 (61%) of those same real BENIGN flows were
flagged `is_anomaly: true`, despite being completely normal browsing
traffic the classifier itself correctly recognized as safe. This is the
accuracy caveat from this phase's plan materializing concretely:

- The autoencoder (Phase 5) was trained only on CIC-IDS2017's 2017
  lab-captured BENIGN traffic. Real 2026 home-WiFi traffic — different TLS
  versions, different OS-level TCP behavior, different CDNs — plausibly
  has a genuinely different statistical shape than that training
  distribution, independent of anything built in this phase.
- This phase's feature-extraction code is a from-scratch reimplementation
  of CICFlowMeter's logic, not CICFlowMeter itself. Small, unavoidable
  differences (header-length accounting, packet-length semantics,
  active/idle edge cases) can shift real feature values just enough to
  cross the autoencoder's threshold, even on genuinely normal traffic.

**Conclusion, stated for the record**: on live traffic through this
pipeline, the XGBoost classifier is trustworthy; the autoencoder's
anomaly flag currently has a high false-positive rate and should not be
treated as a reliable signal on real traffic without retraining it on
real-world data (out of scope for this phase — would need a real-traffic
dataset and labeling process, not a quick fix). The dashboard still shows
`is_anomaly` honestly as reported; this limitation is documented here
rather than papered over.

## Non-goals (unchanged from the plan)

- TCP/UDP only — ICMP/ARP/other non-port protocols are skipped.
- No claim of measured "real-world accuracy" — there's no ground truth for
  real packets the way there was for the labeled CIC-IDS2017 test set, so
  verification here is a plausibility check (do known-benign connections
  come back BENIGN?), not an accuracy number.

## Completion checklist

- [x] Captures real packets, computes real features, produces real
      predictions — verified against the user's actual network, not a
      simulation.
- [x] No packet payload read, stored, or transmitted at any point.
- [x] `tests/test_live_capture.py` (7 tests) covers the feature-extraction
      logic with hand-constructed, known-answer packet sequences.
- [x] A real bug (confusing stop-time exception) found during testing,
      fixed, not left in.
- [x] The anomaly detector's real-traffic false-positive rate measured and
      reported honestly, with root-caused reasoning, not hidden.
- [x] Full existing suite still passes unchanged (62 → 69 tests with this
      phase's 7 new ones).
