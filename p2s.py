#!/usr/bin/env python3
"""
Paper2Skill: Convert a scientific paper into a standard skill.

Usage:
    p2s paper.pdf
    p2s https://arxiv.org/abs/2301.12345
    p2s 10.1038/s41586-024-07487-w

Options:
    -o, --output DIR     Output directory name
    --focus TEXT          Only extract a specific method
    --skill-only         Skip SUBMISSION.md generation
    --model MODEL        Claude model (default: claude-sonnet-4-6)
"""

import sys
import re
import json
import argparse
import tempfile
import os
from pathlib import Path
from datetime import datetime

import anthropic
import fitz  # PyMuPDF


def main():
    parser = argparse.ArgumentParser(description="Convert paper to skill")
    parser.add_argument("source", help="PDF path, arXiv URL/ID, or DOI")
    parser.add_argument("-o", "--output", help="Output directory name")
    parser.add_argument("--focus", help="Focus on specific method")
    parser.add_argument("--skill-only", action="store_true",
                        help="Output SKILL.md only, no SUBMISSION.md")
    parser.add_argument("--model", default="claude-sonnet-4-6",
                        help="Claude model to use")
    args = parser.parse_args()

    # Get API key from environment
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY environment variable not set")
        print("Get your key at: https://console.anthropic.com/")
        sys.exit(1)

    # Step 1: Get paper text
    print(f"Reading: {args.source}")
    try:
        paper_text = read_paper(args.source)
    except Exception as e:
        print(f"Error reading paper: {e}")
        sys.exit(1)

    word_count = len(paper_text.split())
    print(f"  {word_count} words extracted")

    if word_count < 500:
        print("  Warning: very short extraction. Check PDF quality.")

    # Step 2: Call Claude
    print(f"Converting ({args.model})...")
    prompt_template = (Path(__file__).parent / "prompt.md").read_text()
    prompt = build_prompt(prompt_template, paper_text,
                          args.focus, args.skill_only)

    try:
        response = call_claude(prompt, args.model, api_key)
    except Exception as e:
        print(f"Error calling Claude: {e}")
        sys.exit(1)

    # Step 3: Save
    output_dir = args.output or extract_skill_name(response)
    save_skill(response, output_dir, args.skill_only)
    print(f"\nDone: {output_dir}/")
    print(f"  SKILL.md ready — Claude can use this skill now.")
    if not args.skill_only:
        print(f"  SUBMISSION.md ready — submit to Claw4Science via PR.")


# ── Reading papers ──────────────────────────────────────────

def read_paper(source: str) -> str:
    """Read paper from PDF, arXiv, or DOI."""

    if source.endswith(".pdf") and Path(source).exists():
        return extract_pdf(source)

    arxiv_match = re.search(r'(\d{4}\.\d{4,5}(?:v\d+)?)', source)
    if arxiv_match:
        url = f"https://arxiv.org/pdf/{arxiv_match.group(1)}.pdf"
        return download_and_extract(url)

    doi_match = re.match(r'(10\.\d{4,}/\S+)', source)
    if doi_match:
        import urllib.request
        api = (f"https://api.semanticscholar.org/graph/v1/paper/"
               f"DOI:{doi_match.group(1)}?fields=openAccessPdf")
        data = json.loads(urllib.request.urlopen(api).read())
        pdf_url = data.get("openAccessPdf", {}).get("url")
        if not pdf_url:
            raise ValueError(f"No open-access PDF for DOI: {doi_match.group(1)}")
        return download_and_extract(pdf_url)

    if source.startswith("http"):
        return download_and_extract(source)

    raise ValueError(f"Cannot parse: {source}")


def extract_pdf(path: str) -> str:
    """Extract text from a PDF file."""
    doc = fitz.open(path)
    text = "\n".join(page.get_text() for page in doc)
    doc.close()
    return text


def download_and_extract(url: str) -> str:
    """Download PDF from URL and extract text."""
    import urllib.request
    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    try:
        urllib.request.urlretrieve(url, tmp.name)
        text = extract_pdf(tmp.name)
    finally:
        Path(tmp.name).unlink()
    return text


# ── Prompt building ─────────────────────────────────────────

def build_prompt(template: str, paper_text: str,
                 focus: str = None, skill_only: bool = False) -> str:
    """Build the conversion prompt."""

    # Truncate long papers (keep beginning + end)
    max_chars = 80000
    if len(paper_text) > max_chars:
        half = max_chars // 2
        paper_text = (paper_text[:half]
                      + "\n\n[... middle truncated ...]\n\n"
                      + paper_text[-half:])

    focus_block = ""
    if focus:
        focus_block = (f"\nFOCUS: Extract ONLY this method: {focus}\n"
                       f"Ignore everything else in the paper.\n")

    output_mode = "SKILL_AND_SUBMISSION"
    if skill_only:
        output_mode = "SKILL_ONLY"

    return (template
            .replace("{{PAPER_TEXT}}", paper_text)
            .replace("{{FOCUS}}", focus_block)
            .replace("{{OUTPUT_MODE}}", output_mode))


# ── Claude API ──────────────────────────────────────────────

def call_claude(prompt: str, model: str, api_key: str) -> str:
    """Call Claude API with the prompt."""
    client = anthropic.Anthropic(api_key=api_key)
    resp = client.messages.create(
        model=model,
        max_tokens=12000,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text.strip()


# ── Output handling ─────────────────────────────────────────

def extract_skill_name(response: str) -> str:
    """Get directory name from the name: field in SKILL.md frontmatter."""
    match = re.search(r'^name:\s*(.+)$', response, re.MULTILINE)
    if match:
        return match.group(1).strip().strip('"').strip("'")
    return "skill-output"


def save_skill(response: str, output_dir: str, skill_only: bool):
    """Split Claude's response and save to skill directory."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    separator = "=== SUBMISSION.md ==="

    if separator in response:
        skill_part, submission_part = response.split(separator, 1)
    else:
        skill_part = response
        submission_part = ""

    # Clean markdown fences
    skill_md = strip_fences(skill_part)
    (out / "SKILL.md").write_text(skill_md)
    print(f"  SKILL.md ({len(skill_md.splitlines())} lines)")

    if not skill_only and submission_part.strip():
        submission_md = strip_fences(submission_part)
        (out / "SUBMISSION.md").write_text(submission_md)
        print(f"  SUBMISSION.md ({len(submission_md.splitlines())} lines)")


def strip_fences(text: str) -> str:
    """Remove wrapping markdown code fences if present."""
    text = text.strip()
    if text.startswith("```"):
        # Find first newline and skip past it
        lines = text.split("\n", 1)
        if len(lines) > 1:
            text = lines[1]
    if text.endswith("```"):
        text = text.rsplit("```", 1)[0]
    return text.strip()


if __name__ == "__main__":
    main()
