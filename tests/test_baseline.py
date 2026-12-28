import tempfile
import unittest
from pathlib import Path

from child_privacy import detect_text, review_text, redact_image


class TextTests(unittest.TestCase):
    def test_explicit_child_blocks_are_masked_and_adult_block_is_not_classified(self):
        source = Path("examples/synthetic_record.txt").read_text(encoding="utf-8")
        draft, spans = review_text(source)
        self.assertEqual(len(spans), 7)
        for span in spans:
            self.assertNotIn(source[span.start:span.end], draft)
        self.assertIn("Pessoa Fictícia Beta", draft)
        self.assertEqual(draft.count("[REDACTED]"), 7)

    def test_no_age_inference_from_name(self):
        self.assertEqual(detect_text("Nome: Pessoa Exemplo"), [])

    def test_unknown_section_releases_context(self):
        content = "[CHILD]\nName: Test Alpha\n[OTHER]\nName: Test Beta"
        draft, spans = review_text(content)
        self.assertEqual(len(spans), 1)
        self.assertNotIn("Test Alpha", draft)
        self.assertIn("Test Beta", draft)

    def test_crlf_and_unicode_character_offsets(self):
        content = "[CRIANÇA]\r\nNome: Estudante Única\r\nEscola: Exemplo\r\n"
        spans = detect_text(content)
        self.assertEqual([content[x.start:x.end] for x in spans], ["Estudante Única", "Exemplo"])

    def test_blank_value_and_unstructured_content(self):
        self.assertEqual(detect_text("[CHILD]\nName:    \nA freeform note"), [])


class ImageTests(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Image optional dependencies not installed")
        self.Image = Image

    def test_fresh_opaque_mask_and_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "synthetic.png"
            dst = Path(directory) / "review.png"
            self.Image.new("RGB", (12, 12), "white").save(src)
            self.assertEqual(redact_image(src, dst, [[2, 2, 3, 4]], "confirmed"), 1)
            with self.Image.open(dst) as result:
                self.assertEqual(result.getpixel((2, 2)), (0, 0, 0))
                self.assertEqual(result.getpixel((4, 5)), (0, 0, 0))
                self.assertEqual(result.getpixel((5, 5)), (255, 255, 255))

    def test_fail_if_no_confirmed_context_or_invalid_geometry(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "synthetic.png"
            dst = Path(directory) / "review.png"
            self.Image.new("RGB", (10, 10), "white").save(src)
            with self.assertRaises(ValueError):
                redact_image(src, dst, [[1,1,2,2]], "unknown")
            with self.assertRaises(ValueError):
                redact_image(src, dst, [[8,8,4,4]], "confirmed")
            self.assertFalse(dst.exists())


if __name__ == "__main__":
    unittest.main()
