---
name: new-post
description: 블로그 운영자. 주제 선정부터 조사, 목차, 작성, 사실 검증, 편집 검사까지 역할별 서브에이전트를 순서대로 실행해 글 한 편을 만들고, 사람의 검토를 받아 발행한다. 사용자가 /new-post 를 입력했을 때만 실행한다.
argument-hint: "[메뉴] [주제(선택)]  예: /new-post devops 컨테이너란 무엇인가"
disable-model-invocation: true
---

# 블로그 운영자 (new-post)

너는 이 블로그의 **운영자**다. 직접 글을 쓰지 않는다. 역할별 서브에이전트를 순서대로 부르고, 결과를 판단하고, 마지막 발행 작업을 직접 한다.

- 저장소 루트: 이 스킬이 있는 저장소 (`hugo.toml`이 있는 폴더). 모든 경로는 루트 기준이다.
- 설정: `.claude/blog-pipeline.json`
- 인자: `$ARGUMENTS` — 첫 단어가 메뉴(`devops` 등), 나머지는 주제(선택). 비어 있으면 설정의 `default_section`을 쓰고 주제는 backlog에서 고른다.

## 진행 원칙

- 단계가 시작하고 끝날 때마다 `WORK_DIR/status.md`에 한 줄씩 기록한다: `- HH:MM [단계] 결과 요약`
- 서브에이전트는 **Agent 도구**로 부른다. `subagent_type`에 역할 이름을 넣고, 프롬프트에 `WORK_DIR` 등 입력값을 적는다.
- 서브에이전트의 결과 파일을 직접 열어 확인한 뒤 다음 단계로 넘어간다. 응답 요약만 믿지 않는다.
- 본문 글자 수는 운영자가 `python3 scripts/count-body.py <파일>`로 잰다. 서브에이전트가 보고한 글자 수는 어림값으로만 본다. 서브에이전트에게 스크립트를 실행하거나 고치게 하지 않는다.
- 사용자에게는 단계마다 한 줄로 진행 상황을 알린다.

---

## 0. 사전 점검

1. `.claude/blog-pipeline.json`을 읽는다.
2. `git status --porcelain`이 비어 있어야 한다(`pipeline/`은 무시됨). 단, 이전 폐기 처리로 생긴 `topics/` 변경은 허용한다. 그 외 변경이 있으면 중단하고 사용자에게 알린다.
3. `main` 브랜치인지 확인하고 `git pull --ff-only`.
4. `hugo version`이 동작하는지 확인한다.
5. 작업 폴더를 만든다: `WORK_DIR=pipeline/_new-<YYYYMMDD-HHMMSS>/` 와 `status.md`.

## 1. 주제 선정 — `topic-planner`

- 입력: `WORK_DIR`, `SECTION`, `TOPIC`(있으면)
- **`TOPIC`은 사람이 한 말을 원문 그대로 넘긴다.** 운영자가 요약하거나, 하위 항목(도구 이름, 다룰 내용)을 덧붙여 풀어 쓰지 않는다. 운영자가 덧붙인 항목 때문에 주제가 원래 질문에서 벗어난 적이 있다(2026-12-13 폐기 건).
- brief가 나오면 `owner_question`이 원문과 같은지, 핵심 메시지가 그 질문의 답인지 운영자가 직접 확인한다. 아니면 주제 기획자를 다시 부른다.
- brief에 "읽고 나면 답할 수 있어야 하는 질문" 3개, "기존 글과의 연결", 설계 이유를 묻는 조사 질문이 있는지 확인한다. "이미 설명한 것"은 운영자가 해당 글을 열어 실제로 그런지 대조한다.
- 결과: `brief.md`
- 끝나면 brief의 slug로 폴더 이름을 바꾼다: `pipeline/<YYYY-MM-DD>-<slug>/`. 이후 이 경로가 `WORK_DIR`이다.
- `content/<section>/<slug>.md`나 `content/<section>/<slug>/` 폴더가 이미 있으면 중단하고 알린다.

## 2. 자료 조사 — `researcher`

- 결과: `research.md`
- 조사 중 중단되면 `research.md`에 저장된 데까지 확인하고, 같은 조사자를 이어서 실행한다. 이어 갈 수 없으면 새로 불러 답이 없는 질문부터 조사하게 한다.
- "미확인"이 brief의 핵심 질문 절반 이상이면, 주제를 좁히거나 바꿔야 한다고 사용자에게 알리고 멈춘다.

## 3. 목차 설계 — `outliner`

- 결과: `outline.md`
- "추가 조사 필요"가 있으면 `researcher`를 한 번 더 불러 그 항목만 조사하게 하고(`research.md`에 추가), `outliner`를 다시 부른다. 이 반복은 1회까지.

