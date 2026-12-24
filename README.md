# 智能客服系统

基于 **FastAPI + DeepSeek + LangChain + Function Calling + Streamlit** 的智能客服系统，第一周项目整合成果。

## 功能

- 多轮对话，按 `session_id` 隔离会话历史
- 同步对话接口与 SSE 流式对话接口
- LangChain Function Calling：自动调用订单查询、产品查询工具
- Streamlit 聊天界面，支持流式展示与重置对话
- 统一响应格式、参数校验与全局异常处理
- 配置集中管理（`app/config.py` + `.env`）

## 目录结构

```text
day04/
├── .env                  # 真实配置（不提交 Git）
├── .env.example          # 配置模板
├── .gitignore
├── README.md
├── requirements.txt
├── start.py              # 一键启动前后端
├── app/
│   ├── main.py           # FastAPI 入口
│   ├── config.py         # 配置管理
│   ├── core/
│   │   └── conversation.py
│   ├── prompts/
│   │   └── system_prompts.py
│   └── services/
│       ├── langchain_service.py
│       └── tools.py      # 订单 / 产品查询工具
└── frontend/
    └── streamlit_app.py  # 智能客服界面
```

## 环境要求

- Python 3.10+
- DeepSeek API Key

## 快速开始

### 1. 创建并激活虚拟环境

```bash
cd day04
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

复制模板并填写真实密钥：

```bash
copy .env.example .env      # Windows
cp .env.example .env        # macOS / Linux
```

编辑 `.env`，至少填写 `DEEPSEEK_API_KEY`。`.env` 已被 `.gitignore` 忽略，不要提交到仓库。

### 4. 启动服务

#### 方式一：一键启动（推荐）

```bash
python start.py
```

脚本会先启动后端，健康检查通过后再启动 Streamlit 前端，按 `Ctrl+C` 同时关闭两者。

#### 方式二：手动分别启动

```bash
# 终端 1：启动后端（在 day04 目录下）
uvicorn app.main:app --reload --port 8000

# 终端 2：启动前端（在 day04 目录下）
streamlit run frontend/streamlit_app.py
```

### 5. 访问

- 后端 API 文档：<http://localhost:8000/docs>
- 前端界面：<http://localhost:8501>

## API 说明

统一响应格式：

```json
{"code": 0, "msg": "success", "data": {}}
```

`code` 为 `0` 表示成功，非 `0` 表示失败。

| 方法 | 路径 | 说明 |
| :--- | :--- | :--- |
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查 |
| POST | `/api/chat` | 同步对话 |
| POST | `/api/chat/stream` | 流式对话（SSE） |
| GET / POST | `/api/chat/reset?session_id=xxx` | 清空指定会话历史 |

同步对话请求示例：

```json
{
  "message": "帮我查一下订单ORD001",
  "session_id": "demo-session",
  "temperature": 0.7
}
```

## 功能验收

| 序号 | 验收项 | 验证方法 |
| :--- | :--- | :--- |
| ① | 后端启动成功 | 终端显示 `✅ DeepSeek API 配置成功` |
| ② | Swagger 文档 | 访问 `http://localhost:8000/docs` |
| ③ | 同步对话 | Swagger 中调用 `POST /api/chat` |
| ④ | 流式对话 | Swagger 中调用 `POST /api/chat/stream` |
| ⑤ | 查询订单工具 | 输入 `查订单ORD001` |
| ⑥ | 查询产品工具 | 输入 `iPhone 15 Pro多少钱` |
| ⑦ | Streamlit 界面 | 访问 `http://localhost:8501` |
| ⑧ | 多轮对话 | 先自我介绍，再追问"我叫什么" |
| ⑨ | 重置对话 | 点击侧边栏"重置对话" |

## 提交到 GitHub

仓库地址：<https://github.com/SUXIE0321/HGU_FastAPI>

```bash
cd day04
git init -b main
git config user.name "SUXIE0321"
git config user.email "251402034+SUXIE0321@users.noreply.github.com"
git status                    # 确认 .env 未出现在待提交列表
git add .
git commit -m "🎉 智能客服系统"
git remote add origin https://github.com/SUXIE0321/HGU_FastAPI.git
git push -u origin main
```

## 常见问题

| 问题 | 解决方案 |
| :--- | :--- |
| 启动提示 `DEEPSEEK_API_KEY 未设置` | 检查 `day04/.env` 是否存在，变量名是否拼写正确 |
| 前端显示"后端服务未启动" | 先确认后端已启动，且 `BACKEND_URL` 配置正确 |
| 端口被占用 | 修改 `.env` 中的 `PORT` 或 `FRONTEND_PORT` |
| `ModuleNotFoundError: streamlit` | 执行 `pip install -r requirements.txt` |
