# Phase 7 Report — Frontend

_Not in the original Phase 3–6 report list the plan named, added for
completeness — leaving the frontend undocumented while every backend phase
got a report would make the doc set inconsistent._

The frontend went through three real iterations, each driven by direct user
feedback rather than my own guesses at "done":

1. A minimal dark dashboard (3-pane: sidebar filter → alert list → flow
   detail), visually referencing the "Freight Command" template surfaced
   during the Step 2 `motionsites.ai` review.
2. A visual-polish pass ("ui is too dirty and bad") — header bar, KPI row,
   floating card panels, Lucide icons, gradient accents — plus two
   `dataviz`-skill-validated charts added on request.
3. **A full rebuild to match three reference screenshots the user
   provided** of a cyan/glow SOC-dashboard design (Dashboard, Threats, and
   Analytics views) with the instruction "I want this exactly." This is
   what ships. Sections below describe the final (v3) build; v1/v2 are
   kept here only as the record of how it got there.

## What was built (v3)

`frontend/` — React 19 + TypeScript + Tailwind CSS v4 (Vite), five views
behind a persistent sidebar, polling the API directly (no
backend-for-frontend layer):

- **Dashboard** — intro cards (Introduction / Problem Statement / Proposed
  Solution), 3 KPIs, a dual-series Normal-vs-Suspicious traffic area chart,
  a "High Severity Threat" spotlight card wired to the real latest alert,
  Key Features tiles, a Threat Types donut, a Top Targeted Ports list, and
  a Recent Activity feed.
- **Threats** — 4 KPIs, a live threats table (derived severity, status,
  confidence, a real time-range filter), a Threat Details side panel (real
  SHAP top driver, confidence bar, "View Full Details" opening the
  existing full SHAP+raw-feature+incident-report view in a modal), a
  Threat Trend dual-line chart, the same donut, same ports list.
- **Analytics** — 4 KPIs mapped directly to `model_metadata.json`'s
  `final_metrics` (accuracy/precision/recall/F1), an "ML Performance
  Overview" multi-line chart, a real binary confusion matrix, a
  Normal/Malicious traffic donut with a Traffic/Threats toggle, and a
  threat-volume bar chart.
- **Reports** — every incident report generated so far (new `GET
  /reports`), newest first.
- **Settings** — real model metadata, real session stats, and a plain
  statement of what the agent needs to run (`ANTHROPIC_API_KEY`) — no fake
  toggles.

Shared shell: a persistent sidebar (logo, 5-tab nav, a decorative "brain"
card, an admin footer) and a parameterized hero header (icon, title,
subtitle, a decorative dotted "world map" backdrop, a live/disconnected
pill, a clock, a notification bell) reused across every view.

## Backend additions this view needed

The reference screenshots needed real data the API didn't expose yet, so
Phase 3's backend grew four small, honestly-scoped additions (all tested,
`tests/test_stats_and_evaluation.py`):

- `GET /stats` — total flows, benign/attack/anomaly counts, benign rate.
- `GET /flows` (list) + a new `Flow.destination_port` column (extracted at
  ingest from the existing `"Destination Port"` feature) — backs the
  dual-series traffic charts and the targeted-ports list without a second
  preprocessing path.
- `GET /model/evaluation` — serves Phase 2's already-generated
  `false_positive_negative_analysis.json` (binary confusion counts) and
  `model_comparison.csv` (7 trained models × 5 metrics) over HTTP. Real
  numbers from the held-out test set, read once and cached — nothing
  computed from live traffic.
- `GET /reports` (list) — every cached `IncidentReport`, joined with its
  alert.

## Honesty adaptations — what the reference screenshots asked for that this dataset can't honestly back

The reference mockups include figures no real CIC-IDS2017-based system can
produce truthfully. Rather than fabricate them, each was replaced with the
closest real equivalent, visually in the same slot:

| Mockup shows | Why it can't be real here | What ships instead |
|---|---|---|
| Source IP / "Top Attacking Countries" (USA, China, Russia…) | CIC-IDS2017 carries no source-IP or geolocation field at all | **Top Targeted Ports** — real `Destination Port` frequency among non-BENIGN flows |
| "Blocked Attacks: 8,742" | The system detects and reports; it never blocks anything (an explicit non-goal — see `system_specification.md` §1) | **Anomalies Flagged** — real `is_anomaly` count |
| "Total Monitored Traffic: 12.5 TB" | No cumulative byte-volume tracking exists | **Total Flows Monitored** — real flow count |
| "ML Performance Overview" / "Threat Trends" as a fake last-24-hours or Mon–Sun history | This is a single demo session with no real multi-day history, and the model's precision/recall/F1 are static (computed once on the test set), not continuously re-evaluated against live ground truth | **ML Performance**: real metrics compared across the 7 models Phase 2 actually trained (x-axis = model, not hour) — this is also where the honestly-reported "tuned models underperformed" finding from Phase 2 surfaces again. **Threat Trends**: bars bucketed adaptively across the *real* observed time range (same mechanism as the traffic charts), not invented weekdays. |
| World map imagery (header backdrop) | Same — no geodata | Kept as **pure decorative texture** (a dotted pattern + a few pulsing points), never presented as derived from real telemetry |

Everything else on every view — alert counts, confidence, SHAP values,
the confusion matrix, the per-model metrics, severity/status badges,
the anomaly flag — is real, sourced from the actual running backend.

## Design-system work (`dataviz` skill)

Every chart color was validated, not eyeballed, with the skill's
`validate_palette.js` against the dashboard's actual panel surface colors:
the two-series traffic color pair (sky `#0ea5e9` / rose `#f43f5e`), the
4-line ML Performance palette (sky/violet/teal/orange, checked on the
*adjacent*-pairs list — the skill's own documented check for line/bar
charts, not the stricter all-pairs check meant for scatter/maps), and the
Threat Types donut (the skill's own first three pre-validated categorical
slots — blue/orange/aqua — with "Other" as a neutral gray past the
documented 3-slot all-pairs cap). Every chart ships a real hover layer
(crosshair + tooltip on line/area, per-row highlight on bars, per-segment
highlight on the donut).

## Verification

Every iteration was run, not just read:

- v1/v2: backend + replayer + Vite dev server, clicked through in Chrome,
  confirmed alert rendering, SHAP charts, the 503 error path, and label
  filtering against real data (see git history / conversation record for
  the detailed v1/v2 verification notes).
- **v3 (current)**: ran backend + replayer (221 real flows, 202 alerts)
  + frontend together, then clicked through all five views in Chrome:
  Dashboard's traffic chart and threat spotlight populated correctly;
  Threats' table, severity derivation, time-range filter, and Threat
  Details panel (including the real SHAP top driver) all worked; clicking
  "View Full Details" correctly opened the existing full SHAP/raw-feature
  modal, restyled to match; Analytics' confusion matrix showed the exact
  real `tp=85154, fn=22, fp=488, tn=414286` from Phase 2's evaluation
  report; Reports and Settings showed correct empty/real states with no
  `ANTHROPIC_API_KEY` configured.
- Fixed one real layout bug found during this pass: the sidebar was
  scrolling away with long page content instead of staying fixed; root
  container changed from `min-h-screen` to `h-screen` with only `<main>`
  scrolling internally.

Backend suite: **56/56 pytest tests pass** (including the 6 new tests for
`/stats`, `/flows`, `/model/evaluation`, `/reports`). Frontend: `tsc -b &&
vite build` passes with zero type errors.

## Completion checklist

- [x] Matches the three user-provided reference screenshots closely —
      layout, color system, card chrome, typography, iconography.
- [x] Every figure shown is either real (sourced from the live backend) or
      clearly a documented, honest substitute — nothing fabricated.
- [x] All chart colors validated against the dashboard's real surface
      colors with the `dataviz` skill's own tooling, not eyeballed.
- [x] Manually exercised in a real browser against a real running backend
      across all five views, not just reviewed as code.
- [x] Error states (missing API key, no data yet, connection lost) have
      explicit, non-crashing UI.
- [x] No orphaned code — the three prior dashboard iterations' superseded
      components were deleted, not left dead in the tree.
