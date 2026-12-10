"""Build the GitHub Pages version into site/: python3 pages/build.py

The pages are the normal frontend plus browser-backend.js, which runs the Python
backend in the browser. Preview with: python3 -m http.server 8001 --directory site
"""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
PACKAGE = ROOT / "backend" / "museum"
SITE = ROOT / "site"
BACKEND_TAG = '<script src="static/js/browser-backend.js"></script>\n  '


def page(source, script, changes=()):
    html = (FRONTEND / source).read_text(encoding="utf-8")
    tag = '<script src="%s"></script>' % script
    for old, new in [(tag, BACKEND_TAG + tag), *changes]:
        if html.count(old) != 1:
            raise SystemExit("pages/build.py: could not find %r in %s" % (old, source))
        html = html.replace(old, new)
    return html


def main():
    shutil.rmtree(SITE, ignore_errors=True)
    shutil.copytree(FRONTEND, SITE / "static", ignore=shutil.ignore_patterns("*.html", ".DS_Store"))
    shutil.copy(ROOT / "pages" / "browser-backend.js", SITE / "static" / "js" / "browser-backend.js")

    bundle = {
        "package": {path.name: path.read_text(encoding="utf-8") for path in sorted(PACKAGE.glob("*.py"))},
        "media": sorted(path.name for path in (SITE / "static" / "media").iterdir() if path.is_file()),
    }
    (SITE / "static" / "py").mkdir()
    (SITE / "static" / "py" / "museum.json").write_text(json.dumps(bundle), encoding="utf-8")

    (SITE / "index.html").write_text(
        page("kiosk.html", "static/js/kiosk.js", [('href="staff"', 'href="staff.html"')]), encoding="utf-8")
    (SITE / "staff.html").write_text(page("staff.html", "static/js/staff.js", [(
        "Changes are saved to the central database and appear on every kiosk straight away.",
        "Online demo: your changes are saved only in this browser, so feel free to try anything.")]),
        encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    print("Built %s" % SITE)


if __name__ == "__main__":
    main()
