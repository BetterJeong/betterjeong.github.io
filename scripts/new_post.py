"""새 글 파일을 기존 규칙(파일 이름·폴더·front matter)에 맞춰 만든다.

사용법:
  python scripts/new_post.py --category "Java" --title "[Java] 제목" --excerpt "짧은 부제" \
      [--description "검색 결과용 1~2문장 요약"] [--date 2026-12-10] [--ai-assisted] [--align left]

- 파일 이름: YYYY-MM-DD-YYMMDDNN.md (NN은 같은 날짜의 다음 번호). 이 이름이 곧 주소가 된다.
- 폴더: 같은 카테고리의 기존 글이 있는 _posts/<폴더>/ (없으면 카테고리를 소문자·하이픈으로 바꾼 이름)
- 주소: /<카테고리 소문자>/<YYMMDDNN>/
- 본문 정렬: 기본은 가운데 정렬(align: center, 네이버 블로그처럼). --align left면 왼쪽 정렬
만든 파일 경로를 출력한다. 이미 있는 파일은 덮어쓰지 않는다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from collections import Counter

from postlib import POSTS_DIR, ROOT, all_post_paths, load_post

KST = dt.timezone(dt.timedelta(hours=9))


def yaml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--category", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--excerpt", required=True)
    ap.add_argument("--description")
    ap.add_argument("--date", help="YYYY-MM-DD (기본: 오늘, 한국 시간)")
    ap.add_argument("--ai-assisted", action="store_true", help="AI 도움을 받아 작성한 글로 표시")
    ap.add_argument("--align", choices=["center", "left"], default="center", help="본문 정렬 (기본: center)")
    args = ap.parse_args()

    date = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(KST).date()
    posts = [load_post(p) for p in all_post_paths()]

    dirs = Counter(p.path.parent.name for p in posts if p.category == args.category)
    if dirs:
        folder = dirs.most_common(1)[0][0]
    else:
        folder = re.sub(r"[^a-z0-9]+", "-", args.category.lower()).strip("-") or "etc"
        print(f"참고: 새 카테고리 '{args.category}' → 주소는 /{args.category.lower()}/... 가 된다", file=sys.stderr)

    prefix = date.strftime("%y%m%d")
    used = {p.slug for p in posts}
    for n in range(1, 100):
        slug = f"{prefix}{n:02d}"
        if slug not in used:
            break
    else:
        print("같은 날짜에 글이 너무 많다", file=sys.stderr)
        return 1

    path = POSTS_DIR / folder / f"{date.isoformat()}-{slug}.md"
    if path.exists():
        print(f"이미 있는 파일: {path}", file=sys.stderr)
        return 1

    lines = [
        "---",
        f"title: {yaml_str(args.title)}",
        f"excerpt: {yaml_str(args.excerpt)}",
    ]
    if args.description:
        lines.append(f"description: {yaml_str(args.description)}")
    lines += [
        "",
        "categories:",
        f"  - {args.category}",
        "",
        "toc: false",
        "toc_sticky: false",
        "",
        f"date: {date.isoformat()}",
        f"last_modified_at: {date.isoformat()}",
    ]
    if args.ai_assisted:
        lines.append("ai_assisted: true")
    if args.align == "center":
        lines.append("align: center")
    lines += ["---", "", ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(path.relative_to(ROOT).as_posix())
    print(f"주소: /{args.category.lower()}/{slug}/", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
