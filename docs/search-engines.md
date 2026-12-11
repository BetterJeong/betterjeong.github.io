# 검색엔진 등록

블로그 글이 검색에 나오게 하려면 검색엔진마다 사이트 소유를 확인받고 사이트맵을 제출한다.
소유 확인에 쓰는 파일·줄은 지우지 않는다. 지우면 확인이 풀린다.

- 사이트맵: https://betterjeong.github.io/sitemap.xml
- RSS: https://betterjeong.github.io/feed.xml
- robots.txt: `public/robots.txt` (모든 검색엔진 허용, 사이트맵 주소 포함)

## 현재 상태 (2026-12-11 확인)

| 검색엔진 | 소유 확인 | 확인 방법 | `site:betterjeong.github.io` 검색 |
|---|---|---|---|
| 구글 | 됨 | `public/google581d3dd412c441e3.html` | 약 10개 (사이트맵 주소 119개) |
| 네이버 | 됨 | `public/naverc8adea7b7fd4c251035c7fe496f557a6.html` | 확인 못 함 |
| 빙 | 됨 (2026-12-11) | 구글 서치 콘솔에서 가져오기 (사이트맵도 함께 들어옴) | 0개 (반영까지 최대 48시간) |
| 다음 | 됨 (2026-12-11) | `public/robots.txt`의 `#DaumWebMasterTool:` 줄 | 0개 |

`site:` 검색 숫자는 대략적인 값이다. 정확한 색인 수는 각 도구의 색인(페이지) 보고서에서 본다.

## 빙 (Bing Webmaster Tools)

https://www.bing.com/webmasters 에 Microsoft 계정으로 로그인한다.

**방법 A: 구글 서치 콘솔에서 가져오기 (저장소 변경 없음)**

1. 내 사이트 화면에서 **가져오기(Import)** 를 누른다.
2. 구글 계정으로 서치 콘솔 접근을 허용하고 `betterjeong.github.io`를 고른다.
3. 사이트맵이 같이 들어오지 않았으면 **사이트맵** 메뉴에서 위 사이트맵 주소를 제출한다.
   (2026-12-11 가져오기 때는 사이트맵도 함께 들어왔다.)

빙은 서치 콘솔 권한으로 소유를 계속 다시 확인한다. 서치 콘솔 연결을 끊으면 방법 B로 다시 확인받는다.

**방법 B: XML 파일**

1. 사이트를 직접 추가하고 확인 방법에서 XML 파일을 골라 `BingSiteAuth.xml`을 내려받는다.
2. 파일을 `public/BingSiteAuth.xml`로 넣고 PR → 병합 → 배포한다.
3. https://betterjeong.github.io/BingSiteAuth.xml 이 열리면 빙에서 **확인**을 누른다.

## 다음 (Daum 웹마스터도구)

1. https://webmaster.daum.net/join 에서 사이트 URL `https://betterjeong.github.io`와 PIN 코드(영문+숫자 8~12자, 직접 정함)를 넣고 이용 동의 후 확인을 누른다.
   이 PIN 코드는 웹마스터도구 로그인 비밀번호가 된다. 저장소나 `notes/`에 적지 않는다.
2. 발급 화면의 `#DaumWebMasterTool:...` 줄을 복사해 `public/robots.txt` 맨 끝에 한 줄로 넣고 PR → 병합 → 배포한다.
3. https://betterjeong.github.io/robots.txt 에 그 줄이 보이면 웹마스터도구에서 **로봇 룰 테스트**로 인증한다.
4. 인증 뒤 사이트맵과 RSS를 제출한다.

## IndexNow (자동 알림)

배포 작업(`.github/workflows/deploy.yml`)이 배포를 마친 뒤 새로 생기거나 바뀐 주소를
IndexNow(`api.indexnow.org`)로 알린다. 빙·네이버처럼 IndexNow에 참여한 검색엔진끼리 받은 주소를 나눈다.
구글과 다음은 참여하지 않는다.

- 알릴 주소: 배포 전 사이트의 `sitemap.xml`과 새로 빌드한 사이트맵을 비교해 새 주소와 `lastmod`가 바뀐 주소.
  그래서 글을 고칠 때는 `last_modified_at`을 함께 바꿔야 다시 알린다. 일반 페이지(`_pages/`)도 `last_modified_at`을 둔다
  (없으면 빌드할 때마다 `lastmod`가 바뀌어 매번 알리게 된다).
- 키: `public/db70902341f1f0b76b4ca313aa1e7b8d.txt` (공개 값). 파일 이름·내용과 `scripts/indexnow.py`의 `KEY`가 같아야 한다.
  지우면 검색엔진이 알림을 받지 않는다.
- 전체 주소를 한 번에 알리기: Actions → 사이트 배포 → Run workflow에서 `indexnow_all`을 켜고 실행한다. 처음 한 번만 쓴다.
- 결과: 배포 실행 화면의 `indexnow` 작업. 검색엔진 쪽 오류는 경고로만 남고 배포는 성공으로 끝난다.
- 로컬에서 보낼 내용만 보기: `python scripts/indexnow.py send --dry-run --urls '["https://betterjeong.github.io/about/"]'`

## 새 글을 올린 뒤

배포가 끝나면 새 글 주소로 수집을 요청한다. 반영까지 며칠에서 몇 주 걸릴 수 있다.

- 구글 서치 콘솔: URL 검사 → 색인 생성 요청
- 네이버 서치어드바이저: 요청 → 웹 페이지 수집 (IndexNow로도 알려짐)
- 빙: 따로 할 것 없음 (IndexNow로 알려짐)
- 다음: 웹마스터도구의 수집 요청
