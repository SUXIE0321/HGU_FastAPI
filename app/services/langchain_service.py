"""基于 LangChain 的智能客服对话服务。"""

import json
from typing import Any, Iterator, List

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI

from app.core.conversation import ConversationManager
from app.prompts.system_prompts import SYSTEM_PROMPT
from app.services.tools import TOOLS


class LangChainChatService:
    """
    LangChain 版对话服务：
    - ChatOpenAI 指向兼容 OpenAI 接口的 DeepSeek
    - 自动装配 system / 历史消息 / 当前问题
    - 支持 Function Calling 工具调用
    - 与 ConversationManager 共享 session 历史
    """

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        conversation_manager: ConversationManager,
        temperature: float = 0.7,
        max_tool_rounds: int = 4,
    ):
        self.conversation_manager = conversation_manager
        self.max_tool_rounds = max(1, max_tool_rounds)

        self.llm = ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=temperature,
        )

        self.tools = TOOLS
        self.tool_map = {tool.name: tool for tool in self.tools}

    @staticmethod
    def content_to_text(content: Any) -> str:
        """把 LangChain 消息 content 统一转成字符串。"""
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: List[str] = []
            for block in content:
                if isinstance(block, str):
                    parts.append(block)
                elif isinstance(block, dict):
                    if block.get("type") == "text":
                        parts.append(str(block.get("text", "")))
            return "".join(parts)
        return str(content)

    @staticmethod
    def to_lc_messages(history: List[dict]):
        """把 ConversationManager 的字典历史转成 LangChain 消息对象"""
        result = []
        for msg in history:
            if msg["role"] == "user":
                result.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                result.append(AIMessage(content=msg["content"]))
        return result

    def _build_messages(self, session_id: str, message: str):
        # 先取历史，不包含当前消息，避免当前问题重复
        history = self.conversation_manager.get_history(session_id)
        return [
            SystemMessage(content=SYSTEM_PROMPT),
            *self.to_lc_messages(history),
            HumanMessage(content=message),
        ]

    def _run_tool(self, name: str, args: Any) -> str:
        """执行模型请求的工具，任何异常都转换成文本返回给模型。"""
        tool = self.tool_map.get(name)
        if tool is None:
            return json.dumps(
                {"error": f"未知工具: {name}"},
                ensure_ascii=False,
            )
        try:
            result = tool.invoke(args or {})
            if isinstance(result, str):
                return result
            return json.dumps(result, ensure_ascii=False)
        except Exception as exc:  # 工具参数错误、数据异常等
            return json.dumps(
                {"error": f"工具 {name} 执行失败: {exc}"},
                ensure_ascii=False,
            )

    def chat(
        self,
        session_id: str,
        message: str,
        temperature: float | None = None,
    ) -> str:
        """同步对话：返回完整回复字符串，自动完成工具调用。"""
        messages = self._build_messages(session_id, message)
        llm = (
            self.llm.bind(temperature=temperature)
            if temperature is not None
            else self.llm
        )
        llm_with_tools = llm.bind_tools(self.tools)

        reply = ""
        for _ in range(self.max_tool_rounds):
            ai_message = llm_with_tools.invoke(messages)
            messages.append(ai_message)

            tool_calls = getattr(ai_message, "tool_calls", None) or []
            if not tool_calls:
                reply = self.content_to_text(ai_message.content)
                break

            for call in tool_calls:
                result = self._run_tool(call.get("name", ""), call.get("args"))
                messages.append(
                    ToolMessage(
                        content=result,
                        tool_call_id=call.get("id") or "",
                        name=call.get("name"),
                    )
                )
        else:
            # 达到最大工具轮数后，要求模型给出最终答复
            ai_message = llm.invoke(messages)
            reply = self.content_to_text(ai_message.content)

        # 成功拿到回复后再保存历史，避免异常时写入半截数据
        self.conversation_manager.add_message(session_id, "user", message)
        self.conversation_manager.add_message(session_id, "assistant", reply)
        return reply

    def stream_chat(
        self,
        session_id: str,
        message: str,
        temperature: float | None = None,
    ) -> Iterator[str]:
        """流式对话：逐块 yield 字符串，自动完成工具调用。"""
        messages = self._build_messages(session_id, message)
        llm = (
            self.llm.bind(temperature=temperature)
            if temperature is not None
            else self.llm
        )
        llm_with_tools = llm.bind_tools(self.tools)

        full_reply = ""
        for _ in range(self.max_tool_rounds):
            ai_chunk = None
            for chunk in llm_with_tools.stream(messages):
                ai_chunk = chunk if ai_chunk is None else ai_chunk + chunk
                text = self.content_to_text(chunk.content)
                if text:
                    full_reply += text
                    yield text

            if ai_chunk is None:
                break

            tool_calls = getattr(ai_chunk, "tool_calls", None) or []
            if not tool_calls:
                break

            messages.append(ai_chunk)
            for call in tool_calls:
                result = self._run_tool(call.get("name", ""), call.get("args"))
                messages.append(
                    ToolMessage(
                        content=result,
                        tool_call_id=call.get("id") or "",
                        name=call.get("name"),
                    )
                )
        else:
            # 达到最大工具轮数后，要求模型给出最终答复
            for chunk in llm.stream(messages):
                text = self.content_to_text(chunk.content)
                if text:
                    full_reply += text
                    yield text

        # 生成结束后再保存，避免异常时写入半截回复
        self.conversation_manager.add_message(session_id, "user", message)
        self.conversation_manager.add_message(session_id, "assistant", full_reply)
