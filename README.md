# NVIDIA Physical AI 한글 학습 (PWA)

OpenUSD · Isaac Sim · Isaac Lab · Isaac ROS 문서와 NCA-OpenUSD 학습 가이드를 문장 단위 한글 번역·용어 해설·퀴즈·플래시카드로 공부하는 오프라인 웹앱입니다.

- 원문: Learn OpenUSD (NVIDIA, Apache-2.0), Isaac Lab (BSD-3-Clause / Apache-2.0), Isaac Sim 저장소 문서 (Apache-2.0), Isaac ROS 문서 (© NVIDIA, NVIDIA 사이트 이용 약관 적용)
- 비공식 학습용 번역·해설본입니다.

## NCA-OpenUSD 트랙

- **과정 → NCA-OpenUSD**: NVIDIA NCA-OUSD(Certified Associate: OpenUSD Foundations and Workflows) 학습 가이드 v0.4(초안, 2026-11-24)를 영어 원문 + 한국어로 정리했습니다. 가이드 개요·추천 학습 경로, 도메인 1–4 레슨 30개(확인 문제 E1.1–E4.8과 모범 답안), 보충 주제 S1–S3, 워크플로 사례 5개, 용어집, 공식 읽기 목록 R01–R33, 블루프린트 커버리지가 들어 있습니다.
- **연습문제 24개(P01–P24)**: 가이드의 연습 워크북 문항을 그대로 옮겼습니다. 퀴즈 탭의 `NCA` 또는 과정 화면에서 🇺🇸 English / 🇰🇷 한국어 / 영+한 버전으로 풀 수 있고, 보기는 원본 A–D 순서를 유지하며 답을 고르면 보기마다 해설이 나옵니다. 전체 문제은행·모의고사와는 섞이지 않습니다.
- 잠정 블루프린트 기반 초안이므로 승인된 시험 명세나 공식 합격 기준이 아닙니다.
- 원본 데이터는 `nca/`(레슨 `content_*.py`, 연습문제 `practice.py`)에 있고, 수정 후 `python3 tools/build_nca.py`로 `index.html`에 반영합니다.

## 퀴즈 · 시험 대비

- 하단 **퀴즈** 탭: 전체 666문항(OpenUSD 488문항 포함), 트랙·시험 영역·모듈·레슨별 연습, 랜덤 20문제, 안 푼 문제, 오답노트
- **실전 모의고사**: OpenUSD 9개 영역(합성, 콘텐츠 집계, 데이터 모델링, 파이프라인, 데이터 교환, 디버깅, 시각화, 커스터마이징, 로보틱스 × OpenUSD)에서 무작위 60문항 · 90분 · 영역별 성적표
- **언어 옵션**: 퀴즈·모의고사 화면 위 버튼(한국어 / English / 영+한)이나 `나 → 설정 → 퀴즈 언어`에서 바꿀 수 있습니다. 질문·보기·해설 모두 영어 원문 용어로 번역되어 있습니다.
- 문제 원본은 `quiz/*.json`(한국어)과 `quiz/en/*.json`(영어, 같은 순서)이며, 수정 후 `python3 tools/build_quiz.py`로 `index.html`에 반영합니다. 문항 id는 `파일명-순번`이므로 새 문제는 파일 끝에 추가하세요.
