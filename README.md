# MyWord: AI Vocabulary Notebook Agent

MyWord is an AI vocabulary notebook agent for Chinese students preparing for the postgraduate entrance exam or Gaokao English. It accepts text, words, phrases, study requests, and article images. For image input, the system first performs OCR, then feeds the recognized text into the same text analysis pipeline.

## Features

- Unified input box for text, words, phrases, study instructions, and images.
- Image upload, drag-and-drop upload, image preview, and clipboard image paste.
- Vision OCR pipeline: image -> recognized text -> text analysis.
- Intent routing for articles, single words, phrase requests, collocations, and cloze-test options.
- Cloze-test support: detects `[A] [B] [C] [D]` options and generates cards for all option words/phrases.
- Vocabulary cards with phonetic transcription, part of speech, meaning, usage scene, example sentence, source context, and difficulty category.
- Expand/collapse vocabulary cards.
- Star favorite button and batch favorite selection.
- Personal notebook with all/today/date-based views.
- Local persistence for query count, latest query time, and full favorited vocabulary cards.

## Project Structure

```text
.
├─ backend/
│  ├─ app.py              # HTTP server and API routes
│  ├─ models.py           # Query and vocabulary data models
│  ├─ repository.py       # Local JSON persistence
│  └─ services.py         # OCR, intent routing, card generation, Agent orchestration
├─ frontend/
│  ├─ index.html          # Main page
│  ├─ app.js              # Frontend interactions and API calls
│  └─ styles.css          # Styles
├─ docs/
│  ├─ Agent体系结构设计文档.md
│  ├─ Demo演示脚本.md
│  └─ 需求追踪矩阵.md
├─ Requirement.md         # Assignment requirement summary
└─ start_demo.bat         # Windows quick start script
```

Runtime data is generated under `data/app_state.json`. This file is ignored by Git.

## Quick Start

Run the local server:

```bash
python -m backend.app
```

Or double-click:

```text
start_demo.bat
```

Then open:

```text
http://127.0.0.1:8000
```

## Environment Variables

Create a local `.env` file in the project root. Do not commit it.

```text
AI_API_KEY=your-text-model-key
AI_API_BASE_URL=https://api.deepseek.com/chat/completions
AI_MODEL=deepseek-chat
AI_API_TIMEOUT=8

AI_VISION_API_KEY=your-vision-model-key
AI_VISION_API_BASE_URL=https://ark.cn-beijing.volces.com/api/v3/chat/completions
AI_VISION_MODEL=doubao-seed-2-1-turbo-260628
AI_VISION_API_TIMEOUT=180
```

Notes:

- `AI_API_*` is used for text explanations, card completion, and the supplement assistant.
- `AI_VISION_*` is used for image OCR.
- If OCR fails, the backend returns an explicit error instead of using fake sample text.

## Local Persistence

User data is stored locally in:

```text
data/app_state.json
```

It contains:

- `user.latestQueryTime`: latest query time.
- `user.queryCount`: total query count.
- `queries`: recent query summaries.
- `notebook`: full favorited vocabulary cards, including part of speech, meaning, examples, context, category, and favorite time.

Delete `data/app_state.json` to reset local demo data.

## API Overview

| Endpoint | Method | Description |
| --- | --- | --- |
| `/api/analyze/text` | POST | Analyze text, words, phrases, or study instructions |
| `/api/analyze/image` | POST | OCR images first, then analyze recognized text |
| `/api/chat` | POST | Supplement assistant |
| `/api/notebook/favorite` | POST | Favorite a vocabulary card |
| `/api/notebook/unfavorite` | POST | Remove a favorite |
| `/api/notebook/list` | GET | List notebook items, optionally by date |
| `/api/notebook/dates` | GET | List available notebook dates |
| `/api/user/stats` | GET | Get latest query time, query count, and favorite count |

## Assignment Documents

- [Architecture Design Document](docs/Agent体系结构设计文档.md)
- [Demo Script](docs/Demo演示脚本.md)
- [Requirement Traceability Matrix](docs/需求追踪矩阵.md)

## Security

API keys and local user data are intentionally ignored by Git:

```text
.env
data/app_state.json
```

Before committing or pushing, always verify that no real API key appears in tracked files.
