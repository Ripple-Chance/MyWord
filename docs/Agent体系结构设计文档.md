# AI 生词本 Agent 系统体系结构设计文档

> 课程：软件体系结构  
> 作业：智能体（Agent）系统体系结构设计与 Demo 实现  
> 项目：AI 生词本 Agent  
> 姓名/学号：__________  
> 日期：2026 年 6 月

## 1. 项目概述

AI 生词本 Agent 是一个面向考研与高考英语学习者的智能学习工具。系统支持用户输入英文文章、单词、短语或学习指令，也支持上传、拖拽或粘贴图片。对于图片输入，系统先调用视觉模型完成 OCR，再把识别出的全文作为文本输入交给 Agent 分析。

系统会根据输入内容自动判断任务类型：普通文章分析、单词/短语词卡生成、常考短语搭配整理、完形填空选项整理等。最终输出结构化词卡，并允许用户收藏、批量收藏，形成本地个人单词本。

## 2. 用户需求

### 2.1 目标用户

| 用户类型 | 学习目标 | 使用场景 |
| --- | --- | --- |
| 考研学生 | 积累真题阅读、完形和翻译中的核心词汇 | 上传真题截图、输入文章段落、整理常考搭配 |
| 高考学生 | 快速理解阅读和完形材料中的重点词汇 | 输入阅读文本、整理选项词汇 |
| 教师/助教 | 批量整理课堂材料词汇表 | 上传材料图片，生成讲解词表 |

### 2.2 功能需求

| 编号 | 需求 | 当前实现 |
| --- | --- | --- |
| FR-01 | 支持文本输入 | 已实现 |
| FR-02 | 支持图片上传、拖拽、粘贴 | 已实现 |
| FR-03 | 图片先 OCR，再作为文本分析 | 已实现，豆包视觉 API |
| FR-04 | 自动识别输入意图 | 已实现 |
| FR-05 | 提取文章生词并生成词卡 | 已实现 |
| FR-06 | 支持单词、短语、学习指令 | 已实现 |
| FR-07 | 支持完形填空选项全量整理 | 已实现 |
| FR-08 | 词卡包含音标、词性、释义、场景、例句、语境 | 已实现 |
| FR-09 | 点击词卡展开/收回详情 | 已实现 |
| FR-10 | 五角星收藏、批量收藏 | 已实现 |
| FR-11 | 个人单词本按日期查看 | 已实现 |
| FR-12 | 查询次数、最新查询时间、本地单词本持久化 | 已实现 |

### 2.3 非功能需求

| 类型 | 要求 | 实现方式 |
| --- | --- | --- |
| 易用性 | 单页内完成输入、分析、收藏、查看单词本 | 前端统一输入区和快捷导航 |
| 可扩展性 | OCR、文本模型、数据存储可替换 | 服务层与 Repository 分离 |
| 可解释性 | 展示 Agent 运行步骤和原文高亮 | `agentSteps` 与 `recognizedText` |
| 可靠性 | OCR 失败时明确报错，不使用假数据 | 后端错误直接返回前端 |
| 数据持久化 | 用户单词本本地保存 | `data/app_state.json` |

## 3. 功能分解

```mermaid
graph TD
    A[AI 生词本 Agent] --> B[输入感知]
    A --> C[文本处理]
    A --> D[意图识别与 Agent 编排]
    A --> E[词汇知识生成]
    A --> F[个人单词本]
    A --> G[查询统计]
    A --> H[前端交互]

    B --> B1[文本输入]
    B --> B2[图片上传/拖拽/粘贴]
    B --> B3[豆包视觉 OCR]

    C --> C1[文本清洗]
    C --> C2[分词与候选词提取]
    C --> C3[完形选项解析]

    D --> D1[文章分析]
    D --> D2[单词/短语词卡]
    D --> D3[学习指令]
    D --> D4[常考搭配整理]

    E --> E1[本地词库优先]
    E --> E2[外部文本模型补全]
    E --> E3[失败兜底词卡]

    F --> F1[收藏/取消收藏]
    F --> F2[批量收藏]
    F --> F3[按日期查看]

    G --> G1[最新查询时间]
    G --> G2[查询次数]
```

## 4. 体系结构风格

系统采用“分层架构 + 管道过滤器 + Agent 编排”的混合架构。

