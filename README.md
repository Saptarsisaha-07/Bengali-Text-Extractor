# Bengali Document & Text Extractor (Layer 1)

Standalone Bengali text extraction and normalization tool with a Gradio web studio and CLI.

- **Digital Unicode PDFs:** Extracted instantly and free offline using **PyMuPDF**.
- **Scanned or broken-font Bengali PDFs (e.g., Bijoy/SutonnyMJ):** Batched into compressed multi-page PDF chunks and sent directly to **Gemini Flash / Vision** (`gemini-3.5-flash-lite`) with pooled HTTP connections and automatic `429` cooldown retries.
- **Clean prose restoration:** Unwraps PDF line breaks, stitches sentences split across page boundaries onto single continuous lines, strips running headers/footers & standalone page numbers, aligns punctuation from intact text layers when available, and detects a spoken title/author intro.
- **`.txt` files & pasted text:** UTF-8 / UTF-16 decoding and Unicode NFC normalization.

---

## UI Preview

![Bengali Text Extractor UI](docs/ui-preview.png)

> Want to try the layout without starting the Python backend? Open [docs/ui-preview.html](docs/ui-preview.html) directly in any browser for a standalone interactive HTML example of the studio UI.

---

## Project Structure

```text
Layer1 Experiment/
├── app.py                        # Gradio Web Studio (http://127.0.0.1:7860)
├── cli.py                        # Command-line extractor entrypoint
├── docs/
│   ├── ui-preview.html           # Standalone interactive HTML example of the UI
│   └── ui-preview.png            # UI screenshot displayed above
├── .env.example                  # Gemini API key placeholder
├── .env                          # Local API key (git-ignored)
├── extractor/
│   ├── __init__.py               # Public package exports
│   ├── config.py                 # .env loader & placeholder-aware configuration
│   ├── pipeline.py               # Per-page PyMuPDF direct + batched Gemini Vision
│   ├── pdf/
│   │   └── direct_extract.py     # PyMuPDF text extraction & compressed batch slicing
│   ├── engines/
│   │   ├── base.py               # Pooled HTTP client & smart 429 cooldown retries
│   │   └── gemini_vision.py      # Gemini Flash / Vision (batch JSON + bisection fallback)
│   └── text/
│       ├── validator.py          # Bengali Unicode ratio + common-word validation
│       ├── bengali_common_words.py
│       ├── postprocess.py        # Unicode NFC, Bengali fixes & cross-page stitching
│       ├── punct_guide.py        # Damaged-layer punctuation alignment
│       └── header_footer.py      # Running header/footer & page-number stripping
├── tests/                        # Unit & UI tests
├── requirements.txt
└── .gitignore
```

---

## Setup

### 1. Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Gemini API Key (`.env`)
Digital Unicode PDFs work immediately offline with **no API key** (PyMuPDF).

For scanned or broken-font PDFs, copy `.env.example` to `.env` and add your Google AI Studio free-tier key:
```dotenv
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
GEMINI_MODEL=gemini-3.5-flash-lite
```

---

## Usage

### Web Studio (Gradio)
```bash
python app.py
```
Open **http://127.0.0.1:7860** in your browser. Upload a `.pdf` or `.txt` file (or paste Bengali text), click **Extract & Normalize Text**, inspect the per-page breakdown and audit log, and download the cleaned `.txt` output.

### Command Line (`cli.py`)
```bash
# Digital Unicode PDF (PyMuPDF) or scanned PDF (batched Gemini Vision)
python cli.py document.pdf -o extracted.txt

# Force Gemini Vision on every page
python cli.py scanned.pdf -o extracted.txt --force-ocr

# Normalize a .txt file or raw text
python cli.py --txt story.txt -o extracted.txt
python cli.py --text "বাইরে তখন প্রচণ্ড বৃষ্টি পড়ছিল।" -o extracted.txt
```

---

## Running Tests

```bash
python -m unittest discover -s tests -t .
```
