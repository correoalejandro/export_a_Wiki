#!/usr/bin/env python3
"""
Export an Obsidian vault to static HTML using only hyperlinks (no .bib / citeproc).

Features
- Converts [[Wiki Links]] and [[Page|Title]] to normal links
- Preserves folder structure
- Copies common attachments
- Optionally appends a "References" section listing all external links in the note

Usage
  python export_obsidian_links_only.py --vault /path/to/vault --out _site --refs auto

Requirements
  - Python 3.8+
  - Pandoc installed and in PATH
"""
import argparse
import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse, quote

ATTACH_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp",
    ".pdf", ".mp4", ".mov", ".wav", ".mp3"
}

WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

ABS_WIN_PATH = re.compile(r'^[A-Za-z]:[\\/]|^\\\\')   # C:\... or \\server\...
FILE_URI = re.compile(r'^file:///', re.IGNORECASE)
# file:///C:/...

def rewrite_local_markdown_links(md_text: str, current_out_dir: Path, vault_root: Path, site_root):
    """
    Convert Markdown links/images whose URL points inside the vault (absolute Windows path
    or file:///) into correct relative URLs from current_out_dir.
    - .md targets become .html
    - backslashes -> forward slashes
    - spaces/unicode are URL-encoded
    """
    def _fix(url: str) -> str:
        u = url.strip()

        # Normalize various absolute forms to a Windows-like path
        if FILE_URI.match(u):
            # file:///C:/Users/... -> C:\Users\...
            u = u[8:].replace('/', '\\')
        if ABS_WIN_PATH.match(u):
            win_path = Path(u)
        else:
            # Already relative or http/https/mailto => leave as-is
            return url

        # Map only if it’s inside the vault
        try:
            abs_in_vault = win_path.resolve()
        except Exception:
            return url

        try:
            abs_in_vault.relative_to(vault_root)
        except ValueError:
            # points outside the vault → leave it
            return url

        # If it’s a markdown note, target its exported .html in _site mirror
        target = abs_in_vault
        if target.suffix.lower() == ".md":
            target = target.with_suffix(".html")

        # Compute relative path from current output dir
        rel = os.path.relpath(target, current_out_dir)
        rel = rel.replace("\\", "/")                # HTML wants forward slashes
        rel = quote(rel, safe="/:#?&=%@+!,;()~")   # URL-encode spaces/unicode (keep URL separators)
        return rel

    def _sub(m):
        label, url = m.group(1), m.group(2)
        return f'[{label}]({_fix(url)})'

    # links and images share the same (...) URL part; one pass fixes both
    md_links = re.compile(r'!\[([^\]]*)\]\(([^)]+)\)|\[([^\]]+)\]\(([^)]+)\)')
    # Run two targeted passes so we keep labels correct
    md_img  = re.compile(r'!\[([^\]]*)\]\(([^)]+)\)')
    md_anch = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')

    text = md_img.sub(lambda m: f'![{m.group(1)}]({_fix(m.group(2))})', md_text)
    text = md_anch.sub(lambda m: f'[{m.group(1)}]({_fix(m.group(2))})', text)
    return text

def is_external_url(url: str) -> bool:
    p = urlparse(url.strip())
    return p.scheme in {"http", "https"}

def collect_external_links(md_text: str):
    """Return an ordered list of (title, url) for external links, deduped by URL."""
    seen = {}
    for m in MD_LINK_RE.finditer(md_text):
        title, url = m.group(1).strip(), m.group(2).strip()
        if is_external_url(url):
            if url not in seen:
                seen[url] = title or url
    # sort by title (case-insensitive)
    return sorted(((t, u) for u, t in seen.items()), key=lambda x: x[0].lower())

def append_references_section(md_text: str, refs):
    """Append a References section (Markdown list) if refs exist."""
    if not refs:
        return md_text
    lines = []
    lines.append("\n\n## References\n")
    for title, url in refs:
        lines.append(f"- [{title}]({url})")
    return md_text.rstrip() + "\n" + "\n".join(lines) + "\n"

