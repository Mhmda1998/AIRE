import mailbox
import json
import hashlib
import sys
from collections import Counter
from pathlib import Path
from message_content import body_hash as content_body_hash


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def audit_mbox(file_path):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(file_path)

    messages = []
    missing_ids = []
    raw_hashes = []
    body_hashes = []
    message_ids = []

    box = mailbox.mbox(str(path))

    try:
        for index, message in enumerate(box, 1):
            message_id = message.get("Message-ID")
            raw_hash = sha256(message.as_bytes())
            body_hash = content_body_hash(message)

            raw_hashes.append(raw_hash)
            body_hashes.append(body_hash)

            if message_id:
                message_ids.append(message_id.strip())
            else:
                missing_ids.append(index)

            messages.append({
                "number": index,
                "message_id": message_id,
                "raw_sha256": raw_hash,
                "body_sha256": body_hash
            })
    finally:
        box.close()

    counts = Counter(message_ids)

    return {
        "file": path.name,
        "total_messages": len(messages),
        "missing_message_ids": missing_ids,
        "duplicate_message_ids": {
            key: count
            for key, count in counts.items()
            if count > 1
        },
        "duplicate_raw_content_count": (
            len(raw_hashes) - len(set(raw_hashes))
        ),
        "duplicate_body_count": (
            len(body_hashes) - len(set(body_hashes))
        ),
        "messages": messages
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 src/audit.py ARCHIVE.mbox")
        sys.exit(1)

    result = audit_mbox(sys.argv[1])

    output = Path("reports/audit_report.json")
    output.parent.mkdir(exist_ok=True)

    output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("AIRE ARCHIVE AUDIT")
    print("------------------")
    print("Total messages:", result["total_messages"])
    print("Missing IDs:", len(result["missing_message_ids"]))
    print("Duplicate IDs:", len(result["duplicate_message_ids"]))
    print("Duplicate raw content:", result["duplicate_raw_content_count"])
    print("Duplicate bodies:", result["duplicate_body_count"])
    print("Report:", output)
