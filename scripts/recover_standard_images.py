"""Recover a saved standard response by omitting ambiguously placed images."""

import argparse
from collections import Counter
import json
import re

from kaname.composer import compose
from kaname.config import load_config
from kaname.standard_requests import PREFIX, StandardRequests, encode
from kaname.state import State
from kaname.storage import GCSStore


def recover(store, categories, digest, *, apply=False):
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("invalid content digest")
    requests = StandardRequests(store)
    record = requests.load(f"{PREFIX}{digest}.json")
    if record["status"] not in {"response", "complete"}:
        raise ValueError("saved response required")

    dropped = set()

    def compose_repaired(candidate, source, enrichment, *args, **kwargs):
        counts = Counter(selection.image_id for selection in enrichment.images)
        dropped.update(image_id for image_id, count in counts.items() if count > 1)
        known = {item["image_id"] for item in kwargs.get("image_candidates", ())}
        if not dropped or counts.keys() - known:
            raise ValueError("expected duplicate selections of known images")
        selections = [
            selection for selection in enrichment.images if selection.image_id not in dropped
        ]
        repaired = enrichment.model_copy(update={"images": selections})
        return compose(candidate, source, repaired, *args, **kwargs)

    receipt = requests.receipt(record, categories, compose_repaired)
    receipt_name = f"state/receipts/{digest}.json"
    stored_receipt = store.read(receipt_name)
    if stored_receipt is not None and json.loads(stored_receipt) != receipt:
        raise ValueError("conflicting receipt")

    row = receipt["row"]
    note = receipt["note"].encode("utf-8")
    stored_note = store.read(row["note_object"])
    if stored_note is not None and stored_note != note:
        raise ValueError("conflicting Note")

    state = State(store)
    indexed = [
        saved for saved in state.rows
        if saved["status"] == "success" and saved["content_sha256"] == digest
    ]
    if len(indexed) > 1 or any(
        str(row.get(key, "")) != value for saved in indexed for key, value in saved.items()
    ):
        raise ValueError("conflicting index")
    complete = record["status"] == "complete"
    if complete and not (stored_receipt and stored_note and indexed):
        raise ValueError("incomplete saved recovery")

    if not complete:
        requests.repair_usage(record, apply=apply)
    if apply and not complete:
        if stored_receipt is None:
            store.write(receipt_name, encode(receipt), "application/json")
        if stored_note is None:
            store.write(row["note_object"], note, "text/markdown; charset=utf-8")
        if not indexed:
            state.append(row)
        requests.complete(record)

    return dict(status="success", content_sha256=digest, run_id=record["run_id"],
                omitted_image_count=len(dropped), applied=apply, already_complete=complete)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("content_sha256")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        app, _ = load_config("config/app.yaml", "config/sources.yaml")
        store = GCSStore(app.storage.bucket)
        try:
            print(json.dumps(recover(store, app.categories, args.content_sha256, apply=args.apply)))
        finally:
            store.close()
    except Exception as exc:
        print(json.dumps(dict(status="failed", error_type=type(exc).__name__)))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