| 架构风格 | 在本项目中的体现 |
| --- | --- |
| 分层架构 | 前端页面、HTTP API、Agent 服务、Repository 持久化分层 |
| 管道过滤器 | 图片 OCR -> 文本清洗 -> 意图识别 -> 词卡生成 -> 结果展示 |
| Agent 编排 | Agent 根据输入类型动态选择工具和生成策略 |
| 轻量本地持久化 | 使用 JSON 文件保存用户数据，适合课程 Demo |

选择该架构的原因：课程 Demo 需要可运行、可解释、易展示；同时作业文档需要体现模块边界、数据流、视图模型和可扩展能力。该设计既能在本地单机完成，又能自然扩展为数据库、对象存储、独立 OCR 服务和流式生成服务。

## 5. Agent 设计模式

### 5.1 感知-决策-执行模式

| 阶段 | 本项目体现 |
| --- | --- |
| 感知 | 接收文本或图片，图片先 OCR 成全文 |
| 决策 | 判断是文章、完形选项、单词、短语还是学习指令 |
| 执行 | 调用词库/文本模型生成词卡，写入查询记录和单词本 |

### 5.2 工具调用模式

Agent 使用多个工具协作完成任务：

- OCR 工具：豆包视觉模型提取图片文字。
- 文本处理工具：清洗、分词、提取上下文。
- 词卡生成工具：本地词库优先，外部模型补全。
- Repository 工具：读写本地单词本和统计信息。

### 5.3 记忆增强模式

系统维护长期记忆：

- 收藏词卡完整保存在 `data/app_state.json`。
- 查询次数和最新查询时间持续更新。
- 已收藏单词再次出现时优先读取本地词卡，减少重复生成。

### 5.4 意图路由模式

系统不是把所有输入都当成文章，而是先分类：

| 意图类型 | 触发方式 |
| --- | --- |
| `article_analysis` | 长文本文章、完形正文 |
| `cloze_options` | 出现 `[A] [B] [C] [D]` 选项 |
| `single_vocab_card` | 单个英文单词或短语 |
| `multi_vocab_cards` | 多个英文词输入 |
| `collocation_summary` | “常考短语/搭配”等指令 |
| `learning_instruction` | 其他学习问答 |

## 6. 4+1 视图

### 6.1 逻辑视图

```mermaid
classDiagram
    class VocabAgent {
        +analyze_text()
        +analyze_image()
        +detect_intent()
        +analyze_freeform()
    }

    class OcrService {
        +extract_text()
    }

    class TextProcessor {
        +clean()
        +tokens()
        +sentences()
        +context_for()
    }

    class VocabularyGenerator {
        +generate()
        +fallback_card()
    }

    class JsonRepository {
        +favorite_word()
        +unfavorite_word()
        +list_notebook()
        +update_query_stats()
    }

    class VocabularyItem {
        +word
        +phonetic
        +partOfSpeech
        +meaning
        +usageScene
        +example
        +contextSentence
    }

    VocabAgent --> OcrService
    VocabAgent --> TextProcessor
    VocabAgent --> VocabularyGenerator
    VocabAgent --> JsonRepository
    VocabularyGenerator --> VocabularyItem
```

### 6.2 开发视图

```text
backend/
  app.py          HTTP 路由与静态资源服务
  services.py     Agent 编排、OCR、文本处理、词卡生成
  repository.py   JSON 本地持久化
  models.py       数据模型

frontend/
  index.html      页面结构
  app.js          交互逻辑、图片预览、API 调用
  styles.css      样式

data/
  app_state.json  自动生成的用户统计和单词本
```

### 6.3 进程视图

```mermaid
sequenceDiagram
    actor U as 用户
    participant UI as 前端页面
    participant API as Python HTTP API
    participant Agent as VocabAgent
    participant OCR as 豆包视觉 OCR
    participant LLM as 文本模型/本地词库
    participant Repo as JSON Repository

    U->>UI: 输入文本或添加图片
    UI->>API: POST /api/analyze/text 或 /api/analyze/image
    API->>Agent: 创建分析任务
    alt 图片输入
        Agent->>OCR: 提取图片全文
        OCR-->>Agent: OCR 文本
    end
    Agent->>Agent: 意图识别与文本处理
    Agent->>Repo: 读取已收藏词卡
    Agent->>LLM: 生成或补全词卡
    Agent->>Repo: 更新查询统计
    Agent-->>API: 返回词卡列表和识别全文
    API-->>UI: JSON 响应
    UI-->>U: 显示高亮全文和词卡
```

