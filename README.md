# 微信读书 AI 书伴 Demo（本地全栈）

这是一个可本地运行的课程设计 Demo：模拟在「微信读书」里阅读一本非虚构类书籍，并提供 AI 书伴能力（摘要 / RAG 问答 / 测验生成）。

## 快速预览

![项目界面预览](assets/preview.png)

- 在线演示（可能变更）：http://111.229.113.31
- 左侧：书籍目录与章节摘要
- 中间：章节正文阅读
- 右侧：AI 面板（摘要 / 问答（带引用）/ 测验）

## 功能

- 书籍阅读：展示预置书籍的目录与章节正文
- 摘要：
  - 整本书摘要（首次生成后内存缓存）
  - 章节摘要（首次请求时生成后内存缓存）
- 基于书本内容的智能问答（RAG）：检索相关原文片段 + 引用返回
- 测验生成：按整本书或当前章节生成单选题 + 简答题

## 技术栈

- 后端：Python + FastAPI
- 前端：Vite + React（单页应用）
- 大模型：DeepSeek-R1（OpenAI 风格 Chat Completions）
- 向量检索：本地 sentence-transformers 嵌入 + 内存相似度检索

## 目录结构

- `backend/`：FastAPI 后端
- `frontend/`：前端单页应用
- `data/book.txt`：内置书籍纯文本（演示用示例文本）

## 后端启动

1) 安装依赖：

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

2) （可选）配置 `.env`：

- 复制 `.env.example` 为 `.env`，按需填入：
  - `DEEPSEEK_API_BASE`
  - `DEEPSEEK_API_KEY`
  - `DEEPSEEK_MODEL`（默认 `deepseek-r1`）

3) 启动后端：

```bash
python -m uvicorn backend.main:app --reload --port 8000
```

后端接口前缀为 `/api/*`。

## 前端启动

1) 安装依赖：

```bash
cd frontend
npm install
```

2) 启动开发服务器：

```bash
npm run dev
```

Vite 已配置代理：前端请求 `/api/*` 会转发到 `http://localhost:8000`。

## 访问地址

- 前端：`http://localhost:5173`
- 后端：`http://localhost:8000`（可访问 `/docs` 查看 Swagger）

## 未配置 API Key 的行为（重要）

如果没有配置 `DEEPSEEK_API_KEY`：

- 后端不会报错、不会发起真实 HTTP 请求
- 会返回中文“模拟回答/模拟摘要/模拟测验”，用于演示界面效果

