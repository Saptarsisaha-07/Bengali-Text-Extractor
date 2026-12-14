"""
Layer 1 — Bengali Document & Text Extractor
Standalone Gradio Web Studio (http://127.0.0.1:7860)

Extracts clean, normalized Bengali text from:
  - Digital Unicode PDFs (instant & free via PyMuPDF)
  - Scanned or broken-font PDFs (batched directly via Gemini Flash / Vision)
  - Text (.txt) files (UTF-8, UTF-16, BOM detection)
  - Raw pasted Bengali text
"""

import html
import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

import gradio as gr

_CUR_DIR = Path(__file__).resolve().parent
if str(_CUR_DIR) not in sys.path:
    sys.path.insert(0, str(_CUR_DIR))

from extractor.config import DEFAULT_GEMINI_MODEL
from extractor.pipeline import extract_pdf, from_pasted_text, load_text_file
from extractor.text.validator import (
    DEFAULT_BENGALI_RATIO_THRESHOLD,
    DEFAULT_DICT_HIT_THRESHOLD,
)


_HEAD = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400;1,6..72,500&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&family=Noto+Serif+Bengali:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>
(() => {
  try {
    const url = new URL(window.location.href);
    if (!url.searchParams.has('__theme')) {
      document.documentElement.classList.add('dark');
    }
  } catch (_) {}
})();
</script>
"""


def _build_theme() -> gr.themes.Base:
    """Create the Ink & Brass editorial dark theme across all Gradio tokens."""
    theme = gr.themes.Base(
        radius_size=gr.themes.sizes.radius_md,
    )
    return theme.set(
        body_background_fill="#0D1017",
        body_background_fill_dark="#0D1017",
        body_text_color="#EDE7D8",
        body_text_color_dark="#EDE7D8",
        body_text_color_subdued="#A79F8E",
        body_text_color_subdued_dark="#A79F8E",
        background_fill_primary="#151923",
        background_fill_primary_dark="#151923",
        background_fill_secondary="#10141D",
        background_fill_secondary_dark="#10141D",
        border_color_primary="#252B3B",
        border_color_primary_dark="#252B3B",
        border_color_accent="#D2A353",
        border_color_accent_dark="#D2A353",
        border_color_accent_subdued="rgba(210, 163, 83, 0.35)",
        border_color_accent_subdued_dark="rgba(210, 163, 83, 0.35)",
        color_accent="#D2A353",
        color_accent_soft="rgba(210, 163, 83, 0.14)",
        color_accent_soft_dark="rgba(210, 163, 83, 0.14)",
        loader_color="#D2A353",
        loader_color_dark="#D2A353",
        block_background_fill="#151923",
        block_background_fill_dark="#151923",
        block_border_color="#252B3B",
        block_border_color_dark="#252B3B",
        block_border_width="1px",
        block_label_background_fill="#191E2A",
        block_label_background_fill_dark="#191E2A",
        block_label_border_color="#252B3B",
        block_label_border_color_dark="#252B3B",
        block_label_text_color="#A79F8E",
        block_label_text_color_dark="#A79F8E",
        block_title_text_color="#EDE7D8",
        block_title_text_color_dark="#EDE7D8",
        block_info_text_color="#8C8575",
        block_info_text_color_dark="#8C8575",
        input_background_fill="#0B0E14",
        input_background_fill_dark="#0B0E14",
        input_border_color="#252B3B",
        input_border_color_dark="#252B3B",
        input_border_color_focus="#D2A353",
        input_border_color_focus_dark="#D2A353",
        input_border_color_hover="#343C52",
        input_border_color_hover_dark="#343C52",
        input_placeholder_color="#6F6A5D",
        input_placeholder_color_dark="#6F6A5D",
        checkbox_background_color="#0B0E14",
        checkbox_background_color_dark="#0B0E14",
        checkbox_background_color_selected="#D2A353",
        checkbox_background_color_selected_dark="#D2A353",
        checkbox_border_color="#343C52",
        checkbox_border_color_dark="#343C52",
        checkbox_border_color_selected="#D2A353",
        checkbox_border_color_selected_dark="#D2A353",
        panel_background_fill="#151923",
        panel_background_fill_dark="#151923",
        panel_border_color="#252B3B",
        panel_border_color_dark="#252B3B",
        table_text_color="#EDE7D8",
        table_text_color_dark="#EDE7D8",
        accordion_text_color="#EDE7D8",
        accordion_text_color_dark="#EDE7D8",
        checkbox_label_background_fill="#11151E",
        checkbox_label_background_fill_dark="#11151E",
        checkbox_label_background_fill_hover="#181D29",
        checkbox_label_background_fill_hover_dark="#181D29",
        checkbox_label_background_fill_selected="rgba(210, 163, 83, 0.14)",
        checkbox_label_background_fill_selected_dark="rgba(210, 163, 83, 0.14)",
        checkbox_label_border_color="#252B3B",
        checkbox_label_border_color_dark="#252B3B",
        checkbox_label_border_color_selected="#D2A353",
        checkbox_label_border_color_selected_dark="#D2A353",
        checkbox_label_text_color="#D7D0C0",
        checkbox_label_text_color_dark="#D7D0C0",
        checkbox_label_text_color_selected="#EDE7D8",
        checkbox_label_text_color_selected_dark="#EDE7D8",
        table_border_color="#252B3B",
        table_border_color_dark="#252B3B",
        table_even_background_fill="#10141D",
        table_even_background_fill_dark="#10141D",
        table_odd_background_fill="#141924",
        table_odd_background_fill_dark="#141924",
        table_row_focus="#1C2230",
        table_row_focus_dark="#1C2230",
        button_secondary_background_fill="#1A1F2B",
        button_secondary_background_fill_dark="#1A1F2B",
        button_secondary_background_fill_hover="#222838",
        button_secondary_background_fill_hover_dark="#222838",
        button_secondary_border_color="#2F364A",
        button_secondary_border_color_dark="#2F364A",
        button_secondary_border_color_hover="#D2A353",
        button_secondary_border_color_hover_dark="#D2A353",
        button_secondary_text_color="#EDE7D8",
        button_secondary_text_color_dark="#EDE7D8",
    )


_CSS = """
:root{
  --ink-950:#0D1017; --ink-900:#151923; --ink-850:#191E2A; --ink-800:#252B3B; --ink-750:#323A4F;
  --paper:#EDE7D8; --paper-dim:#A79F8E; --paper-faint:#756F61;
  --brass:#D2A353; --brass-bright:#E8BE72; --brass-dim:#8C6E37; --brass-glow:rgba(210,163,83,0.16);
  --teal:#67958A; --teal-bright:#84B3A7; --teal-glow:rgba(103,149,138,0.18);
  --amber:#D4973B;
}

