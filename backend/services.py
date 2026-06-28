import json
import os
import re
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from uuid import uuid4

from .models import QueryRecord, VocabularyItem
from .repository import JsonRepository


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


VOCAB_LIBRARY = {
    "transform": {
        "phonetic": "/trænsˈfɔːrm/",
        "partOfSpeech": "v.",
        "meaning": "改变；转变",
        "usageScene": "常用于描述技术、社会、学习方式或个人状态发生明显变化。",
        "example": "Artificial intelligence can transform the way students learn.",
        "difficulty": "高考 / 考研核心",
    },
    "isolated": {
        "phonetic": "/ˈaɪsəleɪtɪd/",
        "partOfSpeech": "adj.",
        "meaning": "孤立的；单独的",
        "usageScene": "常用于描述脱离上下文、群体或系统的事物。",
        "example": "It is difficult to remember isolated words without context.",
        "difficulty": "考研核心",
    },
    "authentic": {
        "phonetic": "/ɔːˈθentɪk/",
        "partOfSpeech": "adj.",
        "meaning": "真实的；地道的",
        "usageScene": "常用于描述真实材料、地道语言、可靠经历。",
        "example": "Students should read authentic English articles.",
        "difficulty": "考研核心",
    },
    "unfamiliar": {
        "phonetic": "/ˌʌnfəˈmɪliər/",
        "partOfSpeech": "adj.",
        "meaning": "不熟悉的；陌生的",
        "usageScene": "常用于描述学习者尚未掌握的人、词汇或场景。",
        "example": "Mark the unfamiliar words before reading the passage again.",
        "difficulty": "高考核心",
    },
    "scenario": {
        "phonetic": "/səˈnɑːriəʊ/",
        "partOfSpeech": "n.",
        "meaning": "场景；情境；可能发生的情况",
        "usageScene": "常用于描述学习、商业、技术或社会问题中的具体情境。",
        "example": "This phrase is useful in academic writing scenarios.",
        "difficulty": "考研核心",
    },
    "extract": {
        "phonetic": "/ɪkˈstrækt/",
        "partOfSpeech": "v.",
        "meaning": "提取；摘录",
        "usageScene": "常用于描述从文本、数据或材料中取出关键信息。",
        "example": "The agent can extract important words from a long passage.",
        "difficulty": "高考 / 考研核心",
    },
    "context": {
        "phonetic": "/ˈkɒntekst/",
        "partOfSpeech": "n.",
        "meaning": "上下文；背景",
        "usageScene": "常用于语言学习、阅读理解和学术分析。",
        "example": "You need context to understand the exact meaning of a word.",
        "difficulty": "高考核心",
    },
    "provide": {
        "phonetic": "/prəˈvaɪd/",
        "partOfSpeech": "v.",
        "meaning": "提供；供应",
        "usageScene": "常用于说明系统、文章或服务给出某种帮助或资源。",
        "example": "The system provides examples for each new word.",
        "difficulty": "高考核心",
    },
    "assist": {
        "phonetic": "/əˈsɪst/",
        "partOfSpeech": "v.",
        "meaning": "帮助；协助",
        "usageScene": "常用于描述工具、老师或系统对学习者提供帮助。",
        "example": "The vocabulary agent assists students with reading.",
        "difficulty": "考研核心",
    },
    "memorize": {
        "phonetic": "/ˈmeməraɪz/",
        "partOfSpeech": "v.",
        "meaning": "记住；熟记",
        "usageScene": "常用于学习、背诵、考试复习等场景。",
        "example": "Learners should not simply memorize word lists.",
        "difficulty": "高考核心",
    },
    "passage": {
        "phonetic": "/ˈpæsɪdʒ/",
        "partOfSpeech": "n.",
        "meaning": "文章；段落；通道",
        "usageScene": "常用于阅读理解题，表示一段文章材料。",
        "example": "Read the passage carefully before answering questions.",
        "difficulty": "高考核心",
    },
    "analyze": {
        "phonetic": "/ˈænəlaɪz/",
        "partOfSpeech": "v.",
        "meaning": "分析",
        "usageScene": "常用于学术阅读、数据处理和问题研究。",
        "example": "The agent analyzes the passage before selecting words.",
        "difficulty": "考研核心",
    },
    "identify": {
        "phonetic": "/aɪˈdentɪfaɪ/",
        "partOfSpeech": "v.",
        "meaning": "识别；确认",
        "usageScene": "常用于阅读、研究或问题解决中确定目标对象。",
        "example": "The system identifies words that may be difficult.",
        "difficulty": "高考 / 考研核心",
    },
}

STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "to", "of", "in", "on", "for", "with",
    "as", "is", "are", "was", "were", "be", "been", "by", "that", "this", "it",
    "from", "at", "can", "now", "many", "when", "which", "who", "their", "has",
    "have", "had", "into", "through", "not", "still", "each", "way", "students",
    "student", "learn", "learning", "words", "word", "english", "underline", "quad",
}


