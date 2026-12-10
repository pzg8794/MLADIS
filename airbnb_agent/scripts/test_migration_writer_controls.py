"""Offline checks for the effective systemd writer control validation."""

import unittest
from unittest.mock import patch

from code_only_transaction import ReleaseError
from migration_writer_drain import LinuxWriterControls


class StopTimeoutTests(unittest.TestCase):
    def validate_timeout(self, value, graceful=45):
        condition = ("/usr/bin/python3", "/fixture/check_admission.py", "/fixture/admission", "0")
        controls = LinuxWriterControls(
            "fixture-web.service", "fixture-payment.service", condition,
            (("fixture.invalid", 80, "/"),), graceful,
        )

        def show(*args):
            self.assertEqual(args[:3], ("systemctl", "show", "--all"))
            settings = {"LoadState": "loaded", "Slice": "system.slice"}
            if args[-1] == controls.web:
                settings.update(
                    KillMode="mixed", KillSignal="15", TimeoutStopUSec=value,
                    ExecStart=f"{{ path=/fixture/gunicorn ; argv[]=/fixture/gunicorn --graceful-timeout {graceful} }}",
                )
            elif args[-1] == controls.payment:
                settings.update(
                    Type="oneshot", ExecStart="/fixture/payments", SuccessAction="none",
                    ExecCondition=f"{{ path={condition[0]} ; argv[]={' '.join(condition)} ; ignore_errors=no }}",
                )
            else:
                self.fail(f"Unexpected unit: {args[-1]}")
            if value is None:
                settings.pop("TimeoutStopUSec", None)
            return "\n".join(f"{key}={item}" for key, item in settings.items())

        with patch("migration_writer_drain.run", side_effect=show):
            controls.validate()

    def assert_timeout_rejected(self, value, graceful=45):
        with self.assertRaisesRegex(ReleaseError, "effective graceful stop or positive payment admission"):
            self.validate_timeout(value, graceful)

    def test_ninety_second_readbacks_are_equivalent(self):
        for value in ("90s", "1min 30s"):
            with self.subTest(value=value):
                self.validate_timeout(value, graceful=89)
                self.assert_timeout_rejected(value, graceful=90)

    def test_seconds_and_minutes(self):
        for value in ("46s", "1min"):
            with self.subTest(value=value):
                self.validate_timeout(value)

    def test_timeout_must_strictly_exceed_graceful_budget(self):
        self.validate_timeout("45.000001s")
        self.validate_timeout("1min 30.000001s", graceful=90)
        self.assert_timeout_rejected("1min 29.999999s", graceful=90)
        for value in ("0s", "44s", "44.999999s", "45s", "45.000000s"):
            with self.subTest(value=value):
                self.assert_timeout_rejected(value)

    def test_missing_timeout_fails_closed(self):
        with self.assertRaisesRegex(ReleaseError, "incomplete systemd unit observation: TimeoutStopUSec"):
            self.validate_timeout(None)

    def test_malformed_and_unsupported_readbacks_fail_closed(self):
        for value in ("", "0", "90", "-90s", "+90s", "infinity", "1m 30s", "30s 1min",
                      "1min30s", "1min 60s", "90s 1s", "1min 1min", "90s extra",
                      "1min  30s", "1min ", "90.0000001s", "\uff19\uff10s", "9" * 5000 + "s",
                      "18446744073709.551615s", "18446744073710s"):
            with self.subTest(value=value[:40]):
                self.assert_timeout_rejected(value)


if __name__ == "__main__":
    unittest.main(verbosity=2)