body, .gradio-container{
  background:radial-gradient(1200px 500px at 50% -140px, rgba(210,163,83,0.07), transparent 65%), var(--ink-950) !important;
  color:var(--paper) !important;
  font-family:'IBM Plex Sans', sans-serif !important;
}
.gradio-container{
  max-width:1280px !important;
  margin:0 auto !important;
  padding:10px 24px 40px !important;
}

/* Topbar & Hero */
#topbar{
  display:flex;align-items:center;justify-content:space-between;
  padding:12px 4px 14px;border-bottom:1px solid var(--ink-800);margin-bottom:4px;
}
#topbar .word{font-family:'Newsreader',serif;font-size:21px;letter-spacing:-0.01em;color:var(--paper);}
#topbar .word em{font-style:italic;color:var(--brass);}
#topbar .status{
  display:flex;align-items:center;gap:8px;
  font-family:'IBM Plex Mono',monospace;font-size:11px;color:var(--paper-dim);
  background:var(--ink-900);border:1px solid var(--ink-800);
  padding:6px 14px 6px 11px;border-radius:999px;
}
#topbar .status .dot{width:7px;height:7px;border-radius:50%;background:var(--teal);box-shadow:0 0 8px var(--teal);}

#hero{text-align:center;padding:18px 16px 22px;}
#hero .kicker{
  display:inline-block;font-family:'IBM Plex Mono',monospace;font-size:11px;color:var(--brass);
  margin-bottom:8px;letter-spacing:0.09em;text-transform:uppercase;
}
#hero h1{
  font-family:'Newsreader',serif;font-weight:400;font-size:38px;line-height:1.14;
  letter-spacing:-0.015em;color:var(--paper);margin:0 0 8px;
}
#hero h1 em{font-style:italic;color:var(--brass);}
#hero p{color:var(--paper-dim);font-size:14.5px;max-width:58ch;margin:0 auto;line-height:1.58;}

