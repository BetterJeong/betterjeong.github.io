"""글의 요약 카드 이미지(1200x630 PNG)를 만든다. 글자와 간단한 도형만 그리고 다른 곳의 그림은 넣지 않는다.

사이트 디자인(파스텔 색, 둥근 모양)에 맞춰 글의 카테고리 색으로 그린다.
카테고리 색은 src/site.config.ts의 categoryTones와 src/styles/global.css의 .tone-* 색을 그대로 읽는다.

사용법:
  python scripts/make_card.py _posts/<폴더>/<파일>.md \
      --point "12월 17일 2차 출시" --point "2차 라인업 4종" [--embed] [--font <글꼴 경로>]
  python scripts/make_card.py --site-default
      → 대표 이미지가 없는 글과 홈의 공유 이미지(assets/images/og-default.png)를 다시 만든다

- 이미지: assets/images/<YYMMDDNN>/card.png
- front matter에 header.og_image와 header.teaser를 넣는다 (검색·공유 미리보기 대표 이미지).
- --embed: 본문 첫 번째 '## ' 소제목 앞에 카드 이미지를 넣는다 (이미 있으면 건너뜀).
- --point: 카드에 넣을 핵심 정보 한 줄 (최대 3개, 한 줄 20자 안팎 권장).
- 필요: Pillow (python -m pip install pillow), 한글 글꼴.
  글꼴은 --font, 환경 변수 BLOG_CARD_FONT, 아래 FONT_CANDIDATES 순서로 찾는다.
"""
from __future__ import annotations

import argparse
import math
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
TEXT = "#4a4452"
LOGO = ROOT / "assets" / "images" / "flower_88x88.png"
SITE_DEFAULT = {
    "pill": "Better Jeong",
    "points": ["운영체제", "알고리즘", "AI 공부", "요즘 소식"],  # site.config.ts의 tagline과 맞춘다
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


# ───────── 도형 ─────────

def P(*values: float) -> list[int]:
    return [round(v * SS) for v in values]


def sparkle(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, fill: str) -> None:
    """네 갈래 반짝이."""
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        # 아스트로이드 곡선: 가운데가 오목한 반짝이 모양
        pts.append((cx + r * math.cos(t) ** 3, cy + r * math.sin(t) ** 3))
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)


def heart(d: ImageDraw.ImageDraw, cx: float, cy: float, size: float, fill: str) -> None:
    pts = []
    for i in range(64):
        t = 2 * math.pi * i / 64
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * size / 32, cy - (y + 2.5) * size / 32))
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)


def stitch_points(x0: float, y0: float, x1: float, y1: float, rad: float, step: float) -> list[tuple[float, float]]:
    """둥근 사각형 테두리를 따라 step 간격으로 찍을 점."""
    path: list[tuple[float, float]] = []

    def arc(cx: float, cy: float, a0: float, a1: float) -> None:
        for i in range(25):
            a = math.radians(a0 + (a1 - a0) * i / 24)
            path.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))

    arc(x1 - rad, y0 + rad, -90, 0)
    arc(x1 - rad, y1 - rad, 0, 90)
    arc(x0 + rad, y1 - rad, 90, 180)
    arc(x0 + rad, y0 + rad, 180, 270)
    path.append(path[0])
    total = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
    step = total / round(total / step)  # 시작점과 끝점이 겹치지 않게 간격을 맞춘다
    out, carry = [], 0.0
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        seg = math.dist((ax, ay), (bx, by))
        t = carry
        while t < seg:
            out.append((ax + (bx - ax) * t / seg, ay + (by - ay) * t / seg))
            t += step
        carry = t - seg
    return out


