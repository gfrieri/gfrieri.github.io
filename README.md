# Giuliano Frieri — CV site

One source of truth, two outputs: the website (EN + ES) and the LaTeX résumé (4 variants).

```
data/resume.en.yaml      ← edit content here (English)
data/resume.es.yaml      ← edit content here (Spanish)
templates/resume.tex.j2  ← Rover résumé template (LaTeX)
templates/web/           ← website templates (one partial per section)
assets/                  ← site.css, favicon.svg, photo.png
build.py                 ← generates everything into dist/
```

## Update the CV

1. Edit `data/resume.en.yaml` and `data/resume.es.yaml`.
2. Commit and push to `main`. GitHub Actions builds and deploys automatically.

## Build locally

```bash
pip install -r requirements.txt
python build.py                    # web + all 4 PDFs (needs latexmk + texlive-fonts-extra)
python build.py --no-pdf           # web + .tex only
python build.py --only es --photo  # one résumé variant
```

Outputs in `dist/cv/`:

| | No photo | Photo |
|---|---|---|
| English | `cv-en.pdf` / `.tex` | `cv-en-photo.pdf` / `.tex` |
| Spanish | `cv-es.pdf` / `.tex` | `cv-es-photo.pdf` / `.tex` |

To send someone the LaTeX source, send the `.tex` (plus `photo.png` for photo variants). The `.tex` is standalone.

## Web settings (per language, in `meta:`)

- `web_default_pdf` — which variant the "Download" button serves (EN: no photo, ES: photo).
- `web_bullets` — how many bullets each current job shows on the web (the PDF shows all).
- `web_toolkit` — the short tool list on the web.

The phone number appears only in the PDF.

## GitHub Pages setup (once)

Repo → Settings → Pages → Source: **GitHub Actions**.
