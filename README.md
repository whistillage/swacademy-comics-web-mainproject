# 코믹픽 — 만화 추천 웹페이지 (실전프로젝트 · comics 도메인)

굿리즈(Goodreads) 만화·그래픽노블 리뷰 데이터로 만든 만화 추천 서비스 화면입니다.
지식그래프 기반 추천 모델(SPiKE)의 결과를 붙일 수 있게 만들었습니다.

## 화면
- **홈**: 장르 태그(#로맨스, #액션 …) · 인기순/별점순/최신순/추천순 정렬 · 표지 격자 · 실시간 인기 만화 순위
- **만화 상세**: 작가·태그·소개·별점 + "이 만화를 본 독자들이 함께 본 만화"
- **로그인**: ① 내 아이디로 시작 (본 만화를 직접 넣음) ② 데이터 속 실제 독자로 체험
- **추천**: 내가 본 만화를 바탕으로 아직 안 본 만화 추천 (추천 이유 표시)
- **챗봇**: 웹사이트 에이전트가 추천 에이전트에게 A2A(Agent2Agent)로 물어보고 답함 ("나루토 같은 만화 추천해줘", "로맨스 만화 추천해줘", "Saga 어떤 만화야?", "원피스 봤어")
- **마이페이지**: 내 서재 + 내 리뷰 (만화 상세에서 별점·리뷰 작성)
- **추천 검증**: 데이터 속 독자를 골라, 그 독자가 실제로 쓴 리뷰와 비교해 추천이 맞았는지 확인

## 실행
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 에이전트 구조 (A2A)
`
사용자 ─ 챗봇(웹사이트 에이전트, chat_agent.py) ─A2A─▶ 추천 에이전트(rec_agent.py → 이후 SPiKE 에이전트)
`
- 추천 에이전트 소개 카드: `GET /.well-known/agent-card.json`, 요청: `POST /` JSON-RPC 2.0 `message/send`
- 요청 data 예: `{"skill": "similar", "item_id": "s_naruto", "k": 6}`, `{"skill": "recommend", "seen": [...], "user_id": "...", "tag": "로맨스"}`
- 응답 data: `{"items": [{"id": ..., "score": ...}], "source": "..."}`
- 기본은 페이지가 켜질 때 임시 추천 에이전트(포트 9101)가 같이 켜집니다. 다른 추천 에이전트를 쓰려면 환경 변수 `REC_AGENT_URL`에 주소를 넣고 실행하세요.
- 챗봇은 지금 규칙형이며, `chat_agent.py`의 `llm_understand`에 AI(LLM)를 연결할 수 있게 비워 두었습니다.

## 데이터 넣기 (깃허브에는 데이터를 올리지 않음)
굿리즈 데이터는 학술용으로만 허용되어 재배포하지 않습니다. 실행하려면 `data/` 폴더에 아래 파일을 넣어 주세요 (팀 내부 공유).

| 파일 | 내용 |
|---|---|
| `items.json` | 만화 목록: id, 제목, 작가, 표지 주소, 소개, 별점, 리뷰 수, 태그, 연도 |
| `neighbors.json` | 만화마다 "함께 본 만화" 30개와 점수 |
| `readers.json` | 데이터 속 독자별 본 만화 목록 (시간순) |
| `eval.json`, `reviews.json` | 추천 검증 화면용 (시연 독자 300명) |
| `model_recs.csv` | (선택) SPiKE 추천 결과 |
| `users.json` | 페이지에서 만든 아이디와 서재 (자동 생성) |

## 후처리 규칙 (recommender.py)
모델(또는 임시 추천)이 낸 순서를 그대로 보여 주지 않고 한 번 다듬습니다.
- 이미 본 만화 빼기
- **같은 작품의 다른 판 빼기·하나만 남기기**: 제목 앞부분(':' '(' 앞)이 같고 작가가 겹치며, 한쪽이 시리즈 이름 그대로이거나 합본·특별판을 뜻하는 말(Omnibus, Deluxe, Edition, Volume 등)이 붙은 경우
  - 예: 'Rat Queens: Deluxe Edition'을 본 독자에게 'Rat Queens'를 추천하지 않음 (후처리 전에는 실제로 추천 1위였던 사례)
  - 'Batman: Year One'과 'Batman: The Killing Joke'처럼 같은 세계관의 다른 이야기는 그대로 둠

## 추천 검증 방법
독자마다 리뷰를 시간순으로 놓고 앞 80%만 입력으로 써서 추천 20개를 만든 뒤, 뒤 20%(실제로 나중에 본 만화)를 몇 개 맞혔는지 셉니다.
"함께 본 만화" 점수도 모든 독자의 앞 80% 기록으로만 계산해 정답이 새어 들어가지 않게 했습니다.

| 방법 | Recall@20 (독자 11,457명 평균) |
|---|---|
| 인기순 | 12.4% |
| 함께 본 만화 (임시 추천) | 16.3% (인기순 대비 ×1.31) |

검증 숫자는 후처리 규칙을 적용하기 전 기준입니다. 화면에서 쓰는 파일: `eval.json`(시연 독자 300명의 입력·정답·추천), `reviews.json`(그 독자들의 리뷰)

## 모델(SPiKE) 결과 연결하기
`data/model_recs.csv` 를 아래 형식으로 넣으면, 데이터 속 독자에게는 자동으로 모델 추천이 나옵니다
(홈의 "추천순" 정렬과 "추천" 화면). 파일이 없으면 임시 추천(함께 본 만화)이 나옵니다.

```
user_id,item_id,score
0008931c0cde961e9c802c5a58196d23,s_one_piece,0.93
```

- user_id·item_id는 모델 안의 숫자 번호가 아니라 **제출한 데이터(interactions.jsonl, items.csv)의 원래 문자열**이어야 합니다.

새로 만든 아이디는 학습 데이터에 없어서, 본 만화를 바탕으로 "함께 본 만화" 방식으로 추천합니다.

## 출처
Mengting Wan, Julian McAuley. "Item Recommendation on Monotonic Behavior Chains." RecSys 2018.
Mengting Wan, Rishabh Misra, Ndapa Nakashole, Julian McAuley. "Fine-grained Spoiler Detection from Large-Scale Review Corpora." ACL 2019.
