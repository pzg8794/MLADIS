# Writer Binding Review Packet

Feature: `ops.release.migration_capable`. Production readback:
`e79fb84bbbe661d5a073efc4491d56bb0b80c15d`. **Draft only; do not
install, load, start or enable.** Keep the reviewed application,
current serving processes, payment timer and existing backups unchanged.

## Draft Fragments

### Caddy

Use the same fragment before the existing application proxy on each
site that proxies requests. Keep existing sites, certificates, host
redirects and upstreams; do not replace the complete Caddyfile. Wrap
the gate and existing upstream in the same ordered `route` so the
request cannot reach the app when the check fails. The ports here
are draft values; re-read exact local bindings under later authority.

```caddy
(mladis_writer_gate) {
    forward_auth 127.0.0.1:18183 {
        uri /admission?
        header_up -Authorization
        header_up -Cookie
        header_up -Stripe-Signature
        header_up -Referer
        header_up -X-Forwarded-Uri
    }
}

# Disposable validation host only. Retain the real upstream and routing.
http://writer-binding.example.invalid {
    route {
        import mladis_writer_gate
        reverse_proxy 127.0.0.1:18082
    }
    handle_errors {
        header Cache-Control no-store
        header Retry-After 120
        respond "Maintenance" 503
    }
}
```

Only the checker emits the affirmative closure header. Do not add it
to the proxy error response or expose the private health bypass.
The explicit trailing `?` clears the original query on the probe
request. These rewrites apply only to the probe, not the app request.
A checker outage must deny application traffic; a 503 caused by an
outage is not a successful writer-fence proof. Verify rules and
exceptions on all actual hosts and all mutation routes separately.
The current adapter probes ingress over loopback HTTP with an
explicit Host header. Do not assume an HTTPS redirect or a probe
under just one host proves that all public app routes are fenced.

### Shared Admission Checker

The draft companion unit reuses `writer_admission.py`, runs as the
existing proxy user, and binds loopback only. A future approved
operator must bind the exact helper bytes to the approved tooling
SHA in a root-controlled location outside the application tree.
The grant directory is root-owned, traversable but not writable
by either consumer; the exact independent grant is root-owned
0644 with no symlink or extra link. No initial grant is included.
Private release lock, journal and evidence stay separate.

```ini admission-probe.service
[Unit]
Description=MLADIS writer admission read-only probe (draft)
Before=caddy.service

[Service]
Type=simple
User=caddy
ExecStart=/usr/bin/python3 -IB /usr/local/lib/mladis/writer_admission.py /var/lib/mladis-writer-admission/admission 0 --probe-port 18183
Restart=on-failure
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
```

The proposed proxy drop-in explicitly starts the companion on proxy
start and orders it first. Caddy still denies application traffic if
the checker fails or is not yet listening. Caddy and the existing
payment service must check the same grant; neither creates it.

```ini caddy-probe-order.conf
[Unit]
Wants=admission-probe.service
After=admission-probe.service
```

### Gunicorn Drop-In

Preserve the reviewed effective executable, worker settings, bind,
environment references and WSGI application. Replace the inherited
command with its verified equivalent plus an explicit
`--graceful-timeout 45`. The following parser fixture does not
assert that the placeholder command matches the production argv.

```ini web-drain.conf
[Service]
KillMode=mixed
KillSignal=SIGTERM
TimeoutStopSec=90s
ExecStart=
ExecStart=/usr/bin/true --graceful-timeout 45
```

Do not shorten the observed 90-second systemd budget. Debian systemd
may render 90 seconds as `1min 30s`. The [local parser correction](ops.release.migration_capable.md#systemd-stop-timeout-compatibility-local)
accepts both forms with the same strict stop-versus-graceful check.
The correction does not validate or authorize the effective VM binding.

### Payment Service Drop-In

Target only the existing lifecycle **service**. Do not edit, enable,
disable, mask, or restart the timer. Keep the oneshot's command and
environment; the checker runs in its existing service context.
Reject unreviewed success-exit overrides, post-stop hooks, or a
second admission path. Allow already-admitted work to finish.

```ini payment-drain.conf
[Service]
ExecCondition=/usr/bin/python3 -IB /usr/local/lib/mladis/writer_admission.py /var/lib/mladis-writer-admission/admission 0
```

## Verification And Reversal

After a separate installation GO, compare the prospective effective
unit/process settings, full Caddy routing, owner/mode, exact tooling,
grant identity and all writer controls to the review inputs. Establish
the boot ordering explicitly and test pending/admitted work before
relying on the drain. Never probe with a real payment or callback.

Prepare an exact manifest of existing configuration bytes and
introduced artifacts before any approved change. Reversal restores
only those previous bytes and removes only the introduced binding
files. It is not the normal way to reopen admission. If a release
journal is pending, data compatibility is unknown, or a fence is
retained, leave admission closed and use the verified recovery
path; do not restore unguarded ingress as an expedient rollback.
Any reversal must be separately authorized and read back the original
listener, unit settings, timer identity and service health. No backup,
privilege changes, service actions or deployment in this assignment.

References: [Bookworm service semantics](https://manpages.debian.org/bookworm/systemd/systemd.service.5.en.html),
[Bookworm kill modes](https://manpages.debian.org/bookworm/systemd/systemd.kill.5.en.html),
[Caddy forward_auth](https://caddyserver.com/docs/caddyfile/directives/forward_auth),
[Caddy 2.6.2 rewrite](https://github.com/caddyserver/caddy/blob/v2.6.2/modules/caddyhttp/rewrite/rewrite.go),
[Gunicorn signals](https://gunicorn.org/signals/).
