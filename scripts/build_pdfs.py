"""Builds typeset A4 bilingual PDFs (Gameplayer-Triad-en.pdf & Gameplayer-Triad-zh.pdf)
with inline vector SVG figure, placeholder-protected math typography, strict LF normalization,
zero GPU contention (--disable-gpu), and strict pypdf text/link/math verification.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import markdown
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = ROOT / "paper"
DOCS_PAPER_DIR = ROOT / "docs" / "paper"
SVG_PATH = ROOT / "experiments" / "results" / "v1.0.0" / "triad_empirical_chart.svg"


def find_browser_binary() -> Path:
    for candidate in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(candidate)
        if found:
            return Path(found)
    for env_key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(env_key)
        if not base:
            continue
        for rel in (
            ("Google", "Chrome", "Application", "chrome.exe"),
            ("Microsoft", "Edge", "Application", "msedge.exe"),
        ):
            p = Path(base).joinpath(*rel)
            if p.is_file():
                return p
    raise FileNotFoundError("No headless Chromium/Chrome/Edge binary found")


CSS = """
@page { size: A4; margin: 16mm 16mm 18mm 16mm; }
body {
  font-family: "Segoe UI", "Microsoft YaHei", Arial, sans-serif;
  font-size: 10pt;
  line-height: 1.62;
  color: #1e293b;
  margin: 0;
}
main { max-width: 960px; margin: 0 auto; }
header.top-banner {
  font-size: 7.8pt;
  letter-spacing: 0.05em;
  color: #64748b;
  border-bottom: 1px solid #cbd5e1;
  padding-bottom: 6px;
  margin-bottom: 14px;
  display: flex;
  justify-content: space-between;
}
h1 { font-size: 18.5pt; line-height: 1.26; color: #0f172a; margin: 6pt 0 6pt; }
h2 { font-size: 13.5pt; color: #0f4c81; margin-top: 18pt; margin-bottom: 7pt; border-bottom: 1px solid #e2e8f0; padding-bottom: 3pt; }
h3 { font-size: 11pt; color: #1e3a8a; margin-top: 13pt; margin-bottom: 5pt; }
h4 { font-size: 10pt; color: #334155; margin-top: 10pt; margin-bottom: 4pt; }
h1, h2, h3, h4 { break-after: avoid; }
p { margin: 6pt 0; orphans: 3; widows: 3; overflow-wrap: anywhere; text-align: justify; }
li { margin: 3pt 0; overflow-wrap: anywhere; }
hr { border: none; border-top: 1px solid #cbd5e1; margin: 12pt 0; }
table {
  border-collapse: collapse;
  width: 100%;
  font-size: 8.0pt;
  margin: 10pt 0;
  table-layout: auto;
}
th, td {
  border: 1px solid #cbd5e1;
  padding: 5px 6px;
  vertical-align: top;
  overflow-wrap: anywhere;
}
th { background: #f1f5f9; color: #0f172a; font-weight: 700; }
tr { break-inside: avoid; }
thead { display: table-header-group; }
blockquote {
  border-left: 3px solid #0d9488;
  background: #f0fdfa;
  padding: 6px 12px;
  margin: 10pt 0;
}
code {
  font-family: Consolas, "Courier New", monospace;
  font-size: 8.6pt;
  background: #f1f5f9;
  padding: 1px 4px;
  border-radius: 3px;
  overflow-wrap: anywhere;
}
pre {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  padding: 8px 10px;
  border-radius: 6px;
  white-space: pre-wrap;
  font-size: 8.5pt;
}
.math-block {
  background: #f8fafc;
  border-left: 3px solid #0f4c81;
  padding: 7px 12px;
  margin: 9pt 0;
  font-family: "Cambria Math", "Segoe UI Symbol", "Times New Roman", "Microsoft YaHei", serif;
  font-size: 10.2pt;
  text-align: center;
  break-inside: avoid;
}
.math-inline {
  font-family: "Cambria Math", "Segoe UI Symbol", "Times New Roman", serif;
}
.figure-wrap {
  margin: 12pt 0;
  text-align: center;
  break-inside: avoid;
}
.figure-wrap svg {
  width: 100%;
  height: auto;
  max-height: 360px;
}
a { color: #0369a1; text-decoration: none; overflow-wrap: anywhere; }
"""

# Ordered longest-first so compound macros match BEFORE generic \text{...} stripping!
LATEX_SYMBOLS = [
    (r"\xrightarrow{\;\text{OS Driver}\;}", " → [OS Driver] → "),
    (r"\xrightarrow{\;\text{3D Physics / Hitbox}\;}", " → [3D Physics / Hitbox] → "),
    (r"\xrightarrow{\;\text{驱动注入}\;}", " → [驱动注入] → "),
    (r"\xrightarrow{\;\text{三维物理与碰撞}\;}", " → [三维物理与碰撞] → "),
    (r"\Pi_{\text{strong}}", "Π_strong"),
    (r"\mathcal{M}_{\text{gate}}", "ℳ_gate"),
    (r"\pi_{\text{fast}}", "π_fast"),
    (r"\Delta t_{\text{fast}}", "Δt_fast"),
    (r"\Delta t_{\text{mem}}", "Δt_mem"),
    (r"\Delta t_{\text{strong}}", "Δt_strong"),
    (r"a_t^{\text{prop}}", "a_t^prop"),
    (r"a_t^{\text{deliv}}", "a_t^deliv"),
    (r"a_t^{\text{env}}", "a_t^env"),
    (r"\text{HP}_{\max}", "HP_max"),
    (r"\text{HP}_t", "HP_t"),
    (r"\theta_{\text{hp}}", "θ_hp"),
    (r"\theta_{\text{threat}}", "θ_threat"),
    (r"\mathcal{L}_{\text{pend}}", "ℒ_pend"),
    (r"\mathcal{C}_{\text{stop}}", "𝒞_stop"),
    (r"\mathcal{R}_{\text{task}}", "ℛ_task"),
    (r"W_{\text{settle}}", "W_settle"),
    (r"n_{\text{slice},t}", "n_slice,t"),
    (r"L_{\min}", "L_min"),
    (r"t_{\text{issue}}", "t_issue"),
    (r"t_{\text{expire}}", "t_expire"),
    (r"e_{\text{prop}}", "e_prop"),
    (r"\text{deliv}_t", "deliv_t"),
    (r"\text{fg}_t", "fg_t"),
    (r"\text{Commit}(t)", "Commit(t)"),
    (r"\text{id}_k", "id_k"),
    (r"\text{goal}_k", "goal_k"),
    (r"\text{cost}", "cost"),
    (r"\text{reward}", "reward"),
    (r"\texttt{translation}", "translation"),
    (r"\texttt{entity\_hit}", "entity_hit"),
    (r"\texttt{node\_place}", "node_place"),
    (r"\texttt{illumination\_restore}", "illumination_restore"),
    (r"\texttt{inventory\_gain}", "inventory_gain"),
    (r"\texttt{illum}", "illum"),
    (r"\text{--}", "–"),
    (r"\mathbb{R}", "ℝ"),
    (r"\mathbb{N}", "ℕ"),
    (r"\mathbb{I}", "𝕀"),
    (r"\mathcal{A}", "𝒜"),
    (r"\mathcal{T}", "𝒯"),
    (r"\mathcal{M}", "ℳ"),
    (r"\mathcal{L}", "ℒ"),
    (r"\mathcal{C}", "𝒞"),
    (r"\mathcal{R}", "ℛ"),
    (r"\phi_{\kappa_k}", "φ_{κ_k}"),
    (r"\Delta", "Δ"),
    (r"\Pi", "Π"),
    (r"\pi_0", "π₀"),
    (r"\pi", "π"),
    (r"\kappa_k", "κ_k"),
    (r"\kappa", "κ"),
    (r"\phi", "φ"),
    (r"\theta", "θ"),
    (r"\tau", "τ"),
    (r"\ll", "≪"),
    (r"\mid", " | "),
    (r"\sim", "~"),
    (r"\ominus", "⊖"),
    (r"\leftarrow", "←"),
    (r"\rightarrow", "→"),
    (r"\Rightarrow", "⇒"),
    (r"\approx", "≈"),
    (r"\neq", "≠"),
    (r"\le", "≤"),
    (r"\ge", "≥"),
    (r"\times", "×"),
    (r"\cdot", "·"),
    (r"\wedge", "∧"),
    (r"\vee", "∨"),
    (r"\in", "∈"),
    (r"\forall", "∀"),
    (r"\dots", "…"),
    (r"\|", "‖"),
    (r"^\circ", "°"),
    (r"\%", "%"),
    (r"\_", "_"),
    (r"\bigl(", "("),
    (r"\bigr)", ")"),
    (r"\bigl[", "["),
    (r"\bigr]", "]"),
    (r"\{", "{"),
    (r"\}", "}"),
    (r"\;", " "),
]


def clean_latex_expr(expr: str) -> str:
    out = expr.strip()
    for k, v in LATEX_SYMBOLS:
        out = out.replace(k, v)
    out = re.sub(r"\\text\{([^}]*)\}", r"\1", out)
    out = re.sub(r"\\mathbf\{([^}]*)\}", r"\1", out)
    out = re.sub(r"\\texttt\{([^}]*)\}", r"\1", out)
    assert "\\" not in out, f"Unhandled LaTeX macro remaining in math expression: {out!r}"
    return html.escape(out)


def render_markdown_with_math(md_text: str, svg_raw: str) -> str:
    placeholders: dict[str, str] = {}

    def stash(html_fragment: str) -> str:
        key = f"@@TRIADPH{len(placeholders)}@@"
        placeholders[key] = html_fragment
        return key

    # Inline vector SVG before Markdown parsing
    for marker in (
        "![The Gameplayer Triad Empirical Summary](../experiments/results/v1.0.0/triad_empirical_chart.svg)",
        "![长程游戏智能体三元架构四组核心实证结果](../experiments/results/v1.0.0/triad_empirical_chart.svg)",
    ):
        if marker in md_text:
            md_text = md_text.replace(marker, stash(f'<div class="figure-wrap">{svg_raw}</div>'))

    # Stash display math $$ ... $$ BEFORE markdown.markdown so '_' is never turned into <em>!
    md_text = re.sub(
        r"\$\$(.+?)\$\$",
        lambda m: stash(f'<div class="math-block">{clean_latex_expr(m.group(1))}</div>'),
        md_text,
        flags=re.DOTALL,
    )

    # Stash inline math $ ... $ BEFORE markdown.markdown
    md_text = re.sub(
        r"(?<!\$)\$([^\$\n]+?)\$(?!\$)",
        lambda m: stash(f'<span class="math-inline">{clean_latex_expr(m.group(1))}</span>'),
        md_text,
    )

    body = markdown.markdown(md_text, extensions=["tables", "fenced_code", "sane_lists"])
    for key, fragment in placeholders.items():
        body = body.replace(f"<p>{key}</p>", fragment)
        body = body.replace(key, fragment)
    return body


def normalize_all_repo_text_to_lf() -> None:
    text_exts = {".md", ".py", ".json", ".csv", ".svg", ".html", ".cff", ".toml", ".yml", ".bib", ".ris", ".txt", ".gitattributes", ".gitignore"}
    for p in sorted(ROOT.rglob("*")):
        if p.is_dir() or ".git" in p.parts or "__pycache__" in p.parts:
            continue
        if p.suffix.lower() in text_exts or p.name in {".gitattributes", ".gitignore", "LICENSE", "LICENSE-CODE-MIT", "LICENSE-PAPER-CC-BY-4.0"}:
            raw = p.read_bytes()
            lf = raw.replace(b"\r\n", b"\n")
            if raw != lf:
                p.write_bytes(lf)


def build_one(lang: str, svg_raw: str) -> dict:
    md_path = PAPER_DIR / f"Gameplayer-Triad-{lang}.md"
    pdf_path = PAPER_DIR / f"Gameplayer-Triad-{lang}.pdf"
    raw_md = md_path.read_text(encoding="utf-8")
    body = render_markdown_with_math(raw_md, svg_raw)
    doc_title = (
        "The Gameplayer Triad · v1.0.0 Preprint"
        if lang == "en"
        else "长程游戏智能体三元架构 · v1.0.0 预印本"
    )
    full_html = (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        f"<title>{doc_title}</title><style>{CSS}</style></head><body>"
        f"<main><header class='top-banner'><span>THE GAMEPLAYER TRIAD · v1.0.0 · 2026-12-20</span>"
        f"<span>WENYU.YANG/MICKER · PREPRINT · NOT PEER REVIEWED</span></header>"
        f"{body}</main></body></html>"
    )

    with tempfile.TemporaryDirectory(prefix=f"triad-pdf-{lang}-") as tmpdir:
        tmp_html = Path(tmpdir) / f"paper-{lang}.html"
        tmp_html.write_text(full_html, encoding="utf-8")
        profile_dir = Path(tmpdir) / "chrome-profile"
        profile_dir.mkdir(exist_ok=True)
        browser_bin = find_browser_binary()
        cmd = [
            str(browser_bin),
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--user-data-dir={profile_dir}",
            f"--print-to-pdf={pdf_path}",
            tmp_html.as_uri(),
        ]
        subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            timeout=120,
            creationflags=0x08000000,
        )

    assert pdf_path.is_file() and pdf_path.stat().st_size > 30_000, f"PDF too small: {pdf_path}"
    reader = PdfReader(pdf_path)
    pages_text = [pg.extract_text() or "" for pg in reader.pages]
    joined = "\n".join(pages_text)
    assert all(t.strip() for t in pages_text), f"Blank page detected in {pdf_path.name}"
    assert "\ufffd" not in joined, f"Replacement character detected in {pdf_path.name}"
    assert "\\Pi" not in joined and "\\mathcal" not in joined and "\\xrightarrow" not in joined, (
        f"Raw LaTeX leaked into {pdf_path.name}"
    )
    if lang == "en":
        # Verify zero CJK characters anywhere after page 1 bilingual subtitle
        body_after_header = joined.split("Abstract", 1)[-1]
        assert not re.search(r"[\u4e00-\u9fff]", body_after_header), "Stray CJK detected in English PDF body!"
    assert "Wenyu.Yang/Micker" in pages_text[0], f"Missing author byline on page 1 of {pdf_path.name}"
    assert "github.com/Ghoscro/gameplayer-triad" in pages_text[0], f"Missing repo link on page 1 of {pdf_path.name}"
    assert not re.search(r"\b[A-Z]:[\\/]", joined), f"Drive path leak in {pdf_path.name}"

    uris = []
    for pg in reader.pages:
        for ref in pg.get("/Annots", []) or []:
            obj = ref.get_object()
            act = obj.get("/A")
            if act:
                act_obj = act.get_object()
                if act_obj.get("/URI"):
                    uris.append(str(act_obj["/URI"]))

    return {
        "language": lang,
        "pdf": pdf_path.name,
        "pages": len(reader.pages),
        "bytes": pdf_path.stat().st_size,
        "pdf_sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
        "md_sha256": hashlib.sha256(md_path.read_bytes()).hexdigest(),
        "extracted_chars": len(joined),
        "clickable_https_links": len(uris),
    }


def main() -> None:
    normalize_all_repo_text_to_lf()
    svg_raw = SVG_PATH.read_text(encoding="utf-8")
    reports = [build_one("en", svg_raw), build_one("zh", svg_raw)]

    DOCS_PAPER_DIR.mkdir(parents=True, exist_ok=True)
    for fn in [
        "Gameplayer-Triad-en.pdf",
        "Gameplayer-Triad-zh.pdf",
        "Gameplayer-Triad.bib",
        "Gameplayer-Triad.ris",
    ]:
        shutil.copy2(PAPER_DIR / fn, DOCS_PAPER_DIR / fn)
    shutil.copy2(SVG_PATH, DOCS_PAPER_DIR / "triad_empirical_chart.svg")

    checksum_lines = []
    for rel in [
        "paper/Gameplayer-Triad-en.pdf",
        "paper/Gameplayer-Triad-zh.pdf",
        "paper/Gameplayer-Triad-en.md",
        "paper/Gameplayer-Triad-zh.md",
        "articles/case-study-en.md",
        "articles/case-study-zh.md",
        "SPEC.md",
        "RESEARCH_STATUS.md",
        "SBOM.json",
        "experiments/results/v1.0.0/paired_memory_ablation.csv",
        "experiments/results/v1.0.0/campaign_telemetry_summary.json",
    ]:
        digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        checksum_lines.append(f"{digest}  {rel}")
    (ROOT / "docs" / "SHA256SUMS.txt").write_bytes(("\n".join(checksum_lines) + "\n").encode("utf-8"))

    print(json.dumps(reports, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
