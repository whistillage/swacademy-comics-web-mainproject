# 코믹픽 — 만화 추천 웹페이지 (실전프로젝트 · comics 도메인)

굿리즈(Goodreads) 만화·그래픽노블 리뷰 데이터로 만든 만화 추천 서비스 화면입니다.
지식그래프 기반 추천 모델(SPiKE)의 결과를 붙일 수 있게 만들었습니다.

## 화면
- **홈**: 장르 태그(#로맨스, #액션 …) · 인기순/별점순/최신순/추천순 정렬 · 표지 격자 · 실시간 인기 만화 순위
- **만화 상세**: 작가·태그·소개·별점 + "이 만화를 본 독자들이 함께 본 만화"
- **로그인**: ① 내 아이디로 시작 (본 만화를 직접 넣음) ② 데이터 속 실제 독자로 체험
- **내 서재**: 본 만화 추가·빼기
- **추천**: 내가 본 만화를 바탕으로 아직 안 본 만화 추천 (추천 이유 표시)

## 실행
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 데이터 넣기 (깃허브에는 데이터를 올리지 않음)
굿리즈 데이터는 학술용으로만 허용되어 재배포하지 않습니다. 실행하려면 `data/` 폴더에 아래 파일을 넣어 주세요 (팀 내부 공유).

| 파일 | 내용 |
|---|---|
| `items.json` | 만화 목록: id, 제목, 작가, 표지 주소, 소개, 별점, 리뷰 수, 태그, 연도 |
| `neighbors.json` | 만화마다 "함께 본 만화" 30개와 점수 |
| `readers.json` | 데이터 속 독자별 본 만화 목록 (시간순) |
| `model_recs.csv` | (선택) SPiKE 추천 결과 |
| `users.json` | 페이지에서 만든 아이디와 서재 (자동 생성) |

## 모델(SPiKE) 결과 연결하기
`data/model_recs.csv` 를 아래 형식으로 넣으면, 데이터 속 독자에게는 자동으로 모델 추천이 나옵니다
(홈의 "추천순" 정렬과 "추천" 화면). 파일이 없으면 임시 추천(함께 본 만화)이 나옵니다.

```
user_id,item_id,score
0008931c0cde961e9c802c5a58196d23,s_one_piece,0.93
```

새로 만든 아이디는 학습 데이터에 없어서, 본 만화를 바탕으로 "함께 본 만화" 방식으로 추천합니다.

## 출처
Mengting Wan, Julian McAuley. "Item Recommendation on Monotonic Behavior Chains." RecSys 2018.
Mengting Wan, Rishabh Misra, Ndapa Nakashole, Julian McAuley. "Fine-grained Spoiler Detection from Large-Scale Review Corpora." ACL 2019.