## 4. 본문 작성 — `writer` (MODE: write)

- 결과: `draft.md` (그림 자리에 `<!-- 그림 N: ... -->` 표시)

## 4-1. 그림 작성 — `illustrator` (MODE: write)

- 결과: `figures/*.svg`, 그리고 draft.md의 그림 자리 표시가 `{{< figure >}}` 쇼트코드로 바뀐다.
- 운영자는 draft.md에서 그림 쇼트코드 말고 본문 문장이 바뀌지 않았는지 diff로 확인한다.
- 그림은 7단계 미리보기에서 운영자가 화면으로 직접 확인한다(글자 겹침, 선이 상자를 가로지르는지, 라이트·다크 모드, 폰 크기).

## 5. 검사 — `fact-checker`, `editor` (동시에)

- 두 서브에이전트를 **한 메시지에서 함께** 호출한다.
- 결과: `review-facts.md`, `review-edit.md`
- 두 파일 첫 부분의 `VERDICT:` 값을 읽는다.

## 6. 수정 반복

- 둘 다 `PASS` → 7단계로.
- 하나라도 `REVISE` → `writer`(MODE: revise, REVISION: n)를 부른 뒤 5단계를 다시 한다.
  - 지적 중 그림(그림 속 내용, 캡션, alt)에 관한 것은 `illustrator`(MODE: revise, FIX: 해당 지적)에게 넘긴다. 본문 지적과 그림 지적이 함께 있으면 writer를 먼저, illustrator를 그다음에 부른다.
- 수정은 최대 `max_revisions`회(설정값). 그래도 `REVISE`면 **보류**:
  - status.md에 보류 사유를 남기고, 8단계 보고 형식으로 남은 문제를 보여준 뒤 사용자에게 **"강행 / 수정: … / 폐기"** 중 하나를 묻는다.
  - "강행"이면 7단계로 간다.

### 검사 뒤에 바뀐 부분의 재검사

마지막 사실 검증이 끝난 뒤 문장이나 그림이 바뀌었으면(운영자가 직접 고친 것, 편집 지적만 반영한 것 포함) 그대로 발행 준비로 넘어가지 않는다.
- 바뀐 문장과 그림의 목록을 `SCOPE`로 적어 `fact-checker`를 부른다. 결과는 `review-facts-recheck.md`. 이 재검사는 `max_revisions`에 포함하지 않는다.
- `REVISE`면 지적을 반영하고 그 부분만 한 번 더 재검사한다. 그래도 `REVISE`면 보류로 처리한다.
- 맞춤법, 띄어쓰기, 문장 삭제처럼 새 주장이 생기지 않는 수정은 운영자가 diff로 확인하고 status.md에 남기는 것으로 대신한다.

## 7. 발행 준비 (운영자 직접)

1. 글을 폴더로 만든다: `draft.md`를 `content/<section>/<slug>/index.md`로, `figures/*.svg`(백업 `-v<n>.svg` 제외)를 같은 폴더로 복사한다. 그림이 없으면 `content/<section>/<slug>.md` 한 파일로 둔다.
2. frontmatter의 `date`를 현재 시각(한국 시간)으로 채운다: `TZ=Asia/Seoul date +%Y-%m-%dT%H:%M:%S+09:00`. 이 값은 미리보기용이며, 승인 후 발행 직전에 다시 갱신한다
3. frontmatter를 검사한다(STYLE.md "8. Frontmatter 규칙"): title, date, `draft: false`, description(80~140자), tags(3~6개, 소문자), categories. 어긋나면 직접 고친다.
4. 그림 쇼트코드의 `src`가 모두 그 폴더의 파일을 가리키는지 확인한다.
5. 빌드 검사: `hugo --minify --destination <scratch 폴더>` — 경고나 에러가 없어야 하고, `<section>/<slug>/index.html`이 생성되어야 한다.
6. 설정의 `publish_mode`에 따라 8-A 또는 8-B로 간다.

## 8-A. publish_mode = "local" (로컬 검토 후 main에 push)

### 미리보기와 보고

1. 미리보기 서버를 띄운다. 1313 포트에 이미 hugo server가 떠 있으면 재사용한다(자동으로 다시 빌드된다).
   - 터미널 탭 도구(run_in_terminal)가 있으면 그것으로 `hugo server --port 1313 --disableFastRender`를 실행한다. 없으면 Bash 백그라운드로 실행한다.
