#!/usr/bin/env python3
"""Build the CV site and the four résumé variants from data/resume.<lang>.yaml.

    python build.py              # web + .tex + PDFs (if latexmk is available)
    python build.py --no-pdf     # web + .tex only
    python build.py --only es --photo   # a single résumé variant

Output goes to dist/:
    dist/index.html, dist/es/index.html, dist/assets/...
    dist/cv/cv-{en,es}[-photo].{tex,pdf}
"""
from __future__ import annotations

import argparse
import datetime as dt
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).parent
DATA = ROOT / "data"
TPL = ROOT / "templates"
ASSETS = ROOT / "assets"
DIST = ROOT / "dist"

SITE_URL = "https://gfrieri.github.io"
LANGS = ("en", "es")

MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
}

LABELS = {
    "en": dict(
        resume="Résumé", page="Page", of="of", now="now", present="Present",
        experience="Experience", skills="Skills", languages="Languages", interests="Interests",
        publications="Publications", publication="Publication", education="Education",
        certifications="Certifications & Awards", article="Article", toolkit="Toolkit",
        download_cv="Download CV", latex_source="LaTeX source", nav="Sections",
        show_details="Show details", hide_details="Hide details",
        scholarship="Talento Promigas scholar", updated="Updated",
    ),
    "es": dict(
        resume="Hoja de vida", page="Página", of="de", now="hoy", present="Actual",
        experience="Experiencia", skills="Habilidades", languages="Idiomas", interests="Intereses",
        publications="Publicaciones", publication="Publicación", education="Formación",
        certifications="Certificaciones y reconocimientos", article="Artículo", toolkit="Herramientas",
        download_cv="Descargar hoja de vida", latex_source="Fuente LaTeX", nav="Secciones",
        show_details="Ver detalle", hide_details="Ocultar detalle",
        scholarship="Beca Talento Promigas", updated="Actualizado",
    ),
}

TEX_ESCAPES = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}


def tex_escape(value) -> str:
    return "".join(TEX_ESCAPES.get(c, c) for c in str(value))


def as_ym(value):
    """YAML gives 2025-08 as a string and 2025-03-21 as a date."""
    if value is None:
        return None
    if isinstance(value, (dt.date, dt.datetime)):
        return value.year, value.month
    y, m = str(value).split("-")[:2]
    return int(y), int(m)


def make_env(folder: Path, lang: str, latex: bool) -> Environment:
    opts = dict(loader=FileSystemLoader(folder), undefined=StrictUndefined,
                trim_blocks=True, lstrip_blocks=True)
    if latex:  # avoid clashing with LaTeX braces
        opts.update(block_start_string="((*", block_end_string="*))",
                    variable_start_string="(((", variable_end_string=")))",
                    comment_start_string="((=", comment_end_string="=))")
    else:
        opts["autoescape"] = True
    env = Environment(**opts)

    def fmt_date(value):
        ym = as_ym(value)
        if ym is None:
            return LABELS[lang]["present"] if latex else LABELS[lang]["now"]
        return f"{MONTHS[lang][ym[1] - 1]} {ym[0]}"

    env.filters.update(
        date=fmt_date,
        year=lambda v: as_ym(v)[0] if v is not None else LABELS[lang]["now"],
        tex=tex_escape,
        strip_scheme=lambda u: u.split("://", 1)[-1].removeprefix("www."),
    )
    return env


def load(lang: str) -> dict:
    data = yaml.safe_load((DATA / f"resume.{lang}.yaml").read_text(encoding="utf-8"))
    for job in data["experience"]:
        job.setdefault("highlight", False)
    data["lang"] = lang
    data["labels"] = LABELS[lang]
    data["languages_str"] = ", ".join(f"{l['name']} ({l['level']})" for l in data["languages"])
    return data


def build_tex(lang: str, photo: bool, outdir: Path) -> Path:
    data = load(lang)
    data["labels"] = {k: tex_escape(v) for k, v in data["labels"].items()}
    env = make_env(TPL, lang, latex=True)
    tex = env.get_template("resume.tex.j2").render(**data, photo=photo)
    name = f"cv-{lang}{'-photo' if photo else ''}"
    path = outdir / f"{name}.tex"
    path.write_text(tex, encoding="utf-8")
    return path


def compile_pdf(tex: Path) -> bool:
    if not shutil.which("latexmk"):
        print("  ! latexmk not found — skipping PDF", file=sys.stderr)
        return False
    res = subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", tex.name],
        cwd=tex.parent, capture_output=True, text=True,
    )
    if res.returncode != 0:
        print(res.stdout[-3000:], file=sys.stderr)
        raise SystemExit(f"LaTeX failed for {tex.name}")
    subprocess.run(["latexmk", "-c", tex.name], cwd=tex.parent, capture_output=True)
    return True


def build_web() -> None:
    today = dt.date.today()
    for lang in LANGS:
        data = load(lang)
        env = make_env(TPL / "web", lang, latex=False)
        out = DIST if lang == "en" else DIST / lang
        out.mkdir(parents=True, exist_ok=True)
        html = env.get_template("index.html.j2").render(
            **data,
            root="./" if lang == "en" else "../",
            path="/" if lang == "en" else f"/{lang}/",
            site_url=SITE_URL,
            toolkit=data["meta"].get("web_toolkit") or [i for s in data["skills"] for i in s["items"][:3]],
            web_bullets=data["meta"].get("web_bullets", 3),
            year=today.year,
            updated=f"{MONTHS[lang][today.month - 1]} {today.year}",
        )
        (out / "index.html").write_text(html, encoding="utf-8")
        print(f"  web  {out.relative_to(ROOT)}/index.html")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-pdf", action="store_true", help="generate .tex but do not compile")
    ap.add_argument("--only", choices=LANGS, help="build one language only (no web)")
    ap.add_argument("--photo", action="store_true", help="with --only: include photo")
    args = ap.parse_args()

    cvdir = DIST / "cv"
    cvdir.mkdir(parents=True, exist_ok=True)
    shutil.copy(ASSETS / "photo.png", cvdir / "photo.png") if (ASSETS / "photo.png").exists() else None

    variants = [(args.only, args.photo)] if args.only else [(l, p) for l in LANGS for p in (False, True)]
    for lang, photo in variants:
        if photo and not (cvdir / "photo.png").exists():
            print(f"  ! assets/photo.png missing — skipping cv-{lang}-photo", file=sys.stderr)
            continue
        tex = build_tex(lang, photo, cvdir)
        pdf = not args.no_pdf and compile_pdf(tex)
        print(f"  cv   {tex.relative_to(ROOT)}" + (" + .pdf" if pdf else ""))

    if not args.only:
        shutil.copytree(ASSETS, DIST / "assets", dirs_exist_ok=True)
        build_web()


if __name__ == "__main__":
    main()
