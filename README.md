# 코믹픽 — 만화 추천 웹페이지 (실전프로젝트 · comics 도메인)

굿리즈(Goodreads) 만화·그래픽노블 리뷰 데이터로 만든 만화 추천 서비스 화면입니다.
추천은 사이트 안에서 계산하지 않고, 지식그래프 기반 추천 모델 **SPiKE**의 추천 서버에 묻습니다.

## 화면
- **홈**: 장르 태그(#로맨스, #액션 …) · 인기순/별점순/최신순/**추천순** 정렬 · 표지 격자 · 실시간 인기 만화 순위
- **만화 상세**: 작가·태그·소개·별점 + "이 만화와 비슷한 만화" (SPiKE)
- **로그인**: ① 내 아이디로 시작 (본 만화를 직접 넣음) ② 데이터 속 실제 독자로 체험
- **추천**: 내가 본 만화를 바탕으로 아직 안 본 만화 추천 (SPiKE)
- **챗봇**: 로그인 화면을 뺀 모든 화면의 오른쪽 아래 버튼을 누르면 대화창이 뜸. 사이트의 Claude가 대화하며 도구를 골라 부름. 작품 찾기·소개("Saga 어떤 만화야?"), 장르("어떤 장르가 있어?"), 작가의 다른 작품, 서재에 넣기("원피스 봤어")는 사이트 데이터로, 추천("나루토 같은 만화", "다크판타지 중에 골라줘")은 SPiKE 추천 에이전트에게 A2A로 물어봄
- **마이페이지**: 내 서재 + 내 리뷰 (만화 상세에서 별점·리뷰 작성)
- **추천 검증**: 데이터 속 독자를 골라, SPiKE가 학습 때 보지 못한 그 독자의 기록을 추천이 몇 개 맞혔는지 확인

## 실행
SPiKE 쪽 서버 두 개(MCP 서버 9301, 추천 에이전트 9302)가 켜져 있어야 합니다 (`swacademy-mySPiKE-serving-mainproject`).

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
export SPIKE_KEY=spk_comics_…        # SPiKE 접근 키 (따로 받음, git에 올리지 않음)
export ANTHROPIC_API_KEY=…           # 챗봇의 Claude 키 (git에 올리지 않음)
.venv/bin/streamlit run app.py      # → http://localhost:8401 (.streamlit/config.toml)
```

| 환경 변수 | 뜻 | 기본값 |
|---|---|---|
| `SPIKE_KEY` | 사이트 접근 키. 없으면 추천은 대체 목록, 챗봇은 추천하지 못함 | (없음) |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_WORKSPACE_ID` | 챗봇(사이트의 Claude) 키와 워크스페이스. 없으면 챗봇은 "지금은 챗봇을 쓸 수 없어요" | (없음) |
| `SITE_CHAT_MODEL` | 챗봇의 Claude 모델 | `claude-haiku-5-5` |
| `SPIKE_MCP_URL` | SPiKE MCP 서버 (페이지 추천) | `http://127.0.0.1:9301/mcp` |
| `SPIKE_AGENT_URL` | SPiKE 추천 에이전트 (챗봇) | `http://127.0.0.1:9302/` |
| `COMICS_DATA_DIR` | 데이터 폴더 (아래 '데이터 넣기') | 이 저장소의 `data/` |

테스트 (실제 SPiKE 서버·Claude·`data/` 없이, 가짜 SPiKE 서버와 작은 데이터로 돈다: `tests/conftest.py`):

```bash
.venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest
```

화면 전체는 Streamlit `AppTest` 로 머리 없이 켜서 페이지마다 열고 눌러 본다 (`tests/test_app.py`).

## SPiKE와의 연결 (spike.py)
| 화면 | 부르는 곳 | 입력 |
|---|---|---|
| 추천 | MCP `recommend` | 데이터 속 독자는 `user_id`, 새 아이디는 내 서재(`user_items`, 최근 500개) |
| 만화 상세 | MCP `recommend` | 보고 있는 만화(`viewing_item`) |
| 홈 추천순 | 태그 없음: MCP `recommend` 100개 + 나머지 인기순 / 태그: 그 태그의 만화(인기순 1,000개)에 MCP `score_items` | 위와 같은 기준 |
| 추천 검증 | MCP `score_items` (모델 점수, 규칙 없음) | 데이터 속 독자의 `user_id` |
| 챗봇의 추천 (`ask_spike` 도구) | A2A 추천 에이전트 (명세 1.0) | 손님의 말 + `user_id` 또는 `user_items` (+ 손님이 좋아한다고 말한 만화) |

- 후처리 규칙(본 만화 빼기, 같은 작품 빼기·하나만 남기기, 좋아한 작가 올리기)은 모두 SPiKE의 comics 명세에 있습니다. 사이트는 받은 순서대로 보여 줍니다.
- 챗봇(`chat_agent.py`): 사이트의 Claude(Haiku 5.5)가 도구 `search_comics`, `comic_info`, `list_genres`, `author_works`, `add_to_library`, `ask_spike`를 골라 부릅니다. 추천 목록은 사이트 Claude가 만들지 않고, `ask_spike`로 받은 목록만 카드로 보입니다.
- 챗봇의 추천 이유 (SPiKE 단계 B): A2A 답의 상품마다 `reason`은 가로 카드(왼쪽 표지, 오른쪽 제목과 이유 전체)의 초록 상자로, 목록의 `reason_summary`는 카드 묶음 위 한 줄로 코드가 그대로 붙입니다. 사이트 Claude는 답 글에서 한두 권의 이유만 받은 이유 안에서 말합니다. 페이지 추천(MCP)에는 이유가 없습니다.
- 추천 이유 시연: 로그인 → '데이터 속 독자로 체험' → '추천 이유 보기'는 본 만화 11~20권인 독자 100명이고, 고르면 홈으로 갑니다 (오른쪽 아래 버튼으로 챗봇을 엽니다). 본 만화가 많은 독자(추천 검증용, 55권 이상)는 좋아한 작품마다의 몫이 고르게 퍼져 이유가 "취향에 가까운 만화예요"뿐입니다.
- 추천 에이전트가 되물으면 사이트 코드가 먼저 답합니다: 장르 같은 조건 → 그 태그의 만화를 후보로, 말 속의 작품 이름 → 사이트의 제목 검색(한국어 제목 포함)으로 찾은 id, 기준이 없으면 손님의 서재. 그 밖의 질문은 사이트 Claude가 손님에게 전하고 손님의 답을 이어서 보냅니다.
- 학습 데이터에 없는 독자는 서재로 다시 묻습니다. 기록이 없는 손님에게는 인기 만화를 보입니다.
- **대체 목록**: SPiKE 쪽에 닿지 않으면 (꺼짐, 2초 시간 초과, 키 오류) 페이지 추천은 인기순으로 보이고 "대체 목록" 표시를 붙입니다. 챗봇은 "지금은 추천할 수 없어요"라고 답합니다.

## 데이터 넣기 (깃허브에는 데이터를 올리지 않음)
굿리즈 데이터는 학술용으로만 허용되어 재배포하지 않습니다. 실행하려면 `data/` 폴더에 아래 파일을 넣어 주세요 (팀 내부 공유).

| 파일 | 내용 |
|---|---|
| `items.json` | 만화 목록: id, 제목, 작가, 표지 주소, 소개, 별점, 리뷰 수, 태그, 연도 |
| `readers.json` | 데이터 속 독자별 본 만화 목록 (시간순) |
| `reviews.json` | 추천 검증 화면용 리뷰 (시연 독자 300명) |
| `eval_spike.json` | 추천 검증 화면용: 시연 독자의 SPiKE 학습·검증·시험 기록과 전체 평균 (`tools/make_eval_spike.py`로 만듦) |
| `users.json` | 페이지에서 만든 아이디와 서재 (자동 생성) |

예전 임시 추천이 쓰던 `neighbors.json`, `eval.json`, `model_recs.csv`는 더 쓰지 않습니다.

## 추천 검증 방법
SPiKE comics 모델은 독자마다 기록을 무작위로 학습 70% · 검증 10% · 시험 20%로 나눠 학습했습니다. 시험 기록은 모델이 학습 때 보지 않았습니다.
화면은 학습 기록을 바탕으로 추천 20개(모델 점수 순서, 학습·검증 기록은 뺌)를 실시간으로 받아, 시험 기록을 몇 개 맞혔는지 보여 줍니다.

| 방법 | Recall@20 (독자 11,455명 평균) |
|---|---|
| 인기순 (학습 기록의 인기) | 14.1% |
| SPiKE | 24.4% (인기순 대비 ×1.73) |

SPiKE 숫자는 학습 때의 test 결과(Recall@20 0.2441)와 같습니다. 후처리 규칙을 적용하기 전 기준입니다.
`eval_spike.json`은 SPiKE 쪽에서 만듭니다:

```bash
python tools/make_eval_spike.py --prep <mySPiKE/data/comics_v1/prep/v1> --bundle <comics_v1 서빙 묶음 export 폴더>
```

## 출처
Mengting Wan, Julian McAuley. "Item Recommendation on Monotonic Behavior Chains." RecSys 2018.
Mengting Wan, Rishabh Misra, Ndapa Nakashole, Julian McAuley. "Fine-grained Spoiler Detection from Large-Scale Review Corpora." ACL 2019.
