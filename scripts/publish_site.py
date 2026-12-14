"""Turn the local site build into the public GitHub Pages copy in docs/.

The local build in site/_build/ is a private page (noindex). This script copies
it to docs/ and makes it publishable:

- drops the noindex robots tag
- strips code comments from the page's inline CSS and JavaScript
- sets <title> to the paper's full title
- adds a meta description, canonical link, Open Graph / Twitter card tags,
  Google Scholar (Highwire) citation_* tags and schema.org ScholarlyArticle JSON-LD
- points the page's PDF link at site/publish.json's "pdf": a URL (the journal's
  copy, once it exists) is linked as is; a local path is copied to docs/paper.pdf

Metadata lives in site/publish.json. Run from the repo root after building
site/_build/:

    python scripts/publish_site.py

Then commit docs/. GitHub Pages serves it once Pages is set to deploy from the
branch's /docs folder.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROBOTS = '<meta name="robots" content="noindex, nofollow">\n'


def text_of(fragment: str) -> str:
    """Plain text of an HTML fragment, whitespace collapsed."""
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", fragment))).strip()


def meta(name: str, content: str, attr: str = "name") -> str:
    return f'<meta {attr}="{name}" content="{html.escape(content, quote=True)}">'


def is_url(s: str) -> bool:
    return s.startswith(("http://", "https://"))


def pdf_url(cfg: dict) -> str:
    """A URL "pdf" (e.g. the journal's copy) is linked as is; a local path is hosted as paper.pdf."""
    pdf = cfg.get("pdf", "").strip()
    if not pdf:
        return ""
    return pdf if is_url(pdf) else cfg["site_url"].rstrip("/") + "/paper.pdf"


def head_tags(cfg: dict, description: str) -> str:
    url = cfg["site_url"].rstrip("/") + "/"
    title = cfg["title"]
    image = url + cfg["image"] if cfg.get("image") else ""
    pdf = pdf_url(cfg)
    doi = cfg.get("doi", "").strip()

    tags = [
        meta("description", description),
        f'<link rel="canonical" href="{html.escape(url)}">',
        # Google Scholar (Highwire Press) tags
        meta("citation_title", title),
        *(meta("citation_author", a["name"]) for a in cfg["authors"]),
        meta("citation_publication_date", cfg["publication_date"]),
        meta("citation_journal_title", cfg["journal"]),
    ]
    if pdf:
        tags.append(meta("citation_pdf_url", pdf))
    if doi:
        tags.append(meta("citation_doi", doi))
    if cfg.get("keywords"):
        tags.append(meta("citation_keywords", "; ".join(cfg["keywords"])))
    # link previews
    tags += [
        meta("og:type", "article", "property"),
        meta("og:title", title, "property"),
        meta("og:description", description, "property"),
        meta("og:url", url, "property"),
        meta("twitter:card", "summary_large_image" if image else "summary"),
    ]
    if image:
        tags.append(meta("og:image", image, "property"))
    if cfg.get("google_site_verification"):
        tags.append(meta("google-site-verification", cfg["google_site_verification"]))

    ld = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "headline": title,
        "name": title,
        "description": description,
        "url": url,
        "datePublished": cfg["publication_date"],
        "author": [
            {
                "@type": "Person",
                "name": a["name"],
                **({"sameAs": f"https://orcid.org/{a['orcid']}"} if a.get("orcid") else {}),
                **({"affiliation": {"@type": "Organization", "name": a["affiliation"]}} if a.get("affiliation") else {}),
            }
            for a in cfg["authors"]
        ],
        "isPartOf": {"@type": "Periodical", "name": cfg["journal"]},
        "keywords": cfg.get("keywords", []),
    }
    if image:
        ld["image"] = image
    if doi:
        ld["sameAs"] = f"https://doi.org/{doi}"
    if pdf:
        ld["encoding"] = {"@type": "MediaObject", "contentUrl": pdf, "encodingFormat": "application/pdf"}
    if cfg.get("repo_url"):
        ld["isBasedOn"] = {"@type": "Dataset", "name": "Replication files", "url": cfg["repo_url"]}
    # "</" cannot appear inside a <script> element
    ld_json = json.dumps(ld, indent=1, ensure_ascii=False).replace("</", "<\\/")
    tags.append(f'<script type="application/ld+json">\n{ld_json}\n</script>')
    return "\n".join(tags) + "\n"


def strip_comments(page: str) -> str:
    """Drop comments from inline <style> and executable <script> blocks (not JSON data)."""

    def css(m: re.Match) -> str:
        return m.group(1) + re.sub(r"/\*.*?\*/", "", m.group(2), flags=re.S) + m.group(3)

    def js(m: re.Match) -> str:
        code = re.sub(r"/\*.*?\*/", "", m.group(2), flags=re.S)
        code = re.sub(r"^[ \t]*//[^\n]*\n", "", code, flags=re.M)  # whole-line comments
        code = re.sub(r"(?<=[;{}),])[ \t]*//[^\n]*", "", code)  # trailing comments after code
        return m.group(1) + code + m.group(3)

    page = re.sub(r"(<style>)(.*?)(</style>)", css, page, flags=re.S)
    return re.sub(r"(<script>)(.*?)(</script>)", js, page, flags=re.S)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--build", type=Path, default=Path("site/_build"))
    ap.add_argument("--config", type=Path, default=Path("site/publish.json"))
    ap.add_argument("--out", type=Path, default=Path("docs"))
    args = ap.parse_args()

    cfg = json.loads(args.config.read_text())
    page = (args.build / "index.html").read_text()

    if ROBOTS not in page:
        sys.exit(f"{args.build / 'index.html'}: noindex tag not found; has the build format changed?")
    m = re.search(r'<p class="subtitle">(.*?)</p>', page, re.S)
    if not m or not text_of(m.group(1)):
        sys.exit("no subtitle in the build to use as the meta description")
    description = text_of(m.group(1))

    page = strip_comments(page)
    page = page.replace(ROBOTS, head_tags(cfg, description), 1)
    page, n = re.subn(r"<title>.*?</title>", f"<title>{html.escape(cfg['title'])}</title>", page, count=1, flags=re.S)
    if n != 1:
        sys.exit("no <title> in the build")

    if args.out.exists():
        shutil.rmtree(args.out)
    shutil.copytree(args.build, args.out)

    pdf = cfg.get("pdf", "").strip()
    if pdf:
        if is_url(pdf):
            target = pdf
        else:
            shutil.copy2(pdf, args.out / "paper.pdf")
            target = "paper.pdf"
        # point the Materials "Paper (PDF)" button at the hosted or journal copy,
        # not GitHub's PDF viewer page
        page, n = re.subn(r'href="[^"]*/video_experiment\.pdf"', f'href="{html.escape(target)}"', page)
        if n == 0:
            print("warning: no link to video_experiment.pdf found in the page", file=sys.stderr)

    (args.out / "index.html").write_text(page)
    (args.out / ".nojekyll").write_text("")  # serve files as-is, no Jekyll processing
    print(f"wrote {args.out}/ for {cfg['site_url']}")


if __name__ == "__main__":
    main()
