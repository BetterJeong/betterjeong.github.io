"""글의 요약 카드 이미지(1200x630 PNG)를 만든다. 글자와 둥근 사각형만 그리고 다른 곳의 그림은 넣지 않는다.

사이트와 같은 카테고리 파스텔 색 바탕에 흰 카드 한 장을 놓고 가운데 정렬로 쓴다. 장식은 넣지 않는다.
카테고리 색은 src/site.config.ts의 categoryTones와 src/styles/global.css의 .tone-* 색을 그대로 읽는다.

사용법:
  python scripts/make_card.py _posts/<폴더>/<파일>.md \
      --point "12월 17일 2차 출시" --point "2차 라인업 4종" [--embed] [--font <글꼴 경로>]
  python scripts/make_card.py --site-default
      → 대표 이미지가 없는 글과 홈의 공유 이미지(assets/images/og-default.png)를 다시 만든다

- 이미지: assets/images/<YYMMDDNN>/card.png
- front matter에 header.og_image와 header.teaser를 넣는다 (검색·공유 미리보기 대표 이미지).
- --embed: 본문 인사 문단 두 개 다음(그 전에 '## ' 소제목이 있으면 그 앞)에 카드 이미지를 넣는다 (이미 있으면 건너뜀).
- --point: 카드에 넣을 핵심 정보 한 줄 (최대 3개, 한 줄 20자 안팎 권장).
- 필요: Pillow (python -m pip install pillow), 한글 글꼴.
  글꼴은 --font, 환경 변수 BLOG_CARD_FONT, 아래 FONT_CANDIDATES 순서로 찾는다.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from postlib import ROOT, load_post

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:  # pragma: no cover
    print("Pillow가 없다: python -m pip install pillow", file=sys.stderr)
    sys.exit(2)

W, H = 1200, 630
SS = 2  # 2배 크기로 그린 뒤 줄여서 도형 가장자리를 부드럽게 한다
FONT_CANDIDATES = [
    "C:/Windows/Fonts/NotoSansKR-VF.ttf",
    "C:/Windows/Fonts/malgunbd.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/Library/Fonts/NotoSansKR-VF.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
]
# 사이트 기본 이미지 제목용 (홈 제목처럼 명조). 없으면 고딕으로 그린다
SERIF_CANDIDATES = [
    "C:/Windows/Fonts/NotoSerifKR-VF.ttf",
    "/Library/Fonts/NotoSerifKR-VF.ttf",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSerifCJK-Bold.ttc",
]
TONE_NAMES = ["pink", "teal", "purple", "amber", "blue", "green", "coral"]  # src/lib/posts.ts의 TONES와 같은 순서
FALLBACK_TONE = ("#fbeaf0", "#72243e", "#ed93b1")  # (바탕, 글자, 점) = 사이트 분홍
TITLE = "#1d1d22"  # global.css --text
TEXT = "#4a4452"
MUTED = "#8a8a94"  # global.css --text-3
SITE_DEFAULT = {
    "pill": "Better Jeong",
    "points": ["운영체제 · 알고리즘 · AI 공부 · 요즘 소식"],  # site.config.ts의 tagline과 맞춘다
    "footer": "betterjeong.github.io",
}


def find_font(explicit: str | None, candidates: list[str] = FONT_CANDIDATES, required: bool = True) -> str | None:
    for cand in [explicit, *candidates]:
        if cand and Path(cand).exists():
            return cand
    if candidates is FONT_CANDIDATES:
        local = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts"
        for p in sorted(local.glob("NotoSansKR*")) if local.exists() else []:
            return str(p)
    if required:
        print("한글 글꼴을 찾지 못했다. --font로 글꼴 파일을 지정한다.", file=sys.stderr)
        sys.exit(2)
    return None


class Fonts:
    def __init__(self, path: str):
        self.path = path
        self.cache: dict[tuple[int, int], ImageFont.FreeTypeFont] = {}

    def get(self, size: float, weight: int = 400) -> ImageFont.FreeTypeFont:
        """size는 최종 이미지 기준 픽셀. 2배로 그리므로 내부에서 SS를 곱한다."""
        key = (round(size * SS), weight)
        if key not in self.cache:
            index = 1 if self.path.endswith(".ttc") and "CJK" in self.path else 0
            font = ImageFont.truetype(self.path, key[0], index=index)
            try:
                axes = font.get_variation_axes()
                if axes:
                    lo, hi = axes[0].get("minimum", weight), axes[0].get("maximum", weight)
                    font.set_variation_by_axes([max(lo, min(hi, weight))])
            except (OSError, AttributeError):
                pass
            self.cache[key] = font
        return self.cache[key]


def text_w(font: ImageFont.FreeTypeFont, text: str) -> float:
    """최종 이미지 기준 글자 폭."""
    return font.getlength(text) / SS


def wrap(text: str, font: ImageFont.FreeTypeFont, width: float) -> list[str]:
    """공백 단위로 줄을 나누고, 한 단어가 너무 길면 글자 단위로 자른다."""
    lines: list[str] = []
    cur = ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if text_w(font, trial) <= width:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = ""
        for ch in word:
            if text_w(font, cur + ch) <= width:
                cur += ch
            else:
                lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    return lines


def ellipsize(text: str, font: ImageFont.FreeTypeFont, width: float) -> str:
    while text_w(font, text) > width and len(text) > 1:
        text = text[:-2] + "…"
    return text


# ───────── 색 ─────────

def rgb(hex_color: str) -> tuple[int, int, int]:
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def mix(a: str, b: str, t: float) -> str:
    """a에 b를 t만큼 섞은 색."""
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


def site_tones() -> dict[str, tuple[str, str, str]]:
    """global.css의 .tone-<이름> { --t-bg; --t-ink; --t-dot } (밝은 화면 값)."""
    try:
        css = (ROOT / "src" / "styles" / "global.css").read_text(encoding="utf-8")
    except OSError:
        return {}
    tones: dict[str, tuple[str, str, str]] = {}
    pat = r"\.tone-(\w+)\s*\{\s*--t-bg:\s*(#[0-9a-fA-F]{6});\s*--t-ink:\s*(#[0-9a-fA-F]{6});\s*--t-dot:\s*(#[0-9a-fA-F]{6});"
    for m in re.finditer(pat, css):
        tones.setdefault(m.group(1), (m.group(2), m.group(3), m.group(4)))
    return tones


def tone_name(category: str) -> str:
    """src/lib/posts.ts의 toneOf와 같은 규칙: categoryTones에 있으면 그 색, 없으면 이름으로 정한다."""
    try:
        cfg = (ROOT / "src" / "site.config.ts").read_text(encoding="utf-8")
        block = re.search(r"categoryTones:\s*\{(.*?)\}", cfg, re.S)
    except OSError:
        block = None
    if block:
        for m in re.finditer(r"""(?:'([^']+)'|"([^"]+)"|([\w#]+))\s*:\s*'(\w+)'""", block.group(1)):
            if (m.group(1) or m.group(2) or m.group(3)) == category and m.group(4) in TONE_NAMES:
                return m.group(4)
    h = 0
    for ch in category.lower():
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return TONE_NAMES[h % len(TONE_NAMES)]


