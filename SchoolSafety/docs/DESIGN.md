# 개발 구조와 인터페이스

| 파일 | 책임 |
|---|---|
| `app.py` | 로컬 서버 시작·종료와 독립 HTML 생성 |
| `safety/cards.py` | 상황 ID, 검색 표현, 학년별 첫 행동, 다음 행동, 금지 행동, 퀴즈, 출처 |
| `safety/engine.py` | 검색, 선택적 LangGraph·OpenAI 경로, AED XML 파싱·거리 계산, HTTP 처리 |
| `safety/app.html` | 학생 화면, 모드와 학년 상태, 오답 복습, 음성·위치 권한, 오프라인 검색 |
| `tools/build_notebook.py` | 위 파일을 코랩 셀에 담아 독립 실행 노트북 생성 |
| `tests/` | 검색 예문, 서버 처리기와 모델 응답 검사, 화면 상태 검사 |

## 문장 하나가 카드가 되기까지

“가스 냄새가 나고 연기가 올라와요”를 입력하면 공백·구두점을 지운 소문자 문자열에서 상황별 표현을 찾습니다. 일치한 표현 길이의 합을 점수로 사용해 최대 세 개의 상황 ID를 반환합니다. 매칭된 것이 없고 모의훈련 전송에 동의했을 때만 모델 경로를 사용합니다. 응답 JSON의 ID는 카드 목록에서 다시 확인하며 중복을 제거합니다. 학생이 후보를 눌러야 행동 카드를 엽니다.

LangGraph를 사용할 때의 노드는 `retrieve`와 `classify`입니다. 조건부 간선은 모델 사용 동의, 키 설정, 검색 결과 유무를 확인합니다. 기본 검색은 작은 한국어 표현 사전 기반이며 임베딩 색인이나 원문 PDF 자동 수집은 구현 범위 밖입니다. 부정 표현이나 간접 표현에서 부정확한 후보가 나올 수 있어 직접 선택을 항상 제공합니다.

## 서버 인터페이스

| 메서드·경로 | 요청 예시 | 성공 응답 |
|---|---|---|
| GET / | 없음 | 학생 화면 HTML |
| GET /offline.html | 없음 | 카드가 포함된 독립 HTML |
| POST /search | `{"query":"가스 냄새","training_ai":false}` | `["gas"]`. 미분류는 빈 배열 |
| POST /aed | `{"lat":37.5,"lon":127.0}` | `{"status":"AED 키 미설정","items":[]}` 또는 장소·거리 목록 |

POST의 Content-Type은 `application/json`입니다. 본문은 8 KiB까지 허용하며 검색에 사용하는 문장은 300자로 제한합니다. 잘못된 입력은 HTTP 400, 정의되지 않은 경로는 404입니다. 서버는 로컬 또는 개인 코랩 세션용입니다.

## 상태와 데이터의 수명

| 데이터 | 처리 위치 | 수명·외부 전송 |
|---|---|---|
| 훈련 기록 | 브라우저 메모리 | 같은 탭에서 유지, 새로고침 시 초기화 |
| 검색 문장 | 기본 검색은 현재 실행 서버, 오프라인은 브라우저 | 선택한 미분류 훈련 문장만 OpenAI에 전송 |
| 음성 | 브라우저의 음성 인식·합성 기능 | 기기와 제공업체 정책에 따라 외부 인식 서비스 사용 가능 |
| AED 설치 목록 | 서버 메모리 | 서버 시작 후 페이지별 수집, 전체 수집 성공 시 공개 |
| 사용자 좌표 | 브라우저 권한 확인 후 실행 서버 | 설치 목록과 직선거리 계산에 사용, 앱에서 파일에 저장하지 않음 |

## 원자료와 변경 방법

| 자료 | 사용처 |
|---|---|
| [행정안전부 국민행동요령](https://www.safekorea.go.kr/safekorea-kor/acts/nacts/action-guide.do?menuSn=4&category=fires) | 화재, 지진, 전기·가스, 교통. 개별 카드에 해당 행동요령 링크 수록 |
| [미국 적십자 응급처치](https://www.redcross.org/take-a-class/first-aid/performing-first-aid/first-aid-steps) | 심정지 의심, 기도폐쇄, 출혈, 열에 의한 화상. 국내 신고 번호와 학생 역할에 맞춰 요약 |
| [미국 적십자 어린이 수상 안전](https://www.redcross.org/take-a-class/teach-water-safety/whale-tales/lesson-8) | 익수 목격 상황 |
| [국립중앙의료원 AED 공공데이터](https://www.data.go.kr/data/15000652/openapi.do) | 설치 기관, 장소, 주소와 좌표 |

내용을 바꿀 때는 `safety/cards.py`의 상황 ID를 유지하고 해당 원문의 적용 조건을 함께 확인하세요. 연령·장소별 분기가 달라지면 `safety/app.html`도 수정합니다. 이후 아래 명령으로 배포용 파일을 갱신하고 검증합니다.

```shell
python tools/build_notebook.py
python app.py --offline docs/student-demo.html
python -m unittest discover -s tests -v
```
