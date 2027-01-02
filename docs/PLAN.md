# Scope and acceptance

| Phase | Acceptance check |
|---|---|
| 1 Foundation | Migrate SQLite, provision isolated organizations, verify JWT revocation and viewer restrictions, build React and smoke-test PostGIS and Redis in CI |
| 2 Video | Verify local capture and playback, then add private uploads, authorized network streams, retention and reconnect tests |
| 3 Crowd | Compare count MAE and RMSE by held-out scene. Require calibration before physical density estimates |
| 4 Hazards | Test fire, smoke, falls and restricted zones independently on licensed clips with negative controls |
| 5 Fusion | Compare threshold, independent and fused models for incident precision, recall, false alarms/hour, forecast error and warning lead time at 1/3/5 minutes |
| 6 Operations | Verify evidence review, stale-data handling, audit history and human approval |
| 7 Citizen | Test consent, zone targeting, expiry and revocation on test devices in Malayalam, English and Hindi |
| 8 Validation | Publish reproducible tests, hardware throughput, failures, privacy review and demonstration guide |

Separate train, validation and test sets by video and location before frame extraction. Record dataset permissions, model version, seed and parameters. Tune only on validation scenes. Report missing observations as unknown. Do not interpret forecasts as accident probabilities. No face recognition, persistent tracking or automatic public warnings.
