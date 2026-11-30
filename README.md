# NVIDIA Physical AI 한글 학습 (PWA)

OpenUSD · Isaac Sim · Isaac Lab · Isaac ROS 문서를 문장 단위 한글 번역·용어 해설·퀴즈·플래시카드로 공부하는 오프라인 웹앱입니다.

- 원문: Learn OpenUSD (NVIDIA, Apache-2.0), Isaac Lab (BSD-3-Clause / Apache-2.0), Isaac Sim 저장소 문서 (Apache-2.0), Isaac ROS 문서 (© NVIDIA, NVIDIA 사이트 이용 약관 적용)
- 비공식 학습용 번역·해설본입니다.

## 퀴즈 · 시험 대비

- 하단 **퀴즈** 탭: 전체 666문항(OpenUSD 488문항 포함), 트랙·시험 영역·모듈·레슨별 연습, 랜덤 20문제, 안 푼 문제, 오답노트
- **실전 모의고사**: OpenUSD 9개 영역(합성, 콘텐츠 집계, 데이터 모델링, 파이프라인, 데이터 교환, 디버깅, 시각화, 커스터마이징, 로보틱스 × OpenUSD)에서 무작위 60문항 · 90분 · 영역별 성적표
- 문제 원본은 `quiz/*.json`이며, 수정 후 `python3 tools/build_quiz.py`로 `index.html`에 반영합니다. 문항 id는 `파일명-순번`이므로 새 문제는 파일 끝에 추가하세요.

## 실습 노트

- [Day 05 · OmniGraph로 Nova Carter 구동하기 (교재 5-3)](docs/day05-nova-carter-omnigraph.md) — ROS 2 통신 개념, 터미널 명령, Action Graph 노드 11개와 선 13개, 운전 명령, 문제 해결