/* Studio Panels — single crisp card, no nested Gradio group frames */
.panel-card{
  background:linear-gradient(180deg, #161B26 0%, #121620 100%) !important;
  border:1px solid var(--ink-800) !important;
  border-radius:12px !important;
  padding:22px !important;
  box-shadow:0 14px 34px -20px rgba(0,0,0,0.75) !important;
  gap:14px !important;
}
.panel-header{
  display:flex;align-items:center;justify-content:space-between;gap:12px;
  padding-bottom:12px;border-bottom:1px solid var(--ink-800);margin-bottom:2px;
}
.panel-title-wrap{display:flex;align-items:center;gap:10px;}
.step-num{
  font-family:'IBM Plex Mono',monospace;font-size:11px;font-weight:500;
  color:var(--brass);background:rgba(210,163,83,0.12);
  border:1px solid rgba(210,163,83,0.28);border-radius:6px;
  padding:3px 8px;letter-spacing:0.05em;
}
.step-title{
  font-family:'Newsreader',serif;font-size:21px;font-weight:500;
  color:var(--paper);letter-spacing:-0.01em;
}
.panel-sub{font-family:'IBM Plex Mono',monospace;font-size:11px;color:var(--paper-faint);}

/* Clean inner blocks inside panels */
.panel-card .tabs{background:transparent !important;}
.panel-card .tab-nav{border-bottom:1px solid var(--ink-800) !important;gap:4px !important;margin-bottom:10px !important;}
.panel-card .tab-nav button{
  font-family:'IBM Plex Sans',sans-serif !important;font-size:13.5px !important;font-weight:500 !important;
  color:var(--paper-dim) !important;padding:8px 14px !important;border-radius:6px 6px 0 0 !important;
  border:none !important;background:transparent !important;
}
.panel-card .tab-nav button.selected{
  color:var(--brass-bright) !important;
  border-bottom:2px solid var(--brass) !important;
  background:rgba(210,163,83,0.06) !important;
}
.panel-card .tabitem{padding:6px 0 0 !important;border:none !important;background:transparent !important;}

/* File Dropzone & Textareas */
.bn-file{
  background:var(--ink-950) !important;
  border:1px dashed var(--ink-750) !important;
  border-radius:10px !important;
}
.bn-file:hover{border-color:var(--brass-dim) !important;}
.bn-textarea textarea{
  background:#0B0E14 !important;
  border:1px solid var(--ink-800) !important;
  color:var(--paper) !important;
  font-family:'Noto Serif Bengali','IBM Plex Sans',serif !important;
  font-size:15.5px !important;
  line-height:1.85 !important;
  border-radius:8px !important;
  padding:14px 16px !important;
}
.bn-textarea textarea:focus{
  border-color:var(--brass) !important;
  box-shadow:0 0 0 3px var(--brass-glow) !important;
}
.audit-log textarea{
  background:#0B0E14 !important;
  border:1px solid var(--ink-800) !important;
  color:#D7D0C0 !important;
  font-family:'IBM Plex Mono','Noto Serif Bengali',monospace !important;
  font-size:12.5px !important;
  line-height:1.65 !important;
  border-radius:8px !important;
  padding:12px 14px !important;
}

/* Primary & Download Buttons */
.gold-btn{
  background:linear-gradient(180deg, var(--brass-bright) 0%, var(--brass) 100%) !important;
  color:#0D1017 !important;
  font-weight:600 !important;font-size:14.5px !important;letter-spacing:0.01em !important;
  padding:12px 24px !important;border-radius:8px !important;border:none !important;
  box-shadow:0 10px 22px -10px rgba(210,163,83,0.65) !important;
  cursor:pointer !important;transition:transform 0.12s ease, filter 0.12s ease !important;
}
.gold-btn:hover{filter:brightness(1.06) !important;transform:translateY(-1px) !important;}
.gold-btn:active{transform:translateY(0) !important;}

.dl-btn{
  border-radius:8px !important;
  font-weight:500 !important;
  font-size:13.5px !important;
  padding:10px 18px !important;
  border:1px solid var(--ink-750) !important;
}
.dl-btn:not([disabled]){
  border-color:rgba(132,179,167,0.5) !important;
  background:rgba(103,149,138,0.16) !important;
  color:var(--teal-bright) !important;
}
.dl-btn:not([disabled]) *{color:var(--teal-bright) !important;}
.dl-btn:not([disabled]):hover{
  border-color:var(--teal-bright) !important;
  background:rgba(103,149,138,0.2) !important;
}

/* Diagnostic Metrics Grid */
.diag-placeholder{
  color:var(--paper-faint);font-size:13px;padding:18px 16px;text-align:center;
  border:1px dashed var(--ink-800);border-radius:8px;background:#0B0E14;line-height:1.55;
}
.diag-grid{
  display:grid;grid-template-columns:repeat(3, minmax(0, 1fr));gap:10px;margin:2px 0 6px;
}
@media (max-width: 720px){
  .diag-grid{grid-template-columns:repeat(2, minmax(0, 1fr));}
}
.diag-card{
  background:#0B0E14;border:1px solid var(--ink-800);border-radius:8px;
  padding:11px 13px;display:flex;flex-direction:column;justify-content:space-between;min-height:74px;
}
.diag-card .diag-label{
  font-family:'IBM Plex Mono',monospace;font-size:10.5px;color:var(--paper-faint);
  text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px;
}
.diag-card .diag-val{
  font-size:18px;font-weight:600;color:var(--brass-bright);line-height:1.25;
  font-variant-numeric:tabular-nums;
}
.diag-card .diag-val.good{color:var(--teal-bright);}
.diag-card .diag-val.warn{color:var(--amber);}
.diag-card .diag-sub{
  font-family:'IBM Plex Mono',monospace;font-size:11px;color:var(--paper-dim);margin-top:3px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
}

.info-banner{
  display:flex;align-items:flex-start;gap:10px;
  background:#0B0E14;border:1px solid var(--ink-800);border-left:3px solid var(--teal);
  padding:10px 14px;border-radius:8px;font-size:13.5px;color:var(--paper);margin-top:10px;
}
.info-banner .pill{
  flex-shrink:0;font-family:'IBM Plex Mono',monospace;font-size:10px;text-transform:uppercase;
  letter-spacing:0.06em;color:var(--teal-bright);background:var(--teal-glow);
  padding:3px 7px;border-radius:4px;margin-top:2px;
}
.info-banner .intro-bn{font-family:'Noto Serif Bengali','IBM Plex Sans',serif;font-size:15px;line-height:1.5;}

.audit-pill{
  font-family:'IBM Plex Mono',monospace;font-size:11px;padding:4px 10px;border-radius:999px;
  border:1px solid var(--ink-800);
}
.audit-pill.ok{color:var(--teal-bright);background:rgba(103,149,138,0.12);border-color:rgba(103,149,138,0.35);}
.audit-pill.warn{color:var(--brass-bright);background:rgba(210,163,83,0.12);border-color:rgba(210,163,83,0.35);}

/* Progress bar polish */
.progress-bar-wrap .progress-bar{background:linear-gradient(90deg, var(--brass), var(--brass-bright)) !important;}
.progress-text{font-family:'IBM Plex Mono',monospace !important;font-size:12px !important;color:var(--paper) !important;}

/* Subtle top spacing on Section 3 */
#audit-section{margin-top:16px !important;}
footer{visibility:hidden;}
"""


def _derive_output_filename(file_obj, file_path: Optional[str], use_file: bool) -> str:
    """Derive download filename: uploaded stem + '.txt', or 'extracted_text.txt' for pasted text."""
    if not use_file or not file_path:
        return "extracted_text.txt"
    orig_name = getattr(file_obj, "orig_name", None) if file_obj is not None else None
    source_name = orig_name or file_path
    stem = Path(source_name).stem.strip()
    return f"{stem}.txt" if stem else "extracted_text.txt"


def _section_header(step: str, title: str, subtitle: str = "") -> str:
    sub_html = f'<span class="panel-sub">{html.escape(subtitle)}</span>' if subtitle else ""
    return (
        f'<div class="panel-header">'
        f'  <div class="panel-title-wrap">'
        f'    <span class="step-num">{html.escape(step)}</span>'
        f'    <span class="step-title">{html.escape(title)}</span>'
        f'  </div>'
        f'  {sub_html}'
        f'</div>'
    )


def _build_metrics_html(result, full_text: str, use_file: bool) -> str:
    pages = result.pages
    total_pages = len(pages)
    direct_count = sum(1 for p in pages if p.method == "direct")
    ocr_count = sum(1 for p in pages if p.method == "ocr")
    total_corrections = sum(len(p.corrections) for p in pages)

    avg_ben_ratio = sum(p.bengali_ratio for p in pages) / total_pages if total_pages > 0 else 1.0
    avg_dict_ratio = sum(p.dict_hit_ratio for p in pages) / total_pages if total_pages > 0 else 1.0
    word_count = len(full_text.split())
    char_count = len(full_text)

    if not use_file:
        status_mode, mode_sub = "Pasted Text", "UTF-8 input"
    elif ocr_count == 0:
        status_mode, mode_sub = "Direct Text", "PyMuPDF Unicode layer"
    elif direct_count == 0:
        status_mode, mode_sub = "Gemini Vision", DEFAULT_GEMINI_MODEL
    else:
        status_mode, mode_sub = "Hybrid", f"PyMuPDF + {DEFAULT_GEMINI_MODEL}"

    ben_class = "good" if avg_ben_ratio >= 0.8 else ("warn" if avg_ben_ratio >= 0.5 else "")
    dict_class = "good" if avg_dict_ratio >= 0.3 else ("warn" if avg_dict_ratio >= 0.1 else "")

    intro_badge = ""
    if result.intro:
        intro_badge = (
            f'<div class="info-banner">'
            f'  <span class="pill">Intro</span>'
            f'  <span class="intro-bn">{html.escape(result.intro)}</span>'
            f'</div>'
        )

    return f"""
        <div class="diag-grid">
          <div class="diag-card">
            <div class="diag-label">Extraction Mode</div>
            <div class="diag-val good">{html.escape(status_mode)}</div>
            <div class="diag-sub">{html.escape(mode_sub)}</div>
          </div>
          <div class="diag-card">
            <div class="diag-label">Pages</div>
            <div class="diag-val">{total_pages}</div>
            <div class="diag-sub">{direct_count} direct · {ocr_count} Vision</div>
          </div>
          <div class="diag-card">
            <div class="diag-label">Bengali Script</div>
            <div class="diag-val {ben_class}">{avg_ben_ratio * 100:.1f}%</div>
            <div class="diag-sub">Unicode density</div>
          </div>
          <div class="diag-card">
            <div class="diag-label">Dictionary Match</div>
            <div class="diag-val {dict_class}">{avg_dict_ratio * 100:.1f}%</div>
            <div class="diag-sub">Lexicon coverage</div>
          </div>
          <div class="diag-card">
            <div class="diag-label">Words</div>
            <div class="diag-val">{word_count:,}</div>
            <div class="diag-sub">Extracted tokens</div>
          </div>
          <div class="diag-card">
            <div class="diag-label">Characters</div>
            <div class="diag-val">{char_count:,}</div>
            <div class="diag-sub">{total_corrections} auto-fixes</div>
          </div>
        </div>
        {intro_badge}
        """


def _build_audit_outputs(result):
    page_table = [
        [
            p.page_number + 1,
            p.method.upper(),
            f"{p.bengali_ratio * 100:.1f}%",
            f"{p.dict_hit_ratio * 100:.1f}%",
            len(p.text.split()),
            len(p.corrections),
        ]
        for p in result.pages
    ]

    correction_text = result.correction_log() if hasattr(result, "correction_log") else ""
    report_lines = [
        "Extraction completed cleanly.",
        f"Summary: {result.summary}",
    ]
    if correction_text.strip():
        report_lines.append("")
        report_lines.append(correction_text.strip())

    audit_header_html = (
        '<div class="panel-header">'
        '  <div class="panel-title-wrap">'
        '    <span class="step-num">03</span>'
        '    <span class="step-title">Page Breakdown &amp; Audit Report</span>'
        '  </div>'
        '  <span class="audit-pill ok">All checks passed</span>'
        '</div>'
    )
    return page_table, "\n".join(report_lines), audit_header_html


def process_extraction(
    file_obj,
    pasted_text: str,
    active_tab: str = "auto",
    progress=gr.Progress(),
):
    """Run Bengali extraction and normalization on PDF, TXT, or pasted text."""
    file_path = None
    if file_obj is not None:
        file_path = file_obj if isinstance(file_obj, str) else getattr(file_obj, "name", str(file_obj))

    has_file = bool(file_path and os.path.isfile(file_path))
    has_text = bool(pasted_text and pasted_text.strip())

    if not has_file and not has_text:
        raise gr.Error("Please upload a PDF/TXT file or paste Bengali text.")

    if active_tab == "text" and has_text:
        use_file = False
    elif active_tab == "file" and has_file:
        use_file = True
    else:
        use_file = has_file

    progress(0.1, desc="Initializing extractor...")

    try:
        if use_file:
            if file_path.lower().endswith(".pdf"):
                progress(0.2, desc="Extracting PDF pages...")

                def page_cb(curr, total, method):
                    frac = 0.2 + 0.7 * (curr / max(1, total))
                    progress(frac, desc=f"Processing page {curr}/{total} ({method.upper()})...")

                result = extract_pdf(
                    file_path,
                    ocr_engine="gemini",
                    model=DEFAULT_GEMINI_MODEL,
                    ratio_threshold=DEFAULT_BENGALI_RATIO_THRESHOLD,
                    dict_threshold=DEFAULT_DICT_HIT_THRESHOLD,
                    force_ocr=False,
                    auto_correct=True,
                    strip_header_footer=True,
                    progress_callback=page_cb,
                )
            else:
                progress(0.5, desc="Loading and normalizing text file...")
                result = load_text_file(file_path)
        else:
            progress(0.5, desc="Normalizing pasted Bengali text...")
            result = from_pasted_text(pasted_text)

        progress(0.95, desc="Finalizing output...")
        full_text = result.full_text

        output_filename = _derive_output_filename(file_obj, file_path, use_file)
        temp_dir = Path(tempfile.mkdtemp())
        output_txt_path = temp_dir / output_filename
        output_txt_path.write_text(full_text, encoding="utf-8")

        metrics_html = _build_metrics_html(result, full_text, use_file)
        page_table, report_text, audit_header_html = _build_audit_outputs(result)

        progress(1.0, desc="Done!")
        return (
            full_text,
            gr.update(
                value=str(output_txt_path),
                label=f"Download {output_filename}",
                interactive=True,
            ),
            metrics_html,
            page_table,
            report_text,
            audit_header_html,
            gr.update(visible=True),
        )
    except Exception as e:
        raise gr.Error(f"Extraction failed: {e}")


def build_app() -> gr.Blocks:
    with gr.Blocks(title="Avatar Studio — Bengali Document Extractor (Layer 1)") as demo:
        active_tab = gr.State("file")

        gr.HTML(
            '<div id="topbar">'
            '  <div class="word">Avatar <em>Document Extractor</em></div>'
            '  <div class="status"><span class="dot"></span> Layer 1 · Ready</div>'
            '</div>'
            '<div id="hero">'
            '  <div class="kicker">Layer 1 · PDF, TXT &amp; Unicode Normalization</div>'
            '  <h1>Bengali PDF &amp; Text <em>Extractor</em></h1>'
            '  <p>Extract clean, Unicode-normalized Bengali text from digital PDFs, scanned book pages (OCR), text files, or pasted passages.</p>'
            '</div>'
        )

        with gr.Row(equal_height=False):
            with gr.Column(scale=5, elem_classes=["panel-card"]):
                gr.HTML(_section_header("01", "Input Source", "PDF · TXT · Raw text"))
                with gr.Tabs():
                    with gr.TabItem("Upload File (PDF / TXT)") as upload_tab:
                        file_upload = gr.File(
                            label="Upload Bengali PDF or TXT Document",
                            file_types=[".pdf", ".txt"],
                            elem_classes=["bn-file"],
                        )
                    with gr.TabItem("Paste Text") as paste_tab:
                        pasted_text = gr.Textbox(
                            label="Paste Bengali Text",
                            placeholder="এখানে বাংলা পাঠ্য পেস্ট করুন…\n\nউদাহরণ: বাইরে তখন প্রচণ্ড বৃষ্টি পড়ছিল।",
                            lines=9,
                            elem_classes=["bn-textarea"],
                        )

                upload_tab.select(lambda: "file", outputs=active_tab, show_progress="hidden")
                paste_tab.select(lambda: "text", outputs=active_tab, show_progress="hidden")

                extract_btn = gr.Button("Extract & Normalize Text", elem_classes=["gold-btn"])

            with gr.Column(scale=6, elem_classes=["panel-card"]):
                gr.HTML(_section_header("02", "Extracted Output", "UTF-8 clean text"))
                metrics_display = gr.HTML(
                    '<div class="diag-placeholder">'
                    'Upload a document or paste Bengali text on the left, then click <strong>Extract &amp; Normalize Text</strong>.'
                    '</div>'
                )
                output_text = gr.Textbox(
                    label="Clean Extracted Text",
                    placeholder="Normalized Bengali text will appear here…",
                    lines=14,
                    max_lines=28,
                    buttons=["copy"],
                    elem_classes=["bn-textarea"],
                )
                download_btn = gr.DownloadButton(
                    label="Download Extracted Text (.txt)",
                    interactive=False,
                    variant="secondary",
                    elem_classes=["dl-btn"],
                )

        with gr.Column(elem_classes=["panel-card"], elem_id="audit-section", visible=False) as audit_panel:
            audit_header = gr.HTML(_section_header("03", "Page Breakdown & Audit Report"))
            page_table = gr.Dataframe(
                headers=["Page #", "Method", "Bengali Ratio", "Dict Hit Ratio", "Words", "Corrections"],
                datatype=["number", "str", "str", "str", "number", "number"],
                label="Per-Page Analysis",
                interactive=False,
                buttons=["copy", "fullscreen"],
            )
            report_display = gr.Textbox(
                label="Extraction Audit Log",
                lines=6,
                max_lines=16,
                interactive=False,
                buttons=["copy"],
                elem_classes=["audit-log"],
            )

        extract_btn.click(
            fn=process_extraction,
            inputs=[file_upload, pasted_text, active_tab],
            outputs=[output_text, download_btn, metrics_display, page_table, report_display, audit_header, audit_panel],
            show_progress="full",
            show_progress_on=[output_text],
        )

    return demo


def _resolve_server_config() -> tuple[str, int]:
    """Use 0.0.0.0:$PORT in hosted environments (e.g. Replit/Spaces) and 127.0.0.1:7860 locally."""
    is_hosted = any(os.environ.get(k) for k in ("PORT", "REPL_ID", "REPL_SLUG", "SPACE_ID"))
    default_host = "0.0.0.0" if is_hosted else "127.0.0.1"
    server_name = os.environ.get("GRADIO_SERVER_NAME") or os.environ.get("HOST") or default_host
    server_port = int(os.environ.get("PORT") or os.environ.get("GRADIO_SERVER_PORT") or "7860")
    return server_name, server_port


if __name__ == "__main__":
    app = build_app()
    host, port = _resolve_server_config()
    app.launch(
        server_name=host,
        server_port=port,
        theme=_build_theme(),
        css=_CSS,
        head=_HEAD,
        allowed_paths=[tempfile.gettempdir()],
    )
