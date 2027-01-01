"""Check Table 2b counts, template fingerprints and redacted request examples offline."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "historical"
COLUMNS = ("jobs", "primary", "retries", "success", "unresolved")
TOTALS = dict(jobs=32, primary=546822, retries=86, attempts=546908, success=546758, unresolved=64)


def checked(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Template hash mismatch in {path.name}")
    return raw.decode("utf-8")


def verify(folder=ROOT):
    manifest = json.loads((folder / "requests.json").read_bytes())
    rows = manifest["stages"]
    totals = {k: sum(row[k] for row in rows) for k in COLUMNS}
    totals["attempts"] = totals["primary"] + totals["retries"]
    if totals != TOTALS or totals != manifest["totals"]:
        raise ValueError("Inconsistent production totals")
    stages = set()
    for row in rows:
        family, task = row["run"], row["task"]
        stage = family, row["stage"]
        if stage in stages or (family == "original_run_relabeling" and stage[1] != 4):
            raise ValueError("Unexpected or repeated stage")
        stages.add(stage)
        if row["primary"] != row["success"] + row["unresolved"]:
            raise ValueError(f"Unbalanced outcomes for {stage}")
        frames = row["user_templates"]
        if sum(x["count"] for x in frames) != row["primary"]:
            raise ValueError(f"Incomplete request coverage for {stage}")
        root = folder / family
        for frame in frames:
            checked(root / frame["file"], frame["sha256"])
        instructions = checked(root / (task + ".instructions.txt"), row["instructions_sha256"])
        example = json.loads((root / (task + ".example.json")).read_bytes())
        body = example["body"]
        if example["url"] != row["endpoint"] or body["model"] != row["model"]:
            raise ValueError(f"Wrong request configuration for {stage}")
        if example["url"] == "/v1/chat/completions":
            supplied = body["messages"][0]["content"]
            user = body["messages"][1]
            effort = body.get("reasoning_effort")
            if row["effort"] is None and "reasoning_effort" in body:
                raise ValueError("Omitted efforts must stay omitted")
        elif example["url"] == "/v1/responses":
            supplied = body["instructions"]
            user = body["input"][0]
            effort = body["reasoning"]["effort"]
        else:
            raise ValueError("Unknown request endpoint")
        if supplied != instructions or effort != row["effort"]:
            raise ValueError(f"Wrong instruction or reasoning effort for {stage}")
        if user != {"role": "user", "content": "{formatted_user_input}"}:
            raise ValueError("Expected a placeholder in place of all user text")
    if len(stages) != 13:
        raise ValueError("Expected 13 production settings")
    return totals


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