class TextProcessor:
    def clean(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    def sentences(self, text: str) -> list[str]:
        parts = re.split(r"(?<=[.!?])\s+", text)
        return [part.strip() for part in parts if part.strip()]

    def tokens(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z][A-Za-z'-]*", text.lower())

    def context_for(self, word: str, sentences: list[str]) -> str:
        pattern = re.compile(rf"\b{re.escape(word)}(?:s|ed|ing)?\b", re.I)
        for sentence in sentences:
            if pattern.search(sentence):
                return sentence
        return sentences[0] if sentences else ""


class OcrService:
    def extract_text(self, images: list[dict], llm: "ExternalLLMService", extra_text: str = "") -> str:
        text_parts = []
        if extra_text.strip():
            text_parts.append(extra_text.strip())
        if images:
            extracted = llm.extract_text_from_images(images)
            if extracted and extracted.startswith("__OCR_ERROR__"):
                detail = extracted.removeprefix("__OCR_ERROR__")
                raise ValueError(f"图片文字识别失败：{detail}")
            if extracted:
                text_parts.append(extracted)
        clean_text = "\n".join(part for part in text_parts if part.strip()).strip()
        if not clean_text:
            raise ValueError("图片文字识别失败：当前 API/模型可能不支持图片识别，请换用支持视觉的模型，或先把图片内容复制为文本后再分析。")
        return clean_text


class ExternalLLMService:
    def __init__(self) -> None:
        self.api_key = os.getenv("AI_API_KEY", "").strip()
        self.base_url = os.getenv("AI_API_BASE_URL", "").strip()
        self.model = os.getenv("AI_MODEL", "deepseek-chat").strip()
        self.vision_api_key = os.getenv("AI_VISION_API_KEY", self.api_key).strip()
        self.vision_base_url = os.getenv("AI_VISION_API_BASE_URL", self.base_url).strip()
        self.vision_model = os.getenv("AI_VISION_MODEL", self.model).strip()
        self.timeout = float(os.getenv("AI_API_TIMEOUT", "8"))
        self.vision_timeout = float(os.getenv("AI_VISION_API_TIMEOUT", "180"))

    def available(self) -> bool:
        return bool(self.api_key and self.base_url and self.model)

    def complete(self, prompt: str, system: str = "你是严谨、简洁的英语学习 Agent。", temperature: float = 0.3) -> str | None:
        if not self.available():
            return None
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
        }
        request = urllib.request.Request(
            self.base_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")[:500]
            return f"__OCR_ERROR__HTTP {exc.code}: {detail}"
        except (KeyError, json.JSONDecodeError, TimeoutError, urllib.error.URLError) as exc:
            return f"__OCR_ERROR__{type(exc).__name__}: {exc}"

    def extract_text_from_images(self, images: list[dict]) -> str | None:
        if not (self.vision_api_key and self.vision_base_url and self.vision_model) or not images:
            return None
        content = [
            {
                "type": "text",
                "text": (
                    "请对图片做 OCR，只提取图片中的原始文字内容。"
                    "保留题号、选项字母、英文单词和短语的顺序；不要解释、不要翻译、不要补充不存在的内容。"
                    "如果图片有多列选项，请按从上到下、从左到右整理为纯文本。"
                ),
            }
        ]
        for image in images[:4]:
            data_url = str(image.get("dataUrl", "")).strip()
            if data_url.startswith("data:image/"):
                content.append({
                    "type": "image_url",
                    "image_url": {"url": data_url},
                })
        if len(content) == 1:
            return None
        payload = {
            "model": self.vision_model,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一个严格的 OCR 引擎，只输出图片中真实出现的文字。",
                },
                {"role": "user", "content": content},
            ],
            "temperature": 0,
        }
        request = urllib.request.Request(
            self.vision_base_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.vision_api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.vision_timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            text = body["choices"][0]["message"]["content"].strip()
            if not text or text.lower() in {"none", "null", "无法识别"}:
                return None
            return text
        except (KeyError, json.JSONDecodeError, TimeoutError, urllib.error.URLError):
            return None

    def complete(self, prompt: str, system: str = "You are a concise English learning agent.", temperature: float = 0.3) -> str | None:
        if not self.available():
            return None
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
        }
        request = urllib.request.Request(
            self.base_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"].strip()
        except (KeyError, json.JSONDecodeError, TimeoutError, urllib.error.URLError):
            return None

    def extract_text_from_images(self, images: list[dict]) -> str | None:
        if not (self.vision_api_key and self.vision_base_url and self.vision_model):
            return "__OCR_ERROR__vision api key/base url/model is not configured"
        if not images:
            return "__OCR_ERROR__no image data received by backend"

        content = []
        valid_count = 0
        for image in images[:4]:
            data_url = str(image.get("dataUrl", "")).strip()
            if data_url.startswith("data:image/"):
                valid_count += 1
                content.append({
                    "type": "image_url",
                    "image_url": {"url": data_url},
                })
        if valid_count == 0:
            return "__OCR_ERROR__backend received images, but none contained a valid data:image/* URL"

        content.append({
            "type": "text",
            "text": (
                "OCR this image. Output only the exact text visible in the image. "
                "Keep question numbers, option letters, English words, and phrases. "
                "Do not explain, translate, summarize, or add any text that is not in the image. "
                "If the image has columns, preserve a readable top-to-bottom order."
            ),
        })
        payload = {
            "model": self.vision_model,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0,
        }
        request = urllib.request.Request(
            self.vision_base_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.vision_api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=max(self.timeout, 20)) as response:
                body = json.loads(response.read().decode("utf-8"))
            text = body["choices"][0]["message"]["content"].strip()
            if not text or text.lower() in {"none", "null", "无法识别", "no text"}:
                return "__OCR_ERROR__vision model returned empty OCR text"
            return text
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")[:800]
            return f"__OCR_ERROR__HTTP {exc.code}: {detail}"
        except TimeoutError:
            return f"__OCR_ERROR__vision request timed out after {self.vision_timeout} seconds"
        except (KeyError, json.JSONDecodeError, urllib.error.URLError) as exc:
            return f"__OCR_ERROR__{type(exc).__name__}: {exc}"

    def generate_card(
        self,
        word: str,
        context: str,
        exam_type: str,
        local_hint: dict | None = None,
    ) -> dict | None:
        if not self.available():
            return None

        exam_name = "考研" if exam_type == "postgraduate" else "高考"
        hint = json.dumps(local_hint or {}, ensure_ascii=False)
        prompt = (
            "你是一个英语考试词汇学习 Agent。请基于给定单词和原文语境，"
            "生成严格 JSON，不要输出 Markdown。字段必须包含："
            "word, phonetic, partOfSpeech, meaning, usageScene, example, difficulty, reason, "
            "synonyms, confusingWords, collocations。"
            "其中 synonyms、confusingWords、collocations 必须是字符串数组。"
            f"考试类型：{exam_name}。"
            f"单词：{word}。"
            f"原文语境：{context}。"
            f"本地词库参考：{hint}。"
            "要求：中文解释准确；例句必须包含该单词或合理变形；difficulty 用中文。"
        )
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "你只输出一个可解析的 JSON 对象。",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        request = urllib.request.Request(
            self.base_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            content = body["choices"][0]["message"]["content"].strip()
            if content.startswith("```"):
                content = content.strip("`")
                content = content.removeprefix("json").strip()
            data = json.loads(content)
            if not isinstance(data, dict):
                return None
            return data
        except (KeyError, json.JSONDecodeError, TimeoutError, urllib.error.URLError):
            return None

    def chat_text(self, message: str, exam_type: str, context: str = "") -> str | None:
        if not self.available():
            return None

        exam_name = "考研" if exam_type == "postgraduate" else "高考"
        prompt = (
            "你是一个英语考试词汇学习助手，面向高考或考研学生。"
            "请用中文回答，内容要可直接用于复习。"
            "如果用户询问短语搭配，请按“常考搭配、含义、例句、易错点”组织。"
            "如果用户询问单词，请给出音标、核心含义、语境用法和例句。"
            "如果用户询问句子，请解释句子结构和重点词组。"
            f"考试类型：{exam_name}。"
            f"当前文章语境：{context or '无'}。"
            f"用户问题：{message}"
        )
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是严谨、简洁的英语学习 Agent。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
        }
        request = urllib.request.Request(
            self.base_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"].strip()
        except (KeyError, json.JSONDecodeError, TimeoutError, urllib.error.URLError):
            return None


class VocabularyGenerator:
    def __init__(self) -> None:
        self.llm = ExternalLLMService()

    def list_field(self, data: dict, key: str) -> list[str]:
        value = data.get(key)
        if isinstance(value, list):
            return [str(item) for item in value if str(item).strip()]
        if isinstance(value, str) and value.strip():
            return [part.strip() for part in re.split(r"[;；,，\n]", value) if part.strip()]
        return []

    def fallback_card(self, word: str, context: str, exam_type: str) -> VocabularyItem:
        difficulty = "考研拓展" if exam_type == "postgraduate" else "高考拓展"
        return VocabularyItem(
            word=word,
            phonetic="/待查询/",
            partOfSpeech="n. / v.",
            meaning="建议重点积累的上下文词汇",
            usageScene="结合原文语境理解，可加入个人单词本后继续复习。",
            example=f"The word {word} appears in an important reading context.",
            contextSentence=context,
            difficulty=difficulty,
            reason="词长、出现位置或上下文重要性较高",
            synonyms=[f"{word}: 建议结合上下文继续积累近义表达"],
            confusingWords=[f"{word}: 暂无本地形近词，可用 AI 补充助手继续追问"],
            collocations=[f"{word} in context"],
        )

    def generate(self, word: str, context: str, exam_type: str) -> VocabularyItem:
        base = VOCAB_LIBRARY.get(word)
        if base:
            return VocabularyItem(
                word=word,
                phonetic=base["phonetic"],
                partOfSpeech=base["partOfSpeech"],
                meaning=base["meaning"],
                usageScene=base["usageScene"],
                example=base["example"],
                contextSentence=context,
                difficulty=base["difficulty"],
                reason="命中考试核心词库并出现在当前文章语境中",
                synonyms=[f"{word}: 可继续用 AI 补充助手生成近义词辨析"],
                confusingWords=[f"{word}: 可继续用 AI 补充助手生成形近词辨析"],
                collocations=[f"{word} + context", f"{word} in reading"],
            )
        llm_data = self.llm.generate_card(word, context, exam_type, base)
        if llm_data:
            return VocabularyItem(
                word=llm_data.get("word") or word,
                phonetic=llm_data.get("phonetic") or "/待查询/",
                partOfSpeech=llm_data.get("partOfSpeech") or "n. / v.",
                meaning=llm_data.get("meaning") or "建议结合语境积累的词汇",
                usageScene=llm_data.get("usageScene") or "结合原文语境理解。",
                example=llm_data.get("example") or f"The word {word} appears in context.",
                contextSentence=context,
                difficulty=llm_data.get("difficulty") or ("考研拓展" if exam_type == "postgraduate" else "高考拓展"),
                reason=llm_data.get("reason") or "由外部大模型结合上下文生成",
                synonyms=self.list_field(llm_data, "synonyms"),
                confusingWords=self.list_field(llm_data, "confusingWords"),
                collocations=self.list_field(llm_data, "collocations"),
            )
        return self.fallback_card(word, context, exam_type)


class UnknownWordExtractor:
    def extract(self, tokens: list[str], exam_type: str) -> list[str]:
        counts = Counter(tokens)
        library_hits = [word for word in VOCAB_LIBRARY if word in counts]
        candidates = [
            word
            for word, _count in counts.most_common()
            if word not in STOP_WORDS and len(word) >= 7
        ]
        ordered = []
        for word in library_hits + candidates:
            if word not in ordered:
                ordered.append(word)
        limit = 20 if exam_type == "postgraduate" else 16
        return ordered[:limit]


class VocabAgent:
    def __init__(self, repository: JsonRepository):
        self.repository = repository
        self.text_processor = TextProcessor()
        self.ocr = OcrService()
        self.extractor = UnknownWordExtractor()
        self.generator = VocabularyGenerator()

    def classify_item(self, item: dict) -> str:
        text = f"{item.get('difficulty', '')} {item.get('reason', '')}"
        if "核心" in text or "高考" in text or "考研" in text:
            return "need_memory"
        return "meaning_only"

    def is_english_phrase(self, text: str) -> bool:
        tokens = self.text_processor.tokens(text)
        return bool(tokens) and len(tokens) <= 5 and re.fullmatch(r"[A-Za-z][A-Za-z' -]*", text) is not None

    def vocab_item_response(self, text: str, exam_type: str, context: str = "", record_stats: bool = True) -> dict:
        phrase = text.lower()
        context_sentence = context or f"The expression {phrase} appears in exam reading."
        saved_cards = self.repository.notebook_by_word()
        if phrase in saved_cards:
            item_data = dict(saved_cards[phrase])
            item_data["favorited"] = True
        else:
            item = self.generator.generate(phrase, context_sentence, exam_type)
            item.favorited = item.word.lower() in self.repository.favorited_words()
            item_data = item.to_dict()
            item_data["category"] = self.classify_item(item_data)
        query_id = f"q_{uuid4().hex[:10]}"
        if record_stats:
            record = QueryRecord.create(query_id, "freeform", text)
            stats = self.repository.update_query_stats(record.to_dict())
        else:
            stats = self.repository.stats()
        return {
            "queryId": query_id,
            "inputType": "freeform",
            "examType": exam_type,
            "recognizedText": text,
            "agentSteps": [
                "感知输入：识别为单词或短语",
                "优先检索：先查个人单词本与本地词库",
                "执行生成：必要时生成词卡",
            ],
            "latestQueryTime": stats["latestQueryTime"],
            "queryCount": stats["queryCount"],
            "items": [item_data],
            "assistantAnswer": "",
        }

    def split_requested_terms(self, text: str) -> list[str]:
        candidates = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
        stop = {"give", "me", "summary", "summarize", "common", "phrase", "phrases", "collocation", "collocations"}
        terms = []
        for candidate in candidates:
            normalized = " ".join(candidate.lower().split())
            if not normalized or normalized in stop:
                continue
            if normalized not in terms:
                terms.append(normalized)
        return terms[:8]

    def multi_vocab_response(self, terms: list[str], original_text: str, exam_type: str) -> dict:
        query_id = f"q_{uuid4().hex[:10]}"
        record = QueryRecord.create(query_id, "freeform", original_text)
        user_stats = self.repository.update_query_stats(record.to_dict())
        items = []
        for term in terms:
            item_response = self.vocab_item_response(term, exam_type, original_text, record_stats=False)
            items.extend(item_response["items"])
        return {
            "queryId": query_id,
            "inputType": "freeform",
            "examType": exam_type,
            "recognizedText": original_text,
            "agentSteps": [
                "感知输入：识别为多个单词或短语",
                "优先检索：逐个查询个人单词本与本地词库",
                "执行生成：返回多个词卡",
            ],
            "latestQueryTime": user_stats["latestQueryTime"],
            "queryCount": user_stats["queryCount"],
            "items": items,
            "assistantAnswer": "",
        }

    def phrase_summary(self, terms: list[str]) -> str:
        bank = {
            "break": [
                "break down：出故障；崩溃；分解。例句：The machine broke down.",
                "break out：爆发。例句：A fire broke out last night.",
                "break into：闯入；突然开始。例句：He broke into the room.",
                "break up：分手；结束；拆散。例句：The meeting broke up at six.",
                "break through：突破。例句：Scientists made a major breakthrough.",
            ],
            "come": [
                "come across：偶然遇见；偶然发现。例句：I came across an old photo.",
                "come up with：想出；提出。例句：She came up with a new idea.",
                "come out：出版；出现；结果是。例句：The report came out yesterday.",
                "come true：实现。例句：His dream finally came true.",
            ],
            "go": [
                "go through：经历；仔细检查。例句：He went through a difficult time.",
                "go over：复习；检查。例句：Go over your notes before the exam.",
                "go on：继续；发生。例句：The discussion went on for hours.",
                "go out：外出；熄灭。例句：The lights went out.",
            ],
        }
        sections = []
        for term in terms:
            entries = bank.get(term.lower())
            if entries:
                sections.append(f"{term} 常考短语搭配：\n" + "\n".join(f"{i + 1}. {entry}" for i, entry in enumerate(entries)))
        return "\n\n".join(sections)

    def collocation_cards(self, terms: list[str], original_text: str, exam_type: str, record_stats: bool = True) -> dict:
        phrase_bank = {
            "break": [
                ("break down", "分解；出故障；崩溃", "The car broke down on the highway.", "注意与 break up 区分。"),
                ("break up", "分手；打碎；结束", "They decided to break up after three years.", "表示和某人分手时常用 break up with sb."),
                ("break out", "爆发", "A fire broke out in the factory last night.", "通常是不及物短语，后面不直接接宾语。"),
                ("break through", "突破；冲破", "Scientists hope to break through in cancer research.", "注意与 break into 区分。"),
                ("break into", "闯入；突然开始", "Someone broke into the house last night.", "后接地点，或接 tears/laughter/song 等。"),
                ("break off", "中断；折断；突然停止", "He broke off the conversation to answer the phone.", "可作及物或不及物短语。"),
                ("break away", "脱离；挣脱；逃离", "The prisoner broke away from the guards.", "常与 from 连用。"),
            ],
            "come": [
                ("come across", "偶然遇见；偶然发现", "I came across an old photo.", "不是 come cross。"),
                ("come up with", "想出；提出", "She came up with a new idea.", "宾语通常是 idea/plan/solution。"),
                ("come out", "出版；出现；结果是", "The report came out yesterday.", "语义要结合上下文判断。"),
                ("come true", "实现", "His dream finally came true.", "主语常是 dream/hope/wish。"),
            ],
            "go": [
                ("go through", "经历；仔细检查", "He went through a difficult time.", "through 强调穿过或经历过程。"),
                ("go over", "复习；检查", "Go over your notes before the exam.", "常用于复习资料。"),
                ("go on", "继续；发生", "The discussion went on for hours.", "可表示继续发生。"),
                ("go out", "外出；熄灭", "The lights went out.", "主语是灯火时表示熄灭。"),
            ],
        }
        favorited = self.repository.favorited_words()
        items = []
        for term in terms:
            entries = phrase_bank.get(term.lower(), [])
            if not entries:
                continue
            collocations = [
                f"{phrase}：{meaning}。例句：{example} 易错点：{note}"
                for phrase, meaning, example, note in entries
            ]
            first_phrase, first_meaning, first_example, first_note = entries[0]
            card_word = f"{term} 常考短语"
            items.append({
                "word": card_word,
                "phonetic": "/phrase set/",
                "partOfSpeech": "phr.",
                "meaning": f"{term} 的常考短语搭配集合，共 {len(entries)} 个。",
                "usageScene": f"用于集中记忆 {term} 在高考/考研阅读与写作中的常考搭配。",
                "example": f"{first_phrase}: {first_example}",
                "contextSentence": original_text,
                "difficulty": "常考短语",
                "favorited": card_word in favorited,
                "reason": "用户要求整理常考短语搭配",
                "category": "need_memory",
                "collocations": collocations,
            })
        query_id = f"q_{uuid4().hex[:10]}"
        if record_stats:
            record = QueryRecord.create(query_id, "collocation", original_text)
            stats = self.repository.update_query_stats(record.to_dict())
        else:
            stats = self.repository.stats()
        return {
            "queryId": query_id,
            "inputType": "collocation",
            "examType": exam_type,
            "recognizedText": original_text,
            "agentSteps": [
                "感知输入：识别为短语搭配整理",
                "意图执行：按目标词拆分常考短语",
                "结构化输出：每个目标词生成一张短语集合卡",
            ],
            "latestQueryTime": stats["latestQueryTime"],
            "queryCount": stats["queryCount"],
            "items": items,
            "assistantAnswer": "",
        }

    def analyze_freeform(self, text: str, exam_type: str = "postgraduate") -> dict:
        clean_text = self.text_processor.clean(text)
        if not clean_text:
            raise ValueError("请输入文章、单词、短语或学习指令。")
        tokens = self.text_processor.tokens(clean_text)
        has_cjk = re.search(r"[\u4e00-\u9fff]", clean_text) is not None
        requested_terms = self.split_requested_terms(clean_text)
        particles = {"down", "up", "out", "in", "into", "off", "on", "over", "through", "away", "back", "to", "for", "with", "of", "from"}
        if not has_cjk and len(tokens) > 1:
            should_split_words = "\n" in text or len(tokens) > 2 or tokens[1] not in particles
            if should_split_words:
                return self.multi_vocab_response(tokens[:40], clean_text, exam_type)
        if has_cjk and len(requested_terms) > 1 and re.search(r"短语|搭配|词组|常考", clean_text):
            summary = self.phrase_summary(requested_terms)
            if summary:
                query_id = f"q_{uuid4().hex[:10]}"
                record = QueryRecord.create(query_id, "instruction", clean_text)
                user_stats = self.repository.update_query_stats(record.to_dict())
                return {
                    "queryId": query_id,
                    "inputType": "instruction",
                    "examType": exam_type,
                    "recognizedText": clean_text,
                    "agentSteps": [
                        "感知输入：识别为多词短语搭配整理",
                        "决策路由：按单词拆分任务",
                        "执行生成：返回多组常考短语",
                    ],
                    "latestQueryTime": user_stats["latestQueryTime"],
                    "queryCount": user_stats["queryCount"],
                    "items": [],
                    "assistantAnswer": summary,
                }
        if self.is_english_phrase(clean_text):
            return self.vocab_item_response(clean_text, exam_type)
        if has_cjk or len(tokens) < 8:
            chat_result = self.chat(clean_text, exam_type, clean_text)
            query_id = f"q_{uuid4().hex[:10]}"
            record = QueryRecord.create(query_id, "instruction", clean_text)
            user_stats = self.repository.update_query_stats(record.to_dict())
            return {
                "queryId": query_id,
                "inputType": "instruction",
                "examType": exam_type,
                "recognizedText": clean_text,
                "agentSteps": [
                    "感知输入：识别为学习指令或短文本",
                    "决策路由：转入 AI 补充助手",
                    "执行生成：返回学习说明或短语整理",
                ],
                "latestQueryTime": user_stats["latestQueryTime"],
                "queryCount": user_stats["queryCount"],
                "items": [chat_result["item"]] if chat_result.get("item") else [],
                "assistantAnswer": chat_result.get("answer", ""),
            }
        return self._analyze(clean_text, "text", exam_type)

    def detect_intent(self, text: str) -> dict:
        cloze_terms = self.extract_cloze_options(text)
        if cloze_terms:
            return {"type": "cloze_options", "terms": cloze_terms, "confidence": 0.96}
        tokens = self.text_processor.tokens(text)
        has_cjk = re.search(r"[\u4e00-\u9fff]", text) is not None
        terms = self.split_requested_terms(text)
        particles = {"down", "up", "out", "in", "into", "off", "on", "over", "through", "away", "back"}
        asks_collocation = re.search(r"短语|搭配|词组|常考|phrase|collocation", text, re.I) is not None
        if has_cjk and asks_collocation and terms:
            return {"type": "collocation_summary", "terms": terms, "confidence": 0.92}
        if not has_cjk and len(tokens) > 1:
            explicit_list = "\n" in text or re.search(r"[,;，；]", text) is not None
            short_word_list = len(tokens) <= 6 and len(text.split()) == len(tokens) and tokens[1] not in particles and tokens[-1] not in particles
            should_split_words = explicit_list or short_word_list
            if should_split_words:
                return {"type": "multi_vocab_cards", "terms": tokens[:40], "confidence": 0.88}
        if self.is_english_phrase(text):
            return {"type": "single_vocab_card", "terms": [" ".join(tokens)], "confidence": 0.9}
        if has_cjk or len(tokens) < 8:
            return {"type": "learning_instruction", "terms": terms, "confidence": 0.82}
        return {"type": "article_analysis", "terms": terms, "confidence": 0.86}

    def build_agent_prompt(self, intent: dict, text: str, exam_type: str) -> str:
        exam_name = "考研" if exam_type == "postgraduate" else "高考"
        terms = "、".join(intent.get("terms", [])) or "无"
        intent_type = intent["type"]
        if intent_type == "collocation_summary":
            return (
                f"你是{exam_name}英语词汇学习 Agent。用户想整理常考短语搭配。\n"
                f"目标词：{terms}\n"
                "请按每个目标词分别输出：常考短语、中文含义、英文例句、易错点。"
            )
        if intent_type in {"single_vocab_card", "multi_vocab_cards"}:
            return (
                f"你是{exam_name}英语词汇学习 Agent。用户想生成单词或短语词卡。\n"
                f"目标：{terms}\n"
                "请为每个目标生成词卡字段：音标、词性、中文释义、使用场景、例句、难度分类。"
            )
        if intent_type == "article_analysis":
            return (
                f"你是{exam_name}英语阅读词汇 Agent。用户输入的是文章或长文本。\n"
                "请先提取适合考试复习的生词和短语，再为每个项目生成词卡。"
            )
        return (
            f"你是{exam_name}英语学习 Agent。用户输入的是学习指令。\n"
            f"用户原始输入：{text}\n"
            "请判断用户具体需求，并用清晰结构回答。"
        )

    def instruction_response(self, clean_text: str, exam_type: str, intent: dict, prompt: str) -> dict:
        query_id = f"q_{uuid4().hex[:10]}"
        record = QueryRecord.create(query_id, "instruction", clean_text)
        user_stats = self.repository.update_query_stats(record.to_dict())
        answer = self.generator.llm.complete(prompt)
        if not answer:
            if intent["type"] == "collocation_summary":
                answer = self.phrase_summary(intent.get("terms", []))
            if not answer:
                answer = self._fallback_chat(clean_text, exam_type)
        return {
            "queryId": query_id,
            "inputType": "instruction",
            "examType": exam_type,
            "recognizedText": clean_text,
            "intent": intent,
            "promptUsed": prompt,
            "agentSteps": [
                "感知输入：读取用户原始输入",
                f"意图识别：{intent['type']}，置信度 {intent['confidence']}",
                "提示词构建：按意图补充考试场景、输出格式和约束",
                "执行生成：调用模型或本地规则返回结果",
            ],
            "latestQueryTime": user_stats["latestQueryTime"],
            "queryCount": user_stats["queryCount"],
            "items": [],
            "assistantAnswer": answer,
        }

    def analyze_freeform(self, text: str, exam_type: str = "postgraduate") -> dict:
        clean_text = self.text_processor.clean(text)
        if not clean_text:
            raise ValueError("请输入文章、单词、短语或学习指令。")
        intent = self.detect_intent(clean_text)
        prompt = self.build_agent_prompt(intent, clean_text, exam_type)
        if intent["type"] == "collocation_summary":
            result = self.collocation_cards(intent["terms"], clean_text, exam_type)
            if not result["items"]:
                return self.instruction_response(clean_text, exam_type, intent, prompt)
        elif intent["type"] == "multi_vocab_cards":
            result = self.multi_vocab_response(intent["terms"], clean_text, exam_type)
        elif intent["type"] == "single_vocab_card":
            result = self.vocab_item_response(clean_text, exam_type)
        elif intent["type"] == "article_analysis":
            result = self._analyze(clean_text, "text", exam_type)
        else:
            return self.instruction_response(clean_text, exam_type, intent, prompt)
        result["intent"] = intent
        result["promptUsed"] = prompt
        result["agentSteps"] = [
            "感知输入：读取用户原始输入",
            f"意图识别：{intent['type']}，置信度 {intent['confidence']}",
            "提示词构建：按意图补充考试场景、输出格式和约束",
            *result.get("agentSteps", []),
        ]
        return result

    def extract_cloze_options(self, text: str) -> list[str]:
        matches = re.findall(r"\[[A-D]\]\s*([A-Za-z][A-Za-z' -]*?)(?=\s*(?:\[[A-D]\]|\d+\.|$))", text)
        options = []
        for match in matches:
            cleaned = " ".join(match.lower().split())
            cleaned = re.sub(r"\s+(?=\[[A-D]\]|[0-9]+\.|$)", "", cleaned)
            if cleaned and cleaned not in options:
                options.append(cleaned)
        if len(options) >= 12:
            return options[:120]
        return []

    def detect_intent(self, text: str) -> dict:
        cloze_terms = self.extract_cloze_options(text)
        if cloze_terms:
            return {"type": "cloze_options", "terms": cloze_terms, "confidence": 0.96}

        tokens = self.text_processor.tokens(text)
        has_cjk = re.search(r"[\u4e00-\u9fff]", text) is not None
        terms = self.split_requested_terms(text)
        is_cloze_paper = re.search(r"完形|完型|cloze|\\underline|\\quad|quad\d+", text, re.I) is not None and len(tokens) >= 8
        if is_cloze_paper:
            return {"type": "article_analysis", "terms": terms, "confidence": 0.9}
        particles = {"down", "up", "out", "in", "into", "off", "on", "over", "through", "away", "back", "to", "for", "with", "of", "from"}
        asks_collocation = re.search(r"短语|搭配|词组|常考|phrase|collocation", text, re.I) is not None
        if has_cjk and asks_collocation and terms:
            return {"type": "collocation_summary", "terms": terms, "confidence": 0.92}
        if not has_cjk and len(tokens) > 1:
            explicit_list = "\n" in text or re.search(r"[,;，；]", text) is not None
            short_word_list = len(tokens) <= 6 and len(text.split()) == len(tokens) and tokens[1] not in particles and tokens[-1] not in particles
            if explicit_list or short_word_list:
                return {"type": "multi_vocab_cards", "terms": tokens[:40], "confidence": 0.88}
        if self.is_english_phrase(text):
            return {"type": "single_vocab_card", "terms": [" ".join(tokens)], "confidence": 0.9}
        if has_cjk or len(tokens) < 8:
            return {"type": "learning_instruction", "terms": terms, "confidence": 0.82}
        return {"type": "article_analysis", "terms": terms, "confidence": 0.86}

    def analyze_freeform(self, text: str, exam_type: str = "postgraduate") -> dict:
        clean_text = self.text_processor.clean(text)
        if not clean_text:
            raise ValueError("请输入文章、单词、短语或学习指令。")
        intent = self.detect_intent(clean_text)
        prompt = self.build_agent_prompt(intent, clean_text, exam_type)
        if intent["type"] == "cloze_options":
            result = self.multi_vocab_response(intent["terms"], clean_text, exam_type)
            result["inputType"] = "cloze_options"
        elif intent["type"] == "collocation_summary":
            result = self.collocation_cards(intent["terms"], clean_text, exam_type)
            if not result["items"]:
                return self.instruction_response(clean_text, exam_type, intent, prompt)
        elif intent["type"] == "multi_vocab_cards":
            result = self.multi_vocab_response(intent["terms"], clean_text, exam_type)
        elif intent["type"] == "single_vocab_card":
            result = self.vocab_item_response(clean_text, exam_type)
        elif intent["type"] == "article_analysis":
            result = self._analyze(clean_text, "text", exam_type)
        else:
            return self.instruction_response(clean_text, exam_type, intent, prompt)
        result["intent"] = intent
        result["promptUsed"] = prompt
        result["agentSteps"] = [
            "感知输入：读取用户原始输入",
            f"意图识别：{intent['type']}，置信度 {intent['confidence']}",
            "提示词构建：按题型补充考试场景、输出格式和约束",
            *result.get("agentSteps", []),
        ]
        return result

    def chat(self, message: str, exam_type: str = "postgraduate", context: str = "") -> dict:
        clean_message = self.text_processor.clean(message)
        if not clean_message:
            raise ValueError("请输入要补充解析的单词、短语或学习要求。")

        single_word = re.fullmatch(r"[A-Za-z][A-Za-z'-]*", clean_message) is not None
        if single_word:
            context_sentence = context or f"The word {clean_message} appears in exam reading."
            item = self.generator.generate(clean_message.lower(), context_sentence, exam_type)
            item.favorited = item.word.lower() in self.repository.favorited_words()
            item_data = item.to_dict()
            item_data["category"] = self.classify_item(item_data)
            return {
                "mode": "vocab",
                "answer": "已按补充生词生成词卡，并追加到当前生词表。",
                "item": item_data,
            }

        answer = self.generator.llm.chat_text(clean_message, exam_type, context)
        if not answer:
            answer = self._fallback_chat(clean_message, exam_type)
        return {"mode": "chat", "answer": answer, "item": None}

    def _fallback_chat(self, message: str, exam_type: str) -> str:
        lowered = message.lower()
        if "break" in lowered:
            return (
                "break 常考短语搭配：\n"
                "1. break down：出故障；崩溃；分解。例句：The machine broke down.\n"
                "2. break out：爆发。例句：A fire broke out last night.\n"
                "3. break into：闯入；突然开始。例句：He broke into the room.\n"
                "4. break up：分手；拆散；结束。例句：The meeting broke up at six.\n"
                "5. break through：突破。例句：Scientists made a major breakthrough.\n"
                "易错点：break out 通常不用于被动语态；break into 后接地点或活动。"
            )
        exam_name = "考研" if exam_type == "postgraduate" else "高考"
        return (
            f"当前为{exam_name}模式。外部模型暂不可用，建议把问题拆成单词、短语或句子。"
            "如果只输入一个英文单词，系统会生成可收藏的补充词卡。"
        )

    def analyze_text(self, text: str, exam_type: str = "postgraduate") -> dict:
        clean_text = self.text_processor.clean(text)
        if len(clean_text.split()) < 8:
            raise ValueError("请输入至少 8 个英文单词，便于 Agent 分析文章语境。")
        return self._analyze(clean_text, "text", exam_type)

    def analyze_image(
        self,
        image_name: str = "",
        exam_type: str = "postgraduate",
        images: list[dict] | None = None,
        extra_text: str = "",
    ) -> dict:
        text = self.ocr.extract_text(images or [], self.generator.llm, extra_text)
        result = self.analyze_freeform(text, exam_type)
        result["inputType"] = "image"
        result["recognizedText"] = text
        result["agentSteps"] = [
            f"图片 OCR：已接收 {len(images or [])} 张图片（{image_name or '未命名图片'}）",
            "图片 OCR：先提取图片中的真实文字内容",
            "文本识别：将 OCR 文本交给文本分析流程",
            *result.get("agentSteps", []),
        ]
        return result

    def _analyze(self, text: str, input_type: str, exam_type: str) -> dict:
        query_id = f"q_{uuid4().hex[:10]}"
        sentences = self.text_processor.sentences(text)
        tokens = self.text_processor.tokens(text)
        words = self.extractor.extract(tokens, exam_type)
        saved_cards = self.repository.notebook_by_word()
        favorited = set(saved_cards)
        items = []
        for word in words:
            context = self.text_processor.context_for(word, sentences)
            if word in saved_cards:
                item_data = dict(saved_cards[word])
                item_data["favorited"] = True
                item_data["contextSentence"] = context or item_data.get("contextSentence", "")
            else:
                item = self.generator.generate(word, context, exam_type)
                item.favorited = item.word.lower() in favorited
                item_data = item.to_dict()
                item_data["category"] = self.classify_item(item_data)
            items.append(item_data)

        record = QueryRecord.create(query_id, input_type, text)
        user_stats = self.repository.update_query_stats(record.to_dict())
        generation_mode = "外部大模型 API" if self.generator.llm.available() else "本地词库兜底"
        return {
            "queryId": query_id,
            "inputType": input_type,
            "examType": exam_type,
            "recognizedText": text,
            "agentSteps": [
                "感知输入：接收图片或文本",
                "文本处理：清洗、分句、分词",
                "决策筛选：结合考试词库和上下文提取生词",
                f"执行生成：使用{generation_mode}生成音标、注释、使用场景和例句",
                "记忆更新：记录最新查询时间和查询次数",
            ],
            "latestQueryTime": user_stats["latestQueryTime"],
            "queryCount": user_stats["queryCount"],
            "items": items,
        }

    def detect_intent(self, text: str) -> dict:
        cloze_terms = self.extract_cloze_options(text)
        if cloze_terms:
            return {"type": "cloze_options", "terms": cloze_terms, "confidence": 0.96}
        tokens = self.text_processor.tokens(text)
        has_cjk = re.search(r"[\u4e00-\u9fff]", text) is not None
        terms = self.split_requested_terms(text)
        is_cloze_paper = re.search(r"完形|完型|cloze|\\underline|\\quad|quad\d+", text, re.I) is not None and len(tokens) >= 8
        if is_cloze_paper:
            return {"type": "article_analysis", "terms": terms, "confidence": 0.9}
        particles = {"down", "up", "out", "in", "into", "off", "on", "over", "through", "away", "back", "to", "for", "with", "of", "from"}
        asks_collocation = re.search(r"短语|搭配|词组|常考|phrase|collocation", text, re.I) is not None
        if has_cjk and asks_collocation and terms:
            return {"type": "collocation_summary", "terms": terms, "confidence": 0.92}
        if not has_cjk and len(tokens) > 1:
            explicit_list = "\n" in text or re.search(r"[,;，；]", text) is not None
            short_word_list = len(tokens) <= 6 and len(text.split()) == len(tokens) and tokens[1] not in particles and tokens[-1] not in particles
            if explicit_list or short_word_list:
                return {"type": "multi_vocab_cards", "terms": tokens[:40], "confidence": 0.88}
        if self.is_english_phrase(text):
            return {"type": "single_vocab_card", "terms": [" ".join(tokens)], "confidence": 0.9}
        if has_cjk or len(tokens) < 8:
            return {"type": "learning_instruction", "terms": terms, "confidence": 0.82}
        return {"type": "article_analysis", "terms": terms, "confidence": 0.86}

    def analyze_text(self, text: str, exam_type: str = "postgraduate") -> dict:
        return self.analyze_freeform(text, exam_type)


def create_agent() -> VocabAgent:
    root = Path(__file__).resolve().parent.parent
    load_env_file(root / ".env")
    data_path = root / "data" / "app_state.json"
    return VocabAgent(JsonRepository(data_path))
