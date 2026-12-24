<p align="center">
  <a href="./README.md"><img src="https://img.shields.io/badge/English-30363D?style=for-the-badge" alt="Read in English" /></a>
  <a href="./README.ko.md"><img src="https://img.shields.io/badge/한국어-30363D?style=for-the-badge" alt="한국어로 읽기" /></a>
</p>

# Veriloop

Claude Code에서 쓰는 **명세 우선 개발** 플러그인입니다.

요즘 에이전트는 무엇을 만들지 정확히 알면 구현을 잘합니다. 그래서 Veriloop은 거기에 힘을 씁니다. 코드를 쓰기 전에 사용자와 결정을 모두 정하고, 합의한 동작을 수용 테스트로 만듭니다. 그다음 싼 작업자 모델이 테스트가 통과할 때까지 구현하고, 위험한 변경만 리뷰합니다.

<p align="center">
  <a href="https://github.com/dev-geon/veriloop/stargazers"><img src="https://img.shields.io/github/stars/dev-geon/veriloop?style=flat" alt="GitHub 스타" /></a>
  <a href="https://github.com/dev-geon/veriloop/releases/latest"><img src="https://img.shields.io/github/v/release/dev-geon/veriloop?style=flat" alt="최신 릴리스" /></a>
  <a href="https://github.com/dev-geon/veriloop/blob/main/LICENSE"><img src="https://img.shields.io/github/license/dev-geon/veriloop?style=flat" alt="MIT 라이선스" /></a>
</p>

## 워크플로

```
/veriloop:init     작업자·리뷰어 모델과 추론 수준 지정  (저장소마다 한 번, 필수)
/veriloop:spec     코드 읽기 → 결정 질문 → IA.md + 수용 테스트 → 사용자 확정
/veriloop:build    작업자 구현 → 테스트 통과 → 수용 테스트 그대로인지 확인 → 위험 높음이면 리뷰
/veriloop:review   5개 관점 리뷰. 단독으로도, build 안에서도 씀
```

| 일 | 맡는 쪽 | 기본 모델 |
|---|---|---|
| 결정 질문·명세·수용 테스트 | 메인 세션 | 세션 모델 |
| 명세·테스트 독립 검토 | `reviewer` 서브에이전트 | 세션 모델 |
| 구현·실패 수정 | `worker` 서브에이전트 | `sonnet` |
| 테스트 실행·diff 확인 | 메인 세션 | (명령 실행만) |
| 위험 높은 변경 리뷰 | `reviewer` 서브에이전트 | 세션 모델 |

저장소에 `.veriloop.json`이 없으면 어떤 스킬이든 처음 실행할 때 `/veriloop:init`부터 합니다.

`.veriloop.json`에는 두 역할을 적습니다. 역할은 모델 이름 하나로 적거나, 모델과 그 서브에이전트의 추론 수준을 함께 적습니다.

```json
{
  "worker": { "model": "sonnet", "effort": "medium" },
  "reviewer": "inherit"
}
```

`effort`가 없는 역할은 서브에이전트의 평소 추론 수준으로 실행합니다.

작업마다 문서 세 개가 한 폴더에 남습니다. 모두 한국어로 씁니다.

| 파일 | 쓰는 스킬 | 담는 내용 |
|---|---|---|
| `IA.md` | spec | 목적, 범위, 결정 사항, `AC-<n>` 수용 기준, 위험 등급 |
| `BUILD.md` | build | 바뀐 파일, 구현 방식, 테스트 케이스, AC별 결과, 남은 일 |
| `REVIEW.md` | review | 판정, 리뷰어 모델, 근거가 달린 지적, 통과한 관점, 확인하지 못한 것, 지적별 반영 결과 |

### 명세가 계약입니다

`/veriloop:spec`은 `IA.md`에 목적, 범위, 현재·목표 동작, 사용자가 정한 결정, `AC-<n>` 수용 기준, **위험 등급**을 적습니다. 기준과 경계 사례는 실제 테스트로 쓰고, 새 동작 테스트가 지금 코드에서 올바른 이유로 실패하는지 확인합니다. 확정 전에는 독립 검토자가 빠진 결정과 약한 테스트를 찾습니다. 확정하면 `IA.md`와 수용 테스트를 한 커밋으로 묶습니다. 그 뒤 구현 단계는 수용 테스트 파일을 수정·생략·약화할 수 없고, 추가 테스트는 새 파일에 씁니다.

수용 기준은 `| ID | 결과 | 종류 | 검증 |` 표 하나로 씁니다. 종류는 `테스트`, `명령`, `수동`, `배포 후` 중 하나이고, 테스트 이름에는 `AC3_...`, `test_ac3_...`처럼 기준 번호가 들어갑니다. 이 형식 덕분에 CI가 모델 없이 명세를 읽습니다.

### 위험 등급이 리뷰 여부를 정합니다

| 등급 | 해당하는 경우 | build 끝의 리뷰 |
|---|---|---|
| 높음 | 돈, 데이터 손실, 보안, 저장 형식, 동시성, 공개 API, 과금 호출 | 1회 |
| 보통 | 테스트가 모든 결과에 닿는 동작 변경 | `--review`일 때만 |
| 낮음 | 국소적이고 되돌리기 쉬우며 테스트로 다 덮임 | 없음 |

### 리뷰 관점 5개

1. **일관성** — 이 저장소의 방식대로 짰고 읽기 쉬운가
2. **성능·비용** — 불필요한 연산이나 데이터에 비례해 늘어나는 과금 호출이 없는가
3. **보안** — 입력 검증, 권한, 비밀값, 실패 시 데이터 안전
4. **명세 충실도** — 범위 밖 변경, 테스트 약화, 요청하지 않은 동작이 없는가
5. **호환성** — 테스트가 닿지 않는 호출자·저장 데이터·API가 그대로 동작하는가

