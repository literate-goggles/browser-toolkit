"""OpenAI Batch transport for structured Responses requests."""

import json
from collections.abc import Callable
from typing import Any

import httpx


class OpenAIBatch:
    def __init__(
        self,
        api_key: str,
        model: str,
        record: Callable | None = None,
        *,
        feature: str = "math",
    ):
        self.feature = feature
        self.api_key = api_key
        self.model = model
        self.record = record

    def _client(self) -> httpx.AsyncClient:
        if not self.api_key:
            raise RuntimeError("Missing OpenAI key")
        return httpx.AsyncClient(
            base_url="https://api.openai.com/v1/",
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=30,
        )

    async def submit(self, requests: dict[str, dict], token: str) -> str:
        data = "".join(
            json.dumps(
                {
                    "custom_id": subject,
                    "method": "POST",
                    "url": "/v1/responses",
                    "body": {"model": self.model, **body},
                },
                ensure_ascii=False,
            )
            + "\n"
            for subject, body in requests.items()
        )
        async with self._client() as client:
            upload = await client.post(
                "files",
                timeout=180,
                data={"purpose": "batch"},
                files={
                    "file": (
                        f"{self.feature}.jsonl",
                        data.encode(),
                        "application/jsonl",
                    )
                },
            )
            file_id = upload.raise_for_status().json()["id"]
            result = await client.post(
                "batches",
                json={
                    "input_file_id": file_id,
                    "endpoint": "/v1/responses",
                    "completion_window": "24h",
                    "metadata": {f"daily_{self.feature}": token},
                },
            )
            return result.raise_for_status().json()["id"]

    async def recover(self, token: str) -> str | None:
        # A connection loss after POST may mean a paid job already exists.
        async with self._client() as client:
            params = {"limit": "100"}
            while True:
                page = (
                    (await client.get("batches", params=params))
                    .raise_for_status()
                    .json()
                )
                for job in page["data"]:
                    if (job.get("metadata") or {}).get(
                        f"daily_{self.feature}"
                    ) == token:
                        return job["id"]
                if not page.get("has_more"):
                    return None
                params["after"] = page["last_id"]

    async def poll(self, job_id: str) -> dict[str, Any] | None:
        """None means still running. Missing rows are eligible for a single retry."""
        async with self._client() as client:
            job = (await client.get(f"batches/{job_id}")).raise_for_status().json()
            if job["status"] not in {"completed", "expired", "failed", "cancelled"}:
                return None
            results = {}
            if not job.get("output_file_id"):
                print(
                    f"[daily-{self.feature}] {job_id}: {job['status']}, no output",
                    flush=True,
                )
                return results
            output = await client.get(f"files/{job['output_file_id']}/content")
            for line in output.raise_for_status().text.splitlines():
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    response = row.get("response") or {}
                    if response.get("status_code") != 200:
                        continue
                    body = response["body"]
                    if self.record:
                        self.record(
                            self.model,
                            f"math/{row['custom_id']}"
                            if self.feature == "math"
                            else self.feature,
                            body,
                            event_id=f"{job_id}/{row['custom_id']}",
                            batch=True,
                        )
                    usage = body.get("usage") or {}
                    print(
                        f"[daily-{self.feature}] {job_id} {row['custom_id']} "
                        f"input={usage.get('input_tokens')} output={usage.get('output_tokens')}",
                        flush=True,
                    )
                    if body["status"] != "completed":
                        continue
                    text = "".join(
                        part["text"]
                        for item in body["output"]
                        if item["type"] == "message"
                        for part in item["content"]
                        if part["type"] == "output_text"
                    )
                    results[row["custom_id"]] = json.loads(text)
                except (KeyError, ValueError, TypeError, AttributeError):
                    continue
            return results
