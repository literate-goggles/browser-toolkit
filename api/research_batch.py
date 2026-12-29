"""Persist the inputs and token before submitting each dependent Batch stage."""
import json
import os
import uuid
import time
from pathlib import Path


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False))
    tmp.replace(path)


def settings(feature):
    large = feature in {"research_review", "rewind_review"}
    prefix = "OPENAI_" + feature.upper()
    return (os.getenv(prefix + "_MODEL", "gpt-6.3-astra" if large else "gpt-6.1-terra"),
            os.getenv(prefix + "_REASONING", "xhigh" if large else "low"))


def request(feature, schema, instruction, data, images=()):
    content = [{"type": "input_text", "text": json.dumps(data, ensure_ascii=False)}]
    for image in images:
        content.append({"type": "input_image", "image_url": image, "detail": "low"})
    return {
        "input": [{"role": "system", "content": instruction},
                  {"role": "user", "content": content}],
        "reasoning": {"effort": settings(feature)[1]},
        "text": {"format": {"type": "json_schema", "strict": True,
                            "name": feature, "schema": schema.model_json_schema()}},
        "max_output_tokens": 12000 if feature.endswith("_review") else 4500,
        "store": False,
    }


async def advance(path: Path, batch, requests, validate, attempts=2, *, poll_only=False):
    """None means still pending. Never resubmit a successful row or uncertain job."""
    state = json.loads(path.read_text()) if path.exists() else {"results": {}, "attempt": 0}
    results = state["results"]
    missing = {key: value for key, value in requests.items() if key not in results}
    if not missing:
        return results
    if "token" not in state:
        if poll_only or state["attempt"] >= attempts:
            return results
        state.update(attempt=state["attempt"] + 1, token=uuid.uuid4().hex, submitted=time.time())
        save(path, state)
        state["job"] = await batch.submit(missing, state["token"])
        save(path, state)
    elif "job" not in state:
        job = await batch.recover(state["token"])
        if not job:
            # Give an ambiguous creation time to become visible in the Batch list.
            if time.time() - state.get("submitted", 0) >= 300:
                state.pop("token")
                save(path, state)
            return None
        state["job"] = job
        save(path, state)
    output = await batch.poll(state["job"])
    if output is None:
        return None
    for key in missing:
        if key in output:
            try:
                results[key] = validate(key, output[key])
            except (TypeError, KeyError, ValueError):
                continue
    state.pop("token")
    state.setdefault("completed", []).append(state.pop("job"))
    save(path, state)
    return results if poll_only or len(results) == len(requests) or state["attempt"] >= attempts else None
