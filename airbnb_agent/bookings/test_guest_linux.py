import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from scripts import refresh_guests_linux as job


class LinuxGuestsTests(SimpleTestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(job.os.environ, CREDENTIALS_DIRECTORY=directory))
        (Path(directory) / "gmail-personal").write_text(json.dumps(
            dict(client_id="test", client_secret="test", refresh_token="test")))
        self.session = Mock()
        self.token = self.session.post.return_value
        self.token.status_code = 200
        self.token.json.return_value = {"scope": "https://www.googleapis.com/auth/gmail.readonly",
                                        "access_token": "test"}
        self.reader = job.GmailReader(self.session, "personal")
        self.query = job.daily.QUERY + " after:1797453042"
        self.email = "owner@example.test"

    def test_denied_or_overbroad_grant(self):
        self.token.status_code = 400
        with self.assertRaises(ValueError):
            job.GmailReader(self.session, "personal")
        self.token.status_code = 200
        self.token.json.return_value["scope"] += " https://mail.google.com/"
        with self.assertRaises(ValueError):
            job.GmailReader(self.session, "personal")

    def test_account_binding_before_bounded_search(self):
        with patch.object(self.reader, "get", return_value={"emailAddress": self.email}) as read:
            for query, email in [(self.query, "other@example.test"), ("from:airbnb.com", self.email)]:
                with self.assertRaises(ValueError):
                    self.reader.search(query, email)
            self.assertEqual([c.args for c in read.call_args_list], [("profile",), ("profile",)])

    def test_partial_or_missing_result_is_not_zero(self):
        for page in ({"messages": [], "nextPageToken": "more"}, {}, {"resultSizeEstimate": 4}):
            with patch.object(self.reader, "get", side_effect=[{"emailAddress": self.email}, page]):
                with self.assertRaises(ValueError):
                    self.reader.search(self.query, self.email)
        self.session.get.return_value.status_code = 200
        self.session.get.return_value.json.side_effect = [{"emailAddress": self.email}, {"resultSizeEstimate": 0}]
        self.assertEqual(self.reader.search(self.query, self.email)["ids"], [])
        self.assertEqual(self.session.get.call_args.kwargs["params"]["q"], self.query)

    def test_selected_body_is_bound_to_id(self):
        raw = b"From: notice@airbnb.com\r\nSubject: Test\r\n\r\nExample"
        response = dict(raw=base64.urlsafe_b64encode(raw).decode(), id="id", internalDate="1797453042000")
        with patch.object(self.reader, "get", return_value=response):
            with self.assertRaises(ValueError):
                self.reader.notice("another")
            self.assertEqual(self.reader.notice("id")["received"], 1797453042)

    def test_agent_uses_existing_decimal_imap_checkpoint(self):
        page = {"messages": [{"id": "ff"}, {"id": "abc"}]}
        with patch.object(self.reader, "get", side_effect=[{"emailAddress": self.email}, page]), \
                patch.object(self.reader, "notice", return_value="new") as notice:
            old = job.daily.digest("255")
            messages = self.reader.agent_mail(self.email, 1797453042, {old})
            self.assertEqual(messages, {old: None, job.daily.digest("2748"): "new"})
            notice.assert_called_once_with("abc")

    def test_invalid_ids_and_unbounded_queries_do_not_fetch_mail(self):
        for ids in [["aa", "aa"], ["00b"], ["../other"], ["a" * 17]]:
            page = {"messages": [{"id": key} for key in ids]}
            with patch.object(self.reader, "get", side_effect=[{"emailAddress": self.email}, page]), \
                    self.assertRaises(ValueError):
                self.reader.agent_mail(self.email, 1797453042, set())
        with patch.object(self.reader, "get", return_value={"emailAddress": self.email}), self.assertRaises(ValueError):
            self.reader.search(self.query + " OR in:anywhere", self.email)

    def test_only_unseen_bodies_and_no_init(self):
        readers = {"personal": Mock(), "workspace": Mock()}
        for reader in readers.values():
            reader.search.return_value = {"ids": ["seen", "new"], "notices": {}}
        plan = dict(queries=dict.fromkeys(readers, self.query), start=1, version="checkpoint")
        readers["agent"] = Mock()
        picks = {"personal": [], "workspace": [1]}
        with patch.object(job.daily, "run", side_effect=[plan, picks, {"advanced": True}]) as run:
            self.assertTrue(job.collect(readers, dict.fromkeys(readers, self.email), {42})["advanced"])
        readers["personal"].notice.assert_not_called()
        readers["workspace"].notice.assert_called_once_with("new")
        self.assertEqual([c.args[0] for c in run.call_args_list], ["plan", "select", "record"])
        self.assertTrue(all(len(c.args) == 2 and "initialize" not in c.kwargs for c in run.call_args_list))
        self.assertEqual(run.call_args.kwargs, {"agent_reader": readers["agent"].agent_mail, "private_feed_ids": {42}})
