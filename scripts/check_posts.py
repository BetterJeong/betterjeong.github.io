"""블로그 글 검사.

사용법:
  python scripts/check_posts.py                 # origin/master 이후 추가·수정된 글 검사 (커밋 전 변경 포함)
  python scripts/check_posts.py _posts/java/x.md # 지정한 글만 검사
  python scripts/check_posts.py --all           # 모든 글 검사 (보고용)
  python scripts/check_posts.py --check-links   # 바깥 링크 접속 확인까지 (경고만)

오류(error)가 하나라도 있으면 종료 코드 1. 경고(warning)는 사람이 판단한다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter

from postlib import (FILENAME_RE, ROOT, SITE_URL, all_post_paths, changed_post_paths,
                     default_base, exists_in, in_github_actions, load_post)

REQUIRED_KEYS = ["title", "excerpt", "categories", "date", "last_modified_at", "toc", "toc_sticky"]
KST = dt.timezone(dt.timedelta(hours=9))

# 초안 작성 중 남겨 두는 확인 표시. 남아 있으면 발행할 수 없다.
VERIFY_MARKERS = [r"<!--\s*VERIFY", r"\[\[VERIFY", r"TODO\(draft\)"]

# 글에 들어가면 안 되는 비밀 값 패턴 (로그·설정을 붙여 넣을 때 실수 방지)
SECRET_PATTERNS = {
    "AWS 액세스 키": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub 토큰": r"\bgh[pousr]_[A-Za-z0-9]{30,}\b",
    "Anthropic API 키": r"\bsk-ant-[A-Za-z0-9_\-]{20,}",
    "OpenAI API 키": r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}",
    "Google API 키": r"\bAIza[0-9A-Za-z_\-]{35}\b",
    "Slack 토큰": r"\bxox[abpors]-[A-Za-z0-9-]{10,}",
    "개인 키": r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    "JWT": r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
}
PRIVATE_IP = r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"


class Report:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, int | None, str]] = []

    def add(self, level: str, rel: str, line: int | None, msg: str) -> None:
        self.items.append((level, rel, line, msg))

    def errors(self) -> int:
        return sum(1 for i in self.items if i[0] == "error")

    def emit(self) -> None:
        if not self.items:
            print("문제 없음")
        for level, rel, line, msg in self.items:
            label = {"error": "오류", "warning": "경고", "notice": "참고"}[level]
            loc = f"{rel}:{line}" if line else rel
            print(f"[{label}] {loc} {msg}")
            if in_github_actions():
                where = f"file={rel}" + (f",line={line}" if line else "")
                print(f"::{level} {where}::{msg}")
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write("## 글 검사\n\n")
                if not self.items:
                    fh.write("문제 없음\n\n")
                else:
                    fh.write("| 수준 | 위치 | 내용 |\n|---|---|---|\n")
                    for level, rel, line, msg in self.items:
                        loc = f"{rel}:{line}" if line else rel
                        cell = msg.replace("|", "\\|")
                        fh.write(f"| {level} | `{loc}` | {cell} |\n")
                    fh.write("\n")


def as_date(value) -> dt.date | None:
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", value.strip())
        if m:
            return dt.date(*map(int, m.groups()))
    return None


def plain_text(body: str) -> str:
    """중복 비교용: 코드 블록·마크다운 기호·공백을 걷어낸 본문."""
    text = re.sub(r"```.*?```", " ", body, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[#>*`|_\-\\$]", " ", text)
    return re.sub(r"\s+", "", text)


def shingles(text: str, n: int = 5) -> set[str]:
    return {text[i:i + n] for i in range(max(len(text) - n + 1, 0))}


def line_of(body_line: int, body: str, index: int) -> int:
    return body_line + body.count("\n", 0, index)


def check_post(post, report: Report, known_categories: set[str], mode: str) -> None:
    """mode: new(새 글, 모든 검사) / changed(수정된 기존 글, 오류 위주) / all(전체 구조 점검)"""
    rel = post.rel
    strict = mode == "new"
    if post.error:
        report.add("error", rel, 1, f"front matter 오류: {post.error}")
        return
    data, body = post.data, post.body

    m = FILENAME_RE.match(post.path.name)
    if not m:
        report.add("error", rel, None, "파일 이름은 YYYY-MM-DD-YYMMDDNN.md 형식이어야 한다 (이름이 곧 주소가 됨)")
    for key in REQUIRED_KEYS:
        if key not in data or data[key] in (None, ""):
            report.add("error", rel, 1, f"front matter에 '{key}'가 없다")

    cats = data.get("categories")
    if cats is not None and not (isinstance(cats, list) and len(cats) == 1):
        report.add("error", rel, 1, "categories는 항목 하나짜리 목록이어야 한다 (예: categories:\\n  - Java)")
    cat = post.category
    if strict and cat and known_categories and cat not in known_categories:
        level = "warning"
        msg = f"새 카테고리 '{cat}' → 주소가 /{cat.lower()}/{post.slug}/ 가 된다. 기존 카테고리: {', '.join(sorted(known_categories))}"
        if re.search(r"[^a-z0-9-]", cat.lower()):
            msg += " (공백·특수문자는 주소에서 %20 같은 형태로 인코딩되므로 피하는 것이 좋다)"
        report.add(level, rel, 1, msg)

    date = as_date(data.get("date"))
    modified = as_date(data.get("last_modified_at"))
    if data.get("date") is not None and date is None:
        report.add("error", rel, 1, "date 형식은 YYYY-MM-DD여야 한다")
    if m and date and (m.group(1), m.group(2), m.group(3)) != (f"{date.year:04d}", f"{date.month:02d}", f"{date.day:02d}"):
        report.add("error", rel, 1, "파일 이름의 날짜와 front matter의 date가 다르다")
    if m and (m.group(1)[2:], m.group(2), m.group(3)) != (m.group(4), m.group(5), m.group(6)):
        report.add("error", rel, None, "파일 이름 끝의 YYMMDDNN 날짜가 앞의 날짜와 다르다")
    if date and modified and modified < date:
        report.add("error", rel, 1, "last_modified_at이 date보다 이르다")
    today = dt.datetime.now(KST).date()
    if strict and date and date > today:
        report.add("warning", rel, 1, f"date({date})가 미래다. future: true 설정이라 병합하면 바로 공개된다")

    desc = data.get("description")
    if isinstance(desc, str) and desc.strip():
        if not 40 <= len(desc) <= 160:
            report.add("warning", rel, 1, f"description 길이 {len(desc)}자 (권장 40~160자)")
    elif strict:
        report.add("warning", rel, 1, "description이 없다. 검색 결과에 쓰일 1~2문장 요약(40~160자)을 권장")

    tags = data.get("tags")
    if tags is None:
        if strict:
            report.add("warning", rel, 1, "tags가 없다. 부제와 따로, 다른 글과 같이 쓸 넓은 주제어 2~5개를 단다 "
                       "(지금 쓰는 태그: python scripts/new_post.py --list-tags)")
    elif not isinstance(tags, list) or not tags or any(str(t).strip() == "" for t in tags):
        report.add("error", rel, 1, "tags는 비어 있지 않은 목록이어야 한다 (예: tags:\n  - PyTorch\n  - 딥러닝)")
    else:
        names = [str(t).strip() for t in tags]
        for name in names:
            if "/" in name or name.startswith("."):
                report.add("error", rel, 1, f"태그 '{name}': '/'가 들어가거나 '.'으로 시작하면 태그 주소를 만들 수 없다")
        lowered = Counter(n.lower() for n in names)
        for name, n in lowered.items():
            if n > 1:
                report.add("warning", rel, 1, f"태그 '{name}'가 두 번 들어 있다")
        if strict and len(names) > 5:
            report.add("warning", rel, 1, f"태그가 {len(names)}개다. 2~5개를 권장")

    if data.get("ai_assisted") not in (None, True, False):
        report.add("error", rel, 1, "ai_assisted는 true 또는 false여야 한다")
    if data.get("align") not in (None, "left", "center"):
        report.add("error", rel, 1, "align은 center 또는 left여야 한다")

    # 본문 검사 (all 모드는 구조만 본다)
    if mode == "all":
        return
    text_len = len(plain_text(body))
    if strict and text_len < 600:
        report.add("warning", rel, None, f"본문이 짧다 (코드 제외 약 {text_len}자). 직접 겪은 맥락·결과를 보강할 것")

    for pat in VERIFY_MARKERS:
        for mm in re.finditer(pat, body):
            report.add("error", rel, line_of(post.body_line, body, mm.start()), "확인 표시(VERIFY/TODO)가 남아 있다. 사실 확인 후 지울 것")
    for name, pat in SECRET_PATTERNS.items():
        for mm in re.finditer(pat, body):
            report.add("error", rel, line_of(post.body_line, body, mm.start()), f"{name}로 보이는 값이 있다. 지우거나 가릴 것")
    for mm in re.finditer(PRIVATE_IP, body):
        report.add("warning", rel, line_of(post.body_line, body, mm.start()), f"내부 IP({mm.group(0)})가 있다. 회사·개인 환경 정보가 아닌지 확인")

    fences = list(re.finditer(r"^(\s*)(```+|~~~+)(.*)$", body, flags=re.M))
    if len(fences) % 2:
        report.add("error", rel, line_of(post.body_line, body, fences[-1].start()), "코드 블록(```)이 닫히지 않았다")
    for i, f in enumerate(fences):
        if strict and i % 2 == 0 and not f.group(3).strip():
            report.add("warning", rel, line_of(post.body_line, body, f.start()), "코드 블록에 언어 표시가 없다 (예: ```java)")

    for mm in re.finditer(r"!\[([^\]]*)\]\(([^)\s]+)[^)]*\)", body):
        alt, src = mm.group(1), mm.group(2)
        line = line_of(post.body_line, body, mm.start())
        if strict and not alt.strip():
            report.add("warning", rel, line, "이미지 대체 텍스트(alt)가 비어 있다")
        if src.startswith("/") and not (ROOT / src.lstrip("/").split("?")[0]).exists():
            report.add("error", rel, line, f"이미지 파일이 없다: {src}")
    for mm in re.finditer(r"<img\b[^>]*>", body):
        if strict and not re.search(r"\balt\s*=\s*\"[^\"]+\"", mm.group(0)):
            report.add("warning", rel, line_of(post.body_line, body, mm.start()), "<img>에 alt가 없다")



def tag_key(tag) -> str:
    """표기만 다른 태그를 찾을 때 쓰는 값: 소문자, 공백·가운뎃점·하이픈 제거."""
    return re.sub(r"[\s·\-_]+", "", str(tag).strip().lower())


def check_tag_spelling(targets, posts, report: Report) -> None:
    """다른 글과 표기만 다른 태그(코딩테스트 / 코딩 테스트, pytorch / PyTorch)를 알려 준다."""
    target_rels = {t.rel for t in targets}
    spellings: dict[str, Counter] = {}
    for p in posts:
        if p.error or p.rel in target_rels or not isinstance(p.data.get("tags"), list):
            continue
        for tag in p.data["tags"]:
            spellings.setdefault(tag_key(tag), Counter())[str(tag).strip()] += 1
    for post in targets:
        if post.error or not isinstance(post.data.get("tags"), list):
            continue
        for tag in post.data["tags"]:
            name = str(tag).strip()
            known = spellings.get(tag_key(name))
            if known and name not in known:
                usual = known.most_common(1)[0][0]
                report.add("warning", post.rel, 1, f"태그 '{name}': 다른 글은 '{usual}'로 쓴다. 같은 표기로 맞출 것")


def check_duplicates(targets, posts, report: Report) -> None:
    sigs = {p.rel: shingles(plain_text(p.body)) for p in posts if not p.error}
    titles = Counter(str(p.data.get("title", "")).strip() for p in posts if not p.error)
    for post in targets:
        if post.error:
            continue
        title = str(post.data.get("title", "")).strip()
        if title and titles[title] > 1:
            report.add("warning", post.rel, 1, "같은 제목의 글이 이미 있다")
        mine = sigs.get(post.rel) or set()
        if len(mine) < 50:
            continue
        best = []
        for rel, other in sigs.items():
            if rel == post.rel or not other:
                continue
            inter = len(mine & other)
            if not inter:
                continue
            containment = inter / len(mine)
            jaccard = inter / len(mine | other)
            best.append((containment, jaccard, rel))
        best.sort(reverse=True)
        if best:
            containment, jaccard, rel = best[0]
            if containment >= 0.6:
                report.add("error", post.rel, None, f"{rel}와 본문이 {containment:.0%} 겹친다. 같은 내용을 다시 쓰고 있지 않은지 확인")
            elif containment >= 0.35:
                report.add("warning", post.rel, None, f"{rel}와 본문이 {containment:.0%} 겹친다. 기존 글을 보강하거나 링크로 연결하는 편이 나은지 검토")


def check_links(targets, report: Report) -> None:
    seen: dict[str, str | None] = {}
    for post in targets:
        if post.error:
            continue
        for mm in re.finditer(r"https?://[^\s)\"'<>\]]+", post.body):
            url = mm.group(0).rstrip(".,")
            if url.startswith(SITE_URL):
                continue
            if url not in seen:
                seen[url] = probe(url)
            problem = seen[url]
            if problem:
                report.add("warning", post.rel, line_of(post.body_line, post.body, mm.start()), f"링크 확인 필요: {url} ({problem})")


def probe(url: str) -> str | None:
    headers = {"User-Agent": "Mozilla/5.0 (blog link check)"}
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status < 400:
                    return None
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403, 429):
                return None  # 봇 차단·인증 필요: 접속 자체는 됨
            if method == "GET":
                return f"HTTP {exc.code}"
        except Exception as exc:  # noqa: BLE001 - 네트워크 오류는 모두 경고로 보고
            if method == "GET":
                return type(exc).__name__
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="검사할 글 (생략하면 base 이후 바뀐 글)")
    ap.add_argument("--base", default=None, help="비교 기준 브랜치 (기본: origin/master)")
    ap.add_argument("--all", action="store_true", help="모든 글을 검사")
    ap.add_argument("--check-links", action="store_true", help="바깥 링크 접속 확인")
    args = ap.parse_args()

    posts = [load_post(p) for p in all_post_paths()]
    by_path = {p.path.resolve(): p for p in posts}
    report = Report()

    if args.all:
        targets, deleted = posts, []
    elif args.files:
        targets = [by_path.get((ROOT / f).resolve()) or load_post((ROOT / f).resolve()) for f in args.files]
        deleted = []
    else:
        paths, deleted = changed_post_paths(args.base or default_base())
        targets = [by_path[p.resolve()] for p in paths if p.resolve() in by_path]

    base = args.base or default_base()
    is_new = {t.rel: not exists_in(base, t.rel) for t in targets}
    known = {p.category for p in posts if p.category and not is_new.get(p.rel, False)}

    # 주소 충돌: 같은 카테고리·같은 YYMMDDNN
    urls = Counter(p.url for p in posts if p.url)
    for post in targets:
        if post.url and urls[post.url] > 1:
            report.add("error", post.rel, None, f"다른 글과 주소가 겹친다: {post.url}")

    for post in targets:
        mode = "all" if args.all else ("new" if is_new[post.rel] else "changed")
        check_post(post, report, known, mode)
    check_tag_spelling(targets, posts, report)
    if not args.all:
        check_duplicates([t for t in targets if is_new[t.rel]], posts, report)
    if args.check_links:
        check_links(targets, report)
    for rel in deleted:
        report.add("notice", rel, None, "삭제된 글. 옛 주소는 다른 글의 redirect_from으로 연결해야 한다 (빌드 비교에서 확인)")

    print(f"검사 대상 글 {len(targets)}개" + (f", 삭제 {len(deleted)}개" if deleted else ""))
    report.emit()
    return 1 if report.errors() else 0


if __name__ == "__main__":
    sys.exit(main())
