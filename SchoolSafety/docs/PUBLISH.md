# GitHub에 게시하기

1. 배포 ZIP을 모두 풀고 `README.md`, `app.py`, `notebooks`, `.github`가 함께 보이는 폴더를 엽니다. 이 폴더의 내용이 저장소 최상위에 들어갑니다.
2. GitHub의 **New repository**에서 본인 계정 또는 팀 조직에 새 저장소를 생성합니다. 아래 절차는 README를 자동 생성하지 않은 빈 저장소를 기준으로 합니다.
3. VS Code에서 해당 폴더를 열고 터미널에서 다음 명령을 실행합니다. remote add 명령의 주소는 방금 생성한 저장소의 HTTPS 주소로 바꾸세요.

```shell
git init -b main
git add .
git status --short
git commit -m "Add student safety education agent and Colab demo"
git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-REPOSITORY.git
git push -u origin main
```

커밋 전에 `git status --short`에서 노트북, 문서, 소스, 테스트와 워크플로가 포함됐는지 확인하세요. 인증키는 Colab 보안 비밀 또는 환경변수로만 설정합니다. 기존 팀 저장소에 합칠 때는 해당 저장소를 먼저 복제하고 새 브랜치에서 파일을 추가한 뒤 PR을 엽니다.

4. 게시 후 첫 화면의 README에서 실행 안내와 노트북 링크를 열어 보세요. **Actions → Project verification**에서 두 실행 경로의 결과를 확인할 수 있습니다.
5. 공개 저장소에서 발표용 Colab 바로가기를 만들 수 있습니다. 아래 주소의 계정과 저장소명을 바꿔 브라우저에서 열고, 실제 노트북이 표시되는지 확인한 뒤 README 상단에 추가하세요.

```text
https://colab.research.google.com/github/YOUR-ACCOUNT/YOUR-REPOSITORY/blob/main/notebooks/School_Safety_Colab.ipynb
```

프로젝트 소개란에는 “초·중·고 학생을 위한 상황별 안전 대응 안내 및 모의훈련 에이전트. Google Colab과 오프라인 HTML 지원”을 사용할 수 있습니다.
