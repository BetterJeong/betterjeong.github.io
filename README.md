# Done is better than perfect

[![사이트 배포](https://github.com/BetterJeong/betterjeong.github.io/actions/workflows/deploy.yml/badge.svg)](https://github.com/BetterJeong/betterjeong.github.io/actions/workflows/deploy.yml)

**https://betterjeong.github.io**

Better Jeong의 블로그 저장소입니다. 개발 공부와 문제 해결 과정, 일상과 요즘 소식까지 배우고 겪은 것들을 기록합니다.

## 만든 방식

| 항목 | 사용한 것 |
| --- | --- |
| 사이트 | [Astro](https://astro.build) 정적 사이트 (2026년 12월까지는 Jekyll + Minimal Mistakes) |
| 배포 | `master`에 올라오면 GitHub Actions가 빌드해 GitHub Pages로 배포 |
| 댓글 | [utterances](https://utteranc.es) (GitHub 이슈, 글 주소별로 연결) |
| 검색 | [Pagefind](https://pagefind.app) (빌드할 때 색인을 만드는 정적 검색) |
| 수식 | KaTeX (빌드할 때 그림) |
| 글꼴 | Pretendard |

## 폴더 구조

```
_posts/<폴더>/YYYY-MM-DD-YYMMDDNN.md   글 (front matter 형식은 Jekyll 시절 그대로)
_pages/                               소개, 개인정보처리방침
assets/images/                        글 이미지, 요약 카드, 파비콘
public/                               그대로 복사되는 파일 (robots.txt, 검색엔진 확인 파일)
src/site.config.ts                    사이트 설정 (제목, 글쓴이, 댓글, 통계, 광고, 카테고리 색)
src/lib/                              글 주소 규칙, 글 목록, 마크다운 처리
src/pages/                            화면(태그 페이지 /tags/ 포함)과 feed.xml, sitemap.xml, ads.txt, llms.txt
src/components/, src/layouts/, src/styles/   디자인
scripts/                              새 글 만들기, 글 검사, 요약 카드 만들기
docs/                                 글쓰기 규칙과 자동 초안 설정
```

글 주소는 `/<카테고리 소문자>/<파일 이름 끝 YYMMDDNN>/`입니다(예: `/operating%20system/25072401/`). 댓글과 검색 노출이 이 주소에 연결되어 있어서, 기존 글의 파일 이름과 카테고리는 바꾸지 않습니다.

## 로컬에서 보기

Node 22.23 이상이 필요합니다.

```bash
npm install
npm run dev       # http://localhost:4321 (광고 자리가 점선으로 보임)
npm run build     # dist/에 사이트와 검색 색인을 만든다
npm run preview   # 빌드 결과 보기 (검색은 여기서만 동작)
```

## 글 쓰기

```bash
# 새 글 파일 만들기 (파일 이름·폴더·front matter를 규칙에 맞춰 만든다)
python scripts/new_post.py --category "Java" --title "제목" --excerpt "짧은 부제" --tags "JPA, Spring"

# 지금 쓰는 태그와 글 수 보기 (새 태그보다 이 목록에서 먼저 고른다)
python scripts/new_post.py --list-tags

# 요약 카드(대표 이미지) 만들기 (Pillow 필요)
python scripts/make_card.py _posts/<폴더>/<파일>.md --point "핵심 정보" --embed

# 바뀐 글 검사 (형식, 주소 규칙, 태그, 비밀 값, 확인 표시)
python scripts/check_posts.py
```

Windows에서 출력이 깨지면 `PYTHONIOENCODING=utf-8`을 붙입니다.

- 형식과 문체: [docs/style-guide.md](docs/style-guide.md)
- 초안 작성 절차: [docs/drafting-workflow.md](docs/drafting-workflow.md)
- AI 에이전트 작업 규칙: [AGENTS.md](AGENTS.md)
- 글감 노트에서 초안 PR까지 자동으로 만드는 설정: [docs/automation/README.md](docs/automation/README.md)

## 올리는 흐름

1. 브랜치를 만들어 글이나 코드를 고치고 PR을 엽니다. `master`에 바로 올리지 않습니다.
2. PR을 열면 [verify.yml](.github/workflows/verify.yml)이 글을 검사하고, 기준 브랜치와 PR을 각각 빌드해 기존 주소가 사라지지 않았는지, 내부 링크가 깨지지 않았는지 확인합니다.
3. 병합하면 [deploy.yml](.github/workflows/deploy.yml)이 사이트를 빌드해 배포합니다.

## 다국어 지원

한국어는 기존 주소를 유지하고, 영어(/en/), 일본어(/ja/), 간체 중국어(/zh/)는 별도 정적 페이지로 제공한다. 사이트 헤더에서 언어를 선택하며, 번역이 없는 글에서는 해당 언어의 홈으로 연결한다.

- 원문 글 파일과 URL 규칙은 변경하지 않는다. 번역본은 `_translations/posts/<언어>/<원문 ID>.md`에 넣는다.
- front matter에는 `lang`, `source_id`(원문 파일명의 .md 제외), `title`, `excerpt`, `description`, `tags`, `published`를 사용한다. 검수 전에는 `published: false` 또는 생략한다.
- `_translations/pages/<언어>.md`는 언어별 프로필이다.
- UI 번역은 `src/lib/i18n.ts`, 번역 연결은 `src/lib/translations.ts`에서 관리한다.
- 번역본은 독립 URL과 canonical, 상호 hreflang을 가진다. 검색은 Pagefind가 HTML lang을 기반으로 분리한다. 번역본의 댓글은 기존 한국어 원문으로 연결한다.
- 개인정보처리방침·RSS는 기존 한국어 경로를 유지한다. 새 번역은 코드 블록과 출처를 원문과 비교하고, 공개 전에 검토한다.
- `npm run build` 후 `python scripts/check_i18n.py dist`로 언어별 경로·링크·메타데이터·사이트맵을 검사한다.
