from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import Any


@dataclass
class VocabularyItem:
    word: str
    phonetic: str
    partOfSpeech: str
    meaning: str
    usageScene: str
    example: str
    contextSentence: str
    difficulty: str
    favorited: bool = False
    reason: str = ""
    synonyms: list[str] = field(default_factory=list)
    confusingWords: list[str] = field(default_factory=list)
    collocations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QueryRecord:
    queryId: str
    inputType: str
    textSummary: str
    createdAt: str
    wordCount: int

    @classmethod
    def create(cls, query_id: str, input_type: str, text: str) -> "QueryRecord":
        summary = " ".join(text.split())[:160]
        return cls(
            queryId=query_id,
            inputType=input_type,
            textSummary=summary,
            createdAt=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            wordCount=len(text.split()),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
