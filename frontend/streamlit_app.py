"""智能客服系统 Streamlit 前端（圣诞主题 + RAG 引用来源）。"""

import json
import os
import uuid
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
WELCOME_MESSAGE = (
    "🎄 您好！我是智能客服小秋秋，圣诞快乐！🎅\n\n"
    "在这个温馨的节日里，我可以帮您：\n\n"
    "📦 查询订单状态　📱 查询产品信息　🔧 处理退换货\n"
    "🌐 联网搜索最新资讯　🌤️ 查询天气　📞 转接人工客服"
)

CHRISTMAS_CSS = """
<style>
.stApp {
    background:
        radial-gradient(circle at 12% 18%, rgba(255,255,255,.18) 0 2px, transparent 2.5px),
        radial-gradient(circle at 82% 12%, rgba(255,255,255,.14) 0 2px, transparent 2.5px),
        radial-gradient(circle at 30% 78%, rgba(255,255,255,.10) 0 2px, transparent 2.5px),
        radial-gradient(circle at 70% 62%, rgba(255,255,255,.12) 0 1.5px, transparent 2px),
        linear-gradient(180deg, #07162e 0%, #0b2146 52%, #06111f 100%);
    background-size: 180px 180px, 260px 260px, 320px 320px, 220px 220px, auto;
    color: #eaf2ff;
}

.block-container {
    max-width: 940px;
    padding-top: 3rem;
    padding-bottom: 6rem;
}

.christmas-deco {
    text-align: center;
    font-size: 1.35rem;
    letter-spacing: 0.5rem;
    margin-bottom: 0.2rem;
    opacity: 0.95;
}

.christmas-title {
    text-align: center;
    font-size: 2.2rem;
    font-weight: 800;
    color: #ffffff;
    margin: 0;
    text-shadow: 0 0 22px rgba(229, 57, 53, .45);
}

.christmas-subtitle {
    text-align: center;
    color: #bcd0f5;
    font-size: 0.92rem;
    margin-top: 0.35rem;
    margin-bottom: 1.5rem;
}

section[data-testid="stSidebar"] {
    background: rgba(4, 14, 30, 0.94);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}

section[data-testid="stSidebar"] h3 {
    color: #ffffff;
}

div[data-testid="stChatMessage"] {
    border-radius: 18px;
    padding: 12px 16px;
    margin-bottom: 12px;
    max-width: 92%;
    width: fit-content;
    box-shadow: 0 6px 22px rgba(0, 0, 0, 0.18);
    border: 1px solid rgba(255, 255, 255, 0.08);
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    background: rgba(255, 255, 255, 0.97);
    color: #172033;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: linear-gradient(135deg, #d32f2f, #7f1010);
    color: #ffffff;
    margin-left: auto;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stMarkdownContainer"],
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stMarkdownContainer"] * {
    color: #172033 !important;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stMarkdownContainer"],
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stMarkdownContainer"] * {
    color: #ffffff !important;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) code {
    background: rgba(23, 32, 51, 0.08) !important;
    color: #172033 !important;
}

[data-testid="stChatMessageAvatarUser"],
[data-testid="stChatMessageAvatarAssistant"] {
    border-radius: 12px;
    flex: 0 0 auto;
}

.stButton > button {
    background: rgba(255, 255, 255, 0.08);
    color: #f4f7ff;
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 12px;
}

.stButton > button:hover {
    border-color: #f5c542;
    color: #ffe9a8;
}

[data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 14px;
}

[data-testid="stExpander"] summary {
    color: #ffe7a3;
    font-weight: 600;
}

[data-testid="stChatInput"] {
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 16px;
}
</style>
"""

# ---------- 页面配置 ----------
st.set_page_config(
    page_title="🎄 智能客服系统 · 圣诞版",
    page_icon="🎄",
    layout="centered",
)

st.markdown(CHRISTMAS_CSS, unsafe_allow_html=True)
st.markdown(
    """
    <div class="christmas-deco">🎄 ❄️ 🔔 🎁 ⛄ 🎅 ⛄ 🎁 🔔 ❄️ 🎄</div>
    <h1 class="christmas-title">🎄 智能客服系统 · 圣诞版 🎄</h1>
    <p class="christmas-subtitle">
        🎅 Merry Christmas · 基于 DeepSeek + LangChain + RAG（Chroma）+ 联网搜索 + Streamlit 的智能客服助手
    </p>
    """,
    unsafe_allow_html=True,
)

# ---------- 初始化会话状态 ----------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": WELCOME_MESSAGE, "sources": []}
    ]

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]


def request_stream(
    prompt: str,
    placeholder,
    top_k: int,
    temperature: float,
    use_web_search: bool,
) -> tuple[str, list]:
    """调用后端流式接口，返回（完整回复, 引用来源）。"""
    full_response = ""
    sources: list = []
    try:
        with requests.post(
            f"{BACKEND_URL}/api/chat/stream",
            json={
                "message": prompt,
                "session_id": st.session_state.session_id,
                "temperature": temperature,
                "rag_top_k": top_k,
                "use_web_search": use_web_search,
            },
            stream=True,
            timeout=(5, 120),
        ) as response:
            if response.status_code != 200:
                try:
                    detail = response.json().get("msg", response.text)
                except ValueError:
                    detail = response.text
                message = f"❌ 请求失败（{response.status_code}）：{detail}"
                placeholder.markdown(message)
                return message, []

            for raw_line in response.iter_lines():
                if not raw_line:
                    continue
                line = raw_line.decode("utf-8", errors="replace")
                if not line.startswith("data:"):
                    continue

                data_str = line[5:].strip()
                try:
                    data = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                content = data.get("content", "")
                if data.get("done"):
                    sources = data.get("sources") or sources
                    if content and content != "[DONE]":
                        full_response += content
                    break
                if content == "[DONE]":
                    break

                full_response += content
                placeholder.markdown(full_response + "▌")

            placeholder.markdown(full_response or "（未收到回复）")
            return full_response, sources
    except requests.RequestException as exc:
        message = f"❌ 连接失败：{exc}"
        placeholder.markdown(message)
        return message, []