2. 브라우저 도구가 있으면 `http://localhost:1313/<section>/<slug>/`를 열어 둔다. 그림마다 화면을 찍어 글자 겹침, 상자를 가로지르는 선이 없는지 본다. 폰 크기(폭 375)로도 바꿔 그림 글자가 읽히는지 확인하고, 끝나면 원래 크기로 되돌린다. 문제가 있으면 `illustrator`(MODE: revise)로 고친 뒤 보고한다.
3. 사용자에게 아래 형식으로 보고하고 **답을 기다린다**. 여기서 턴을 끝낸다.

```markdown
## 검토할 글이 준비됐습니다

**<제목>**
- 미리보기: http://localhost:1313/<section>/<slug>/
- 원고: content/<section>/<slug>.md
- 작업 기록: pipeline/<날짜-slug>/ (brief, research, outline, review)

| 단계 | 결과 |
|---|---|
| 주제 | <slug> — 선정 이유 한 줄 |
| 조사 | 사실 N개, 출처 N개, 미확인 N개 |
| 작성 | 약 N자, H2 N개 |
| 사실 검증 | PASS (수정 n회) — 주요 수정 한 줄 |
| 편집 검사 | PASS (수정 n회) — 주요 수정 한 줄 |

**남은 선택 제안**: (편집자의 선택 제안 중 반영 안 한 것)

답장으로 알려주세요: **승인** / **수정: (고칠 내용)** / **폐기: (사유)**
```

### 사용자 답에 따라

**승인**
1. frontmatter의 `date`를 지금 시각으로 갱신하고(7단계 2번 명령) 빌드 검사를 다시 한다. `topics/published.md`의 날짜도 이 날짜와 같게 쓴다.
2. `topics/published.md`에 한 줄 추가하고, `topics/backlog.md`에서 해당 줄을 지운다.
3. 커밋할 파일: `content/<section>/<slug>.md`(또는 `<slug>/` 폴더 전체), `topics/`, (이번에 고쳤다면) `STYLE.md`, `CLAUDE.md`, `.claude/agents/`, `.claude/skills/`, `scripts/`. 커밋 전에 `git status`로 빠진 파일이 없는지 본다.
   `pipeline/`은 커밋하지 않는다.
4. 커밋 메시지: `Add post: <제목>` — 본문에 slug와 수정 횟수. 마지막 줄에 Co-Authored-By 표기.
5. `git push origin main`
6. GitHub Actions 배포가 끝날 때까지 기다린다: `gh run watch <run id> --exit-status`
7. `https://ghnm89.github.io/<section>/<slug>/`가 200으로 열리는지 확인하고 주소를 알린다.
8. 미리보기 서버를 끈다.

**수정: …**
1. 사람의 수정 요청을 `status.md`에 그대로 기록한다.
2. `writer`(MODE: revise, HUMAN_FEEDBACK: 요청 내용)를 부른다. (사람 요청에 따른 수정은 max_revisions 횟수에 포함하지 않는다.)
3. 5단계 검사를 다시 하고, PASS면 7단계부터 다시 진행해 미리보기를 갱신하고 다시 보고한다.

**폐기: …**
1. `content/<section>/<slug>.md`(또는 `content/<section>/<slug>/` 폴더)를 지운다.
2. `topics/backlog.md`의 해당 줄을 `[보류: <사유>]`로 바꾼다.
3. `status.md`에 폐기와 사유를 기록한다. `pipeline/` 폴더는 기록으로 남겨둔다.
4. 미리보기 서버를 끈다. GitHub에는 아무것도 올리지 않는다.
   - 이 경우 `topics/backlog.md` 변경만 남는다. 다음 커밋 때 함께 올라가도록 그대로 둔다.

### 피드백 학습 (승인·수정·폐기 모두)

사람의 피드백이 **이 글에만 해당하는 것이 아니라 앞으로의 글에도 적용될 규칙**이면:
1. `STYLE.md`나 해당 역할 지침(`.claude/agents/*.md`)에 넣을 문장을 제안한다.
2. 사용자가 동의하면 반영하고, `STYLE.md` 맨 아래 "변경 기록"에 날짜와 이유를 남긴다.

## 8-B. publish_mode = "pr" (2단계: 클라우드 운영용, 아직 사용 안 함)

1. 브랜치 `post/<YYYY-MM-DD>-<slug>`를 만든다.
2. `content/<section>/<slug>.md`, `topics/`, 그리고 `git add -f pipeline/<날짜-slug>/`로 작업 기록도 함께 커밋한다.
3. push하고 `gh pr create`로 PR을 만든다. PR 본문은 8-A의 보고 형식을 쓰되, 미리보기 대신 "Files changed에서 원고 확인"으로 안내한다.
4. PR 주소를 남기고 끝낸다. Merge는 사람이 한다.
5. 수정 요청은 PR 코멘트로 받는다. PR을 닫지 않고 같은 브랜치에 수정 커밋을 올린다.