def tone_for(category: str | None) -> tuple[str, str, str]:
    tones = site_tones()
    name = tone_name(category) if category else "pink"
    return tones.get(name) or tones.get("pink") or FALLBACK_TONE


def P(*values: float) -> list[int]:
    return [round(v * SS) for v in values]


# ───────── 카드 ─────────

def draw_card(
    title: str,
    pill: str,
    points: list[str],
    footer: str,
    tone: tuple[str, str, str],
    fonts: Fonts,
    title_fonts: Fonts | None = None,
) -> Image.Image:
    """카테고리 색 바탕 위에 둥근 흰 카드 한 장. 알약(카테고리), 제목, 핵심 정보 줄, 주소를 가운데 정렬로 쓴다."""
    bg, ink, _dot = tone
    title_fonts = title_fonts or fonts
    img = Image.new("RGB", (W * SS, H * SS), bg)
    d = ImageDraw.Draw(img)

    # 옅은 그림자와 흰 카드
    x0, y0, x1, y1 = 60, 50, W - 60, H - 50
    shadow = Image.new("L", img.size, 0)
    ImageDraw.Draw(shadow).rounded_rectangle(P(x0, y0 + 10, x1, y1 + 10), radius=36 * SS, fill=60)
    shadow = shadow.filter(ImageFilter.GaussianBlur(14 * SS))
    img.paste(Image.new("RGB", img.size, mix(bg, ink, 0.3)), (0, 0), shadow)
    d.rounded_rectangle(P(x0, y0, x1, y1), radius=36 * SS, fill="#ffffff")

    # 위쪽 알약 (카테고리)
    pill_font = fonts.get(26, 700)
    pw = text_w(pill_font, pill) + 44
    d.rounded_rectangle(P((W - pw) / 2, 104, (W + pw) / 2, 150), radius=23 * SS, fill=bg)
    d.text(P(W / 2, 127), pill, font=pill_font, fill=ink, anchor="mm")

    # 제목과 핵심 정보: 모두 들어갈 때까지 제목 글자를 줄이고, 가장 작게 해도 넘치면 핵심 정보를 줄인다
    top, bottom, max_w = 176, 504, 920
    point_font = fonts.get(27, 500)
    point_lh, gap = 44, 26

    def need(n_lines: int, lh: float, n_pts: int) -> float:
        return n_lines * lh + (gap + n_pts * point_lh if n_pts else 0)

    sizes = (64, 58, 52, 46)
    layout = None
    for size in sizes:
        title_font = title_fonts.get(size, 800)
        lines, lh = wrap(title, title_font, max_w), size * 1.25
        if len(lines) <= 3 and need(len(lines), lh, len(points)) <= bottom - top:
            layout = (title_font, lines, lh, list(points))
            break
    if layout is None:
        title_font = title_fonts.get(sizes[-1], 800)
        lines, lh = wrap(title, title_font, max_w), sizes[-1] * 1.25
        if len(lines) > 3:
            lines = lines[:3]
            lines[-1] = lines[-1][:-1] + "…"
        pts = list(points)
        while pts and need(len(lines), lh, len(pts)) > bottom - top:
            pts.pop()
        layout = (title_font, lines, lh, pts)
    title_font, lines, lh, pts = layout
    if len(pts) < len(points):
        print(f"참고: 공간이 모자라 핵심 정보 {len(points) - len(pts)}개를 뺐다", file=sys.stderr)

    y = top + (bottom - top - need(len(lines), lh, len(pts))) / 2
    for line in lines:
        d.text(P(W / 2, y + lh / 2), line, font=title_font, fill=TITLE, anchor="mm")
        y += lh
    if pts:
        y += gap
        for p in pts:
            d.text(P(W / 2, y + point_lh / 2), ellipsize(p, point_font, max_w), font=point_font, fill=TEXT, anchor="mm")
            y += point_lh

    # 아래쪽: 주소·날짜
    d.text(P(W / 2, y1 - 44), footer, font=fonts.get(22, 500), fill=MUTED, anchor="mm")

    return img.resize((W, H), Image.LANCZOS)


