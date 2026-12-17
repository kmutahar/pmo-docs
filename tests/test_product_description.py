"""Tests for the product-description generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_product_description"""
import unittest

from tests.helpers import AcmeCase, fill_prose, set_draft_lang, tool


class TestProductDescription(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "product-description", "--entry", "GL-001", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Product description GL-001.md"
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("# Product description - Launch portal beta", text)
        self.assertIn("Deliverable `GL-001` (Launch portal beta): output Beta site; objectives `O-001`.", text)
        self.assertIn("- `T-001` Set up staging server", text)
        self.assertIn("- `T-002` Design login page", text)
        self.assertIn("- `REQ-001` Users can log in", text)
        self.assertIn("- `GL-001` Ten users sign in", text)
        self.assertIn("- `TST-002` Login with valid credentials", text)
        self.assertIn("| Alice Example | not set | Sam Example |", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "product-description", "--entry", "GL-001", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`GL-001`", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