## 왜 이렇게 바꿨나

같은 과제 3개(숨김 테스트 49개)에서 0.19.0의 개발→리뷰→수정 루프, 서브에이전트+리뷰 1회, 혼자 구현이 모두 49/49였습니다. 루프는 혼자 구현보다 시간과 비용이 약 9배 들었습니다. 품질을 정한 건 반복 리뷰가 아니라 명세였습니다. 자세한 내용은 [`evals/bench`](evals/bench/README.md)에 있습니다.

## 설치

```text
/plugin marketplace add dev-geon/veriloop
/plugin install veriloop@veriloop
```

## 1.2.0 변경 사항

1.2.0은 역할마다 추론 수준을 지정할 수 있게 하고, 리뷰가 보지 못한 범위를 문서에 남기게 합니다.

- `.veriloop.json`의 역할을 `{ "model": ..., "effort": ... }` 묶음으로 적을 수 있습니다. `spec`·`build`·`review` 스킬이 그 역할의 서브에이전트를 지정한 추론 수준으로 띄웁니다.
- 모델 이름 하나로 적은 역할은 전과 같이 추론 수준 없이 동작합니다. `init`은 추론 수준을 비워 두는 쪽을 추천합니다.
- 역할을 묶음으로 적은 뒤에는 그 파일을 함께 쓰는 모두가 1.2.0 이상이어야 합니다.
- 작업자에게 변경 때문에 사실과 달라진 주석과 범위 안 문서를 함께 고치라고 지시합니다. 리뷰가 경고로 되풀이해 적던 항목입니다.
- `REVIEW.md`에 리뷰 대상과 리뷰어의 모델·추론 수준을 적고, 돌리지 않은 테스트·보지 못한 데이터·끝까지 추적하지 못한 경로를 `### 확인하지 못한 것` 절에 적습니다.
- `### 반영 결과`는 지적마다 한 줄인 표(`지적 | 처리 | 확인`)로 쓰고, 한 번뿐인 리뷰가 보지 못한 변경을 `**리뷰 뒤에 바뀐 것**` 줄에 적습니다. `**미해결 Failed**: <n>` 줄과 `scripts/check.py`는 그대로입니다.

## 1.1.0 변경 사항

1.1.0은 명세와 리뷰 문서의 몇 군데를 고정된 형식으로 바꿔, CI가 모델 없이 검사할 수 있게 합니다.

- 수용 기준을 `| ID | 결과 | 종류 | 검증 |` 표 하나로 씁니다. `테스트` 기준은 테스트 파일 경로를, `명령` 기준은 그대로 실행하는 명령을 적습니다.
- 테스트 이름에 기준 번호를 `AC3_...`, `test_ac3_...` 형태로 넣습니다.
- 사용자가 확정하면 `IA.md`와 수용 테스트를 한 커밋으로 묶습니다. 그 뒤 수용 테스트 파일은 `IA.md`를 함께 바꾸는 커밋에서만 바뀔 수 있습니다.
- `IA.md`의 위험 등급은 `**등급**: 높음` 줄로 시작하고, `REVIEW.md`의 반영 결과는 `**미해결 Failed**: 0` 줄로 시작합니다.
- `scripts/check.py`를 추가했습니다. `spec`은 표와 기준별 테스트를, `guard`는 수용 테스트가 명세와 함께만 바뀌었는지를, `docs`는 `BUILD.md`와 위험 높음의 `REVIEW.md`를 검사합니다. `spec`·`build` 스킬과 CI가 같은 스크립트를 씁니다. 1.0.0에서 없앤 보조 스크립트는 반복 루프의 기록 관리용이었고, 이것은 CI 판정용입니다.
- 1.0.0 형식으로 쓴 `IA.md`는 그대로 두어도 됩니다. 표가 없는 명세는 `guard`가 건너뜁니다.

GitHub Actions 예시는 [docs/ci.md](docs/ci.md)에 있습니다.

## 1.0.0 변경 사항

1.0.0은 루프를 명세 우선 개발로 바꾸며 0.x와 호환되지 않습니다.

- 스킬은 `init`, `spec`, `build`, `review` 네 개입니다. `draft-spec`, `run-review-loop`, `veriloop`, `apply-review-findings`, `initialize-review-loop`는 없앴습니다.
- 수용 테스트를 명세와 함께 쓰고 확정합니다. 구현 단계는 이를 바꿀 수 없습니다.
- 작업자 모델이 구현하고, 세션 모델은 명령으로 결과를 확인합니다.
- 리뷰는 위험 높은 변경에만 1회, 새로 정의한 5개 관점으로 합니다.
- Codex 지원을 없앴습니다. Veriloop은 Claude Code 전용 플러그인입니다.
- strict blind 모드, 지적 원장, 3회 반복 루프, 최종 게이트, 실행 보관, JSON 스키마, 보조 스크립트, 진행 기록을 없앴습니다. `.agent-review/`는 더 이상 쓰지 않고 설정은 `.veriloop.json`에 둡니다.

## 저장소 구조

```
skills/init     모델 설정
skills/spec     명세와 수용 테스트 (+ references/requirement-quality.md)
skills/build    작업자 모델의 구현
skills/review   5개 관점 리뷰 (+ references/)
scripts/check.py  명세·수용 테스트·문서를 모델 없이 검사 (스킬과 CI가 함께 씀)
tests/          check.py 의 테스트
evals/bench     숨김 테스트로 채점하는 행동 벤치
docs/ci.md      CI에서 검사 돌리기
```

## 라이선스

MIT
