"""知识库管理。

支持两种方式：
1. 手动添加（写在代码里）；
2. 从目录加载（读取 .txt / .md / .docx / .pdf 文件）。
"""

import re
from pathlib import Path
from typing import List

from app.config import config


def _is_section_heading(line: str) -> bool:
    """判断是否为“一、公司概况”这类章节标题。"""
    return bool(re.match(r"^[一二三四五六七八九十]+、", line.strip()))


def _is_skippable_line(line: str) -> bool:
    """判断一行是否需要跳过（空行、分类标题、Markdown 标题等）。"""
    line = line.strip()
    if not line:
        return True
    if line.startswith("【") and line.endswith("】"):
        return True
    if line.startswith("#"):
        return True
    # 跳过“一、公司概况”“二、发展历程”这类章节标题
    if _is_section_heading(line):
        return True
    return False


class KnowledgeBase:
    """知识库管理类：负责加载、切分文档并生成 metadata。"""

    def __init__(self, kb_dir: str | Path | None = None):
        """
        初始化。

        Args:
            kb_dir: 知识库目录路径，默认从 config 读取
        """
        self.kb_dir = Path(kb_dir or config.KNOWLEDGE_BASE_DIR)
        self.documents: List[str] = []
        self.sources: List[str] = []

    # ============================================
    # 方式 1：手动添加
    # ============================================
    def add_documents(self, docs: List[str], source: str = "手动添加"):
        """手动添加文档。"""
        self._add_documents(docs, source)

    @staticmethod
    def _split_text(text: str, max_length: int = 160) -> List[str]:
        """把过长的段落按句子切分成小块，提升检索精度。"""
        text = text.strip()
        if not text:
            return []
        if len(text) <= max_length:
            return [text]

        sentences = re.split(r"(?<=[。！？!?])", text)
        chunks: List[str] = []
        current = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            if current and len(current) + len(sentence) > max_length:
                chunks.append(current)
                current = sentence
            else:
                current += sentence
        if current:
            chunks.append(current)
        return chunks

    def _add_documents(self, docs: List[str], source: str) -> int:
        """添加文档，并记录每条文档的来源文件。"""
        before = len(self.documents)
        for doc in docs:
            for chunk in self._split_text(doc):
                self.documents.append(chunk)
                self.sources.append(source)
        return len(self.documents) - before

    # ============================================
    # 方式 2：从目录加载（支持 txt / md / docx / pdf）
    # ============================================
    def load_from_directory(self) -> int:
        """
        从目录加载所有支持的文档文件。

        Returns:
            加载的文档数量
        """
        if not self.kb_dir.exists():
            print(f"⚠️ 知识库目录不存在：{self.kb_dir}", flush=True)
            return 0

        loaded_count = 0
        for filepath in sorted(self.kb_dir.iterdir()):
            if not filepath.is_file():
                continue

            try:
                suffix = filepath.suffix.lower()
                if suffix in {".txt", ".md"}:
                    count = self._load_text_file(filepath)
                elif suffix == ".docx":
                    count = self._load_docx_file(filepath)
                elif suffix == ".pdf":
                    count = self._load_pdf_file(filepath)
                else:
                    continue

                loaded_count += count
                print(f"✅ 已加载：{filepath.name}（{count} 条）", flush=True)
            except Exception as exc:
                print(f"❌ 加载失败：{filepath.name} - {exc}", flush=True)

        print(f"\n📚 共加载 {loaded_count} 条知识", flush=True)
        return loaded_count

    def _load_text_file(self, filepath: Path) -> int:
        """读取纯文本文件（.txt / .md），按行拆分，跳过标题行。"""
        with filepath.open("r", encoding="utf-8") as file:
            lines = [
                line.strip()
                for line in file
                if not _is_skippable_line(line)
            ]
        return self._add_documents(lines, filepath.name)

    def _load_docx_file(self, filepath: Path) -> int:
        """读取 Word 文档（.docx），按段落拆分。"""
        from docx import Document

        document = Document(str(filepath))
        paragraphs: List[str] = []
        current_heading = ""
        heading_attached = False
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            if _is_section_heading(text):
                current_heading = text
                heading_attached = False
                continue
            if _is_skippable_line(text):
                continue
            # 章节标题不单独作为文档，但拼到该章节第一段前面，提升检索命中
            if current_heading and not heading_attached:
                text = f"{current_heading}：{text}"
                heading_attached = True
            paragraphs.append(text)
        return self._add_documents(paragraphs, filepath.name)

    def _load_pdf_file(self, filepath: Path) -> int:
        """读取 PDF 文档（.pdf），按“一、二、三”章节拆分。"""
        from pypdf import PdfReader

        reader = PdfReader(str(filepath))
        chunks: List[str] = []
        for page in reader.pages:
            raw_text = page.extract_text() or ""
            lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

            sections = []
            current_title = ""
            current_lines: List[str] = []
            for line in lines:
                if re.match(r"^[一二三四五六七八九十]+、", line):
                    if current_lines:
                        sections.append((current_title, current_lines))
                    current_title = line
                    current_lines = []
                else:
                    current_lines.append(line)
            if current_lines:
                sections.append((current_title, current_lines))

            if not sections:
                # 没有章节标题时退化为整页一个文档
                sections = [("", lines)]

            for title, body_lines in sections:
                # PDF 换行通常只是排版换行，直接拼接可以恢复完整句子
                body = "".join(body_lines).strip()
                if not body:
                    continue
                text = f"{title}：{body}" if title else body
                chunks.extend(self._split_text(text))

        return self._add_documents(chunks, filepath.name)

    # ============================================
    # 通用方法
    # ============================================
    def get_all(self) -> List[str]:
        """获取所有原文档。"""
        return self.documents

    def get_sources(self) -> List[str]:
        """获取每个文档对应的来源文件。"""
        return self.sources

    def get_metadatas(self) -> List[dict]:
        """为每条文档生成 Chroma 元数据。

        所有文档都带 source（来源文件）和 type（faq / knowledge_base），
        另带全局唯一的 chunk_id，便于后续按来源过滤和定位原文。
        """
        metadatas: List[dict] = []
        for index, document in enumerate(self.documents):
            source = (
                self.sources[index]
                if index < len(self.sources)
                else "未知来源"
            )
            doc_type = (
                "faq"
                if Path(source).name.lower() == "faq.txt"
                else "knowledge_base"
            )
            metadatas.append(
                {
                    "source": source,
                    "type": doc_type,
                    "chunk_id": index,
                }
            )
        return metadatas

    def size(self) -> int:
        """文档数量。"""
        return len(self.documents)
