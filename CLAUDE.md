# ghnm89.github.io 블로그

Hugo + PaperMod 테마로 만든 블로그. `main`에 push하면 GitHub Actions(`.github/workflows/hugo.yml`)가 빌드해 GitHub Pages(https://ghnm89.github.io)로 배포한다.

## 글 작성 파이프라인

글은 사람이 `/new-post`를 실행하면 역할별 서브에이전트가 나눠서 만든다.

| 단계 | 역할 | 지침 | 결과물 |
|---|---|---|---|
| 운영 | 운영자 | `.claude/skills/new-post/SKILL.md` | 발행 |
| 1 | 주제 기획자 | `.claude/agents/topic-planner.md` | `brief.md` |
| 2 | 자료 조사자 | `.claude/agents/researcher.md` | `research.md` |
| 3 | 목차 설계자 | `.claude/agents/outliner.md` | `outline.md` |
| 4 | 작성자 | `.claude/agents/writer.md` | `draft.md` |
| 4-1 | 그림 작성자 | `.claude/agents/illustrator.md` | `figures/*.svg` |
| 5 | 사실 검증자 | `.claude/agents/fact-checker.md` | `review-facts.md` |
| 6 | 편집자 | `.claude/agents/editor.md` | `review-edit.md` |

- 공통 기준: `STYLE.md` (모든 역할이 읽는다)
- 본문 글자 수 측정: `python3 scripts/count-body.py <글.md>` (운영자만 실행한다)
- 설정: `.claude/blog-pipeline.json` — `publish_mode`가 `local`이면 로컬 미리보기 검토 후 main에 push, `pr`이면 PR 생성
- 주제 목록: `topics/backlog.md`(후보), `topics/published.md`(발행됨)
- 중간 결과물: `pipeline/<날짜-slug>/` — `.gitignore` 처리되어 GitHub에 올라가지 않는다 (pr 모드에서만 강제로 포함)

## 폴더 구조

- `content/<메뉴>/` — 메뉴 하나가 폴더 하나. `_index.md`에 메뉴 소개.
- `content/archives.md`, `content/search.md` — 공통 페이지
- `themes/PaperMod` — git submodule. 직접 수정하지 않는다.
- `archetypes/default.md` — 새 글 템플릿

## 메뉴 추가 방법

1. `content/<메뉴>/_index.md` 생성 (title, description)
2. `hugo.toml`의 `[params] mainSections`에 메뉴 이름 추가
3. `hugo.toml`의 `[menu]`에 `[[menu.main]]` 항목 추가 (주제 메뉴는 weight 1~9)
4. `.claude/blog-pipeline.json`의 `sections`에 추가
5. `topics/backlog.md`에 `## <메뉴>` 섹션과 후보 추가

## 규칙

- 발행(main push)은 사람이 승인한 뒤에만 한다.
- `public/`은 커밋하지 않는다. 빌드는 GitHub Actions가 한다.
- 로컬 빌드 확인: `hugo --minify --destination <임시 폴더>`, 미리보기: `hugo server --port 1313`
- 배포 워크플로 파일(`.github/workflows/`)을 바꾸려면 gh 로그인에 `workflow` 권한이 필요하다: `gh auth refresh -h github.com -s workflow`
