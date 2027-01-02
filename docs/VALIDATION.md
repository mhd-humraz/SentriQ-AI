# Diagnostic evaluation · January 2027

These small local checks measure specific samples. They do not establish real-world reliability, generalization or suitability for emergency use. No dataset files are distributed here.

| Evaluation | Earlier method | Revised method |
|---|---:|---:|
| COCO128 person count MAE | 1.952 HOG | 1.016 pose |
| COCO128 person count RMSE | 3.916 | 2.613 |
| False boxes across 65 images without person labels | 7 | 2 |
| ShanghaiTech B count MAE | 65.33 raw CSRNet Lite | 39.08 pilot correction |
| ShanghaiTech B count RMSE | 87.53 | 48.45 |

**Sparse scenes.** [COCO128](https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip) contains training images. We used 126 images with matching labels and supported dimensions. Class zero provided 254 person boxes. HOG found 22 boxes overall and pose found 130. Count agreement is not localization accuracy. Training overlap is likely. Severe undercounting remains possible. The original empty FFmpeg testsrc2 frame at 320×240 yielded 21.6 from raw CSRNet Lite. Pose detected zero and the new guard returned zero. The guard may also suppress a real crowd when people are heavily occluded.

**Dense scenes.** First 20 rows of the [ShanghaiTech B](https://huggingface.co/datasets/KTAEHWA/shanghaitech-crowd-counting) training split fitted a line from raw density sums rounded to tenths to ground truth. The first 20 test rows were examined separately. The fitted slope is 2.3990041152 and intercept −18.9587996291. Clamp below zero. All 20 test images passed the three-box gate. Scores above round to tenths before error computation. Test predictions were inspected during development. These diagnostics are exploratory and need independent replication. Benchmark values exclude any inference latency.

**Fire and smoke.** From [D-Fire](https://huggingface.co/datasets/badsaarow/d-fire) test shard 00000, the first 12 each of empty, smoke-only and fire-only label sets were used. Smoke was detected on 8/12 smoke-only images, fire on 12/12 fire-only images. Two fire-only images also yielded smoke candidates. Neither class was detected on the 12 negatives. These are image-level results. They do not measure temporal confirmation, localization or false alarms per hour. The model was trained on D-Fire. Fall and restricted-region rules have synthetic tests only.

## Reproduction

Install project requirements, download models as in README, and install pyarrow separately for Parquet input. Supply authorized local copies. Run each check separately.

```sh
python benchmark.py --coco /path/to/coco128
python benchmark.py --dense train_B.parquet test_B.parquet
python benchmark.py --fire test-00000-of-00003.parquet
```

The benchmark script reports unrounded adjusted metrics. See the table for the portal precision. Full split evaluation, local camera calibration, independent video validation, hazard lead times and annotated falls remain outstanding.

## Phase 5 implementation checks

The deterministic forecast test uses 80 synthetic points at five-second intervals, increasing by 0.5 per step. At 1, 3 and 5 minutes, the rolling-origin linear forecast MAE was 0 for 56, 32 and 8 eligible origins, compared with persistence MAE of 6, 18 and 30. This deliberately linear fixture checks calculation and evaluation logic. It provides no evidence of superiority on real crowd sequences. Missing inputs, time gaps, model changes and stale data are tested for forecast suppression. The new labeled review comparison CLI requires independent incident annotations before meaningful precision/recall can be reported.

## Phase 6 implementation checks

SQLite tests cover station association, stale observation suppression, alert lifecycle, optimistic version conflicts, organization isolation and approval permissions. The Playwright scenario exercises the mapped zone, station-linked analysis, history, shared clips and human-approved drill alert publication/cancellation. These checks verify application behavior, not safety readiness. Automatic route recommendations, public notification delivery, independent incident ground truth, field camera calibration and on-site drills remain outstanding.

## Phase 7 starter checks

Guest API tests verify disabled-by-default operation, consent, coordinate validation, language selection, in/out-of-zone distance, event and organization isolation, draft exclusion, expiry, cancellation, minimal response fields and no-store response headers. The mobile prototype supports on-demand checks using manual coordinates or a one-time Android location request. GPS accuracy, push delivery, Android device acceptance and independent translation review remain pending.

### Episode comparison

Run `python evaluate_fusion.py clips.jsonl --episodes` on independent, continuously sampled recordings. Each line must contain duration in seconds, onset in seconds (null for a confirmed negative clip) and ordered samples with at in seconds and observation as above. Include one incident per positive clip. Use a consistent pre-event window. The first detection in that window or later in the clip determines signed lead time. Negative lead means late detection. Unmatched positive clips count as misses. False alarms count rising edges on negative clips divided by total negative recording hours. Missing predictions do not reset an active alarm. Inspect unknown sample totals and recording coverage before comparing rates. Sparse sampling and long gaps can bias results.

## Phase 8 acceptance run

Run `python validate_release.py` from the repository root. The command reports each exit status and returns a failure if any required tool or check is missing. Run the isolated browser workflow in CI with a disposable admin account. Never point browser tests at a production workspace.

For each language, record the Android version, device model, build commit and pass/fail for denied permission, approximate location, precise location, manual fallback, inside/outside targeting, expired drills, cancellation on recheck and consent withdrawal. Use a synthetic event, discard coordinates and verify server logs contain no request bodies. Confirm an unavailable feed never appears as an empty successful result.

Before field acceptance, collect authorized held-out camera sequences, record hardware and model versions, measure throughput and report count error, incident misses, false alarms/hour and signed lead times by scene. Keep real safety decisions outside this prototype.

## Phase 8 local measurements

Run `python benchmark_runtime.py` for a seeded 640 × 480 MJPG fixture, one warm-up and five measured passes. On the development x86_64 CPU with OpenCV 4.14.0 and HOG, median throughput was 10.46 analyzed samples/s across five passes of 12 samples each. This measures offline clip decoding and sparse sampling. Live latency, dense inference throughput and incident accuracy require separate evaluation.

The test suite checks scope, publication, cancellation, mocked provider success and failure, route validity, revocation and language-specific display. For Android acceptance, record opt-in, notification denial, background receipt, language, tap, cancellation, unsubscribe, and offline recovery with the approved test project. Record independent review of route cards and observed closure delay. No campus drill, real provider delivery or hardware acceptance is claimed.

## Android preview verification

The standalone com.sentriq.sentriq_citizen.preview APK was packaged with the Flutter 3.50.4 ARM64 release engine, AOT snapshot, D8, AAPT2 and a temporary preview signing key. It targets API 34 and requires Android 8 or newer. ZIP integrity and Android signature verification passed. It is a separate offline build without Firebase or GPS. The standard Gradle build and device launch remain unverified. Six Flutter widget tests passed locally, including the offline preview. Thirty-six Python tests passed, plus TypeScript, the portal build and Chromium workflow. Remote notification delivery, campus path review and field accuracy are still open acceptance items.
