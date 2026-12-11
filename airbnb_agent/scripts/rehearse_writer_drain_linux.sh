#!/usr/bin/env bash
# Test-only job for a disposable GitHub-hosted Ubuntu VM; never a deploy entrypoint.
set -Eeuo pipefail
[[ ( $# == 2 || ( $# == 3 && ( $3 == --adapter || $3 == --gunicorn-26 || $3 == --operator ) ) ||
    ( $# == 5 && $3 == --transaction && $5 =~ ^(before|after)$ ) ) &&
    $1 == --disposable-github-linux && $EUID == 0 ]]
[[ "$(uname -s)" == Linux && "$(cat /proc/1/comm)" == systemd ]]
pkg="$(realpath -- "$2")"
caddy="$pkg/usr/bin/caddy"
gunicorn="$pkg/usr/bin/gunicorn"
gunicorn_path="$pkg/usr/lib/python3/dist-packages"
gunicorn_entry="$gunicorn"
stop_budget=16
graceful_budget=10
if [[ "${3:-}" == --gunicorn-26 || "${3:-}" == --operator ]]; then
    [[ -f "$gunicorn_path/gunicorn/app/wsgiapp.py" ]]
    gunicorn_entry="-m gunicorn.app.wsgiapp"
    stop_budget=90
    graceful_budget=45
else
    [[ -f "$gunicorn" ]]
fi
[[ -x "$caddy" ]]
root="$(mktemp -d /var/tmp/mladis-drain.XXXXXXXX)"
id="mladis-drain-${root##*.}"
web="$id-web.service"
edge="$id-edge.service"
pay="$id-pay.service"
probe="$id-probe.service"
drop="/run/systemd/system/$pay.d"
web_ready="$root/data/web.ready"
pay_ready="$root/data/pay.ready"

cleanup() {
    local result=$? cleanup_result=0
    trap - EXIT
    if (( result )); then
        journalctl --no-pager -n 40 -u "$web" -u "$edge" -u "$pay" || true
    fi
    for unit in "$edge" "$web" "$pay" "$probe"; do
        if [[ -f "/run/systemd/system/$unit" ]]; then
            systemctl stop "$unit" || cleanup_result=1
        fi
    done
    systemctl reset-failed "$edge" "$web" "$pay" >/dev/null 2>&1 || true
    for path in "/run/systemd/system/$edge" "/run/systemd/system/$web" \
                "/run/systemd/system/$pay" "/run/systemd/system/$probe" "$drop/10-fixture-gate.conf"; do
        [[ ! -e "$path" ]] || unlink "$path" || cleanup_result=1
    done
    [[ ! -d "$drop" ]] || rmdir "$drop" || cleanup_result=1
    systemctl daemon-reload || cleanup_result=1
    if [[ -e "/run/netns/$id" ]]; then
        [[ -z "$(ip netns pids "$id")" ]] || cleanup_result=1
        ip netns delete "$id" || cleanup_result=1
    fi
    rm -r -- "$root" || cleanup_result=1
    [[ ! -e "$root" && ! -e "/run/netns/$id" ]] || cleanup_result=1
    (( cleanup_result == 0 )) && echo "PASS: fixture units, namespace, processes and scratch removed"
    (( result == 0 && cleanup_result == 0 ))
}
trap cleanup EXIT
trap 'echo "Fixture command failed at line $LINENO: $BASH_COMMAND" >&2' ERR

chmod 0755 "$root"
install -d -m 0755 "$root/gate" "$drop"
install -d -m 0700 -o nobody -g nogroup "$root/data"
ip netns add "$id"
ip -n "$id" link set lo up
test "$(ip -n "$id" -o link show | wc -l)" = 1
test -z "$(ip -n "$id" route show)"
echo "ISOLATION: fixture uses loopback only in a network namespace; no timers or real data"
HOME="$root" "$caddy" version
if [[ "${3:-}" == --gunicorn-26 || "${3:-}" == --operator ]]; then
    version="$(env PYTHONPATH="$gunicorn_path" /usr/bin/python3 -B -c 'import gunicorn; print(gunicorn.__version__)')"
    [[ "$version" == "26.0.0" ]]
    printf 'Gunicorn package version: %s\n' "$version"
else
    env PYTHONPATH="$gunicorn_path" /usr/bin/python3 -B "$gunicorn" --version
fi
systemctl --version | head -1

cat >"$root/fixture.py" <<'PY'
import os
from pathlib import Path
import time

data = Path(__file__).parent / "data"

def wait_for(name):
    for _ in range(1000):
        if (data / name).exists():
            return
        time.sleep(0.02)
    raise RuntimeError(f"fixture timed out: {name}")

def application(environ, start_response):
    path = environ["PATH_INFO"]
    if path == "/hold":
        (data / "web.ready").write_text(str(os.getpid()))
        wait_for("web.finish")
    with (data / "web.log").open("a") as log:
        print(path, file=log)
    start_response("200 OK", [("Content-Type", "text/plain"), ("X-Fixture-Upstream", "yes")])
    return [b"fixture response"]

if __name__ == "__main__":
    (data / "pay.ready").touch()
    wait_for("pay.finish")
    with (data / "pay.log").open("a") as log:
        print("committed synthetic work", file=log)
PY

cat >"$root/Caddyfile" <<EOF
{
    admin off
    auto_https off
}
http://primary.fixture.invalid:18081, http://alias.fixture.invalid:18081 {
    bind 127.0.0.1
    @closed file {
        root $root/gate
        try_files /closed
    }
    route {
        header @closed Retry-After 120
        header @closed Cache-Control no-store
        respond @closed "Maintenance" 503
        reverse_proxy 127.0.0.1:18082
    }
}
EOF

write_unit() {
    local unit="$1"
    shift
    {
        printf '[Service]\nUser=nobody\nGroup=nogroup\n'
        printf 'NetworkNamespacePath=/run/netns/%s\nWorkingDirectory=%s\n' "$id" "$root"
        printf 'Environment=HOME=%s/data\n' "$root"
        printf '%s\n' "$@"
    } >"/run/systemd/system/$unit"
}
write_unit "$edge" "ExecStart=$caddy run --config $root/Caddyfile --adapter caddyfile"
write_unit "$web" "KillMode=mixed" "TimeoutStopSec=${stop_budget}s" "Restart=always" \
    "Environment=PYTHONPATH=$gunicorn_path" \
    "ExecStart=/usr/bin/python3 -B $gunicorn_entry --workers 2 --bind 127.0.0.1:18082 --graceful-timeout $graceful_budget fixture:application"
write_unit "$pay" "Type=oneshot" "TimeoutStartSec=25s" \
    "ExecStart=/usr/bin/python3 -B $root/fixture.py"
printf '[Unit]\nConditionPathExists=!%s/gate/closed\n' "$root" >"$drop/10-fixture-gate.conf"
if [[ "${3:-}" == --adapter || "${3:-}" == --transaction || "${3:-}" == --gunicorn-26 || "${3:-}" == --operator ]]; then
    scripts="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
    install -m 0644 "$scripts/writer_admission.py" "$root/writer_admission.py"
    condition="/usr/bin/python3 -B $root/writer_admission.py $root/gate/admission 0"
    printf '[Service]\nExecCondition=%s\n' "$condition" >"$drop/10-fixture-gate.conf"
    write_unit "$probe" "ExecStart=$condition --probe-port 18083"
    install -d -m 0700 "$root/state" "$root/release"
    if [[ "$3" == --transaction ]]; then
        install -m 0600 /dev/null "$root/writers.lock"
    fi
    printf 'mladis-writers-open-v1\n' >"$root/gate/admission"
    chmod 0644 "$root/gate/admission"
    cat >"$root/Caddyfile" <<'CADDY'
{
    admin off
    auto_https off
}
http://primary.fixture.invalid:18081, http://alias.fixture.invalid:18081 {
    bind 127.0.0.1
    route {
        forward_auth 127.0.0.1:18083 {
            uri /admission
        }
        reverse_proxy 127.0.0.1:18082
    }
    handle_errors {
        header Cache-Control no-store
        header Retry-After 120
        respond "Maintenance" 503
    }
}
CADDY
    systemctl daemon-reload
    runuser -u nobody -- env HOME="$root/data" "$caddy" validate --config "$root/Caddyfile" --adapter caddyfile
    systemctl start "$probe" "$web" "$edge"
    if [[ "$3" == --transaction ]]; then
        runner_dir="$(cd "$(dirname "$4")" && pwd -P)"
        [[ "$runner_dir" == "$pkg/"* && -x "$4" && -f "$runner_dir/../pyvenv.cfg" ]]
        root_repo="$(cd "$scripts/../.." && pwd -P)"
        [[ "${GIT_CONFIG_VALUE_0:-}" == "$root_repo" ]]
        nsenter --net="/run/netns/$id" "$4" -B "$scripts/test_migration_linux_integration.py" \
            "$root" "$id" "$condition" "$pkg" "$5"
    elif [[ "$3" == --operator ]]; then
        nsenter --net="/run/netns/$id" /usr/bin/python3 -B "$scripts/test_operator_writer_drain_linux.py" \
            "$root" "$id" "$condition"
    elif [[ "$3" == --gunicorn-26 ]]; then
        nsenter --net="/run/netns/$id" /usr/bin/python3 -B "$scripts/test_writer_drain_linux.py" \
            "$root" "$id" "$condition" --gunicorn-26
    else
        nsenter --net="/run/netns/$id" /usr/bin/python3 -B "$scripts/test_writer_drain_linux.py" \
            "$root" "$id" "$condition"
    fi
    exit
