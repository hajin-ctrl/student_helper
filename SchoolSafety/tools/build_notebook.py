"""저장소 원본으로부터 단독 실행 가능한 코랩 노트북을 만든다."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cells = []

def add(kind, body):
    c = dict(cell_type=kind, id=f"school-{len(cells):02}", metadata={},
             source=body.strip().splitlines(keepends=True))
    if kind == "code":
        c.update(outputs=[], execution_count=None)
    cells.append(c)

add("markdown", """# 안전 한 걸음 · 학생 안전 대응 에이전트
**런타임 → 모두 실행**을 누르면 마지막 셀에 학생 화면이 열립니다. CPU 런타임으로 충분합니다. 파일 업로드나 Google Drive 연결 없이 실행됩니다.

첫 시연은 **모의훈련 → 화재 → 퀴즈 → 나의 훈련 기록** 순서로 진행하세요. 실제 상황 모드에서는 신고 버튼을 누르지 않고 화면만 시연하세요. 실제 위급 상황에서는 안전 확보와 긴급 신고가 우선입니다.

선택 기능은 왼쪽 열쇠 아이콘에서 비밀을 등록하고 노트북 액세스를 허용한 뒤 아래 스위치를 켜세요. OpenAI에는 사용자가 동의한 미분류 훈련 문장만 보냅니다. 공공데이터포털의 AED 서비스는 승인된 일반 인증키(Decoding)를 사용합니다. 위치 권한과 마이크가 막히면 새 창에서 여세요.
""")
add("code",'''# @title 1. 실행 준비
ENABLE_TRAINING_AI = False # @param {type:"boolean"}
ENABLE_AED = False # @param {type:"boolean"}
USE_LANGGRAPH = True # @param {type:"boolean"}
import os, sys, subprocess, importlib.util
from pathlib import Path
from google.colab import userdata

ROOT = Path("/content/school_safety_demo")
(ROOT / "safety").mkdir(parents=True, exist_ok=True)
if USE_LANGGRAPH and importlib.util.find_spec("langgraph") is None:
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "langgraph>=1,<2"], check=True, timeout=150)
    except (OSError, subprocess.SubprocessError):
        print("LangGraph 설치가 어려워 기본 검색을 사용합니다.")

env = os.environ.copy()
for key, enabled in [("OPENAI_API_KEY",ENABLE_TRAINING_AI),("DATA_GO_KR_KEY",ENABLE_AED)]:
    env.pop(key, None)
    if enabled:
        try:
            env[key] = userdata.get(key) or ""
        except Exception:
            print(key, "등록 상태와 액세스를 확인하세요. 기본 기능으로 계속합니다.")
env["SAFETY_DISABLE_GRAPH"] = "0" if USE_LANGGRAPH else "1"
''')
add("markdown","## 2. 프로젝트 파일 준비\n각 셀은 현재 코랩 작업 공간에 저장소와 같은 파일을 작성합니다. 키와 훈련 결과는 소스 파일에 기록하지 않습니다.")
for name in ("safety/__init__.py","safety/cards.py","safety/app.html","safety/engine.py","app.py"):
    add("code",f"%%writefile /content/school_safety_demo/{name}\n"+(ROOT/name).read_text(encoding="utf-8")+"\n")
add("markdown","## 3. 실행과 종료\n학생 화면을 새 창 또는 아래에서 열 수 있습니다. 연결 없이 사용할 때는 화면 하단의 HTML을 미리 저장하세요. 시연 후에는 **런타임 → 연결 해제 및 런타임 삭제**로 종료합니다.")
add("code",'''from google.colab import output
from IPython.display import HTML, display
from urllib.parse import urlsplit
import html
if "student_server" in globals() and student_server.poll() is None:
    student_server.terminate()
    student_server.wait(timeout=10)
student_server = subprocess.Popen(
    [sys.executable, "-u", "app.py", "--port", "0"], cwd=ROOT, env=env,
    stdout=subprocess.PIPE, text=True, encoding="utf-8")
startup = student_server.stdout.readline().strip()
if not startup.startswith("http://"):
    raise RuntimeError("서버가 시작되지 않았습니다. 바로 위 오류와 파일 작성 셀을 확인하세요.")
port = urlsplit(startup.split()[0]).port
try:
    url = output.eval_js(f"google.colab.kernel.proxyPort({port})")
    display(HTML(f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">학생 화면 새 창에서 열기 ↗</a>'))
except Exception:
    print("아래 화면을 사용하세요.")
output.serve_kernel_port_as_iframe(port, height=820)
''')
notebook = dict(nbformat=4, nbformat_minor=5, cells=cells, metadata=dict(
    kernelspec=dict(display_name="Python 3",name="python3"),language_info=dict(name="python")))
(ROOT/"notebooks/School_Safety_Colab.ipynb").write_text(
    json.dumps(notebook,ensure_ascii=False,indent=1)+"\n", encoding="utf-8")
