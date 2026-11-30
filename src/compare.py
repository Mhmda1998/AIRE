import mailbox
from message_content import body_hash
import json
import sys
from pathlib import Path
from collections import defaultdict


def load_archive(filename):
    path = Path(filename)

    if not path.is_file():
        raise FileNotFoundError(filename)

    messages = defaultdict(list)
    missing = []

    box = mailbox.mbox(str(path))

    try:
        for number, message in enumerate(box, 1):
            mid = message.get("Message-ID")
            digest = body_hash(message)

            if mid:
                messages[mid.strip()].append(digest)
            else:
                missing.append({"number": number, "body_sha256": digest})
    finally:
        box.close()

    return messages, missing


def compare(a, b):
    ids_a, missing_a = load_archive(a)
    ids_b, missing_b = load_archive(b)

    only_a = sorted(set(ids_a) - set(ids_b))
    only_b = sorted(set(ids_b) - set(ids_a))
    common = set(ids_a) & set(ids_b)

    same = []
    different = []
    count_mismatches = []

    for mid in sorted(common):
        if set(ids_a[mid]) == set(ids_b[mid]):
            same.append(mid)
        else:
            different.append(mid)

        if len(ids_a[mid]) != len(ids_b[mid]):
            count_mismatches.append({
                "message_id": mid,
                "count_in_a": len(ids_a[mid]),
                "count_in_b": len(ids_b[mid]),
                "difference": len(ids_a[mid]) - len(ids_b[mid])
            })

    from collections import Counter

    missing_hashes_a = Counter(
        item["body_sha256"] for item in missing_a
    )
    missing_hashes_b = Counter(
        item["body_sha256"] for item in missing_b
    )

    missing_body_candidates = []

    for digest in sorted(set(missing_hashes_a) & set(missing_hashes_b)):
        missing_body_candidates.append({
            "body_sha256": digest,
            "count_in_a": missing_hashes_a[digest],
            "count_in_b": missing_hashes_b[digest]
        })

    hashes_a = {}
    hashes_b = {}

    for mid in only_a:
        for digest in ids_a[mid]:
            hashes_a.setdefault(digest, []).append(mid)

    for mid in only_b:
        for digest in ids_b[mid]:
            hashes_b.setdefault(digest, []).append(mid)

    changed_id_candidates = []

    for digest in sorted(set(hashes_a) & set(hashes_b)):
        changed_id_candidates.append({
            "body_sha256": digest,
            "message_ids_in_a": sorted(set(hashes_a[digest])),
            "message_ids_in_b": sorted(set(hashes_b[digest])),
            "review_required": True
        })

    body_counts_a = Counter(
        digest for digests in ids_a.values() for digest in digests
    )
    body_counts_b = Counter(
        digest for digests in ids_b.values() for digest in digests
    )

    body_counts_a.update(item["body_sha256"] for item in missing_a)
    body_counts_b.update(item["body_sha256"] for item in missing_b)

    body_occurrence_mismatches = []

    for digest in sorted(set(body_counts_a) | set(body_counts_b)):
        count_a = body_counts_a[digest]
        count_b = body_counts_b[digest]

        if count_a != count_b:
            body_occurrence_mismatches.append({
                "body_sha256": digest,
                "count_in_a": count_a,
                "count_in_b": count_b,
                "difference": count_a - count_b
            })

    return {
        "archive_a": a,
        "archive_b": b,
        "missing_id_body_match_candidates": missing_body_candidates,
        "same_body_different_id_candidates": changed_id_candidates,
        "only_in_a": only_a,
        "only_in_b": only_b,
        "same_id_same_body": same,
        "same_id_different_body": different,
        "occurrence_count_mismatches": count_mismatches,
        "body_occurrence_mismatches": body_occurrence_mismatches,
        "duplicates_in_a": {
            k: len(v) for k, v in ids_a.items() if len(v) > 1
        },
        "duplicates_in_b": {
            k: len(v) for k, v in ids_b.items() if len(v) > 1
        },
        "missing_ids_in_a": missing_a,
        "missing_ids_in_b": missing_b
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 src/compare.py A.mbox B.mbox")
        sys.exit(1)

    result = compare(sys.argv[1], sys.argv[2])

    output = Path("reports/comparison_report.json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")

    print("AIRE ARCHIVE COMPARISON")
    print("-----------------------")
    print("Only in A:", len(result["only_in_a"]))
    print("Only in B:", len(result["only_in_b"]))
    print("Same ID and body:", len(result["same_id_same_body"]))
    print("Same ID, different body:", len(result["same_id_different_body"]))
    print("Occurrence count mismatches:", len(result["occurrence_count_mismatches"]))
    print("Duplicates in A:", len(result["duplicates_in_a"]))
    print("Duplicates in B:", len(result["duplicates_in_b"]))
    print("Missing IDs in A:", len(result["missing_ids_in_a"]))
    print("Missing IDs in B:", len(result["missing_ids_in_b"]))
    print("Report:", output)
