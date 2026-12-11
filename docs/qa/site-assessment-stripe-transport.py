"""Offline-only Stripe transport design checks. No external addresses or keys."""

import errno
import json
import os
import re
import select
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import closing, contextmanager
from pathlib import Path


SCRIPT = str(Path(__file__).resolve())
API = "api.fixture.invalid:443"
STREAM = "stream.fixture.invalid:443"
EVENT = "test_helpers.test_clock.created"
ACCOUNT = "acct_fixture_self"
OBJECT = "clock_fixture_only"
SIZE_LIMIT = 32 * 1024


class Rejected(Exception):
    pass


def require(predicate):
    if not predicate:
        raise Rejected


def exact_unique_object(pairs):
    result = {}
    folded = set()
    for key, val in pairs:
        require(key.lower() not in folded)
        folded.add(key.lower())
        result[key] = val
    return result


def parse_object(raw):
    def invalid_number(_value):
        raise Rejected

    result = json.loads(raw, object_pairs_hook=exact_unique_object, parse_constant=invalid_number)
    require(type(result) is dict)
    return result


class EventGuard:
    """Test the seam before raw logging or the pinned CLI's asynchronous dispatch."""

    def __init__(self, expected_account, bound_account, expected_clock=None):
        self.armed = expected_clock is not None
        self.clock = expected_clock
        self.account_verified = bool(expected_account and expected_account == bound_account)
        self.closed = False
        self.lock = threading.Lock()

    def receive(self, opcode, raw, dispatch):
        with self.lock:
            if self.closed:
                return "closed"
            try:
                require(self.account_verified and self.armed)
                require(opcode == "text" and type(raw) is bytes and 0 < len(raw) <= SIZE_LIMIT)
                envelope = parse_object(raw.decode("utf-8"))
                require(envelope.get("type") == "webhook_event")
                require(all(type(envelope.get(key)) is str and envelope[key] for key in (
                    "webhook_id", "webhook_conversation_id", "event_payload",
                )))
                event = parse_object(envelope["event_payload"])
                require(event.get("object") == "event" and event.get("type") == EVENT)
                require(type(event.get("id")) is str and re.fullmatch(r"evt_[A-Za-z0-9_]+", event["id"]))
                require(event.get("livemode") is False and "account" not in event and "context" not in event)
                obj = event["data"]["object"]
                require(type(obj) is dict and obj.get("object") == "test_helpers.test_clock")
                require(obj.get("livemode") is False and obj.get("id") == self.clock)
            except (Rejected, KeyError, ValueError, TypeError, RecursionError):
                self.closed = True
                return "abort"
            # Consume the permit before any side effect. Never retain or forward the body.
            self.armed = False
            dispatch()
            return "accepted"


def frame(**override):
    obj = {"object": "test_helpers.test_clock", "id": OBJECT, "livemode": False}
    event = {
        "object": "event", "type": EVENT, "id": "evt_fixture_only",
        "livemode": False, "data": {"object": obj}, **override,
    }
    return json.dumps({
        "type": "webhook_event", "webhook_id": "we_fixture",
        "webhook_conversation_id": "conversation_fixture", "event_payload": json.dumps(event),
    }).encode()


