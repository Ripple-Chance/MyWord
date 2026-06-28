import json
from pathlib import Path
from typing import Any


class JsonRepository:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.save(self._default_data())

    def _default_data(self) -> dict[str, Any]:
        return {
            "user": {
                "userId": "demo-user",
                "username": "考研英语学习者",
                "examType": "postgraduate",
                "latestQueryTime": "",
                "queryCount": 0,
            },
            "queries": [],
            "notebook": [],
        }

    def load(self) -> dict[str, Any]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, FileNotFoundError):
            data = self._default_data()
            self.save(data)
            return data

    def save(self, data: dict[str, Any]) -> None:
        self.path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def update_query_stats(self, record: dict[str, Any]) -> dict[str, Any]:
        data = self.load()
        data["queries"].insert(0, record)
        data["queries"] = data["queries"][:20]
        data["user"]["latestQueryTime"] = record["createdAt"]
        data["user"]["queryCount"] = int(data["user"].get("queryCount", 0)) + 1
        self.save(data)
        return data["user"]

    def favorite_word(self, item: dict[str, Any]) -> dict[str, Any]:
        data = self.load()
        word = item["word"].lower()
        item.setdefault("category", "need_memory")
        exists = next(
            (entry for entry in data["notebook"] if entry["word"].lower() == word),
            None,
        )
        if exists:
            exists.update(item)
            result = exists
        else:
            data["notebook"].insert(0, item)
            result = item
        self.save(data)
        return result

    def unfavorite_word(self, word: str) -> bool:
        data = self.load()
        before = len(data["notebook"])
        data["notebook"] = [
            entry for entry in data["notebook"] if entry["word"].lower() != word.lower()
        ]
        self.save(data)
        return len(data["notebook"]) != before

    def list_notebook(self, date: str | None = None) -> list[dict[str, Any]]:
        items = self.load()["notebook"]
        if not date:
            return items
        return [item for item in items if self.item_date(item) == date]

    def notebook_dates(self) -> list[str]:
        dates = {self.item_date(item) for item in self.load()["notebook"]}
        return sorted([date for date in dates if date], reverse=True)

    def item_date(self, item: dict[str, Any]) -> str:
        if item.get("favoriteDate"):
            return str(item["favoriteDate"])
        favorite_time = str(item.get("favoriteTime", ""))
        if len(favorite_time) >= 10 and favorite_time[4:5] == "-":
            return favorite_time[:10]
        return ""

    def stats(self) -> dict[str, Any]:
        data = self.load()
        return {
            **data["user"],
            "favoriteCount": len(data["notebook"]),
            "recentQueries": data["queries"][:5],
        }

    def favorited_words(self) -> set[str]:
        return {entry["word"].lower() for entry in self.load()["notebook"]}

    def notebook_by_word(self) -> dict[str, dict[str, Any]]:
        return {entry["word"].lower(): entry for entry in self.load()["notebook"]}
