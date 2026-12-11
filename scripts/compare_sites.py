"""두 빌드 결과 폴더(Jekyll _site 또는 Astro dist)를 비교해 기존 주소가 사라지지 않았는지, 새로 깨진 내부 링크가 없는지 검사한다.

사용법:
  python scripts/compare_sites.py <기준 빌드 폴더> <새 빌드 폴더>

- 기준 빌드에 있던 HTML 페이지 주소가 새 빌드에 없으면 오류 (삭제한 글은 redirect_from으로 연결해야 함)
- 새 빌드에서 새로 생긴 깨진 내부 링크는 오류 (기존부터 깨져 있던 링크는 참고로만 표시)
- 새 빌드 sitemap.xml의 주소가 실제로 없으면 오류
페이지 번호 목록(/page2/ 등)은 글 수에 따라 바뀌므로 비교에서 뺀다.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE_HOST = "betterjeong.github.io"
PAGINATION = re.compile(r"^/page\d+/$")


def page_urls(site: Path) -> set[str]:
    urls = set()
    for f in site.rglob("*.html"):
        rel = "/" + f.relative_to(site).as_posix()
        url = rel[: -len("index.html")] if rel.endswith("/index.html") or rel == "/index.html" else rel
        if not PAGINATION.match(url):
            urls.add(url)
    return urls


def exists(site: Path, path: str) -> bool:
    target = site / path.lstrip("/")
    if path.endswith("/"):
        return (target / "index.html").is_file()
    return target.is_file() or (target / "index.html").is_file() or Path(str(target) + ".html").is_file()


def internal_links(site: Path) -> set[tuple[str, str]]:
    """(링크가 있는 페이지, 깨진 링크 대상) 집합."""
    broken = set()
    attr = re.compile(r"""(?:href|src)\s*=\s*["']([^"'#?]+)[^"']*["']""", re.I)
    for f in site.rglob("*.html"):
        rel = "/" + f.relative_to(site).as_posix()
        html = f.read_text(encoding="utf-8", errors="replace")
        # 리다이렉트 페이지와 주석 안의 링크는 검사하지 않는다
        html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
        for m in attr.finditer(html):
            link = m.group(1).strip()
            parts = urlsplit(link)
            if parts.scheme and parts.scheme not in ("http", "https"):
                continue
            if parts.netloc and parts.netloc != SITE_HOST:
                continue
            path = unquote(parts.path)
            if not path.startswith("/"):
                continue  # 상대 경로는 테마가 거의 쓰지 않으므로 생략
            if not exists(site, path):
                broken.add((rel, path))
    return broken


def sitemap_locs(site: Path) -> list[str]:
    f = site / "sitemap.xml"
    if not f.is_file():
        return []
    return [unquote(urlsplit(u).path) for u in re.findall(r"<loc>([^<]+)</loc>", f.read_text(encoding="utf-8"))]


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    base, head = Path(sys.argv[1]), Path(sys.argv[2])
    errors: list[str] = []
    notes: list[str] = []

    base_urls, head_urls = page_urls(base), page_urls(head)
    removed = sorted(base_urls - head_urls)
    added = sorted(head_urls - base_urls)
    for url in removed:
        errors.append(f"기존 주소가 사라졌다: {url} (삭제·이동한 글이면 다른 글의 redirect_from에 추가)")

    base_broken, head_broken = internal_links(base), internal_links(head)
    for page, target in sorted(head_broken - base_broken):
        errors.append(f"새로 깨진 내부 링크: {page} → {target}")
    old_broken = head_broken & base_broken
    if old_broken:
        notes.append(f"기존부터 깨져 있던 내부 링크 {len(old_broken)}개 (이번 변경과 무관)")

    for path in sitemap_locs(head):
        if not exists(head, path):
            errors.append(f"sitemap.xml에 있지만 실제로 없는 주소: {path}")

    print(f"기준 페이지 {len(base_urls)}개 / 새 빌드 페이지 {len(head_urls)}개, 추가 {len(added)}개, 사라짐 {len(removed)}개")
    for url in added:
        print(f"  + {url}")
    for msg in notes:
        print(f"[참고] {msg}")
    for msg in errors:
        print(f"[오류] {msg}")
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(f"::error::{msg}")
    if not errors:
        print("주소 보존 검사 통과")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("## 주소 보존·내부 링크 검사\n\n")
            fh.write(f"- 기준 {len(base_urls)}개 → 새 빌드 {len(head_urls)}개 (추가 {len(added)}, 사라짐 {len(removed)})\n")
            for url in added:
                fh.write(f"- 추가: `{url}`\n")
            for msg in notes + errors:
                fh.write(f"- {msg}\n")
            fh.write("\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
