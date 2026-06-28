import json
import mimetypes
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from backend.services import create_agent


ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
agent = create_agent()


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


class VocabHandler(SimpleHTTPRequestHandler):
    server_version = "AIVocabAgent/0.2"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/api/notebook/list":
            date = query.get("date", [""])[0] or None
            self.send_json({
                "items": agent.repository.list_notebook(date),
                "date": date,
            })
            return
        if path == "/api/notebook/dates":
            self.send_json({"dates": agent.repository.notebook_dates()})
            return
        if path == "/api/user/stats":
            self.send_json(agent.repository.stats())
            return
        self.serve_static(path)

    def do_POST(self) -> None:
        try:
            path = urlparse(self.path).path
            payload = self.read_json()
            if path == "/api/analyze/text":
                result = agent.analyze_text(
                    payload.get("text", ""),
                    payload.get("examType", "postgraduate"),
                )
                self.send_json(result)
                return
            if path == "/api/analyze/image":
                result = agent.analyze_image(
                    payload.get("imageName", ""),
                    payload.get("examType", "postgraduate"),
                    payload.get("images", []),
                    payload.get("text", ""),
                )
                self.send_json(result)
                return
            if path == "/api/chat":
                result = agent.chat(
                    payload.get("message", ""),
                    payload.get("examType", "postgraduate"),
                    payload.get("context", ""),
                )
                self.send_json(result)
                return
            if path == "/api/notebook/favorite":
                item = payload.get("item")
                if not item or not item.get("word"):
                    raise ApiError("收藏数据缺少单词字段。")
                item["favoriteTime"] = payload.get("favoriteTime", "")
                item["favoriteDate"] = payload.get("favoriteDate", "")
                item["reviewStatus"] = item.get("reviewStatus", "未复习")
                self.send_json({"item": agent.repository.favorite_word(item)})
                return
            if path == "/api/notebook/unfavorite":
                word = payload.get("word", "")
                self.send_json({"removed": agent.repository.unfavorite_word(word)})
                return
            raise ApiError("接口不存在。", 404)
        except ValueError as exc:
            self.send_json({"error": str(exc)}, 400)
        except ApiError as exc:
            self.send_json({"error": exc.message}, exc.status)
        except Exception as exc:
            self.send_json({"error": f"服务器处理失败：{exc}"}, 500)

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def send_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_static(self, path: str) -> None:
        if path == "/":
            path = "/index.html"
        target = (FRONTEND / path.lstrip("/")).resolve()
        try:
            target.relative_to(FRONTEND.resolve())
        except ValueError:
            self.send_error(403)
            return
        if not target.exists() or not target.is_file():
            self.send_error(404)
            return
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main() -> None:
    address = ("127.0.0.1", 8000)
    httpd = ThreadingHTTPServer(address, VocabHandler)
    print("AI 生词本 Agent running at http://127.0.0.1:8000")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