def paste_logo(img: Image.Image, x: float, y: float, size: float, color: str) -> bool:
    """사이트 로고(꽃 선화)를 color로 칠해서 붙인다."""
    if not LOGO.exists():
        return False
    src = Image.open(LOGO).convert("RGBA")
    # 꽃잎 안쪽이 흰색으로 채워져 있으므로 어두운 선만 남긴다 (투명도 × 어두운 정도)
    lines = Image.eval(src.convert("L"), lambda v: 255 - v)
    mask = Image.composite(lines, Image.new("L", src.size, 0), src.split()[-1])
    mask = mask.resize((round(size * SS),) * 2, Image.LANCZOS)
    img.paste(Image.new("RGB", mask.size, color), (round(x * SS), round(y * SS)), mask)
    return True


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
    bg, ink, dot = tone
    title_fonts = title_fonts or fonts
    img = Image.new("RGB", (W * SS, H * SS), bg)
    d = ImageDraw.Draw(img)

    # 바탕: 카드 뒤로 살짝 보이는 동그라미
    blob = mix(bg, dot, 0.3)
    for cx, cy, rad in ((92, 64, 130), (1146, 596, 170), (1168, 92, 52), (34, 566, 46)):
        d.ellipse(P(cx - rad, cy - rad, cx + rad, cy + rad), fill=blob)

    # 그림자와 흰 카드, 안쪽 점선 테두리
    x0, y0, x1, y1 = 64, 54, W - 64, H - 54
    shadow = Image.new("L", img.size, 0)
    ImageDraw.Draw(shadow).rounded_rectangle(P(x0, y0 + 12, x1, y1 + 12), radius=46 * SS, fill=80)
    shadow = shadow.filter(ImageFilter.GaussianBlur(16 * SS))
    img.paste(Image.new("RGB", img.size, mix(bg, ink, 0.35)), (0, 0), shadow)
    d.rounded_rectangle(P(x0, y0, x1, y1), radius=46 * SS, fill="#ffffff")
    stitch = mix("#ffffff", dot, 0.5)
    for px, py in stitch_points(x0 + 16, y0 + 16, x1 - 16, y1 - 16, 32, 15):
        d.ellipse(P(px - 2.2, py - 2.2, px + 2.2, py + 2.2), fill=stitch)

    # 반짝이·하트 장식 (오른쪽 위, 왼쪽 아래)
    sparkle(d, x1 - 96, y0 + 78, 26, dot)
    sparkle(d, x1 - 58, y0 + 122, 13, mix("#ffffff", dot, 0.55))
    d.ellipse(P(x1 - 138 - 5, y0 + 124 - 5, x1 - 138 + 5, y0 + 124 + 5), fill=mix("#ffffff", dot, 0.45))
    sparkle(d, x0 + 86, y1 - 96, 18, mix("#ffffff", dot, 0.6))
    heart(d, x0 + 126, y1 - 64, 22, mix("#ffffff", dot, 0.75))

    # 위쪽 알약 (카테고리)
    pill_font = fonts.get(26, 700)
    pw = text_w(pill_font, pill) + 46
    d.rounded_rectangle(P((W - pw) / 2, 98, (W + pw) / 2, 146), radius=24 * SS, fill=bg)
    d.text(P(W / 2, 122), pill, font=pill_font, fill=ink, anchor="mm")

    # 제목과 핵심 정보: 모두 들어갈 때까지 제목 글자를 줄이고, 가장 작게 해도 넘치면 핵심 정보를 줄인다
    top, bottom = 168, 486
    max_w, title_w = 860, 920  # 핵심 정보 칸 폭, 제목 칸 폭 (제목은 장식과 겹치지 않는 높이라 조금 더 넓다)
    chip_font = fonts.get(26, 600)
    chip_h, chip_gap, row_gap, chips_top = 50, 12, 12, 30
    chip_pad = 22 + 26 + 22  # 왼쪽 여백 + 하트 + 오른쪽 여백

    def chip_rows(pts: list[str]) -> list[list[tuple[str, float]]]:
        rows: list[list[tuple[str, float]]] = []
        cur: list[tuple[str, float]] = []
        cur_w = 0.0
        for p in pts:
            w = min(text_w(chip_font, p) + chip_pad, max_w)
            if cur and cur_w + chip_gap + w > max_w:
                rows.append(cur)
                cur, cur_w = [], 0.0
            cur_w += (chip_gap if cur else 0) + w
            cur.append((p, w))
        if cur:
            rows.append(cur)
        return rows

    def need(n_lines: int, lh: float, rows: list) -> float:
        return n_lines * lh + (chips_top + len(rows) * chip_h + (len(rows) - 1) * row_gap if rows else 0)

    sizes = (66, 60, 54, 48)
    layout = None
    for size in sizes:
        title_font = title_fonts.get(size, 800)
        lines, lh = wrap(title, title_font, title_w), size * 1.3
        rows = chip_rows(points)
        if len(lines) <= 3 and need(len(lines), lh, rows) <= bottom - top:
            layout = (size, title_font, lines, lh, rows)
            break
    if layout is None:
        size = sizes[-1]
        title_font = title_fonts.get(size, 800)
        lines, lh = wrap(title, title_font, title_w), size * 1.3
        if len(lines) > 3:
            lines = lines[:3]
            lines[-1] = lines[-1][:-1] + "…"
        pts = list(points)
        while pts and need(len(lines), lh, chip_rows(pts)) > bottom - top:
            pts.pop()
        if len(pts) < len(points):
            print(f"참고: 공간이 모자라 핵심 정보 {len(points) - len(pts)}개를 뺐다", file=sys.stderr)
        layout = (size, title_font, lines, lh, chip_rows(pts))
    size, title_font, lines, lh, rows = layout

    y = top + (bottom - top - need(len(lines), lh, rows)) / 2
    marker = mix(bg, dot, 0.35)
    for line in lines:
        lw = text_w(title_font, line)
        mid = y + lh / 2
        # 형광펜: 글자 아래쪽에 연한 카테고리 색
        d.rounded_rectangle(P((W - lw) / 2 - 10, mid + size * 0.06, (W + lw) / 2 + 10, mid + size * 0.44), radius=8 * SS, fill=marker)
        d.text(P(W / 2, mid), line, font=title_font, fill=ink, anchor="mm")
        y += lh

    if rows:
        y += chips_top
        chip_fill, chip_line = mix("#ffffff", bg, 0.55), mix("#ffffff", dot, 0.45)
        for row in rows:
            row_w = sum(w for _, w in row) + chip_gap * (len(row) - 1)
            x = (W - row_w) / 2
            for text, w in row:
                d.rounded_rectangle(P(x, y, x + w, y + chip_h), radius=chip_h / 2 * SS, fill=chip_fill, outline=chip_line, width=2 * SS)
                heart(d, x + 22 + 10, y + chip_h / 2, 20, dot)
                d.text(P(x + 22 + 26, y + chip_h / 2), ellipsize(text, chip_font, w - chip_pad), font=chip_font, fill=TEXT, anchor="lm")
                x += w + chip_gap
            y += chip_h + row_gap

    # 아래쪽: 로고 + 주소·날짜
    foot_font = fonts.get(22, 500)
    foot_color = mix(ink, "#ffffff", 0.3)
    logo, gap = 34, 10
    fw = logo + gap + text_w(foot_font, footer)
    fx, fy = (W - fw) / 2, y1 - 46
    if not paste_logo(img, fx, fy - logo / 2, logo, foot_color):
        fx -= (logo + gap) / 2
    d.text(P(fx + logo + gap, fy), footer, font=foot_font, fill=foot_color, anchor="lm")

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
    m = re.search(r"^## ", text, re.M)
    if not m:
        return "본문에 '## ' 소제목이 없어 카드를 넣지 않았다"
    tag = f"![{alt}]({image_url})\n\n"
    path.write_text(text[: m.start()] + tag + text[m.start():], encoding="utf-8", newline="\n")
    return "본문 첫 소제목 앞에 카드를 넣었다"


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
    ap.add_argument("--embed", action="store_true", help="본문 첫 소제목 앞에 카드 이미지를 넣는다")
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

    img = draw_card(title, category, points, f"betterjeong.github.io  ·  {date} 기준", tone_for(category), fonts)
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