def set_header(path: Path, image_url: str) -> str:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return "front matter를 찾지 못해 header를 넣지 않았다"
    fm = m.group(1)
    if re.search(r"^header:", fm, re.M):
        if image_url in fm:
            return "header에 이미 카드가 있다"
        return "header가 이미 있어 바꾸지 않았다. og_image·teaser를 직접 확인한다"
    block = f"\nheader:\n  og_image: {image_url}\n  teaser: {image_url}"
    new = f"---\n{fm.rstrip()}\n{block}\n---\n" + text[m.end():]
    path.write_text(new, encoding="utf-8", newline="\n")
    return "front matter에 header.og_image·teaser를 넣었다"


def embed(path: Path, image_url: str, alt: str) -> str:
    text = path.read_text(encoding="utf-8")
    if image_url in text.split("\n---\n", 1)[-1]:
        return "본문에 이미 카드가 있다"
    # 인사 문단 두 개 다음에 넣는다. 그 전에 '## ' 소제목이 나오면 소제목 앞에 넣는다.
    # (제목 '# ', 안내 인용문 '>', 주석 '<!--' 덩어리는 문단으로 세지 않는다)
    body_start = text.find("\n---\n") + 5
    blocks = [m.start() + body_start for m in re.finditer(r"(?:^[^\S\n]*\S.*(?:\n|$))+", text[body_start:], re.M)]
    at, paras = None, 0
    for i, start in enumerate(blocks):
        line = text[start:].lstrip()
        if line.startswith("## "):
            at = start
            break
        if line.startswith(("# ", ">", "<!--")):
            continue
        paras += 1
        if paras == 2:
            at = blocks[i + 1] if i + 1 < len(blocks) else None
            break
    if at is None:
        return "카드를 넣을 자리(인사 문단 두 개 다음)를 찾지 못해 넣지 않았다"
    tag = f"![{alt}]({image_url})\n\n"
    path.write_text(text[:at] + tag + text[at:], encoding="utf-8", newline="\n")
    return "본문 인사 문단 다음에 카드를 넣었다"