### 6.4 物理视图

```mermaid
graph TD
    Browser[浏览器] --> Server[本地 Python HTTP 服务 127.0.0.1:8000]
    Server --> File[(data/app_state.json)]
    Server --> Doubao[豆包视觉 API]
    Server --> TextModel[文本大模型 API]
```

课程 Demo 部署在本地计算机上，前后端由同一 Python 服务提供；数据落在本地 JSON 文件；外部依赖包括豆包视觉 OCR 和文本模型。

### 6.5 场景视图

#### 场景 1：图片生成生词表

```mermaid
flowchart TD
    A[用户粘贴/上传图片] --> B[前端生成图片预览]
    B --> C[后端接收 base64 图片]
    C --> D[豆包 OCR 提取全文]
    D --> E[全文展示并高亮生词]
    E --> F[Agent 生成词卡]
    F --> G[用户收藏或批量收藏]
    G --> H[写入 data/app_state.json]
```

#### 场景 2：完形填空选项整理

```mermaid
flowchart TD
    A[OCR 文本包含 A/B/C/D 选项] --> B[识别为 cloze_options]
    B --> C[提取全部选项词和短语]
    C --> D[去重并生成词卡]
    D --> E[用户批量收藏]
```

#### 场景 3：个人单词本查看

```mermaid
flowchart TD
    A[用户点击全部/今日/指定日期] --> B[调用 /api/notebook/list]
    B --> C[从本地 JSON 读取 notebook]
    C --> D[按常考需记忆/只需知道意思分类展示]
    D --> E[点击词条打开完整词卡]
```

## 7. 数据设计

### 7.1 本地数据文件

本项目使用 `data/app_state.json` 保存本地用户数据。示例结构：

```json
{
  "user": {
    "userId": "demo-user",
    "username": "考研英语学习者",
    "examType": "postgraduate",
    "latestQueryTime": "2026-06-28 16:16:46",
    "queryCount": 11
  },
  "queries": [],
  "notebook": []
}
```

### 7.2 词卡字段

| 字段 | 说明 |
| --- | --- |
| `word` | 单词或短语 |
| `phonetic` | 音标 |
| `partOfSpeech` | 词性 |
| `meaning` | 中文释义 |
| `usageScene` | 使用场景 |
| `example` | 例句 |
| `contextSentence` | 原文语境 |
| `difficulty` | 难度标签 |
| `category` | 常考需记忆 / 只需知道意思 |
| `favoriteTime` | 收藏时间 |
| `favoriteDate` | 收藏日期 |

## 8. API 设计

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/analyze/text` | POST | 分析文本、单词、短语或学习指令 |
| `/api/analyze/image` | POST | 接收图片，OCR 后分析 |
| `/api/chat` | POST | AI 补充助手 |
| `/api/notebook/favorite` | POST | 收藏词卡 |
| `/api/notebook/unfavorite` | POST | 取消收藏 |
| `/api/notebook/list` | GET | 获取单词本，可按日期筛选 |
| `/api/notebook/dates` | GET | 获取已有收藏日期 |
| `/api/user/stats` | GET | 获取最新查询时间、查询次数、收藏数 |

## 9. 风险与改进

| 风险 | 影响 | 当前处理 |
| --- | --- | --- |
| OCR 识别错误 | 生词提取不准 | 展示 OCR 全文，便于用户检查 |
| 图片识别耗时 | 用户等待较久 | 视觉接口单独设置较长超时 |
| 词卡数量多 | 一次性返回等待较久 | 已放宽数量限制；后续可改为 SSE 流式生成 |
| 模型不可用 | 生成质量下降 | 本地词库和兜底词卡 |
| 本地数据误删 | 单词本丢失 | 文档说明数据文件位置，可备份 |

## 10. 成员分工表

个人独立完成时填写：

| 姓名 | 学号 | 负责模块 | 权重 | 贡献系数 |
| --- | --- | --- | --- | --- |
| ________ | ________ | 需求分析、架构设计、Agent 模式、4+1 视图、Demo 实现、文档整理 | 100% | 1.0 |