fi
systemctl daemon-reload
systemctl show "$pay" -p DropInPaths --value | grep -Fx "$drop/10-fixture-gate.conf"
runuser -u nobody -- env HOME="$root/data" "$caddy" validate --config "$root/Caddyfile" --adapter caddyfile
systemctl start "$web" "$edge"
[[ "$(systemctl show -p KillMode --value "$web")" == mixed ]]

request() {
    local host="$1" method="$2" route="$3"
    shift 3
    ip netns exec "$id" curl --noproxy '*' -sS --max-time 22 -X "$method" \
        -H "Host: $host:18081" "$@" "http://127.0.0.1:18081$route"
}

wait_until() {
    local limit=$((SECONDS + 12))
    until "$@"; do
        if (( SECONDS >= limit )); then printf 'Timed out: %s\n' "$*" >&2; return 1; fi
        sleep 0.05
    done
}

ready() {
    [[ "$(request primary.fixture.invalid GET / -o /dev/null -w '%{http_code}' 2>/dev/null)" == 200 ]]
}

private_ready() {
    [[ "$(ip netns exec "$id" curl --noproxy '*' -sS --max-time 2 -o /dev/null \
        -w '%{http_code}' http://127.0.0.1:18082/ 2>/dev/null)" == 200 ]]
}

