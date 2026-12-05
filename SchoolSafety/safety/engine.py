import json
import math
import os
from pathlib import Path
import re
import threading
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import TypedDict
from .cards import CARDS

MODEL = os.getenv("SAFETY_MODEL", "gpt-4o-mini")
AI_KEY = os.getenv("OPENAI_API_KEY", "")
AED_KEY = os.getenv("DATA_GO_KR_KEY", "")
TEMPLATE = Path(__file__).with_name("app.html").read_text(encoding="utf-8")

def make_page(offline=False):
    return (TEMPLATE.replace("__CARDS__", json.dumps(CARDS, ensure_ascii=False).replace("<", r"\u003c"))
            .replace("__OFFLINE__", json.dumps(offline))
            .replace("__AI__", json.dumps(bool(AI_KEY) and not offline))
            .replace("__AED__", json.dumps(bool(AED_KEY) and not offline)))

def create_server(port=0):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    if AED_KEY:
        threading.Thread(target=refresh_aed, args=(aed_cache, AED_KEY), daemon=True).start()
    return server

def normalize(value):
    return re.sub(r"[^가-힣a-z0-9]", "", value.lower())

def retrieve(query):
    """검색 대상은 출처가 있는 카드. 일치하지 않는 질문은 빈 목록을 반환한다."""
    query = normalize(query)
    scores = []
    for name, c in CARDS.items():
        terms = set(map(normalize, [c["title"], *c["keys"]]))
        score = sum(len(term) for term in terms if term in query)
        if score:
            scores.append((score, name))
    return [name for _, name in sorted(scores, reverse=True)[:3]]

class State(TypedDict, total=False):
    query: str
    use_ai: bool
    matches: list

def search_node(state):
    return {"matches": retrieve(state["query"])}

def model_node(state):
    # 선택적 언어 모델은 훈련 문장의 상황 ID만 제안한다.
    prompt = "가상 훈련 문장에서 가능한 상황 ID 최대 3개를 고르세요. 불명확하면 빈 목록. JSON 객체 ids 배열로만 반환. " + str({k:v["title"] for k,v in CARDS.items()})
    body = dict(model=MODEL, messages=[dict(role="system",content=prompt),
                dict(role="user",content=state["query"])],response_format={"type":"json_object"})
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions",
          data=json.dumps(body).encode(), headers={"Content-Type":"application/json","Authorization":"Bearer "+AI_KEY})
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            raw=json.load(response)["choices"][0]["message"]["content"]
        ids=json.loads(raw)["ids"]
        if isinstance(ids,list):
            return {"matches":list(dict.fromkeys(i for i in ids if isinstance(i,str) and i in CARDS))[:3]}
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        pass
    return {"matches":[]}

def use_model(state):
    return bool(AI_KEY and state.get("use_ai") and not state["matches"])

try:
    if os.getenv("SAFETY_DISABLE_GRAPH") == "1":
        raise ImportError
    from langgraph.graph import START, END, StateGraph
except ImportError:
    graph = None
else:
    builder = StateGraph(State)
    builder.add_node("retrieve", search_node)
    builder.add_node("classify", model_node)
    builder.add_edge(START,"retrieve")
    builder.add_conditional_edges("retrieve", use_model, {True:"classify", False:END})
    builder.add_edge("classify",END)
    graph = builder.compile()

def candidates(query, use_ai=False):
    state = {"query":query[:300], "use_ai":use_ai}
    if graph is not None:
        return graph.invoke(state)["matches"]
    state.update(search_node(state))
    return model_node(state)["matches"] if use_model(state) else state["matches"]

def parse_page(raw):
    root = ET.fromstring(raw)
    if root.findtext(".//resultCode") != "00":
        raise ValueError("AED API 응답을 확인할 수 없습니다.")
    items = root.findall(".//items/item")
    rows = []
    for item in items:
        try:
            lat, lon = (float(item.findtext(field) or "") for field in ("wgs84Lat","wgs84Lon"))
        except ValueError:
            continue
        if 32 < lat < 40 and 124 < lon < 133:
            label = " · ".join(filter(None,(item.findtext(k) for k in ("org","buildPlace","buildAddress"))))
            if label:
                rows.append((lat,lon,label))
    return int(root.findtext(".//totalCount") or 0), len(items), rows

def nearest(rows, lat, lon):
    def distance(row):
        a,b=map(math.radians,(lat,row[0]))
        h=math.sin((a-b)/2)**2+math.cos(a)*math.cos(b)*math.sin(math.radians(lon-row[1])/2)**2
        return round(12742000*math.asin(math.sqrt(min(1,h))))
    return sorted((dict(label=r[2],metres=distance(r)) for r in rows),key=lambda r:r["metres"])[:3]

aed_cache = {"status":"AED 키 미설정", "rows":[]}
def refresh_aed(cache, key):
    cache["status"]="전국 AED 목록을 준비 중입니다."
    seen, rows = 0, []
    try:
        for page in range(1,301):
            params=urllib.parse.urlencode(dict(serviceKey=key,pageNo=page,numOfRows=1000))
            url="https://apis.data.go.kr/B552657/AEDInfoInqireService/getEgytAedManageInfoInqire?"+params
            with urllib.request.urlopen(url,timeout=15) as res:
                total,count,new=parse_page(res.read())
            seen+=count
            rows.extend(new)
            if seen>=total and rows:
                cache.update(rows=rows,status="준비 완료")
                return
            if not count:
                break
    except (OSError,ValueError,ET.ParseError):
        pass
    cache["status"]="목록을 받지 못했습니다. 키 승인 상태와 네트워크를 확인하세요."

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def send_data(self,status,mime,body):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path.split("?")[0] in ("/","/offline.html"):
            page=make_page(offline=self.path.startswith("/offline"))
            self.send_data(200,"text/html; charset=utf-8",page.encode())
        else:
            self.send_error(404)
    def do_POST(self):
        try:
            if self.headers.get_content_type()!="application/json":
                raise ValueError
            length=int(self.headers.get("Content-Length","0"))
            if not 0 < length <= 8192:
                raise ValueError
            data=json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
            if self.path=="/search":
                if not isinstance(data.get("query"), str):
                    raise ValueError
                result=candidates(data["query"],data.get("training_ai") is True)
            elif self.path=="/aed":
                lat,lon=float(data["lat"]),float(data["lon"])
                if not (-90<=lat<=90 and -180<=lon<=180):
                    raise ValueError
                result={"status":aed_cache["status"],"items":nearest(aed_cache["rows"],lat,lon)}
            else:
                self.send_error(404)
                return
            self.send_data(200,"application/json",json.dumps(result).encode())
        except (ValueError,TypeError,KeyError):
            self.send_error(400)
