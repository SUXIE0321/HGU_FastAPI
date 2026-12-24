"""应用配置：统一从项目根目录的 .env 读取配置。"""

import os
from pathlib import Path

from dotenv import load_dotenv

# day04/.env，无论从哪个目录启动都能找到
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


class Config:
    """集中管理所有配置项。"""

    # ==========================================
    # 大模型配置
    # ==========================================
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    # 兼容 DEEPSEEK_BASE_URL 与笔记中的 BASE_URL 两种写法
    DEEPSEEK_BASE_URL = (
        os.getenv("DEEPSEEK_BASE_URL")
        or os.getenv("BASE_URL")
        or "https://api.deepseek.com/v1"
    )

    # ==========================================
    # 服务器配置
    # ==========================================
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = _env_int("PORT", 8000)
    FRONTEND_PORT = _env_int("FRONTEND_PORT", 8501)
    BACKEND_URL = os.getenv("BACKEND_URL", f"http://127.0.0.1:{PORT}")

    # ==========================================
    # 对话配置
    # ==========================================
    MAX_HISTORY = _env_int("MAX_HISTORY", 20)
    DEFAULT_TEMPERATURE = _env_float("DEFAULT_TEMPERATURE", 0.7)
    MAX_TOOL_ROUNDS = _env_int("MAX_TOOL_ROUNDS", 4)

    @classmethod
    def validate(cls) -> bool:
        """验证必要的配置是否已设置。"""
        if not cls.DEEPSEEK_API_KEY:
            print("⚠️ 警告：DEEPSEEK_API_KEY 未设置，请在 day04/.env 中配置")
            return False
        return True

    @classmethod
    def safe_summary(cls) -> dict:
        """返回可安全打印的配置摘要（不包含密钥）。"""
        return {
            "model": cls.DEEPSEEK_MODEL,
            "base_url": cls.DEEPSEEK_BASE_URL,
            "host": cls.HOST,
            "port": cls.PORT,
            "frontend_port": cls.FRONTEND_PORT,
            "max_history": cls.MAX_HISTORY,
            "default_temperature": cls.DEFAULT_TEMPERATURE,
            "api_key_configured": bool(cls.DEEPSEEK_API_KEY),
        }


# 全局配置实例
config = Config()
