"""智能客服系统 Streamlit 前端。"""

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
    "👋 您好！我是智能客服小秋秋，很高兴为您服务！\n\n"
    "我可以帮您：\n"
    "📦 查询订单状态\n"
    "📱 查询产品信息\n"
    "🔧 处理退换货\n"
    "📞 转接人工客服"
)

# ---------- 页面配置 ----------
st.set_page_config(
    page_title="🤖 智能客服系统",
    page_icon="💬",
    layout="centered",
)

# ---------- 标题 ----------
st.title("🤖 智能客服系统")
st.caption("💡 基于 DeepSeek + LangChain Function Calling 的智能客服助手")

# ---------- 初始化会话状态 ----------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": WELCOME_MESSAGE}
    ]

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]


def request_stream(prompt: str, placeholder) -> str:
    """调用后端流式接口，边收边显示，返回完整回复。"""
    full_response = ""
    try:
        with requests.post(
            f"{BACKEND_URL}/api/chat/stream",
            json={
                "message": prompt,
                "session_id": st.session_state.session_id,
                "temperature": 0.7,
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
                return message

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
                if content == "[DONE]":
                    break
                if data.get("done"):
                    if content:
                        full_response += content
                    break

                full_response += content
                placeholder.markdown(full_response + "▌")

            placeholder.markdown(full_response or "（未收到回复）")
            return full_response
    except requests.RequestException as exc:
        message = f"❌ 连接失败：{exc}"
        placeholder.markdown(message)
        return message


# ---------- 侧边栏 ----------
with st.sidebar:
    st.markdown("### 🔧 设置")
    st.markdown(f"**会话ID**: `{st.session_state.session_id}`")

    if st.button("🔄 重置对话", use_container_width=True):
        try:
            response = requests.post(
                f"{BACKEND_URL}/api/chat/reset",
                params={"session_id": st.session_state.session_id},
                timeout=5,
            )
            response.raise_for_status()
            st.session_state.messages = [
                {"role": "assistant", "content": "👋 对话已重置，有什么可以帮您的？"}
            ]
            st.session_state.pop("pending_prompt", None)
            st.rerun()
        except requests.RequestException as exc:
            st.error(f"重置失败：{exc}")

    st.markdown("---")
    st.markdown("### 💡 示例提问")
    examples = [
        "帮我查一下订单ORD001",
        "iPhone 15 Pro多少钱？",
        "查一下华为Mate80有货吗",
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
        else:
            st.error("❌ 后端服务异常")
    except requests.RequestException:
        st.error("❌ 后端服务未启动")

# ---------- 显示历史消息 ----------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ---------- 处理输入（示例按钮或输入框） ----------
pending_prompt = st.session_state.pop("pending_prompt", None)
typed_prompt = st.chat_input("请输入您的问题...")
prompt = typed_prompt or pending_prompt

if prompt:
    # 添加并显示用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 调用流式 API 并实时显示
    with st.chat_message("assistant"):
        response_container = st.empty()
        full_response = request_stream(prompt, response_container)

    if full_response:
        st.session_state.messages.append(
            {"role": "assistant", "content": full_response}
        )

    st.rerun()
