"""IndexNow로 검색엔진(빙·네이버 등)에 새로 생기거나 바뀐 주소를 알린다. 표준 라이브러리만 사용한다.

배포 작업(.github/workflows/deploy.yml)이 두 번에 나눠 부른다.

  python scripts/indexnow.py pick --old 이전사이트맵.xml --new dist/sitemap.xml [--all]
      배포 전 사이트맵과 새 사이트맵을 비교해 새 주소와 lastmod가 바뀐 주소를 고른다.
      GITHUB_OUTPUT이 있으면 거기에 urls=<JSON 배열>을 쓰고, 없으면 화면에 출력한다.
      --all이면 새 사이트맵의 모든 주소를 고른다 (처음 한 번 전체를 알릴 때).

  python scripts/indexnow.py send --urls '<JSON 배열>' [--dry-run]
      배포가 끝난 뒤 키 파일이 사이트에 올라가 있는지 확인하고 api.indexnow.org로 보낸다.
      IndexNow에 참여한 검색엔진끼리 받은 주소를 서로 나눈다. 구글은 참여하지 않는다.

검색엔진 쪽 오류는 경고만 남기고 종료 코드 0으로 끝낸다 (배포는 이미 끝났으므로).
키는 공개 값이다. public/<KEY>.txt로 사이트에 그대로 나가야 검색엔진이 키를 확인할 수 있다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://betterjeong.github.io"
HOST = urlsplit(SITE_URL).hostname
KEY = "db70902341f1f0b76b4ca313aa1e7b8d"
KEY_FILE = ROOT / "public" / f"{KEY}.txt"
KEY_URL = f"{SITE_URL}/{KEY}.txt"
ENDPOINT = "https://api.indexnow.org/indexnow"
MAX_URLS = 10_000  # IndexNow 한 번 요청의 최대 주소 수
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
USER_AGENT = "betterjeong-blog-indexnow"

RESPONSES = {
    200: "접수됨",
    202: "접수됨 (검색엔진이 아직 키를 확인하는 중)",
    400: "요청 형식이 잘못됨",
    403: "키가 맞지 않음 (키 파일이 사이트에 없거나 내용이 다름)",
    422: "주소가 이 사이트 것이 아니거나 키와 맞지 않음",
    429: "너무 자주 보냄",
}


def warn(message: str) -> None:
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::warning title=IndexNow::{message}")
    else:
        print(f"경고: {message}")


def read_sitemap(path: str | Path) -> dict[str, str] | None:
    """사이트맵의 {주소: lastmod}. 파일이 없거나 읽을 수 없으면 None."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return None
    urls: dict[str, str] = {}
    for url in root.iter(f"{SITEMAP_NS}url"):
        loc = (url.findtext(f"{SITEMAP_NS}loc") or "").strip()
        if loc:
            urls[loc] = (url.findtext(f"{SITEMAP_NS}lastmod") or "").strip()
    return urls


def own_urls(urls: list[str]) -> list[str]:
    return [u for u in urls if urlsplit(u).hostname == HOST][:MAX_URLS]


def pick(old_path: str | None, new_path: str, everything: bool) -> list[str]:
    new = read_sitemap(new_path)
    if new is None:
        raise SystemExit(f"새 사이트맵을 읽지 못했습니다: {new_path}")
    if everything:
        return own_urls(list(new))
    old = read_sitemap(old_path) if old_path else None
    if old is None:
        # 비교할 기준이 없을 때 전체를 보내면 매번 같은 주소를 몰아서 보내게 되므로 이번에는 건너뛴다.
        warn("배포 전 사이트맵을 읽지 못해 이번 배포는 알리지 않습니다. "
             "전체를 알리려면 배포 작업을 수동 실행하며 indexnow_all을 고르세요.")
        return []
    return own_urls([u for u, lastmod in new.items() if old.get(u) != lastmod])


def write_output(urls: list[str]) -> None:
    line = "urls=" + json.dumps(urls, ensure_ascii=False)
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    print(f"IndexNow로 알릴 주소 {len(urls)}개")
    for u in urls:
        print(f"  {u}")
    if not output:
        print(line)


def fetch_text(url: str) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError):
        return None


def send(urls: list[str], dry_run: bool) -> None:
    urls = own_urls(urls)
    if not urls:
        print("알릴 주소가 없습니다.")
        return
    if not KEY_FILE.is_file() or KEY_FILE.read_text(encoding="utf-8").strip() != KEY:
        raise SystemExit(f"키 파일이 없거나 내용이 키와 다릅니다: {KEY_FILE.relative_to(ROOT)}")

    body = {"host": HOST, "key": KEY, "keyLocation": KEY_URL, "urlList": urls}
    print(f"IndexNow로 주소 {len(urls)}개를 알립니다.")
    for u in urls:
        print(f"  {u}")
    if dry_run:
        print("(--dry-run: 보내지 않음)")
        print(json.dumps(body, ensure_ascii=False, indent=2))
        return

    # 검색엔진은 keyLocation의 파일로 키를 확인한다. 배포 직후 파일이 보이는지 먼저 본다.
    live_key = fetch_text(f"{KEY_URL}?run={int(time.time())}")
    if live_key is None or live_key.strip() != KEY:
        warn(f"사이트에서 키 파일을 확인하지 못해 보내지 않았습니다: {KEY_URL}")
        return

    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": USER_AGENT},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status, text = resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, text = e.code, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as e:
        warn(f"IndexNow 서버에 연결하지 못했습니다: {e}")
        return

    meaning = RESPONSES.get(status, "알 수 없는 응답")
    if status in (200, 202):
        print(f"IndexNow 응답 {status}: {meaning}")
    else:
        warn(f"IndexNow 응답 {status}: {meaning} {text[:300]}".strip())


def main() -> None:
    parser = argparse.ArgumentParser(description="IndexNow로 바뀐 주소 알리기")
    sub = parser.add_subparsers(dest="command", required=True)
    p_pick = sub.add_parser("pick", help="이전·새 사이트맵을 비교해 알릴 주소 고르기")
    p_pick.add_argument("--old", help="배포 전 사이트맵 파일")
    p_pick.add_argument("--new", required=True, help="새로 빌드한 사이트맵 파일 (dist/sitemap.xml)")
    p_pick.add_argument("--all", action="store_true", help="새 사이트맵의 모든 주소를 고르기")
    p_send = sub.add_parser("send", help="고른 주소를 IndexNow로 보내기")
    p_send.add_argument("--urls", required=True, help="주소 JSON 배열")
    p_send.add_argument("--dry-run", action="store_true", help="보내지 않고 보낼 내용만 출력")
    args = parser.parse_args()

    if args.command == "pick":
        write_output(pick(args.old, args.new, args.all))
    else:
        try:
            urls = json.loads(args.urls)
        except json.JSONDecodeError as e:
            raise SystemExit(f"--urls가 JSON 배열이 아닙니다: {e}")
        if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
            raise SystemExit("--urls는 문자열 JSON 배열이어야 합니다.")
        send(urls, args.dry_run)


if __name__ == "__main__":
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
