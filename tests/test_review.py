"""Offline checks. Only fictional messages and reserved example URLs are used."""

import io
import json
import queue
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import Mock, patch

import messenger_tool as app


class RecipientTests(unittest.TestCase):
    def test_canonical_chat_url(self):
        for raw in (
            "@sample.user",
            "https://www.facebook.com/messages/t/sample.user/?ref=x",
            "https://www.messenger.com/e2ee/t/sample.user",
            "https://m.me/sample.user",
        ):
            with self.subTest(raw=raw):
                self.assertEqual(
                    app.normalize_target(raw), "https://www.messenger.com/t/sample.user"
                )

    def test_reject_unexpected_recipient(self):
        for raw in (
            "",
            "...",
            "sample/user",
            "http://m.me/example",
            "https://example.org/",
            "https://www.messenger.com/",
            "https://www.messenger.com/t/one/two",
            "https://www.messenger.com/t/../",
            "https://www.messenger.com/t/a%2Fone",
            "https://www.messenger.com/t/one\nchild",
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                app.normalize_target(raw)

    def test_wrong_chat_stops_before_interaction(self):
        session = app.MessengerSession(Mock())
        session.page = Mock(url="https://www.messenger.com/t/other")
        with self.assertRaises(RuntimeError):
            session.fill_message("example", "Test draft")
        session.page.query_selector_all.assert_not_called()
        session.page.keyboard.insert_text.assert_not_called()

    def test_different_editor_text_stops_confirmation(self):
        session = app.MessengerSession(Mock())
        session.page = Mock(url="https://www.messenger.com/t/example")
        editor = Mock()
        editor.inner_text.return_value = "Unexpected editor content"
        with (
            patch.object(session, "fill_message", return_value=editor),
            self.assertRaises(RuntimeError),
        ):
            session.send_message("example", "Reviewed draft")
        editor.press.assert_not_called()

    def test_recipient_changed_during_editor_review(self):
        session = app.MessengerSession(Mock())
        session.page = Mock(url="https://www.messenger.com/t/example")
        editor = Mock()

        def simulate_change():
            session.page.url = "https://www.messenger.com/t/other"
            return "Reviewed draft"

        editor.inner_text.side_effect = simulate_change
        with (
            patch.object(session, "fill_message", return_value=editor),
            self.assertRaises(RuntimeError),
        ):
            session.send_message("example", "Reviewed draft")
        editor.press.assert_not_called()

    def test_ambiguous_editor_stops(self):
        session = app.MessengerSession(Mock())
        session.page = Mock()
        first = Mock()
        first.get_attribute.return_value = "Message"
        session.page.query_selector_all.return_value = [first, first]
        with self.assertRaises(RuntimeError):
            session._wait_for_message_editor()

    def test_cancel_send(self):
        form = Mock()
        form._require_target.return_value = "sample"
        form._require_message.return_value = "Reviewed draft"
        form.clear_var.get.return_value = True
        with patch.object(app.messagebox, "askyesno", return_value=False) as prompt:
            app.ModernMessengerToolApp.confirm_and_send(form)
        self.assertIn("/t/sample", prompt.call_args.args[1])
        self.assertIn("Reviewed draft", prompt.call_args.args[1])
        self.assertEqual(prompt.call_args.kwargs["default"], app.messagebox.NO)
        form._run_task.assert_not_called()

    def test_append_mode_never_sends(self):
        form = Mock()
        form._require_target.return_value = "sample"
        form._require_message.return_value = "Another sentence"
        form.clear_var.get.return_value = False
        with patch.object(app.messagebox, "showwarning") as warning:
            app.ModernMessengerToolApp.confirm_and_send(form)
        warning.assert_called_once()
        form._run_task.assert_not_called()


class DraftTests(unittest.TestCase):
    def setUp(self):
        self.args = {
            "base_url": "https://model.example.org/v1",
            "api_key": "fixture",
            "model": "fixture-model",
            "tone": "Friendly",
            "goal": "Confirm Tuesday",
            "context": "Are you free on Tuesday?",
        }

    def test_api_destination(self):
        self.assertEqual(
            app.model_endpoint("https://model.example.org/v1/"),
            "https://model.example.org/v1/chat/completions",
        )
        for value in (
            "",
            "http://example.org",
            "https://example.org/#path",
            "https://a@b.example.org",
            "https://example.org:99999",
            "https://example.org/v1?sample=x",
            "https://a/b/../c",
            "https://example.org\\sample",
            "https://example.org/v1\nrelated",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                app.model_endpoint(value)

    def test_redirect_blocked(self):
        with self.assertRaises(RuntimeError):
            app._NoRedirect().redirect_request(
                None, None, 307, "", {}, "https://other.example.org"
            )

    def test_cancel_data_sharing(self):
        form = Mock()
        form.ai_key_var.get.return_value = self.args["api_key"]
        form.ai_model_var.get.return_value = self.args["model"]
        form.ai_context_text.get.return_value = self.args["context"]
        form.ai_goal_text.get.return_value = self.args["goal"]
        form.ai_base_url_var.get.return_value = self.args["base_url"]
        form.ai_tone_var.get.return_value = self.args["tone"]
        with patch.object(app.messagebox, "askyesno", return_value=False) as prompt:
            app.ModernMessengerToolApp.draft_with_ai(form)
        self.assertIn("model.example.org", prompt.call_args.args[1])
        self.assertNotIn(self.args["api_key"], prompt.call_args.args[1])
        form._run_task.assert_not_called()

    @patch.object(app.urllib.request, "build_opener")
    def test_draft_response_and_request_scope(self, create):
        response = create.return_value.open.return_value.__enter__.return_value
        response.read.return_value = (
            b'{"choices":[{"message":{"content":"Tuesday works."}}]}'
        )
        self.assertEqual(app.generate_openai_draft(**self.args), "Tuesday works.")
        request = create.return_value.open.call_args.args[0]
        self.assertEqual(
            request.full_url, "https://model.example.org/v1/chat/completions"
        )
        body = json.loads(request.data)
        self.assertEqual(set(body), {"messages", "model", "max_tokens"})
        self.assertEqual(
            body["messages"][1]["content"],
            "Tone: Friendly\nGoal: Confirm Tuesday\nReviewed context:\nAre you free on Tuesday?",
        )

    @patch.object(app.urllib.request, "build_opener")
    def test_provider_error_excludes_response_body(self, create):
        create.return_value.open.side_effect = urllib.error.HTTPError(
            self.args["base_url"], 403, "Denied", {}, io.BytesIO(b"sample-sensitive")
        )
        with self.assertRaises(RuntimeError) as result:
            app.generate_openai_draft(**self.args)
        self.assertIn("403", str(result.exception))
        self.assertNotIn("sample-sensitive", str(result.exception))

    @patch.object(app.urllib.request, "build_opener")
    def test_watch_queues_local_context_only(self, create):
        form = Mock()
        form.watch_target = "example"
        form.closing = False
        form.busy = False
        form.events = queue.Queue()
        form.target_var.get.return_value = "example"
        form.session.read_chat_context.return_value = "Fixture update"
        form._run_task.side_effect = lambda task: task()
        app.ModernMessengerToolApp._watch_tick(form)
        self.assertEqual(
            form.events.get_nowait(), ("watch", ("example", "Fixture update"))
        )
        form.session.send_message.assert_not_called()
        form.session.fill_message.assert_not_called()
        create.assert_not_called()


class ContactTests(unittest.TestCase):
    def test_contact_round_trip(self):
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(app, "CONTACTS_FILE", Path(td) / "contacts.json"),
        ):
            items = [app.Contact("Example", "sample")]
            self.assertEqual(app.load_contacts(), [])
            app.save_contacts(items)
            self.assertEqual(app.load_contacts(), items)
            self.assertFalse(app.CONTACTS_FILE.with_suffix(".json.tmp").exists())

    def test_malformed_contact_file_is_preserved(self):
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(app, "CONTACTS_FILE", Path(td) / "contacts.json"),
        ):
            app.CONTACTS_FILE.write_text("invalid", encoding="utf8")
            with self.assertRaises(RuntimeError):
                app.load_contacts()
            self.assertEqual(app.CONTACTS_FILE.read_text(encoding="utf8"), "invalid")


if __name__ == "__main__":
    unittest.main()