class EventTests(unittest.TestCase):
    def assert_abort(self, raw, *, opcode="text", bound=ACCOUNT, clock=OBJECT):
        guard = EventGuard(ACCOUNT, bound, clock)
        effects = []
        dispatch = lambda: effects.extend(("dispatch", "ack", "safe_marker", "forward"))
        self.assertEqual(guard.receive(opcode, raw, dispatch), "abort")
        self.assertTrue(guard.closed)
        self.assertEqual(guard.receive("text", frame(), dispatch), "closed")
        self.assertEqual(effects, [])

    def test_rejected_events_have_no_effects(self):
        event = json.loads(frame())
        without_mode = json.loads(event["event_payload"])
        del without_mode["livemode"]
        unsigned_mode = json.dumps({**event, "event_payload": json.dumps(without_mode)}).encode()
        for name, raw, opcode in (
            ("wrong type", frame(type="fixture.other"), "text"),
            ("foreign account", frame(account="acct_fixture_other"), "text"),
            ("unverified context", frame(context="fixture_other"), "text"),
            ("live", frame(livemode=True), "text"),
            ("null mode", frame(livemode=None), "text"),
            ("missing mode", unsigned_mode, "text"),
            ("no boolean coercion", frame(livemode=0), "text"),
            ("wrong object", frame(data={"object": {"object": "test_helpers.test_clock",
                "id": "clock_other", "livemode": False}}), "text"),
            ("malformed", b'{"type":', "text"),
            ("non-object envelope", b"[]", "text"),
            ("duplicate outer key", frame().replace(b'{', b'{"type":"webhook_event",', 1), "text"),
            ("ambiguous nested key", frame().replace(
                b'\\"livemode\\": false', b'\\"Livemode\\": true, \\"livemode\\": false', 1), "text"),
            ("unknown envelope", json.dumps({**event, "type": "v2_event"}).encode(), "text"),
            ("binary", frame(), "binary"),
            ("oversized", b" " * (SIZE_LIMIT + 1), "text"),
        ):
            with self.subTest(name=name):
                self.assert_abort(raw, opcode=opcode)

    def test_account_attestation_and_readiness_zero_budget(self):
        self.assert_abort(frame(), bound="acct_fixture_other")
        self.assert_abort(frame(), bound=None)
        self.assert_abort(frame(), clock=None)

    def test_validate_before_dispatch_ack_and_log_then_reject_duplicate(self):
        guard = EventGuard(ACCOUNT, ACCOUNT, OBJECT)
        effects = []

        def dispatch():
            self.assertFalse(guard.armed)
            self.assertFalse(guard.closed)
            effects.extend(("dispatch", "ack", "safe_marker"))

        self.assertEqual(guard.receive("text", frame(), dispatch), "accepted")
        self.assertEqual(guard.receive("text", frame(), dispatch), "abort")
        self.assertEqual(effects, ["dispatch", "ack", "safe_marker"])

    def test_concurrent_duplicate_single_admission(self):
        guard = EventGuard(ACCOUNT, ACCOUNT, OBJECT)
        barrier = threading.Barrier(2, timeout=3)
        outcomes, effects = [], []

        def attempt():
            barrier.wait()
            outcomes.append(guard.receive("text", frame(), lambda: effects.append("ack")))

        workers = [threading.Thread(target=attempt) for _ in range(2)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=4)
        self.assertEqual(sorted(outcomes), ["abort", "accepted"])
        self.assertEqual(effects, ["ack"])


def authority_hostname(expected, supplied):
    require(supplied == expected)
    return expected.removesuffix(":443")


@contextmanager
def broker_tls(authority, expected, port, trust):
    name = authority_hostname(expected, authority)
    # Fixture wiring is always loopback; a request cannot supply an IP or port.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_verify_locations(cafile=trust)
    with socket.create_connection(("127.0.0.1", port), timeout=3) as transport:
        with ctx.wrap_socket(transport, server_hostname=name) as tls:
            yield tls


def fixture_tls_server(server, cert, key, calls):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    try:
        conn, _ = server.accept()
        with conn:
            conn.settimeout(4)
            with ctx.wrap_socket(conn, server_side=True) as secure:
                if secure.recv(64) == b"fixture":
                    calls.append("verified_tls_application_data")
                    secure.sendall(b"ok")
    except (OSError, ssl.SSLError):
        pass


def broker_child(root, endpoint_specs):
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(str(root / "broker.sock"))
        listener.listen(32)
        print("ready", flush=True)
        for _ in range(10):
            conn, _ = listener.accept()
            with conn:
                conn.settimeout(4)
                try:
                    with conn.makefile("rb") as stream:
                        request = stream.readline(512)
                    require(len(request) < 512 and request.endswith(b"\n"))
                    authority = request[:-1].decode("ascii")
                    expected, port, trust = endpoint_specs[authority]
                    with broker_tls(authority, expected, port, trust) as tls:
                        tls.sendall(b"fixture")
                        require(tls.recv(2) == b"ok")
                    answer = b"allow"
                except ssl.SSLCertVerificationError:
                    answer = b"deny_tls"
                except (KeyError, Rejected, UnicodeError, OSError):
                    answer = b"deny"
                conn.sendall(answer)


def client_child(root, forbidden_tcp_port, forbidden_ipv6_port):
    cases = (API, STREAM, "badcert.fixture.invalid:443", "wrongname.fixture.invalid:443",
             "other.fixture.invalid:443", "api.fixture.invalid.evil.invalid:443",
             "127.0.0.1:443", "api.fixture.invalid:444", "api.fixture.invalid:443@other.invalid",
             "API.fixture.invalid:443")
    answers = []
    for authority in cases:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(4)
            client.connect(str(root / "broker.sock"))
            client.sendall(authority.encode() + b"\n")
            answers.append(client.recv(64).decode())
    with (socket.socket() as raw, socket.socket(socket.AF_INET6) as ipv6,
          socket.socket(socket.AF_UNIX) as other):
        denied = (errno.EPERM, errno.EACCES)
        assert raw.connect_ex(("127.0.0.1", forbidden_tcp_port)) in denied
        assert ipv6.connect_ex(("::1", forbidden_ipv6_port)) in denied
        assert other.connect_ex(str(root / "other.sock")) in denied
    print(json.dumps(answers))