closed() {
    local host="$1" method="$2" route="$3"
    [[ "$(request "$host" "$method" "$route" -o /dev/null -D "$root/headers" -w '%{http_code}')" == 503 ]] &&
        tr -d '\r' <"$root/headers" | grep -Eix 'Retry-After: *120' >/dev/null &&
        tr -d '\r' <"$root/headers" | grep -Eix 'Cache-Control: *no-store' >/dev/null &&
        ! grep -qi '^X-Fixture-Upstream:' "$root/headers"
}

assert_gate() {
    [[ -f "$root/gate/closed" && ! -L "$root/gate/closed" ]] &&
        [[ "$(stat -c %u "$root/gate/closed")" == 0 ]] &&
        runuser -u nobody -- test -r "$root/gate/closed" &&
        closed primary.fixture.invalid POST /stripe/webhook/
}

no_unit_writer() {
    [[ "$(systemctl show "$1" -p ActiveState -p MainPID -p ControlPID -p Job --value |
        grep -v '^$' | sort | xargs)" == '0 0 inactive' ]]
}

wait_until ready
request primary.fixture.invalid GET /hold -o "$root/inflight" -w '%{http_code}' >"$root/inflight.status" &
inflight=$!
systemctl start --no-block "$pay"
wait_until test -f "$web_ready"
wait_until test -f "$pay_ready"
[[ "$(systemctl show -p SubState --value "$pay")" == start ]]
master="$(systemctl show "$web" -p MainPID --value)"
web_cgroup="$(systemctl show "$web" -p ControlGroup --value)"
[[ "$web_cgroup" == "/system.slice/$web" ]]
mapfile -t workers < <(pgrep -P "$master")
[[ "${#workers[@]}" == 2 ]]

# Simulate loss of the operator process immediately after the atomic marker publish.
killed=0
bash -ec 'install -m 0444 /dev/null "$1/new"; mv -T "$1/new" "$1/closed"; sync -f "$1"; kill -KILL "$$"' _ "$root/gate" || killed=$?
[[ "$killed" == 137 ]]
assert_gate
before="$(wc -l <"$root/data/web.log")"
for host in primary.fixture.invalid alias.fixture.invalid; do
    for route in / /admin/ /api/ /stripe/webhook/; do
        closed "$host" GET "$route"
        closed "$host" POST "$route"
    done
done
[[ "$(wc -l <"$root/data/web.log")" == "$before" ]]
printf 'PASS: Caddy returned retryable 503 on 16 requests; none reached Gunicorn\n'

systemctl stop --no-block "$web"
master_stopping() {
    journalctl --no-pager -u "$web" -o cat | grep -i 'handling signal: term' >/dev/null
}
wait_until master_stopping
[[ "$(systemctl show "$web" -p ActiveState --value)" == deactivating ]]
request_worker="$(cat "$web_ready")"
[[ " ${workers[*]} " == *" $request_worker "* ]]
kill -0 "$request_worker"
[[ ! -s "$root/inflight.status" && ! -e "$root/data/pay.log" ]]
touch "$root/data/web.finish" "$root/data/pay.finish"
wait "$inflight"
[[ "$(cat "$root/inflight.status")" == 200 ]]
grep -Fx 'fixture response' "$root/inflight"
wait_until no_unit_writer "$web"
wait_until no_unit_writer "$pay"
for pid in "$master" "${workers[@]}"; do ! kill -0 "$pid" 2>/dev/null || exit 1; done
[[ ! -e "/sys/fs/cgroup$web_cgroup/cgroup.procs" ]] ||
    [[ -z "$(cat "/sys/fs/cgroup$web_cgroup/cgroup.procs")" ]]
echo "PASS: master-first SIGTERM; admitted HTTP response completed; master and both workers gone"
grep -Fx 'committed synthetic work' "$root/data/pay.log"
systemctl start "$pay"
[[ "$(systemctl show "$pay" -p ConditionResult --value)" == no ]]
no_unit_writer "$pay"
[[ "$(wc -l <"$root/data/pay.log")" == 1 ]]
echo "PASS: admitted oneshot finished normally; next manual activation skipped by systemd"

# Restart the fixture services while closed, then test loss of gate visibility.
systemctl restart "$edge"
systemctl start "$web"
wait_until assert_gate
chmod 0700 "$root/gate"
if assert_gate; then echo 'Unsafe: unreadable marker was treated as a verified gate'; exit 1; fi
chmod 0755 "$root/gate"
mv -T "$root/gate/closed" "$root/gate/saved"
if assert_gate; then echo 'Unsafe: missing marker was treated as a verified gate'; exit 1; fi
mv -T "$root/gate/saved" "$root/gate/closed"
assert_gate
systemctl start "$pay"
[[ "$(systemctl show "$pay" -p ConditionResult --value)" == no ]]
[[ "$(wc -l <"$root/data/pay.log")" == 1 ]]
echo "PASS: fence retained after controller interruption and service restart; guard rejects lost visibility"

# Use a separate verification/reopen phase; no automatic removal on failure.
wait_until private_ready
assert_gate
no_unit_writer "$pay"
[[ "$(systemctl is-active "$web")" == active ]]
[[ "$(wc -l <"$root/data/pay.log")" == 1 ]]
unlink "$root/data/pay.finish"
unlink "$pay_ready"
unlink "$root/gate/closed"
wait_until ready
[[ "$(request alias.fixture.invalid POST /stripe/webhook/ -o /dev/null -w '%{http_code}')" == 200 ]]
systemctl start --no-block "$pay"
wait_until test -f "$pay_ready"
[[ "$(systemctl show "$pay" -p ConditionResult --value)" == yes ]]
touch "$root/data/pay.finish"
wait_until no_unit_writer "$pay"
[[ "$(wc -l <"$root/data/pay.log")" == 2 ]]
echo "PASS: explicit reopen restored web and payment admission"
