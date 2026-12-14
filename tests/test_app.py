import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import (
    _build_theme,
    _derive_output_filename,
    _resolve_server_config,
    build_app,
    process_extraction,
)


class TestLayer1App(unittest.TestCase):
    def test_build_app_and_theme(self):
        import gradio as gr

        theme = _build_theme()
        self.assertIsNotNone(theme)
        self.assertNotEqual(theme.to_dict(), gr.themes.Default().to_dict())
        demo = build_app()
        self.assertIsNotNone(demo)

    def test_derive_output_filename_uploaded_file(self):
        self.assertEqual(_derive_output_filename(None, "/tmp/sample2.pdf", True), "sample2.txt")
        self.assertEqual(_derive_output_filename(None, "/tmp/story.txt", True), "story.txt")
        self.assertEqual(_derive_output_filename(None, "/tmp/বৃষ্টির_চিঠি.pdf", True), "বৃষ্টির_চিঠি.txt")

    def test_derive_output_filename_pasted_text(self):
        self.assertEqual(_derive_output_filename(None, "/tmp/sample2.pdf", False), "extracted_text.txt")
        self.assertEqual(_derive_output_filename(None, None, False), "extracted_text.txt")

    def test_process_extraction_uses_uploaded_filename(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "my_bengali_story.txt"
            src.write_text("বাইরে তখন প্রচণ্ড বৃষ্টি পড়ছিল।", encoding="utf-8")

            text, dl_update, metrics_html, page_table, report, audit_hdr, audit_panel = process_extraction(
                str(src),
                "",
                active_tab="file",
            )
            self.assertIn("বৃষ্টি", text)
            self.assertEqual(Path(dl_update["value"]).name, "my_bengali_story.txt")
            self.assertEqual(dl_update["label"], "Download my_bengali_story.txt")
            self.assertTrue(dl_update["interactive"])
            self.assertEqual(len(page_table), 1)
            self.assertIn("Direct Text", metrics_html)
            self.assertIn("Bengali Script", metrics_html)
            self.assertIn("Page Breakdown", audit_hdr)
            self.assertTrue(audit_panel["visible"])
            self.assertTrue(report.strip())

    def test_process_extraction_pasted_text_uses_default_filename(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "ignored_when_paste_tab_active.txt"
            src.write_text("অন্য লেখা।", encoding="utf-8")

            text, dl_update, *_ = process_extraction(
                str(src),
                "আজ আকাশে অনেক মেঘ জমেছে।",
                active_tab="text",
            )
            self.assertIn("মেঘ", text)
            self.assertEqual(Path(dl_update["value"]).name, "extracted_text.txt")
            self.assertEqual(dl_update["label"], "Download extracted_text.txt")

    def test_resolve_server_config(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(_resolve_server_config(), ("127.0.0.1", 7860))
        with patch.dict(os.environ, {"PORT": "8080"}, clear=True):
            self.assertEqual(_resolve_server_config(), ("0.0.0.0", 8080))
        with patch.dict(os.environ, {"REPL_ID": "abc123"}, clear=True):
            self.assertEqual(_resolve_server_config(), ("0.0.0.0", 7860))

    def test_ui_missing_key_error(self):
        import fitz
        import gradio as gr

        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = Path(tmpdir) / "scan.pdf"
            doc = fitz.open()
            doc.new_page(width=300, height=400)
            doc.save(str(pdf_path))
            doc.close()

            with patch.dict(os.environ, {"GEMINI_API_KEY": "YOUR_GEMINI_API_KEY_HERE"}, clear=True):
                with self.assertRaises(gr.Error) as ctx:
                    process_extraction(
                        str(pdf_path),
                        "",
                        active_tab="file",
                    )
                self.assertIn("GEMINI_API_KEY", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
