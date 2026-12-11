#!/usr/bin/env bash
set -euo pipefail
umask 077

[[ $# == 4 && "$1" = /* && "$2" = /* && "$3" = /* && "$4" = /* ]]
qa="$1"
scratch="$2"
python="$3"
out="$4"
mode="${MLADIS_SITE_ASSESSMENT_MODE:-fixture}"
[[ "$mode" = fixture || "$mode" = logout || "$mode" = booking-contrast ]]
if [[ "$mode" = logout || "$mode" = booking-contrast ]]; then
  [[ ${MLADIS_PAID_FIXTURE:-} != 1 ]]
  [[ ${MLADIS_QA_APP_SHA:-} =~ ^[0-9a-f]{40}$ ]]
  [[ ${MLADIS_QA_BASE_SHA:-} =~ ^[0-9a-f]{40}$ ]]
  [[ ! -e "$out" ]]
fi
export MLADIS_SITE_ASSESSMENT_MODE="$mode"
[[ ! -e "$scratch/airbnb_agent/.env" && ! -e "$scratch/airbnb_agent/db.sqlite3" ]]
cd "$scratch/airbnb_agent"
export PYTHONPATH="$PWD:$qa" DJANGO_SETTINGS_MODULE=site_assessment_settings
export SECRET_KEY=mladis-isolated-site-assessment DEBUG=True
export ALLOWED_HOSTS=127.0.0.1,localhost,testserver
export ACCOUNT_DEFAULT_HTTP_PROTOCOL=http SITE_DOMAIN=127.0.0.1:8173
export EMAIL_BACKEND=django.core.mail.backends.filebased.EmailBackend
export EMAIL_FILE_PATH="$scratch/mail" STRIPE_MODE=test
export BOOKING_INQUIRY_RECIPIENTS=ops@example.test DEFAULT_FROM_EMAIL=noreply@example.test
unset STRIPE_SECRET_KEY STRIPE_WEBHOOK_SECRET PAYPAL_CLIENT_ID PAYPAL_CLIENT_SECRET OPENAI_API_KEY
if [[ ${MLADIS_PAID_FIXTURE:-} = 1 ]]; then
  export STRIPE_SECRET_KEY=sk_test_fixture_only STRIPE_WEBHOOK_SECRET=whsec_fixture_only
fi
mkdir -p "$out"
"$python" manage.py migrate --noinput > "$out/migrate.log"
"$python" manage.py collectstatic --noinput --verbosity 0
"$python" "$qa/site-assessment-seed.py"
if [[ ${MLADIS_PAID_FIXTURE:-} = 1 ]]; then
  "$python" "$qa/site-assessment-paid-provider.py" > "$out/django.log" 2>&1 &
else
  "$python" manage.py runserver 127.0.0.1:8173 --noreload > "$out/django.log" 2>&1 &
fi
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true' EXIT
for _ in {1..30}; do
  if curl -fsS http://127.0.0.1:8173/healthz >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:8173/healthz
if [[ ${MLADIS_PAID_FIXTURE:-} = 1 ]]; then
  node "$qa/site-assessment-paid-browser.cjs" "$out"
elif [[ "$mode" = logout || "$mode" = booking-contrast ]]; then
  MLADIS_QA_PYTHON="$python" node "$qa/site-assessment-browser.cjs" "$mode" "$out"
else
  node "$qa/site-assessment-browser.cjs" fixture "$out"
  "$python" "$qa/site-assessment-state.py" "$out"
fi
