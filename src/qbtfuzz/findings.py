import hashlib
import json
from pathlib import Path


def has_dup_content_length(request: bytes) -> bool:
    head = request.partition(b"\r\n\r\n")[0]
    values = set()
    for line in head.split(b"\r\n")[1:]:
        name, sep, value = line.partition(b":")
        if sep and name.strip().lower() == b"content-length":
            values.add(value.strip())
    return len(values) > 1


def categorize(request: bytes) -> str:
    if has_dup_content_length(request):
        return "dup_content_length"
    return "other"


def save_finding(output: str, request: bytes, category: str, real, expected) -> str:
    fid = hashlib.sha256(request).hexdigest()[:12]
    folder = Path(output) / category
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{fid}.bin"
    if not path.exists():
        path.write_bytes(request)
        with open(folder / "index.jsonl", "a") as f:
            f.write(json.dumps({"id": fid, "real": str(real), "oracle": expected.name}) + "\n")
    return fid