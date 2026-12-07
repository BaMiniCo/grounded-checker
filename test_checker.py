import unittest

from checker import check


REFERENCE = """Customers may return unused items within 30 days of delivery.
Refunds are issued to the original payment method after inspection.
Return shipping is paid by the customer."""


class CheckerTests(unittest.TestCase):
    def test_supported_claim(self):
        result = check(REFERENCE, "Customers may return unused items within 30 days of delivery.")
        self.assertEqual(result[0]["verdict"], "supported")
        self.assertIn("30 days", result[0]["evidence"])

    def test_numeric_mismatch_is_contradicted(self):
        result = check(REFERENCE, "Customers may return unused items within 14 days of delivery.")
        self.assertEqual(result[0]["verdict"], "contradicted")

    def test_mixed_answer_has_supported_and_unsupported_claims(self):
        answer = "Unused items can be returned within 30 days. Gift wrapping is free."
        result = check(REFERENCE, answer)
        self.assertEqual([item["verdict"] for item in result], ["supported", "unsupported"])

    def test_opposing_policy_terms_are_contradicted(self):
        result = check(REFERENCE, "Return shipping is free.")
        self.assertEqual(result[0]["verdict"], "contradicted")


if __name__ == "__main__":
    unittest.main()