def wikilink_to_markdown(text: str, current_out_dir: Path, vault_root: Path, site_root):
    """Convert [[Page]], [[Folder/Page]], [[Page|Title]] → [Title](relative/path.html)"""
    def repl(m):
        page = m.group(1).strip()
        title = (m.group(2) or page).strip()

        # Resolve to a .md in the vault if possible
        target_md = None
        direct = (vault_root / page).with_suffix(".md")
        if direct.exists():
            target_md = direct
        else:
            lowered = page.lower()
            for p in vault_root.rglob("*.md"):
                stem = p.stem.lower()
                path_no_ext = str(p.with_suffix("")).lower()
                if stem == lowered or path_no_ext.endswith("/" + lowered):
                    target_md = p
                    break

        if target_md:
             # map VAULT path -> SITE mirror path
            rel_vault = target_md.relative_to(vault_root)
            target_site = (site_root / rel_vault).with_suffix(".html")
            rel = os.path.relpath(target_site, current_out_dir)
        else:
            rel = page + ".html"

        rel = rel.replace("\\", "/")
        rel = quote(rel, safe="/:#?&=%@+!,;()~")
        rel = rel.replace(" ", "%20")
        return f"[{title}]({rel})"

    return WIKILINK_RE.sub(repl, text)

def should_copy(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in ATTACH_EXTS

def run_pandoc(src_md: Path, out_html: Path, vault_root: Path, css_name: str | None):
    args = [
        "pandoc", str(src_md),
        "--from=markdown+pipe_tables+tex_math_dollars",
        "--standalone",
        "--toc",
        "--mathjax",
        "--metadata", "link-uri-schemes=http,https,mailto",
    ]
    if css_name:
        args += ["--css", css_name]  # we copy site.css alongside outputs

    args += ["-o", str(out_html)]
    subprocess.run(args, check=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True, help="Path to Obsidian vault")
    ap.add_argument("--out", default="_site", help="Output directory")
    ap.add_argument("--clean", action="store_true", help="Clean output before build")
    ap.add_argument("--refs", choices=["auto","none"], default="auto",
                   help="Append 'References' section from hyperlinks")
    args = ap.parse_args()

    vault = Path(args.vault).resolve()
    out = Path(args.out).resolve()
    if args.clean and out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    # Copy attachments and site.css if present
    for path in vault.rglob("*"):
        if ".obsidian" in path.parts:
            continue
        if should_copy(path):
            rel = path.relative_to(vault)
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)

    css_src = vault / "site.css"
    css_name = None
    if css_src.exists():
        # Put one copy at the root; browsers will resolve relative hrefs
        shutil.copy2(css_src, out / "site.css")
        css_name = "site.css"

    # Convert markdown files
    for md in vault.rglob("*.md"):
        if ".obsidian" in md.parts:
            continue

        rel_dir = md.parent.relative_to(vault)
        out_dir = out / rel_dir
        out_dir.mkdir(parents=True, exist_ok=True)

        # 1) Load & optionally append references
        text = md.read_text(encoding="utf-8")

        # Convert wikilinks BEFORE collecting references so any [[http…]] (rare) would become normal links
        text = wikilink_to_markdown(text, current_out_dir=out_dir, vault_root=vault, site_root=out)
        text = rewrite_local_markdown_links(text, current_out_dir=out_dir, vault_root=vault, site_root=out)


        if args.refs == "auto":
            refs = collect_external_links(text)
            text = append_references_section(text, refs)

        # 2) Write a temp MD next to target
        tmp_md = out_dir / (md.stem + ".__tmp__.md")
        tmp_md.write_text(text, encoding="utf-8")

        # 3) Pandoc → HTML
        out_html = out_dir / (md.stem + ".html")
        run_pandoc(tmp_md, out_html, vault, css_name=css_name)

        # 4) Cleanup
        try:
            tmp_md.unlink()
        except FileNotFoundError:
            pass

    print(f"Built site → {out}")

if __name__ == "__main__":
    main()
