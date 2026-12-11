"""Reproduce Stripe CLI startup checks offline; never start an event listener."""

import json
import os
import re
import selectors
import socket
import subprocess
import sys
import time
from pathlib import Path


ANSI = re.compile(rb"\x1b\[[0-?]*[ -/]*[@-~]")
READY = re.compile(
    rb"(?:> )?Ready! (?:You are using Stripe API Version \[[^]\r\n]+\]\. )?"
    rb"Your webhook signing secret is whsec_[A-Za-z0-9]{16,} \(\^C to quit\)"
)


def profile_command(root, port, host, command, *, offline=False):
    profile = (
        '(version 1) (allow default) (deny file-write*) '
        '(allow file-write* (subpath (param "ROOT")) (literal "/dev/null")) '
        '(deny network-inbound) (deny network-outbound) '
        f'(allow network-outbound (remote tcp "*:443") (remote tcp "{host}:{port}"))'
    )
    if offline:
        profile += " (deny network*)"
    return ["/usr/bin/sandbox-exec", "-D", f"ROOT={root}", "-p", profile, *command]


def run(command, cwd, env):
    return subprocess.run(
        command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, timeout=6, check=False,
    )


def startup_state(command, cwd, env, timeout):
    deadline = time.monotonic() + timeout
    with subprocess.Popen(
        command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ) as child, selectors.DefaultSelector() as selector:
        try:
            for pipe in (child.stdout, child.stderr):
                selector.register(pipe, selectors.EVENT_READ, bytearray())
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return "deadline_exceeded", None
                for key, _ in selector.select(remaining):
                    chunk = os.read(key.fd, 4096)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    key.data.extend(chunk)
                    if len(key.data) > 8192:
                        return "output_limit", None
                    while b"\n" in key.data:
                        line, _, pending = key.data.partition(b"\n")
                        key.data[:] = pending
                        if READY.fullmatch(ANSI.sub(b"", line).strip()):
                            return "ready", None
            remaining = max(0, deadline - time.monotonic())
            try:
                return "exited_before_ready", child.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                return "deadline_exceeded", None
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=2)


def verify(root, cli):
    paths = {name: Path(root) / subdir for name, subdir in (
        ("HOME", "cli-home"), ("TMPDIR", "tmp"), ("XDG_CONFIG_HOME", "config"),
    )}
    for path in paths.values():
        path.mkdir(mode=0o700, exist_ok=True)
    env = {
        "PATH": "/usr/bin:/bin", **{name: str(path) for name, path in paths.items()},
        "STRIPE_NO_AUTO_UPDATE": "1",
        "STRIPE_CLI_TELEMETRY_OPTOUT": "1", "DO_NOT_TRACK": "1",
    }
    py = [sys.executable, "-I", "-B", "-c"]
    with socket.socket() as allowed, socket.socket() as other:
        for sock in (allowed, other):
            sock.bind(("127.0.0.1", 0))
            sock.listen()
        port = allowed.getsockname()[1]
        blocked_port = other.getsockname()[1]
        cli_help = [cli, "listen", "--skip-update", "--events-from", "@self",
                    "--events", "test_helpers.test_clock.created", "--help"]
        original = run(profile_command(root, port, "127.0.0.1", cli_help, offline=True), root, env)
        assert original.returncode == 65 and not original.stdout
        assert b"host must be * or localhost in network address" in original.stderr
        fixed = run(profile_command(root, port, "localhost", cli_help, offline=True), root, env)
        assert fixed.returncode == 0 and b"--events-from" in fixed.stdout
        assert os.access(cli, os.X_OK), "CLI path collided with isolated configuration"
        old_start = profile_command(root, port, "127.0.0.1", ["/usr/bin/true"])
        assert startup_state(old_start, root, env, 3) == ("exited_before_ready", 65)

        # Connect-only socket control. No application, TLS, or webhook is involved.
        tcp_probe = """
import errno, socket, sys
with socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=1):
    pass
with socket.socket() as conn:
    conn.settimeout(1)
    assert conn.connect_ex(("127.0.0.1", int(sys.argv[2]))) in (errno.EPERM, errno.EACCES)
with socket.socket() as listener:
    try:
        listener.bind(("127.0.0.1", 0))
    except PermissionError:
        pass
    else:
        raise AssertionError("unexpected bind permission")
"""
        probe = [*py, tcp_probe, str(port), str(blocked_port)]
        result = run(profile_command(root, port, "localhost", probe), root, env)
        assert result.returncode == 0, "loopback scope controls failed"

    prefix = "Ready! Your webhook signing secret is "
    secret = "whsec_" + "x" * 24
    plain = prefix + secret + " (^C to quit)"
    styled = ("> Ready! You are using Stripe API Version [fixture]. "
              "Your webhook signing secret is \033[1m" + secret + "\033[0m (^C to quit)")
    controls = (
        ("stdout", f"print({plain!r}, flush=True)", 3, ("ready", None)),
        ("stderr_split_ansi", f"import sys,time; sys.stderr.write({styled[:43]!r}); "
         f"sys.stderr.flush(); time.sleep(.15); print({styled[43:]!r}, file=sys.stderr, flush=True)",
         3, ("ready", None)),
        ("delayed", f"import time; time.sleep(.3); print({plain!r}, flush=True)", 3, ("ready", None)),
        ("immediate_exit", "raise SystemExit(65)", 3, ("exited_before_ready", 65)),
        ("malformed_marker", f"print({prefix!r} + 'not-a-secret (^C to quit)')",
         3, ("exited_before_ready", 0)),
        ("deadline", "import time; print('Getting ready...', flush=True); time.sleep(15)",
         .7, ("deadline_exceeded", None)),
    )
    for case, source, timeout, expected in controls:
        cmd = profile_command(root, 44007, "localhost", [*py, source], offline=True)
        assert startup_state(cmd, root, env, timeout) == expected, case

    return {
        "original_profile_exit": original.returncode,
        "original_profile_error": "numeric loopback host rejected before process launch",
        "original_detector_exit_classification_verified": True,
        "corrected_cli_help_exit": fixed.returncode,
        "corrected_intended_loopback_connect": True,
        "corrected_other_loopback_connection_denied": True,
        "corrected_inbound_bind_denied": True,
        "readiness_controls_passed": [case for case, *_ in controls],
        "stripe_sessions_started": 0,
        "provider_events": 0,
        "application_requests": 0,
    }


if __name__ == "__main__":
    print(json.dumps(verify(*sys.argv[1:]), sort_keys=True))
