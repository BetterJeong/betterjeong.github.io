---
name: draft-post
description: notes/의 글감 노트(직접 겪은 오류·실험·코드)로 기존 블로그 문체에 맞는 글 초안을 _posts/에 만들고, 검사한 뒤 초안 PR을 연다.
argument-hint: "[notes/글감파일.md]"
disable-model-invocation: true
---

# 블로그 글 초안 만들기

글감 노트: $ARGUMENTS

`docs/drafting-workflow.md`의 "2. 초안 만들기" 절차를 그대로 따른다. 시작 전에 `docs/style-guide.md`와 `AGENTS.md`를 읽는다.

1. 글감 노트가 지정되지 않았으면 `notes/`의 파일 목록을 보여 주고 어떤 것으로 쓸지 묻는다.
2. 노트에서 환경, 문제 상황(오류 원문), 시도, 해결 코드, 결과 중 비어 있는 항목이 있으면 초안을 쓰기 전에 묻는다. 경험 재료가 없으면 작성을 멈추고 이유를 말한다.
3. `_posts/`에서 같은 주제의 글을 찾는다. 겹치면 새 글 대신 기존 글 보강을 제안하고 답을 기다린다.
4. 문체는 `docs/style-guide.md`의 "문체"(글쓴이 네이버 블로그 말투)를 따른다. 기존 글(평서체)은 형식·구성 참고용으로만 1~2편 읽는다.
5. `python scripts/new_post.py ... --tags "태그1, 태그2" --ai-assisted`로 파일을 만들고 본문을 쓴다.
   - 태그는 `python scripts/new_post.py --list-tags`의 기존 태그를 먼저 고른다. 부제(excerpt)와 따로, 여러 글을 묶는 넓은 주제어 2~5개.
   - 노트에 없는 사실은 공식 문서로 확인한 것만 쓰고, 못 한 것은 `<!-- VERIFY: ... -->`로 표시한다.
   - 새로 쓴 코드는 가능하면 실행해 확인하고, 못 하면 VERIFY로 표시한다.
   - 링크는 실제로 열어 확인한 것만 남긴다. 다른 사람의 글·문제 원문을 옮기지 않는다.
   - 회사 내부 정보, 호스트, IP, 계정, 토큰, 고객 데이터는 지우거나 가린다.
6. `PYTHONIOENCODING=utf-8 python scripts/check_posts.py`를 실행해 VERIFY 표시를 뺀 오류를 모두 고친다.
7. 브랜치 `post/<YYMMDDNN>-<짧은-영문-설명>`를 만들어 커밋하고 `gh pr create --draft`로 초안 PR을 연다. PR 본문에 노트 요약, 남은 VERIFY 목록, 사람이 확인할 점을 적는다. `notes/`는 커밋하지 않는다.
8. 병합하지 않는다. PR 주소와 남은 확인 항목을 알려 주고 끝낸다.
