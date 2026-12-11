import os
import unittest
from unittest.mock import AsyncMock, Mock, patch

import httpx
from fastapi import HTTPException

import app


def answer(reason="STOP", text="Transcribed"):
    return httpx.Response(200, json={"candidates": [{
        "finishReason": reason,
        "content": {"parts": [{"thought": True, "text": "internal"}, {"text": text}]},
    }]})


@patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
class GeminiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.post = self.enterContext(patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock))
        self.sleep = self.enterContext(patch("app.asyncio.sleep", new_callable=AsyncMock))

    async def test_unavailable_then_success_resends_same_page(self):
        self.post.side_effect = [httpx.Response(503, headers={"Retry-After": "3"}), answer()]
        parts = [{"inline_data": {"mime_type": "application/pdf", "data": "JVBERi0="}}]
        self.assertEqual(await app.gemini(parts, "Transcribe", model=app.PDF_MODEL), "Transcribed")
        self.sleep.assert_awaited_once_with(3)
        first, retry = self.post.await_args_list
        self.assertEqual(first, retry)
        self.assertTrue(first.args[0].endswith(f"/{app.PDF_MODEL}:generateContent"))
        self.assertEqual(first.kwargs["json"]["contents"][0]["parts"], parts)

    async def test_timeout_after_outage_can_recover(self):
        self.post.side_effect = [httpx.Response(503), httpx.ReadTimeout("slow"), answer()]
        self.assertEqual(await app.gemini([], "Transcribe", model=app.PDF_MODEL), "Transcribed")
        self.assertEqual(self.post.await_count, 3)

    async def test_outage_stops_after_three_attempts(self):
        self.post.return_value = httpx.Response(503)
        with self.assertRaises(HTTPException) as error:
            await app.gemini([], "Transcribe")
        self.assertEqual(error.exception.status_code, 503)
        self.assertEqual(self.post.await_count, 3)
        self.assertEqual(self.sleep.await_count, 2)

    async def test_connection_failure_then_success(self):
        self.post.side_effect = [httpx.ConnectError("unavailable"), answer()]
        self.assertEqual(await app.gemini([], "Answer", 4096), "Transcribed")
        self.assertTrue(self.post.await_args.args[0].endswith(f"/{app.CHAT_MODEL}:generateContent"))
        self.assertEqual(self.post.await_args.kwargs["json"]["generationConfig"]["maxOutputTokens"], 4096)

    async def test_no_retry_for_quota_configuration_errors_or_long_delays(self):
        for status, expected in [(429, 429), (403, 503), (404, 503), (400, 502), (503, 503)]:
            with self.subTest(status=status):
                self.post.reset_mock()
                self.post.return_value = httpx.Response(status, text="private", headers={"Retry-After": "60"})
                with self.assertRaises(HTTPException) as error:
                    await app.gemini([], "Transcribe")
                self.assertEqual(error.exception.status_code, expected)
                self.assertNotIn("private", error.exception.detail)
                self.post.assert_awaited_once()

    async def test_rejects_partial_blocked_empty_or_malformed_content(self):
        blocked = httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}})
        for response, expected in [
            (answer("MAX_TOKENS"), 422), (answer("SAFETY"), 422), (blocked, 422),
            (answer(text=""), 502), (httpx.Response(200, json={"candidates": []}), 502),
            (httpx.Response(200, text="invalid JSON"), 502),
        ]:
            with self.subTest(response=response):
                with self.assertRaises(HTTPException) as error:
                    app.gemini_text(response)
                self.assertEqual(error.exception.status_code, expected)


class ConversionTests(unittest.TestCase):
    @patch("app.quota")
    @patch("app.db")
    def test_existing_job_can_resume_before_charging_for_another_conversion(self, db, quota):
        request = Mock()
        request.state.sid = "this-session"
        execute = db.return_value.__enter__.return_value.execute
        pending = {"id": "job", "next_page": 2}
        execute.return_value.fetchone.return_value = pending
        body = app.ConversionStart(title="file.pdf", pages=5, offer_resume=True)
        self.assertEqual(app.begin_conversion(request, body), pending)
        self.assertEqual(execute.call_args.args[1], ("this-session", "file.pdf", 5))
        quota.assert_not_called()

        body.offer_resume = False
        self.assertNotEqual(app.begin_conversion(request, body)["id"], "job")
        quota.assert_called_once_with("this-session", "conversion", 1, 2, 20)
