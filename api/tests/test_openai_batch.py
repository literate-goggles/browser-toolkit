import json
import unittest
from unittest.mock import patch

import httpx

from api.openai_batch import OpenAIBatch


class BatchTransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_submit_recover_poll_and_out_of_order_results(self):
        def handle(request):
            path = request.url.path
            if path == "/v1/files":
                self.assertIn(b'name="purpose"\r\n\r\nbatch', request.content)
                rows = [
                    json.loads(line)
                    for line in request.content.splitlines()
                    if line.startswith(b"{")
                ]
                self.assertEqual([row["custom_id"] for row in rows], ["a", "b"])
                self.assertTrue(
                    all(
                        row["body"]["model"] == "math-model"
                        and row["url"] == "/v1/responses"
                        for row in rows
                    )
                )
                return httpx.Response(200, json={"id": "input"})
            if path == "/v1/batches" and request.method == "POST":
                spec = json.loads(request.content)
                self.assertEqual(
                    spec,
                    {
                        "endpoint": "/v1/responses",
                        "completion_window": "24h",
                        "input_file_id": "input",
                        "metadata": {"daily_math": "token"},
                    },
                )
                return httpx.Response(200, json={"id": "batch1"})
            if path == "/v1/batches":
                return httpx.Response(
                    200,
                    json={
                        "data": [
                            {"id": "other"},
                            {"id": "batch1", "metadata": {"daily_math": "token"}},
                        ]
                    },
                )
            if path == "/v1/batches/batch1":
                return httpx.Response(200, json=next(statuses))
            self.assertEqual(path, "/v1/files/output/content")
            return httpx.Response(
                200,
                text="\n".join(
                    json.dumps(
                        {
                            "custom_id": sid,
                            "response": {
                                "status_code": 200,
                                "body": {
                                    "status": "completed",
                                    "output": [
                                        {
                                            "type": "message",
                                            "content": [
                                                {
                                                    "type": "output_text",
                                                    "text": json.dumps({"value": sid}),
                                                }
                                            ],
                                        }
                                    ],
                                    "usage": {"input_tokens": 15, "output_tokens": 30},
                                },
                            },
                        }
                    )
                    for sid in ("b", "a")
                ),
            )

        statuses = iter(
            [
                {"status": "in_progress"},
                {"status": "completed", "output_file_id": "output"},
            ]
        )
        client = OpenAIBatch("not-a-key", "math-model")

        def connection():
            return httpx.AsyncClient(
                base_url="https://test/v1/", transport=httpx.MockTransport(handle)
            )

        with patch.object(client, "_client", connection):
            job = await client.submit({"a": {}, "b": {}}, "token")
            self.assertEqual(job, await client.recover("token"))
            self.assertIsNone(await client.poll(job))
            self.assertEqual(
                await client.poll(job), {"a": {"value": "a"}, "b": {"value": "b"}}
            )