def site_title() -> str:
    try:
        cfg = (ROOT / "src" / "site.config.ts").read_text(encoding="utf-8")
        m = re.search(r"^\s*title:\s*'([^']+)'", cfg, re.M)
        if m:
            return m.group(1)
    except OSError:
        pass
    return "Done is better than perfect"


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post", nargs="?")
    ap.add_argument("--point", action="append", default=[], help="카드에 넣을 핵심 정보 한 줄 (최대 3개)")
    ap.add_argument("--title", help="카드 제목 (기본: 글 제목에서 [카테고리] 뺀 것)")
    ap.add_argument("--embed", action="store_true", help="본문 인사 문단 다음에 카드 이미지를 넣는다")
    ap.add_argument("--site-default", action="store_true", help="사이트 기본 공유 이미지(og-default.png)를 만든다")
    ap.add_argument("--font")
    args = ap.parse_args()

    fonts = Fonts(find_font(args.font) or "")

    if args.site_default:
        serif = find_font(None, SERIF_CANDIDATES, required=False)
        img = draw_card(
            site_title(),
            SITE_DEFAULT["pill"],
            SITE_DEFAULT["points"],
            SITE_DEFAULT["footer"],
            tone_for(None),
            fonts,
            Fonts(serif) if serif else None,
        )
        out = ROOT / "assets" / "images" / "og-default.png"
        img.save(out, optimize=True)
        print(out.relative_to(ROOT).as_posix())
        return 0

    if not args.post:
        ap.error("글 파일 경로가 필요하다 (사이트 기본 이미지는 --site-default)")
    path = Path(args.post).resolve()
    post = load_post(path)
    if post.error:
        print(f"front matter 오류: {post.error}", file=sys.stderr)
        return 1
    category = post.category or "Blog"
    title = args.title or re.sub(r"^\[[^\]]+\]\s*", "", str(post.data.get("title", "")))
    date = str(post.data.get("date", ""))[:10].replace("-", ".")
    points = [p.strip() for p in args.point if p.strip()][:3]

    img = draw_card(title, category, points, f"betterjeong.github.io  ·  {date}", tone_for(category), fonts)
    out = ROOT / "assets" / "images" / post.slug / "card.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    url = f"/assets/images/{post.slug}/card.png"
    print(out.relative_to(ROOT).as_posix())
    print(set_header(path, url), file=sys.stderr)
    if args.embed:
        print(embed(path, url, f"{title} 요약"), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
