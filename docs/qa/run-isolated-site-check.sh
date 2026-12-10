#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 || ! "$1" =~ ^[0-9a-f]{40}$ || "$2" != /* || ! -x "$2" ]]; then
  printf 'Usage: bash %s FULL_GIT_SHA /absolute/path/to/existing/python\n' "$0" >&2
  exit 2
fi
if [[ ! -x /usr/bin/sandbox-exec ]]; then
  echo 'This harness requires macOS write and network isolation.' >&2
  exit 2
fi
revision="$1"
python="$2"
repo="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
if [[ "$(git -C "$repo" rev-parse --verify "$revision^{commit}")" != "$revision" ]]; then
  echo 'Expected an exact Git commit.' >&2
  exit 2
fi

umask 077
scratch="$(mktemp -d "${TMPDIR:-/tmp}/mladis-site-check.XXXXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
scratch="$(cd "$scratch" && pwd -P)"
git -C "$repo" archive "$revision" airbnb_agent frontend | tar -x -C "$scratch"
cd "$scratch/airbnb_agent"
test ! -e .env
test ! -e db.sqlite3

isolated=(/usr/bin/sandbox-exec -D "SCRATCH=$scratch"
  -p '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath (param "SCRATCH")) (literal "/dev/null"))'
  /usr/bin/env -i PATH=/usr/bin:/bin HOME="$scratch" TMPDIR="$scratch"
  SECRET_KEY=isolated-fixture-only DEBUG=True ALLOWED_HOSTS=localhost,127.0.0.1,testserver
  ACCOUNT_DEFAULT_HTTP_PROTOCOL=http SITE_DOMAIN=testserver SITE_NAME=MLADIS-fixture
  EMAIL_BACKEND=django.core.mail.backends.locmem.EmailBackend
  STRIPE_MODE=test STRIPE_SECRET_KEY=sk_test_fixture STRIPE_WEBHOOK_SECRET=whsec_fixture
  PAYPAL_CLIENT_ID=fixture PAYPAL_CLIENT_SECRET=fixture "$python" -B)

printf 'Isolated source: %s\n' "$revision"
"${isolated[@]}" manage.py check
"${isolated[@]}" manage.py makemigrations --check --dry-run
"${isolated[@]}" manage.py collectstatic --noinput --verbosity 0
result=0
"${isolated[@]}" manage.py test bookings operations --verbosity 1 > "$scratch/test.log" 2>&1 || result=$?
grep -E '^Found [0-9]+ test|^Ran [0-9]+ test|^OK|^FAILED|^(FAIL|ERROR):|^System check' "$scratch/test.log" || true
exit "$result"
