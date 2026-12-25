"""Validate the multilingual static HTML, language relationships, and sitemap after build."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote
import sys
import xml.etree.ElementTree as ET

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
HOST = "https://betterjeong.github.io"
LANGS = {"": "ko", "en": "en", "ja": "ja", "zh": "zh-Hans"}


class Page(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.lang = None
        self.canonical = None
        self.hreflang = {}
        self.anchors = set()
        self.feed(data)

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "html":
            self.lang = attr.get("lang")
        elif tag == "link" and attr.get("rel") == "canonical":
            self.canonical = attr.get("href")
        elif tag == "link" and attr.get("rel") == "alternate" and attr.get("hreflang"):
            self.hreflang[attr["hreflang"]] = attr.get("href")
        elif tag == "a":
            self.anchors.add(attr.get("href"))


def read(path):
    file = ROOT / unquote(path.strip("/")) / "index.html"
    assert file.is_file(), f"Missing {path}"
    return Page(file.read_text(encoding="utf-8"))


def route(locale, suffix):
    return ("/" + locale if locale else "") + suffix


suffixes = ["/", "/about/", "/categories/", "/tags/", "/baekjoon/24111201/"]
for suffix in suffixes:
    expected = {lang: HOST + route(locale, suffix) for locale, lang in LANGS.items()}
    expected["x-default"] = HOST + suffix
    for locale, lang in LANGS.items():
        path = route(locale, suffix)
        page = read(path)
        assert page.lang == lang, (path, page.lang, lang)
        assert page.canonical == HOST + path, (path, page.canonical)
        assert page.hreflang == expected, (path, page.hreflang, expected)
        for target in LANGS:
            if target != locale:
                assert route(target, suffix) in page.anchors, (path, target)
        if locale and suffix == "/baekjoon/24111201/":
            assert suffix in page.anchors, f"Missing Korean original {path}"

for locale, lang in LANGS.items():
    path = route(locale, "/search/")
    assert read(path).lang == lang, f"Search locale mismatch: {path}"

sitemap = ET.parse(ROOT / "sitemap.xml")
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
urls = [element.text for element in sitemap.findall(".//s:loc", ns)]
assert len(urls) == len(set(urls)), "Duplicate sitemap URL"
for suffix in suffixes:
    for locale in LANGS:
        assert HOST + route(locale, suffix) in urls, f"Missing sitemap entry: {locale}{suffix}"
for locale in LANGS:
    assert HOST + route(locale, "/search/") not in urls, "Search should not be indexed"
# Derive every published translation group from the content files, not only
# the original sample. Find the preserved Korean canonical route by source slug
# in the built site, including categories containing spaces or special characters.
import re

groups = {}
for file in Path("_translations/posts").glob("**/*.md"):
    sections = file.read_text(encoding="utf-8").split("---", 2)
    assert len(sections) == 3 and not sections[0].strip(), f"Invalid front matter: {file}"
    meta = sections[1]
    if not re.search(r"(?m)^published:\s*true\s*$", meta):
        continue
    source = re.search(r"""(?m)^source_id:[ \t]*["']?(\d{4}-\d{2}-\d{2}-\d{8})["']?[ \t]*$""", meta)
    language = re.search(r"""(?m)^lang:[ \t]*["']?(en|ja|zh)["']?[ \t]*$""", meta)
    assert source and language, f"Missing source_id or lang: {file}"
    group = groups.setdefault(source.group(1), set())
    assert language.group(1) not in group, f"Duplicate translation: {file}"
    group.add(language.group(1))

for source_id, translations in groups.items():
    slug = source_id[11:]
    originals = []
    for file in ROOT.glob(f"*/{slug}/index.html"):
        page = Page(file.read_text(encoding="utf-8"))
        if page.canonical and page.lang == "ko":
            suffix = urlparse(page.canonical).path
            if unquote(suffix).strip("/") == file.relative_to(ROOT).parent.as_posix():
                originals.append(suffix)
    assert len(originals) == 1, (source_id, originals)
    suffix = originals[0]
    locales = ["", *sorted(translations)]
    expected = {LANGS[locale]: HOST + route(locale, suffix) for locale in locales}
    expected["x-default"] = HOST + suffix
    indexed = HOST + suffix in urls
    for locale in locales:
        path = route(locale, suffix)
        page = read(path)
        assert page.lang == LANGS[locale], (path, page.lang)
        assert page.canonical == HOST + path, (path, page.canonical)
        assert page.hreflang == expected, (path, page.hreflang, expected)
        assert all(route(other, suffix) in page.anchors for other in locales if other != locale), path
        assert (HOST + path in urls) == indexed, f"Translation sitemap mismatch: {path}"
print(f"Validated {len(groups)} translated post groups ({sum(map(len, groups.values()))} translations).")

print("Multilingual HTML, links, metadata and sitemap verified.")
