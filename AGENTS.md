# AI 에이전트 작업 규칙

개인 기술 블로그 저장소다. Jekyll + Minimal Mistakes(테마 파일을 저장소에 직접 포함)이고,
GitHub Pages가 `master` 브랜치를 직접 빌드해 https://betterjeong.github.io 로 배포한다.

## 바꾸면 안 되는 것 (검색 노출과 댓글 유지)

- 기존 글의 파일 이름, `categories` 값, `_config.yml`의 `permalink`·`url`·`repository`
- 글 주소 = `/<카테고리 소문자>/<파일 이름 끝 YYMMDDNN>/` (예: `/operating%20system/25072401/`). 폴더 이름은 주소와 무관하다.
- `repository: BetterJeong/blog-comments`는 utterances 댓글 저장소다. 글 주소별로 댓글이 연결되어 있다.
- 글을 지우거나 옮길 때는 남는 글의 front matter에 `redirect_from`으로 옛 주소를 남긴다.

## 글 작성

- 형식과 문체: `docs/style-guide.md`
- 초안 작성 절차: `docs/drafting-workflow.md`. 글은 두 종류다.
  - 경험 글: 사람이 준 경험 재료(`notes/` 또는 글감 노트 메모)로 쓴다. 겪지 않은 일을 지어내지 않는다.
  - 정보 정리 글: 주제만 받아도 된다. 공식 발표·주요 언론을 직접 찾아 읽고, 사실만 뽑아 직접 쓴 문장으로 정리하고, 출처를 단다. 문장·이미지를 베끼지 않는다.
- 새 글 파일은 `python scripts/new_post.py`로 만든다. 대표 이미지는 `python scripts/make_card.py`로 글자만 써서 만든다(Pillow 필요). 다른 곳의 이미지는 넣지 않는다.
- 확인하지 못한 사실·코드에는 `<!-- VERIFY: ... -->`를 남긴다. 사람이 확인한 뒤 지운다.

## 검증

- `python scripts/check_posts.py` — 바뀐 글의 형식·주소 규칙·비밀 값·확인 표시·중복 검사 (오류 0이어야 함)
- PR을 열면 `.github/workflows/verify.yml`이 GitHub Pages와 같은 환경으로 빌드하고, 기존 주소가 사라지지 않았는지 확인한다.
- Windows에서 Python 출력이 깨지면 `PYTHONIOENCODING=utf-8`을 붙인다.

## 작업 방식

- `master`에 직접 커밋·푸시하지 않는다. 브랜치를 만들고 초안 PR로 올린다. 병합은 사람이 한다.
- `notes/`는 개인 메모(로그 원문 포함)이므로 커밋하지 않는다.
- GitHub Pages는 front matter가 없는 `.md` 파일도 페이지로 만든다. 사이트에 공개하지 않을 파일을 추가하면 `_config.yml`의 `exclude`에 넣는다.
- 저장소 설정(Actions 권한, Pages 설정, 브랜치 보호)은 사람에게 확인받고 바꾼다.
