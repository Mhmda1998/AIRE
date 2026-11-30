import sys
import mailbox
import tempfile
import unittest

from pathlib import Path
from email.message import EmailMessage

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from audit import audit_mbox
from compare import compare
from message_content import body_hash


class AIRETests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def create_archive(self, name, messages):
        path = self.root / name
        box = mailbox.mbox(str(path))

        try:
            for item in messages:
                msg = EmailMessage()
                msg["From"] = "test@example.com"
                msg["To"] = "archive@example.com"
                msg["Subject"] = "AIRE test"

                if item.get("id"):
                    msg["Message-ID"] = item["id"]

                if item.get("html"):
                    msg.set_content(item["body"], subtype="html")
                else:
                    msg.set_content(
                        item["body"],
                        charset="utf-8",
                        cte=item.get("cte", "7bit")
                    )

                if item.get("attachment"):
                    msg.add_attachment(
                        item["attachment"].encode("utf-8"),
                        maintype="text",
                        subtype="plain",
                        filename="test.txt"
                    )

                box.add(msg)
        finally:
            box.close()

        return path

    def test_audit_message_count(self):
        path = self.create_archive("audit.mbox", [
            {"id": "<1@example.com>", "body": "One"},
            {"id": "<2@example.com>", "body": "Two"}
        ])
        result = audit_mbox(path)
        self.assertEqual(result["total_messages"], 2)

    def test_duplicate_message_ids(self):
        path = self.create_archive("duplicates.mbox", [
            {"id": "<1@example.com>", "body": "First"},
            {"id": "<1@example.com>", "body": "Second"}
        ])
        result = audit_mbox(path)
        self.assertEqual(
            result["duplicate_message_ids"]["<1@example.com>"], 2
        )

    def test_missing_message_id(self):
        path = self.create_archive("missing.mbox", [
            {"body": "No identifier"}
        ])
        result = audit_mbox(path)
        self.assertEqual(result["missing_message_ids"], [1])

    def test_only_in_each_archive(self):
        a = self.create_archive("a.mbox", [
            {"id": "<a@example.com>", "body": "A"}
        ])
        b = self.create_archive("b.mbox", [
            {"id": "<b@example.com>", "body": "B"}
        ])
        result = compare(a, b)
        self.assertEqual(result["only_in_a"], ["<a@example.com>"])
        self.assertEqual(result["only_in_b"], ["<b@example.com>"])

    def test_same_id_different_body(self):
        a = self.create_archive("a.mbox", [
            {"id": "<1@example.com>", "body": "Original"}
        ])
        b = self.create_archive("b.mbox", [
            {"id": "<1@example.com>", "body": "Modified"}
        ])
        result = compare(a, b)
        self.assertEqual(
            result["same_id_different_body"], ["<1@example.com>"]
        )

    def test_duplicate_occurrence_mismatch(self):
        a = self.create_archive("a.mbox", [
            {"id": "<1@example.com>", "body": "Same"},
            {"id": "<1@example.com>", "body": "Same"}
        ])
        b = self.create_archive("b.mbox", [
            {"id": "<1@example.com>", "body": "Same"}
        ])
        result = compare(a, b)
        self.assertEqual(len(result["occurrence_count_mismatches"]), 1)
        self.assertEqual(result["same_id_different_body"], [])

    def test_encoding_normalization(self):
        a = self.create_archive("base64.mbox", [
            {
                "id": "<1@example.com>",
                "body": "AIRE encoding test",
                "cte": "base64"
            }
        ])
        b = self.create_archive("quoted.mbox", [
            {
                "id": "<1@example.com>",
                "body": "AIRE encoding test",
                "cte": "quoted-printable"
            }
        ])
        result = compare(a, b)
        self.assertEqual(result["same_id_same_body"], ["<1@example.com>"])

    def test_html_body_extraction(self):
        html = "<html><body><p>AIRE HTML test</p></body></html>"
        a = self.create_archive("html_a.mbox", [
            {"id": "<1@example.com>", "body": html, "html": True}
        ])
        b = self.create_archive("html_b.mbox", [
            {"id": "<1@example.com>", "body": html, "html": True}
        ])
        result = compare(a, b)
        self.assertEqual(result["same_id_same_body"], ["<1@example.com>"])

    def test_attachment_exclusion(self):
        a = self.create_archive("mime_a.mbox", [
            {
                "id": "<1@example.com>",
                "body": "AIRE MIME body",
                "attachment": "Attachment A"
            }
        ])
        b = self.create_archive("mime_b.mbox", [
            {
                "id": "<1@example.com>",
                "body": "AIRE MIME body",
                "attachment": "Attachment B"
            }
        ])
        result = compare(a, b)
        self.assertEqual(result["same_id_same_body"], ["<1@example.com>"])

    def test_audit_compare_hash_consistency(self):
        path = self.create_archive("consistent.mbox", [
            {"id": "<1@example.com>", "body": "Consistency test"}
        ])
        audit_result = audit_mbox(path)

        box = mailbox.mbox(str(path))
        try:
            message = next(iter(box))
            comparison_hash = body_hash(message)
        finally:
            box.close()

        self.assertEqual(
            audit_result["messages"][0]["body_sha256"],
            comparison_hash
        )


    def test_same_body_different_message_ids(self):
        a = self.create_archive("old.mbox", [
            {"id": "<old@example.com>", "body": "Identical message"}
        ])
        b = self.create_archive("new.mbox", [
            {"id": "<new@example.com>", "body": "Identical message"}
        ])

        result = compare(a, b)
        candidates = result["same_body_different_id_candidates"]

        self.assertEqual(len(candidates), 1)
        self.assertEqual(
            candidates[0]["message_ids_in_a"],
            ["<old@example.com>"]
        )
        self.assertEqual(
            candidates[0]["message_ids_in_b"],
            ["<new@example.com>"]
        )
        self.assertTrue(candidates[0]["review_required"])


    def test_body_occurrence_mismatches(self):
        a = self.create_archive("occurrences_a.mbox", [
            {"id": "<one@example.com>", "body": "Repeated content"},
            {"id": "<two@example.com>", "body": "Repeated content"}
        ])
        b = self.create_archive("occurrences_b.mbox", [
            {"id": "<three@example.com>", "body": "Repeated content"}
        ])

        result = compare(a, b)
        mismatches = result["body_occurrence_mismatches"]

        self.assertEqual(len(mismatches), 1)
        self.assertEqual(mismatches[0]["count_in_a"], 2)
        self.assertEqual(mismatches[0]["count_in_b"], 1)
        self.assertEqual(mismatches[0]["difference"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
