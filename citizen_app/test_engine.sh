#!/usr/bin/env bash
# Offline Linux fallback for the pinned Flutter 3.50.4 SDK and cached packages.
set -euo pipefail
cd "$(dirname "$0")"
: "${FLUTTER_ROOT:?Set FLUTTER_ROOT to your extracted Flutter SDK}"
dart_bin="$FLUTTER_ROOT/bin/cache/dart-sdk/bin"
engine="$FLUTTER_ROOT/bin/cache/artifacts/engine/linux-x64"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$dart_bin/dart" pub get --offline --enforce-lockfile
"$dart_bin/dart" analyze
for suite in test/*_test.dart preview_test/*_test.dart; do
  preview=false
  if [[ "$suite" == preview_test/* ]]; then preview=true; fi
  "$dart_bin/dartaotruntime" "$engine/frontend_server_aot.dart.snapshot" \
    --sdk-root "$FLUTTER_ROOT/bin/cache/artifacts/engine/common/flutter_patched_sdk/" \
    --target=flutter -DOFFLINE_PREVIEW="$preview" --packages=.dart_tool/package_config.json \
    --output-dill="$tmp/test.dill" "$suite" >"$tmp/compiler.log" || {
      cat "$tmp/compiler.log"
      exit 1
    }
  FLUTTER_TEST=true timeout 90 "$engine/flutter_tester" --disable-vm-service \
    --enable-checked-mode --use-test-fonts --non-interactive \
    --icu-data-file-path="$engine/icudtl.dat" "$tmp/test.dill" 2>&1 | tee "$tmp/results"
  grep -q 'All tests passed!' "$tmp/results"
done
