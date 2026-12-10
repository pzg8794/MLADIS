"""End-to-end fixture for the real Linux adapter; invoked only inside its namespace."""

from contextlib import closing
from http.client import HTTPConnection
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
from unittest.mock import patch

from code_only_transaction import ReleaseError, json_bytes, remove, replace
from migration_operational_contract import OperationalAdapter, WriterObservation
from migration_writer_drain import LinuxWriterControls, LinuxWriterDrain, run, stop_timeout_microseconds


def eventually(probe, seconds=5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if probe():
            return
        time.sleep(0.05)
    raise AssertionError("fixture observation timed out")


def refused(operation, *args, expected=None, **kwargs):
    try:
        operation(*args, **kwargs)
    except ReleaseError as error:
        if expected and expected not in str(error):
            raise
        return
    raise AssertionError("unsafe operation was accepted")


def build(root, name, condition, *, version_matched=False):
    hosts = ("primary.fixture.invalid", "alias.fixture.invalid")
    controls = LinuxWriterControls(name + "-web.service", name + "-pay.service", tuple(condition.split()),
                                   tuple((f"{host}:18081", 18081, path) for host in hosts
                                         for path in ("/", "/admin/", "/api/", "/stripe/webhook/")),
                                   45 if version_matched else 10)
    inventory = {"web": controls.web, "scheduled_payments": controls.payment,
                 "manual_and_external": "isolated-fixture-processes"}

    def inventory_check():
        if not (root / "unknown").exists():
            return [WriterObservation(inventory["manual_and_external"], "drained", True)]
        return [WriterObservation("uncontrolled-fixture-writer", "unknown", False)]

    drain = LinuxWriterDrain(controls, root / "gate", root / "state", root / "release/pending.json",
                             inventory_check)
    return drain, controls, inventory


def main(root, name, condition, *, version_matched):
    drain, controls, inventory = build(root, name, condition, version_matched=version_matched)
    manifest = "a" * 64
    if sys.argv[-1] == "--interrupt":
        drain.acquire_fence(manifest, inventory)
        raise AssertionError("controller should have been interrupted during drain")
    eventually(lambda: controls.ingress_is(200))
    if version_matched:
        controls.validate()
        timeout = controls.inspect(controls.web, "TimeoutStopUSec")["TimeoutStopUSec"]
        assert stop_timeout_microseconds(timeout) == 90_000_000, timeout
        invocation = controls.describe(controls.web)["InvocationID"]
        assert "Starting gunicorn 26.0.0" in run(
            "journalctl", "--no-pager", "-o", "cat", "_SYSTEMD_INVOCATION_ID=" + invocation,
        )
        print(f"PASS: running Gunicorn 26.0.0; loaded stop {timeout}, grace 45s, KillMode=mixed, SIGTERM")
    (root / "unknown").touch()
    refused(drain.acquire_fence, manifest, inventory, expected="manual/external writer inventory")
    assert controls.ingress_is(200)
    (root / "unknown").unlink()
    print("PASS: unknown/manual writer inventory refused before any stop")

    url = "http://127.0.0.1:18081/hold"
    run("systemctl", "start", "--no-block", controls.payment)
    with subprocess.Popen(["curl", "--noproxy", "*", "-fsS", "--max-time", "16",
                           "-H", "Host: primary.fixture.invalid:18081", url],
                          stdout=subprocess.PIPE, text=True) as in_flight:
        eventually((root / "data/web.ready").exists)
        eventually((root / "data/pay.ready").exists)
        print("fixture web state:", controls.describe(controls.web), controls.members(controls.web), flush=True)
        print("fixture cgroup mounts:", run("findmnt", "-n", "-o", "TARGET,FSTYPE", "-T", "/sys/fs/cgroup"),
              flush=True)
        with subprocess.Popen([sys.executable, "-B", *sys.argv, "--interrupt"]) as controller:
            try:
                eventually(lambda: controls.describe(controls.web)["ActiveState"] == "deactivating")
                controller.kill()
                assert controller.wait(timeout=5) == -9
            finally:
                if controller.poll() is None:
                    controller.kill()
                    controller.wait(timeout=5)
        assert controls.ingress_is(503)
        assert not (root / "data/pay.log").exists()
        assert in_flight.poll() is None
        if version_matched:
            begin = drain.data()["begin"]
            assert int((root / "data/web.ready").read_text()) in begin["workers"]
            with closing(HTTPConnection("127.0.0.1", 18081, timeout=2)) as conn:
                conn.request("POST", "/new-fixture-write", body="synthetic",
                             headers={"Host": "alias.fixture.invalid:18081"})
                with conn.getresponse() as response:
                    assert response.status == 503
                    assert response.getheader("X-MLADIS-Writer-Admission") == "closed"
        (root / "data/web.finish").touch()
        (root / "data/pay.finish").touch()
        assert in_flight.communicate(timeout=12)[0] == "fixture response"
        assert in_flight.returncode == 0

    resumed, controls, _ = build(root, name, condition, version_matched=version_matched)
    lease = resumed.acquire_fence(manifest, inventory)
    assert {item.writer for item in resumed.observe(lease)} == set(inventory.values())
    assert len((root / "data/pay.log").read_text().splitlines()) == 1
    if version_matched:
        assert controls.web_completed(begin) and controls.idle(controls.web)
        assert "/new-fixture-write" not in (root / "data/web.log").read_text().splitlines()
        print("PASS: prior request finished; new POST fenced; exact workers exited normally")
    print("PASS: actual controller SIGKILL, same retained lease, web and payment writers drain cleanly")

    # Exercise the real operational contract without applying any migration.
    class Manifest:
        checksum, writers = manifest, inventory

    class Runtime:
        def schema(self, database_id):
            with closing(sqlite3.connect(root / "fixture.sqlite")) as db:
                return db.execute("PRAGMA user_version").fetchone()[0]

    with closing(sqlite3.connect(root / "fixture.sqlite")) as db:
        db.execute("PRAGMA user_version=33")
    runtime = OperationalAdapter(Manifest(), Runtime(), resumed)
    runtime.lease = lease
    identifier = [33, "disposable-sqlite-fixture"]
    assert runtime.schema(identifier) == 33

    run("systemctl", "restart", name + "-probe.service", name + "-edge.service")
    eventually(lambda: controls.ingress_is(503))
    original = resumed.grant.read_bytes()
    for mode, content in ((None, b""), (0o600, original), (0o644, b"invalid\n")):
        if mode is None:
            remove(resumed.grant)
        else:
            replace(resumed.grant, content, mode)
        refused(runtime.check_writers)
        assert controls.ingress_is(503)
        run("systemctl", "start", controls.payment)
        assert len((root / "data/pay.log").read_text().splitlines()) == 1
        replace(resumed.grant, original, 0o644)
    run("systemctl", "stop", name + "-probe.service")
    # Transport failure is also a retryable 503, but not a positive closure proof.
    with closing(HTTPConnection("127.0.0.1", 18081, timeout=2)) as conn:
        conn.request("POST", "/stripe/webhook/", headers={"Host": "alias.fixture.invalid:18081"})
        with conn.getresponse() as response:
            assert response.status == 503 and response.getheader("Retry-After") == "120"
    refused(runtime.check_writers)
    run("systemctl", "start", name + "-probe.service")
    eventually(lambda: controls.ingress_is(503))
    print("PASS: after restart, missing/unreadable/corrupt grants deny actual web and payment admission; probe outage fails closed")

    result = {"side": "base", "database_id": identifier}
    verify = dict(authorized=True, verify_destination=lambda: result, verify_private_health=lambda: False)
    refused(resumed.mark_verified, lease, "base", identifier)
    replace(resumed.journal, json_bytes({"writer_fence": lease, "database_id": identifier}), 0o600)
    runtime.finish("base", identifier)
    refused(resumed.reopen, lease, **verify)
    remove(resumed.journal)
    refused(resumed.reopen, lease, **{**verify, "authorized": False})
    refused(resumed.reopen, lease, **{**verify, "verify_destination": lambda: {}})
    refused(resumed.reopen, lease, **verify)
    assert controls.ingress_is(503)
    assert json.loads(resumed.record.read_bytes())["phase"] == "opening"

    def private_health():
        try:
            return run("curl", "--noproxy", "*", "-fsS", "--max-time", "2",
                       "http://127.0.0.1:18082/") == "fixture response"
        except ReleaseError:
            return False

    eventually(private_health)
    fresh, _, _ = build(root, name, condition, version_matched=version_matched)
    fresh.reopen(lease, **{**verify, "verify_private_health": private_health})
    assert controls.ingress_is(200)
    assert len((root / "data/pay.log").read_text().splitlines()) == 1
    run("systemctl", "start", controls.payment)
    assert len((root / "data/pay.log").read_text().splitlines()) == 2
    assert json.loads(fresh.record.read_bytes())["phase"] == "reopened"
    print("PASS: exact journal proof; denied stale/unapproved reopen; failed private health retains fence; explicit recovery reopens")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    flags = sys.argv[4:]
    assert flags in ([], ["--interrupt"], ["--gunicorn-26"], ["--gunicorn-26", "--interrupt"])
    assert root.name.startswith("mladis-drain.")
    main(root, *sys.argv[2:4], version_matched="--gunicorn-26" in flags)
