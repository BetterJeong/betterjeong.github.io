"""글의 요약 카드 이미지(1200x630 PNG)를 만든다. 글자만 쓰고 다른 곳의 그림은 넣지 않는다.

사용법:
  python scripts/make_card.py _posts/<폴더>/<파일>.md \
      --point "12월 17일 2차 출시" --point "2차 라인업 4종" [--embed] [--font <글꼴 경로>]

- 이미지: assets/images/<YYMMDDNN>/card.png
- front matter에 header.og_image와 header.teaser를 넣는다 (검색·공유 미리보기 대표 이미지).
- --embed: 본문 첫 번째 '## ' 소제목 앞에 카드 이미지를 넣는다 (이미 있으면 건너뜀).
- --point: 카드에 넣을 핵심 정보 한 줄 (최대 3개, 한 줄 20자 안팎 권장).
- 필요: Pillow (python -m pip install pillow), 한글 글꼴.
  글꼴은 --font, 환경 변수 BLOG_CARD_FONT, 아래 FONT_CANDIDATES 순서로 찾는다.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from pathlib import Path

from postlib import ROOT, load_post

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    print("Pillow가 없다: python -m pip install pillow", file=sys.stderr)
    sys.exit(2)

W, H = 1200, 630
FONT_CANDIDATES = [
    "C:/Windows/Fonts/NotoSansKR-VF.ttf",
    "C:/Windows/Fonts/malgunbd.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/Library/Fonts/NotoSansKR-VF.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
]
# 카테고리별 강조색 (없으면 이름으로 고른다)
ACCENTS = ["#2f5fd0", "#0f8a6a", "#c2410c", "#7c3aed", "#be185d", "#0e7490", "#a16207"]
FIXED_ACCENT = {"Goods": "#e0569a", "Trend": "#2f5fd0", "AI": "#7c3aed"}


def find_font(explicit: str | None) -> str:
    for cand in [explicit, os.environ.get("BLOG_CARD_FONT"), *FONT_CANDIDATES]:
        if cand and Path(cand).exists():
            return cand
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts"
    for p in sorted(local.glob("NotoSansKR*")) if local.exists() else []:
        return str(p)
    print("한글 글꼴을 찾지 못했다. --font로 글꼴 파일을 지정한다.", file=sys.stderr)
    sys.exit(2)


class Fonts:
    def __init__(self, path: str):
        self.path = path
        self.cache: dict[tuple[int, int], ImageFont.FreeTypeFont] = {}

    def get(self, size: int, weight: int = 400) -> ImageFont.FreeTypeFont:
        key = (size, weight)
        if key not in self.cache:
            index = 1 if self.path.endswith(".ttc") and "CJK" in self.path else 0
            font = ImageFont.truetype(self.path, size, index=index)
            try:
                axes = font.get_variation_axes()
                if axes:
                    font.set_variation_by_axes([weight])
            except (OSError, AttributeError):
                pass
            self.cache[key] = font
        return self.cache[key]


def text_w(font: ImageFont.FreeTypeFont, text: str) -> float:
    return font.getlength(text)


def wrap(text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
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


def accent_for(category: str) -> str:
    if category in FIXED_ACCENT:
        return FIXED_ACCENT[category]
    h = int(hashlib.md5(category.encode("utf-8")).hexdigest(), 16)
    return ACCENTS[h % len(ACCENTS)]


def tint(hex_color: str, amount: float) -> tuple[int, int, int]:
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(round(c + (255 - c) * amount) for c in (r, g, b))  # type: ignore[return-value]


def draw_card(title: str, category: str, date: str, points: list[str], fonts: Fonts) -> Image.Image:
    accent = accent_for(category)
    img = Image.new("RGB", (W, H), "#eef1f5")
    d = ImageDraw.Draw(img)

    # 카드 판
    x0, y0, x1, y1 = 40, 40, W - 40, H - 40
    d.rounded_rectangle((x0, y0, x1, y1), radius=30, fill="#ffffff")
    strip_mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(strip_mask)
    md.rounded_rectangle((x0, y0, x1, y1), radius=30, fill=255)
    md.rectangle((x0 + 14, 0, W, H), fill=0)  # 카드 모서리 곡선 안쪽의 왼쪽 띠만 남긴다
    img.paste(Image.new("RGB", (W, H), accent), (0, 0), strip_mask)
    d.rounded_rectangle((x0, y0, x1, y1), radius=30, outline="#dfe4eb", width=2)
    left, right = x0 + 70, x1 - 70
    width = right - left

    # 카테고리 칩
    chip_font = fonts.get(26, 700)
    cw = text_w(chip_font, category)
    d.rounded_rectangle((left, 92, left + cw + 40, 140), radius=24, fill=tint(accent, 0.86))
    d.text((left + 20, 116), category, font=chip_font, fill=accent, anchor="lm")

    # 제목과 핵심 정보: 모두 들어갈 때까지 제목 글자를 줄이고, 가장 작게 해도 넘치면 핵심 정보를 줄인다
    top, bottom = 170, 504
    point_font = fonts.get(30, 500)
    point_lh, gap = 46, 22

    def need(n_lines: int, lh: int, n_pts: int) -> int:
        return n_lines * lh + (gap + n_pts * point_lh if n_pts else 0)

    sizes = (64, 58, 52, 46)
    layout = None
    for size in sizes:
        title_font = fonts.get(size, 800)
        lines, lh = wrap(title, title_font, width), round(size * 1.22)
        if len(lines) <= 3 and need(len(lines), lh, len(points)) <= bottom - top:
            layout = (title_font, lines, lh, list(points))
            break
    if layout is None:
        title_font = fonts.get(sizes[-1], 800)
        lines, lh = wrap(title, title_font, width), round(sizes[-1] * 1.22)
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

    y = top
    for line in lines:
        d.text((left, y), line, font=title_font, fill="#141821")
        y += lh
    y += gap
    for p in pts:
        cy = y + point_lh // 2 - 4
        d.ellipse((left, cy - 6, left + 12, cy + 6), fill=accent)
        shown = p
        while text_w(point_font, shown) > width - 28 and len(shown) > 1:
            shown = shown[:-2] + "…"
        d.text((left + 28, cy), shown, font=point_font, fill="#3a4150", anchor="lm")
        y += point_lh

    # 아래쪽 정보
    foot = fonts.get(24, 500)
    d.line((left, 520, right, 520), fill="#e6eaf0", width=2)
    d.text((left, 556), "betterjeong.github.io", font=foot, fill="#8a93a3", anchor="lm")
    d.text((right, 556), f"{date} 기준", font=foot, fill="#8a93a3", anchor="rm")
    return img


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


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post")
    ap.add_argument("--point", action="append", default=[], help="카드에 넣을 핵심 정보 한 줄 (최대 3개)")
    ap.add_argument("--title", help="카드 제목 (기본: 글 제목에서 [카테고리] 뺀 것)")
    ap.add_argument("--embed", action="store_true", help="본문 첫 소제목 앞에 카드 이미지를 넣는다")
    ap.add_argument("--font")
    args = ap.parse_args()

    path = Path(args.post).resolve()
    post = load_post(path)
    if post.error:
        print(f"front matter 오류: {post.error}", file=sys.stderr)
        return 1
    category = post.category or "Blog"
    title = args.title or re.sub(r"^\[[^\]]+\]\s*", "", str(post.data.get("title", "")))
    date = str(post.data.get("date", ""))[:10].replace("-", ".")
    points = [p.strip() for p in args.point if p.strip()][:3]

    fonts = Fonts(find_font(args.font))
    img = draw_card(title, category, date, points, fonts)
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
