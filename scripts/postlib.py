"""블로그 글(_posts) 공통 유틸리티. 표준 라이브러리만 사용한다.

front matter는 이 블로그에서 쓰는 단순한 YAML(키: 값, 목록, 한 단계 중첩)만 해석한다.
복잡한 YAML이 필요하면 Astro 빌드(npm run build)에서 최종 확인된다.
"""
from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "_posts"
SITE_URL = "https://betterjeong.github.io"
FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-(\d{2})(\d{2})(\d{2})(\d{2})\.md$")


class FrontMatterError(ValueError):
    pass


def _parse_scalar(raw: str):
    s = raw.strip()
    if s == "" or s in ("~", "null"):
        return None
    if s[0] == '"':
        end = s.rfind('"')
        if end <= 0:
            raise FrontMatterError(f"따옴표가 닫히지 않음: {raw!r}")
        return s[1:end].replace('\\"', '"').replace("\\\\", "\\")
    if s[0] == "'":
        end = s.rfind("'")
        if end <= 0:
            raise FrontMatterError(f"따옴표가 닫히지 않음: {raw!r}")
        return s[1:end].replace("''", "'")
    # 따옴표 없는 값의 줄 끝 주석 제거
    s = re.sub(r"\s+#.*$", "", s).strip()
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        return [_parse_scalar(x) for x in inner.split(",")] if inner else []
    low = s.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def parse_front_matter(text: str) -> tuple[dict, str, int]:
    """(front matter dict, 본문, 본문 시작 줄 번호)를 돌려준다."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontMatterError("파일이 '---' front matter로 시작하지 않음")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise FrontMatterError("front matter를 닫는 '---'가 없음") from None

    data: dict = {}
    current_key = None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        if indent == 0:
            m = re.match(r"^([A-Za-z0-9_\-]+)\s*:(.*)$", line)
            if not m:
                raise FrontMatterError(f"해석할 수 없는 줄: {raw!r}")
            key, rest = m.group(1), m.group(2)
            if rest.strip() == "" or rest.strip().startswith("#"):
                data[key] = None
                current_key = key
            else:
                data[key] = _parse_scalar(rest)
                current_key = None
            continue
        if current_key is None:
            raise FrontMatterError(f"들여쓴 줄의 상위 키가 없음: {raw!r}")
        if line.startswith("- "):
            if data[current_key] is None:
                data[current_key] = []
            if not isinstance(data[current_key], list):
                raise FrontMatterError(f"'{current_key}'에 목록과 하위 키가 섞여 있음")
            data[current_key].append(_parse_scalar(line[2:]))
        else:
            m = re.match(r"^([A-Za-z0-9_\-]+)\s*:(.*)$", line)
            if not m:
                raise FrontMatterError(f"해석할 수 없는 줄: {raw!r}")
            if data[current_key] is None:
                data[current_key] = {}
            if not isinstance(data[current_key], dict):
                raise FrontMatterError(f"'{current_key}'에 목록과 하위 키가 섞여 있음")
            data[current_key][m.group(1)] = _parse_scalar(m.group(2))
    body = "\n".join(lines[end + 1:])
    return data, body, end + 2


@dataclass
class Post:
    path: Path
    data: dict = field(default_factory=dict)
    body: str = ""
    body_line: int = 1
    error: str | None = None

    @property
    def rel(self) -> str:
        return self.path.relative_to(ROOT).as_posix()

    @property
    def slug(self) -> str:
        return self.path.stem[11:]

    @property
    def category(self) -> str | None:
        cats = self.data.get("categories")
        if isinstance(cats, list) and cats:
            return str(cats[0])
        if isinstance(cats, str):
            return cats
        return None

    @property
    def url(self) -> str | None:
        """글 주소(디코딩된 형태). src/lib/posts.ts의 postPath와 같은 규칙이다."""
        if not self.category:
            return None
        return f"/{self.category.lower()}/{self.slug}/"


def load_post(path: Path) -> Post:
    post = Post(path=path)
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        post.error = "UTF-8로 읽을 수 없음"
        return post
    try:
        post.data, post.body, post.body_line = parse_front_matter(text)
    except FrontMatterError as exc:
        post.error = str(exc)
    return post


def all_post_paths() -> list[Path]:
    return sorted(POSTS_DIR.rglob("*.md"))


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout


def changed_post_paths(base: str) -> tuple[list[Path], list[str]]:
    """base 이후 추가·수정된 글과 삭제된 글 목록 (커밋 전 변경과 새 파일 포함)."""
    changed: set[str] = set()
    deleted: set[str] = set()
    for out in (git("diff", "--name-status", f"{base}...HEAD", "--", "_posts"),
                git("diff", "--name-status", "HEAD", "--", "_posts")):
        for line in out.splitlines():
            parts = line.split("\t")
            status = parts[0]
            if status.startswith("D"):
                deleted.add(parts[1])
            elif status.startswith("R"):
                deleted.add(parts[1])
                changed.add(parts[2])
            elif parts[-1]:
                changed.add(parts[-1])
    for name in git("ls-files", "--others", "--exclude-standard", "_posts").splitlines():
        changed.add(name)
    paths = [ROOT / p for p in sorted(changed) if p.endswith(".md") and (ROOT / p).exists()]
    deleted -= {p.relative_to(ROOT).as_posix() for p in paths}
    return paths, sorted(deleted)


def exists_in(ref: str, rel: str) -> bool:
    """ref(브랜치) 시점에 해당 파일이 있었는지."""
    return subprocess.run(["git", "cat-file", "-e", f"{ref}:{rel}"], cwd=ROOT, capture_output=True).returncode == 0


def default_base() -> str:
    for ref in ("origin/master", "master"):
        if subprocess.run(["git", "rev-parse", "--verify", "-q", ref], cwd=ROOT, capture_output=True).returncode == 0:
            return ref
    return "HEAD"


def in_github_actions() -> bool:
    return os.environ.get("GITHUB_ACTIONS") == "true"
