import unittest
from pathlib import Path

from checker import check


REFERENCE = """Customers may return unused items within 30 days of delivery.
Refunds are issued to the original payment method after inspection.
Return shipping is paid by the customer."""
EXAMPLES = Path(__file__).parent / "examples"


def example(name: str) -> str:
    return (EXAMPLES / name).read_text()


class CheckerTests(unittest.TestCase):
    def test_supported_claim(self):
        result = check(REFERENCE, "Customers may return unused items within 30 days of delivery.")
        self.assertEqual(result[0]["verdict"], "supported")
        self.assertIn("30 days", result[0]["evidence"])

    def test_less_detailed_true_claim_is_supported(self):
        result = check(REFERENCE, "Customers may return unused items.")
        self.assertEqual(result[0]["verdict"], "supported")

    def test_unrelated_number_is_not_a_contradiction(self):
        result = check(REFERENCE, "Orders ship within 2 days.")
        self.assertEqual(result[0]["verdict"], "unsupported")

    def test_negated_used_items_agrees_with_unused_policy(self):
        result = check(REFERENCE, "Customers cannot return used items.")
        self.assertEqual(result[0]["verdict"], "supported")

    def test_numeric_mismatch_is_contradicted(self):
        result = check(REFERENCE, "Customers may return unused items within 14 days of delivery.")
        self.assertEqual(result[0]["verdict"], "contradicted")

    def test_mixed_answer_has_supported_and_unsupported_claims(self):
        result = check(example("reference.txt"), example("partial.txt"))
        self.assertEqual([item["verdict"] for item in result], ["supported", "unsupported"])

    def test_example_files_have_expected_verdicts(self):
        supported = check(example("reference.txt"), example("supported.txt"))
        unsupported = check(example("reference.txt"), example("unsupported.txt"))
        contradicted = check(example("reference.txt"), example("contradicted.txt"))
        self.assertEqual([item["verdict"] for item in supported], ["supported", "supported"])
        self.assertEqual([item["verdict"] for item in unsupported], ["unsupported"])
        self.assertEqual([item["verdict"] for item in contradicted], ["contradicted", "contradicted"])

    def test_opposing_policy_terms_are_contradicted(self):
        result = check(REFERENCE, "Return shipping is free.")
        self.assertEqual(result[0]["verdict"], "contradicted")


if __name__ == "__main__":
    unittest.main()
