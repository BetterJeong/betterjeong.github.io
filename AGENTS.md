# AI 에이전트 작업 규칙

개인 기술 블로그 저장소다. Astro로 정적 사이트를 만들고, `master`에 올라오면
`.github/workflows/deploy.yml`이 빌드해 GitHub Pages(https://betterjeong.github.io)로 배포한다.
(2026-12까지는 Jekyll + Minimal Mistakes였다. 주소·글 파일 형식은 그때와 같다.)

## 구조

- `_posts/<폴더>/YYYY-MM-DD-YYMMDDNN.md` — 글. front matter 형식은 Jekyll 시절 그대로다.
- `_pages/*.md` — 소개·개인정보처리방침 (front matter의 `permalink`가 주소)
- `assets/images/` — 글 이미지·요약 카드·파비콘. `/assets/...` 주소로 그대로 나간다.
- `public/` — 그대로 복사되는 파일 (robots.txt, 검색엔진 소유 확인 파일). 검색엔진 등록 상태와 방법은 `docs/search-engines.md`
- `src/site.config.ts` — 사이트 설정 (제목, 주소, 글쓴이, 댓글, 통계, 애드센스, 카테고리 색)
- `src/lib/posts.ts` — 글 주소 규칙, 글 목록, 설명 문구
- `src/pages/` — 화면과 `feed.xml`·`sitemap.xml`·`ads.txt`·`llms.txt`. 태그 페이지는 `src/pages/tags/` (`/tags/`, `/tags/<태그 소문자>/`)
- `src/components/`, `src/layouts/`, `src/styles/global.css` — 디자인

## 바꾸면 안 되는 것 (검색 노출과 댓글 유지)

- 기존 글의 파일 이름, `categories` 값, `src/site.config.ts`의 `url`·`comments.repo`, `src/lib/posts.ts`의 주소 규칙
- 글 주소 = `/<카테고리 소문자>/<파일 이름 끝 YYMMDDNN>/` (예: `/operating%20system/25072401/`). 폴더 이름은 주소와 무관하다.
- `comments.repo: BetterJeong/blog-comments`는 utterances 댓글 저장소다. 글 주소(pathname)별로 댓글이 연결되어 있다.
- `/feed.xml`, `/sitemap.xml`, `/ads.txt` 경로 (검색엔진·애드센스에 등록되어 있다)
- `public/`의 검색엔진 소유 확인 파일과 `robots.txt`의 확인 줄 (지우면 소유 확인이 풀린다), IndexNow 키 파일 (`docs/search-engines.md`)
- 글을 지우거나 옮길 때는 남는 글의 front matter에 `redirect_from`으로 옛 주소를 남긴다.

## 글 작성

- 형식과 문체: `docs/style-guide.md`
- 초안 작성 절차: `docs/drafting-workflow.md`. 글은 두 종류다.
  - 경험 글: 사람이 준 경험 재료(`notes/` 또는 글감 노트 메모)로 쓴다. 겪지 않은 일을 지어내지 않는다.
  - 정보 정리 글: 주제만 받아도 된다. 공식 발표·주요 언론을 직접 찾아 읽고, 사실만 뽑아 직접 쓴 문장으로 정리하고, 출처를 단다. 문장·이미지를 베끼지 않는다.
- 글마다 front matter `tags`(넓은 주제어 2~5개)를 단다. 부제(`excerpt`)와 따로 쓰고, 기존 태그(`python scripts/new_post.py --list-tags`)를 먼저 고른다. 글이 하나뿐인 태그 페이지는 noindex다.
- 새 글 파일은 `python scripts/new_post.py`로 만든다. 대표 이미지는 `python scripts/make_card.py`로 글자만 써서 만든다(Pillow 필요). 다른 곳의 이미지는 넣지 않는다.
- 본문은 일반 마크다운(GFM)이다. 수식은 `$...$`, `$$...$$`(빌드할 때 KaTeX로 그림). 목차는 소제목이 3개 이상이면 자동으로 붙는다.
- front matter에 `align: center`가 있으면 본문이 가운데 정렬된다(네이버 블로그처럼, `new_post.py`로 만든 새 글의 기본값). 2026년 11월까지의 기존 글은 왼쪽 정렬 그대로 둔다.
- 확인하지 못한 사실·코드에는 `<!-- VERIFY: ... -->`를 남긴다. 사람이 확인한 뒤 지운다.

## 미리보기와 검증

- 처음 한 번 `npm install` (Node 22.23 이상)
- `npm run dev` — http://localhost:4321 미리보기. 광고가 들어갈 자리가 점선으로 보인다(개발 화면에서만).
- `npm run build` — `dist/`에 사이트를 만들고 검색 색인(Pagefind)까지 만든다. `npm run preview`로 결과를 본다(검색은 이때만 동작).
- `python scripts/check_posts.py` — 바뀐 글의 형식·주소 규칙·비밀 값·확인 표시·중복 검사 (오류 0이어야 함)
- PR을 열면 `.github/workflows/verify.yml`이 기준 브랜치와 PR을 각각 빌드하고, 기존 주소가 사라지지 않았는지·내부 링크가 깨지지 않았는지 확인한다.
- Windows에서 Python 출력이 깨지면 `PYTHONIOENCODING=utf-8`을 붙인다.

## 작업 방식

- `master`에 직접 커밋·푸시하지 않는다. 브랜치를 만들고 초안 PR로 올린다. 병합은 사람이 한다.
- `notes/`는 개인 메모(로그 원문 포함)이므로 커밋하지 않는다.
- 사이트에는 `src/pages/`, `_posts/`, `_pages/`, `assets/`, `public/`만 나간다. `docs/`, `scripts/`, `notes/`는 공개되지 않는다.
- 광고 단위 ID(애드센스 승인 뒤 만든 것)는 `src/site.config.ts`의 `adsense.slots`에 넣는다. 비워 두면 자동 광고만 동작한다.
  이 자리 광고 크기는 `src/layouts/Base.astro`의 `<style>`이 고정한다(목록·본문 가로 배너 90~100px, 사이드바 200×200). 광고가 채워지지 않은 칸(`data-ad-status="unfilled"`)은 같은 `<style>`에서 숨긴다. `data-ad-format="auto"`·`data-full-width-responsive`를 다시 넣지 않는다(광고가 크게 늘어난다).
- 글 아래 "관련 글"은 태그·본문 링크·카테고리로 자동으로 고른다(`src/lib/posts.ts`의 `relatedPosts`). 태그를 잘 달수록 정확해지고, 맞는 글이 없으면 나오지 않는다.
- 글 조회수는 GoatCounter로 세고 글 화면·목록에 보여준다(`analytics.goatcounter`, `src/components/ViewCount.astro`). 조회수 자리는 글 주소(`postUrl`)로 숫자를 찾으므로 canonical 경로와 같아야 한다.
- 저장소 설정(Actions 권한, Pages 설정, 브랜치 보호)은 사람에게 확인받고 바꾼다.
