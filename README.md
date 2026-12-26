# 智能客服系统

基于 **FastAPI + DeepSeek + LangChain + Function Calling + RAG（Chroma 向量数据库）+ Streamlit** 的智能客服系统，第一周项目整合成果。

系统支持多轮对话、SSE 流式输出、订单 / 产品工具调用，以及基于 Chroma 的本地知识库检索，同时提供联网搜索与天气查询能力。

## 一、功能

- 多轮对话，按 `session_id` 隔离会话历史
- 同步对话接口与 SSE 流式对话接口
- LangChain Function Calling：自动调用订单查询、产品查询工具
- RAG 知识库：本地 15 个知识库文件（`.txt` / `.md` / `.docx` / `.pdf`），共 205 条知识
- Chroma 持久化向量库：重启后直接复用已有向量，无需重新向量化
- metadata 过滤：每条知识带 `source` / `type` / `chunk_id`，支持 `where` 条件过滤
- 联网搜索（Bing RSS）与天气查询（Open-Meteo）
- Streamlit 聊天界面：流式展示回答与引用来源，支持重新加载知识库
- 配置集中管理（`app/config.py` + `.env`）
- 一键启动前后端（`start.py`）

## 二、项目结构

```text
.
├── app/
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 集中配置
│   ├── core/conversation.py    # 会话历史
│   ├── prompts/system_prompts.py
│   ├── knowledge_base/         # 15 个知识库文件，共 205 条知识
│   ├── rag/
│   │   ├── embeddings.py       # BGE-small-zh 模型封装
│   │   ├── knowledge_base.py   # 知识库加载、切块、metadata
│   │   └── vector_store.py     # Chroma 向量数据库封装
│   └── services/
│       ├── langchain_service.py
│       ├── rag_service.py      # RAG 知识库检索服务
│       ├── tools.py            # 订单 / 产品查询工具
│       ├── web_search.py       # 联网搜索
│       └── weather.py          # 天气查询
├── frontend/streamlit_app.py   # Streamlit 前端
├── .env.example                # 配置模板（真实 .env 不提交）
├── .streamlit/config.toml
├── requirements.txt
├── start.py                    # 一键启动前后端
└── README.md
```

运行后会自动生成 `chroma_db/`（Chroma 持久化目录，已在 `.gitignore` 中排除）。

## 三、快速开始

### 1. 创建虚拟环境并安装依赖

```powershell
python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
```

依赖中包含 `sentence-transformers`、`torch`、`chromadb`，首次安装体积较大。

### 2. 配置 `.env`

```powershell
copy .env.example .env
```

编辑 `.env`，至少填写 `DEEPSEEK_API_KEY`。常用配置：

```env
DEEPSEEK_API_KEY=sk-你的真实密钥
DEEPSEEK_MODEL=deepseek-chat
EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5
RAG_ENABLED=true
RAG_TOP_K=3
RAG_MIN_SIMILARITY=0.40
CHROMA_DB_DIR=./chroma_db
CHROMA_COLLECTION=knowledge
```

首次运行如需下载 Embedding 模型，保留 `.env.example` 中的 `HF_ENDPOINT=https://hf-mirror.com`；模型缓存到本地后可设置 `HF_HUB_OFFLINE=1` 离线运行。

### 3. 启动服务

一键启动（推荐）：

```powershell
python start.py
```

脚本会先启动后端，健康检查通过后再启动 Streamlit 前端；按 `Ctrl+C` 同时关闭两者。

也可以手动分别启动：

```powershell
# 终端 1：后端
uvicorn app.main:app --reload --port 8000

# 终端 2：前端
streamlit run frontend/streamlit_app.py
```

### 4. 访问

- 后端 API 文档：<http://localhost:8000/docs>
- 前端界面：<http://localhost:8501>
- RAG 检索接口：<http://localhost:8000/api/rag/search?query=怎么退货&top_k=3>

第一次启动会把知识库向量化并写入 `chroma_db/`；之后再次启动会直接复用已有向量。

## 四、RAG 说明

```text
第一次启动：
知识库文件 → 读取 / 切块 → metadata（source / type / chunk_id）
          → BGE-small-zh 向量化 → Chroma PersistentClient
          → chroma.sqlite3 + HNSW 索引文件（落盘）

后续每次启动：
直接读取 Chroma 中已持久化的向量，无需重新向量化知识库

每次提问：
用户问题 → BGE 查询向量 → Chroma cosine 检索 Top-K（可带 where 过滤）
        → 按相似度阈值筛选 → 拼接参考资料与对话历史 → DeepSeek
        → 前端展示回答与引用来源
```

### metadata

每条知识生成如下 metadata：

```python
{"source": "faq.txt", "type": "faq", "chunk_id": 7}
```

- `source`：来源文件名
- `type`：`faq` 或 `knowledge_base`
- `chunk_id`：知识块序号

因此可以按条件检索：

```python
vector_store.search("退货", top_k=2, where={"type": "faq"})
```

### 向量库

- 使用 `chromadb.PersistentClient` 持久化到 `CHROMA_DB_DIR`
- 集合使用 `cosine` 距离，`similarity = 1 - distance`
- 文档写入与查询统一使用 `BAAI/bge-small-zh-v1.5`
- 向量为空时启动会自动建库；已有向量时直接复用
- `POST /api/rag/reload` 可以清空并重新同步知识库

## 五、接口说明

统一响应格式：

```json
{"code": 0, "msg": "success", "data": {}}
```

| 方法 | 路径 | 说明 |
| :--- | :--- | :--- |
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查，包含 `vector_store`、`knowledge_count` |
| GET | `/api/rag/search?query=怎么退货&top_k=3` | 只查 Chroma，返回相似度与 metadata |
| POST | `/api/rag/reload` | 重新加载知识库并同步到 Chroma |
| POST | `/api/chat` | RAG + 工具调用，返回回答和引用来源 |
| POST | `/api/chat/stream` | SSE 流式对话 |
| POST | `/api/web/search` | 联网搜索 |
| GET/POST | `/api/chat/reset?session_id=xxx` | 清空会话 |

## 六、常见问题

| 问题 | 处理 |
| :--- | :--- |
| 启动提示 `DEEPSEEK_API_KEY 未设置` | 检查项目根目录 `.env` 是否存在，变量名是否拼写正确 |
| 首次启动等待时间较长 | 首次需要加载模型并嵌入 205 条知识；确认 `.env` 的 `HF_ENDPOINT` |
| 启动报 `HF_HUB_OFFLINE` | 模型尚未缓存时注释 `.env` 中的 `HF_HUB_OFFLINE=1`，联网下载一次后再打开 |
| 想强制重建向量库 | 删除 `chroma_db/`，或调用 `POST /api/rag/reload` |
| 修改了知识库文件但回答没变化 | 使用前端“重新加载知识库”或 `POST /api/rag/reload` |
| 前端显示“后端服务未启动” | 确认后端已启动，且 `.env` 中 `BACKEND_URL` 配置正确 |
| 端口被占用 | 修改 `.env` 中的 `PORT` 或 `FRONTEND_PORT` |

## 七、技术栈

FastAPI、Uvicorn、DeepSeek（OpenAI 兼容接口）、LangChain、ChromaDB、sentence-transformers（BGE-small-zh）、Streamlit、python-docx、pypdf、requests。