def render_sources(sources: list):
    """在回答下方展示知识库/联网搜索引用来源。"""
    if not sources:
        return
    with st.expander(f"📚 引用来源（{len(sources)} 条）", expanded=False):
        for index, source in enumerate(sources, start=1):
            if source.get("type") == "web":
                title = source.get("source") or "联网搜索结果"
                url = str(source.get("url", "")).strip()
                published = source.get("published") or ""
                st.markdown(f"**[{index}] 🌐 {title}**")
                if url:
                    st.markdown(f"[{url}]({url})")
                if published:
                    st.caption(f"发布时间：{published}")
                st.markdown(str(source.get("text", "")))
                if index < len(sources):
                    st.divider()
                continue

            source_name = Path(str(source.get("source", "未知来源"))).stem
            similarity = float(source.get("similarity", 0) or 0)
            st.markdown(
                f"**[{index}] 《{source_name}》（相似度 {similarity:.3f}）**"
            )
            st.markdown(str(source.get("text", "")))
            if index < len(sources):
                st.divider()


# ---------- 侧边栏 ----------
with st.sidebar:
    st.markdown("### 🔧 设置")
    st.markdown(f"**会话ID**: `{st.session_state.session_id}`")

    top_k = st.slider(
        "检索条数 top_k",
        min_value=1,
        max_value=10,
        value=3,
        step=1,
        key="rag_top_k",
    )
    temperature = st.slider(
        "temperature",
        min_value=0.0,
        max_value=1.5,
        value=0.7,
        step=0.05,
        key="temperature",
    )
    use_web_search = st.toggle(
        "🌐 启用联网搜索",
        value=True,
        key="web_search_enabled",
    )

    if st.button("🔄 清空对话", use_container_width=True):
        try:
            response = requests.post(
                f"{BACKEND_URL}/api/chat/reset",
                params={"session_id": st.session_state.session_id},
                timeout=5,
            )
            response.raise_for_status()
            st.session_state.messages = [
                {
                    "role": "assistant",
                    "content": "🎄 对话已清空，有什么可以帮您的？",
                    "sources": [],
                }
            ]
            st.session_state.pop("pending_prompt", None)
            st.rerun()
        except requests.RequestException as exc:
            st.error(f"清空失败：{exc}")

    if st.button("🔄 重新加载知识库", use_container_width=True):
        try:
            with st.spinner("正在重新加载知识库..."):
                response = requests.post(
                    f"{BACKEND_URL}/api/rag/reload",
                    timeout=120,
                )
                response.raise_for_status()
            st.success("知识库已重新加载并同步到 Chroma")
            st.rerun()
        except requests.RequestException as exc:
            st.error(f"重新加载失败：{exc}")

    st.markdown("---")
    st.markdown("### 💡 示例提问")
    examples = [
        "你是哪家公司的？",
        "有哪些手机品牌？",
        "华为产品有哪些？",
        "会员有哪些等级和优惠？",
        "智核科技的保修政策是什么？",
        "怎么退货？",
        "支持哪些支付方式？",
        "怎么转人工？",
        "今天有什么科技新闻？",
        "DeepSeek 最新消息",
        "上海今天天气怎么样？",
    ]
    for index, example in enumerate(examples):
        if st.button(example, key=f"example-{index}", use_container_width=True):
            st.session_state.pending_prompt = example
            st.rerun()

    st.markdown("---")
    st.markdown("### 📊 系统状态")
    try:
        resp = requests.get(f"{BACKEND_URL}/health", timeout=2)
        if resp.status_code == 200 and resp.json().get("code") == 0:
            st.success("✅ 后端服务正常")
            health_data = resp.json().get("data", {})
            if health_data.get("rag_enabled"):
                st.info(
                    f"📚 RAG 知识库：{health_data.get('knowledge_count', 0)} 条知识"
                    f"（Chroma / `{health_data.get('vector_collection', 'knowledge')}`）\n\n"
                    f"Embedding：`{health_data.get('embedding_model', '-')}`"
                )
            else:
                st.warning("⚠️ RAG 未启用，当前为普通聊天模式")
            if health_data.get("web_search_enabled"):
                st.caption("🌐 联网搜索：Bing RSS")
                st.caption("🌤️ 天气查询：Open-Meteo")
            else:
                st.caption("🌐 联网搜索未启用")
        else:
            st.error("❌ 后端服务异常")
    except requests.RequestException:
        st.error("❌ 后端服务未启动")

# ---------- 显示历史消息 ----------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
    render_sources(message.get("sources") or [])

# ---------- 处理输入（示例按钮或输入框） ----------
pending_prompt = st.session_state.pop("pending_prompt", None)
typed_prompt = st.chat_input("请输入您的问题...")
prompt = typed_prompt or pending_prompt

if prompt:
    # 添加并显示用户消息
    st.session_state.messages.append(
        {"role": "user", "content": prompt, "sources": []}
    )
    with st.chat_message("user"):
        st.markdown(prompt)

    # 调用流式 API 并实时显示
    with st.chat_message("assistant"):
        response_container = st.empty()
        full_response, sources = request_stream(
            prompt,
            response_container,
            top_k=top_k,
            temperature=temperature,
            use_web_search=use_web_search,
        )

    if full_response:
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": full_response,
                "sources": sources,
            }
        )

    st.rerun()
