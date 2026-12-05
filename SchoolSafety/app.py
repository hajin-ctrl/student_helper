"""로컬 시연 서버와 오프라인 안내 파일 생성."""
import argparse
from pathlib import Path

from safety.engine import create_server, make_page

def main():
    parser = argparse.ArgumentParser(description="안전 한 걸음 · 학생 안전교육")
    parser.add_argument("--port", type=int, default=7860, help="로컬 포트 (기본 7860)")
    parser.add_argument("--offline", type=Path, help="오프라인 HTML 생성 후 종료")
    args = parser.parse_args()
    if args.offline:
        args.offline.write_text(make_page(offline=True), encoding="utf-8")
        print(args.offline.resolve())
        return
    with create_server(args.port) as server:
        print(f"http://127.0.0.1:{server.server_port}  ·  종료하려면 Ctrl+C", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
