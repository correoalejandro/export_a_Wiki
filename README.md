# Obsidian Vault → Static HTML Export (v1)

This tool converts a full [Obsidian](https://obsidian.md) vault (bóveda) into a static HTML website using **Pandoc** as the rendering engine.

---

## Description

Export Obsidian Vault to Static HTML (Pandoc-based)
A Python tool that converts an entire Obsidian
 vault into a portable static HTML site.

Preserves vault folder structure and attachments

Converts [[Wiki Links]] to working HTML links

Supports custom CSS, Table of Contents, and MathJax

Optional auto-generated References section (external links)

Powered by Pandoc for robust Markdown → HTML conversion

---

##  Features

- Converts `[[Wiki Links]]` and `[[Page|Title]]` into working HTML links.
- Preserves the folder structure of your vault.
- Copies attachments (images, audio, video, PDFs, etc.).
- Optional **References** section: automatically collects and deduplicates external hyperlinks per note.
- Generates standalone HTML with:
  - Table of Contents
  - MathJax for inline and block math
  - Optional `site.css` styling if present in the vault root
- Cleans output folder if `--clean` is used.

---

## ⚙️ Requirements

- Python 3.8+
- [Pandoc](https://pandoc.org/installing.html) installed and in PATH

---

##  Usage

```bash
python export_obsidian_links_only.py --vault /path/to/vault --out _site --clean --refs auto
```

### Options

- `--vault PATH`  
  Path to your Obsidian vault (the root folder containing `.md` notes).
- `--out PATH`  
  Output directory for the exported HTML site (default: `_site`).
- `--clean`  
  Remove the output directory before building (fresh export).
- `--refs auto|none`  
  Append a **References** section with external links if `auto` (default).

---

##  Example

```powershell
python export_obsidian_links_only.py ^
  --vault "C:\Users\aleja\Documents\sistemasKnowledgeGraph" ^
  --out _site ^
  --clean ^
  --refs auto
```

After running, open any HTML file in `_site/` with your browser, or serve with a local server:

```bash
cd _site
python -m http.server 8000
```

Then visit [http://localhost:8000](http://localhost:8000).

---

## 🔮 Roadmap

- **v1** → Export whole vault (this version).
- **v2** → Export selected notes and linked subgraphs.

---

## 📜 License

MIT License – free to use and adapt.
