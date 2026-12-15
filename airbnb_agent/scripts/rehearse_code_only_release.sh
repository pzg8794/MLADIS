#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"
RUNNER="$SCRIPT_DIR/rehearse_code_only_release.py"
if [[ "${1:-}" == "migration" ]]; then
  shift
  [[ "$#" == 0 ]] || { echo "Migration rehearsal accepts no runtime arguments." >&2; exit 1; }
  RUNNER="$SCRIPT_DIR/test_migration_release.py"
elif [[ "${1:-}" == "local-booking" ]]; then
  shift
  [[ "$#" == 0 ]] || { echo "Local booking rehearsal accepts no runtime arguments." >&2; exit 1; }
  RUNNER="$SCRIPT_DIR/test_local_booking_migration.py"
fi
[[ -x /usr/bin/sandbox-exec ]] || {
  echo "Code-only rehearsal requires the macOS network/write sandbox." >&2
  exit 1
}
PYTHON="$(command -v "${MLADIS_REHEARSAL_PYTHON:-python3}")"
[[ "$PYTHON" = /* && -x "$PYTHON" ]] || exit 1
SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/mladis-code-only.XXXXXXXX")"
trap 'rm -rf -- "$SCRATCH"' EXIT
SCRATCH="$(cd "$SCRATCH" && pwd -P)"

# Do not pass launcher, provider, gcloud, or Git override variables into the rehearsal.
env -i PATH=/usr/bin:/bin HOME="$SCRATCH" TMPDIR="$SCRATCH" LANG=en_US.UTF-8 \
  GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
  /usr/bin/sandbox-exec -D "SCRATCH=$SCRATCH" \
  -p '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath (param "SCRATCH")) (literal "/dev/null"))' \
  "$PYTHON" -B "$RUNNER" "$ROOT" "$SCRATCH" "$@"