def cert_for(root, name):
    cert, key = (root / f"{name}.{suffix}" for suffix in ("crt", "key"))
    subprocess.run(["openssl", "req", "-new", "-x509", "-newkey", "rsa:2048", "-nodes",
                    "-days", "1", "-subj", f"/CN={name}", "-addext", f"subjectAltName=DNS:{name}",
                    "-keyout", key, "-out", cert], check=True, capture_output=True, timeout=10)
    return cert, key


def sandbox(root, network, args):
    policy = ('(version 1)(allow default)(deny file-write*)'
              '(allow file-write* (subpath (param "ROOT")) (literal "/dev/null"))'
              f'(deny network*){network}')
    return ["/usr/bin/sandbox-exec", "-D", f"ROOT={root}", "-p", policy,
            sys.executable, "-I", "-B", SCRIPT, *args]


class TransportTests(unittest.TestCase):
    def test_broker_tls_and_kernel_enforcement(self):
        with tempfile.TemporaryDirectory(prefix="broker-", dir=os.environ["TASK_SCRATCH"]) as tmp:
            root = Path(tmp)
            ca_cert, _ = cert_for(root, "unknown-trust.fixture.invalid")
            specs, checks, workers, listeners = {}, [], [], []
            env = {"HOME": tmp, "PATH": "/usr/bin:/bin"}
            try:
                for host, cert_host, trusted in (
                    ("api.fixture.invalid", "api.fixture.invalid", True),
                    ("stream.fixture.invalid", "stream.fixture.invalid", True),
                    ("badcert.fixture.invalid", "badcert.fixture.invalid", False),
                    ("wrongname.fixture.invalid", "different.fixture.invalid", True),
                ):
                    cert, key = cert_for(root, cert_host)
                    server = socket.socket()
                    listeners.append(server)
                    server.bind(("127.0.0.1", 0))
                    server.listen(1)
                    server.settimeout(8)
                    port = server.getsockname()[1]
                    calls = []
                    checks.append(calls)
                    worker = threading.Thread(target=fixture_tls_server, args=(server, cert, key, calls))
                    workers.append(worker)
                    specs[host + ":443"] = (host + ":443", port, str(cert if trusted else ca_cert))
                for worker in workers:
                    worker.start()
                ports = " ".join(f'(remote tcp "localhost:{port}")' for _, port, _ in specs.values())
                broker_sock = f'(local unix-socket (literal "{root}/broker.sock"))'
                broker_rules = (f'(allow network-bind {broker_sock})'
                                f'(allow network-inbound {broker_sock})'
                                f'(allow network-outbound {ports})')
                broker = subprocess.Popen(
                    sandbox(root, broker_rules, ["broker", tmp, json.dumps(specs)]),
                    env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                try:
                    with (closing(socket.socket(socket.AF_UNIX)) as other, closing(socket.socket()) as direct,
                          closing(socket.socket(socket.AF_INET6)) as ipv6):
                        other.bind(str(root / "other.sock"))
                        other.listen(1)
                        direct.bind(("127.0.0.1", 0))
                        direct.listen(1)
                        ipv6.bind(("::1", 0))
                        ipv6.listen(1)
                        readable, _, _ = select.select([broker.stdout], [], [], 4)
                        self.assertTrue(readable and broker.stdout.readline().strip() == "ready",
                                        "fixture-only broker did not start")
                        rule = f'(allow network-outbound (remote unix-socket (literal "{root}/broker.sock")))'
                        client = subprocess.run(
                            sandbox(root, rule, ["client", tmp, str(direct.getsockname()[1]),
                                                str(ipv6.getsockname()[1])]),
                            env=env, capture_output=True, text=True, timeout=8, check=True,
                        )
                        self.assertEqual(json.loads(client.stdout), [
                            "allow", "allow", "deny_tls", "deny_tls", "deny",
                            "deny", "deny", "deny", "deny", "deny",
                        ])
                        _, _ = broker.communicate(timeout=4)
                        self.assertEqual(broker.returncode, 0)
                    for worker in workers:
                        worker.join(timeout=5)
                    self.assertFalse(any(worker.is_alive() for worker in workers))
                    self.assertEqual([len(calls) for calls in checks], [1, 1, 0, 0])
                finally:
                    if broker.poll() is None:
                        broker.kill()
                    broker.communicate(timeout=4)
            finally:
                for server in listeners:
                    server.close()
                for worker in workers:
                    if worker.ident is not None:
                        worker.join(timeout=5)


if __name__ == "__main__":
    if sys.argv[1:2] == ["broker"]:
        broker_child(Path(sys.argv[2]), json.loads(sys.argv[3]))
    elif sys.argv[1:2] == ["client"]:
        client_child(Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    else:
        unittest.main()
