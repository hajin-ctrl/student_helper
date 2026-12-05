import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from safety import engine
from safety.cards import CARDS

class Request:
    """HTTP 처리기를 실제 요청 바이트로 호출하는 메모리 전송 계층."""
    def __init__(self, raw):
        self.raw = raw
        self.output = bytearray()

    def makefile(self, *args):
        return io.BytesIO(self.raw)

    def sendall(self, data):
        self.output.extend(data)

def request(path, data=None):
    body = json.dumps(data).encode() if data is not None else b""
    method = "POST" if body else "GET"
    head = (f"{method} {path} HTTP/1.0\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(body)}\r\n\r\n").encode()
    conn = Request(head + body)
    engine.Handler(conn, ("local",0), None)
    header, body = conn.output.split(b"\r\n\r\n", 1)
    return int(header.split()[1]), body.decode()

class ProjectTests(unittest.TestCase):
    def test_sources_and_quizzes(self):
        self.assertEqual(len(CARDS), 10)
        for name, card in CARDS.items():
            with self.subTest(name=name):
                self.assertTrue(card["source"].startswith("https://"))
                self.assertIn(name, engine.retrieve(card["title"]))
                self.assertTrue(card["choices"][card["correct"]])
                self.assertTrue(all(card[k] for k in ("first","follow","avoid")))

    def test_examples(self):
        samples = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))
        for msg, ids in samples:
            with self.subTest(msg=msg):
                self.assertEqual(set(engine.candidates(msg)), set(ids))

    def test_no_model_for_live(self):
        with patch.object(engine, "AI_KEY", "fixture"), patch.object(engine.urllib.request, "urlopen") as model:
            self.assertEqual(engine.candidates("구름", False), [])
            model.assert_not_called()

    def test_classifier_filters_response(self):
        payload={"choices":[{"message":{"content":json.dumps({"ids":["gas","gas","undefined"]})}}]}
        with patch.object(engine.urllib.request,"urlopen",return_value=io.BytesIO(json.dumps(payload).encode())):
            self.assertEqual(engine.model_node({"query":"훈련 문장"})["matches"],["gas"])

    def test_model_unavailable(self):
        with patch.object(engine.urllib.request,"urlopen",side_effect=TimeoutError):
            self.assertEqual(engine.model_node({"query":"훈련 문장"})["matches"],[])

    def test_aed_sort_and_parse(self):
        self.assertEqual(engine.nearest([(37.51,127,"B"),(37.5,127,"A")],37.5,127)[0],
                         {"label":"A","metres":0})
        raw=b"<r><resultCode>00</resultCode><totalCount>1</totalCount><items><item><wgs84Lat>bad</wgs84Lat></item></items></r>"
        self.assertEqual(engine.parse_page(raw),(1,1,[]))
        with self.assertRaises(ValueError):
            engine.parse_page(b"<r><resultCode>30</resultCode></r>")

    def test_http(self):
        for path in ("/","/offline.html"):
            status,body=request(path)
            self.assertEqual(status,200)
            self.assertIn("안전 한 걸음",body)
            self.assertNotIn("__CARDS__",body)
        self.assertEqual(json.loads(request("/search",{"query":"가스 냄새"})[1]),["gas"])
        self.assertEqual(request("/search",{"query":12})[0],400)
        self.assertEqual(request("/aed",{"lat":99,"lon":127})[0],400)
        self.assertEqual(request("/missing")[0],404)

    def test_notebook_contains_current_sources(self):
        root=Path(__file__).resolve().parents[1]
        nb=json.loads((root/"notebooks/School_Safety_Colab.ipynb").read_text(encoding="utf-8"))
        names=[]
        for cell in nb["cells"]:
            if cell["cell_type"]!="code":
                continue
            src="".join(cell["source"])
            if src.startswith("%%writefile "):
                line,_,body=src.partition("\n")
                name=line.removeprefix("%%writefile /content/school_safety_demo/")
                self.assertEqual(body.rstrip(),(root/name).read_text(encoding="utf-8").rstrip())
                names.append(name)
            else:
                compile(src,"notebook","exec")
        self.assertEqual(len(names),5)
