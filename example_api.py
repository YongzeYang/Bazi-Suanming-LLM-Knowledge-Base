from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib import error, request


ROOT = Path(__file__).resolve().parent
KB_DIR = ROOT / "knowledge_base"


@dataclass
class KnowledgeDoc:
    path: Path
    title: str
    content: str
    score: int = 0


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def load_prompt() -> tuple[str, str]:
    for file_name in ("prompt.md", "prompt.template.md"):
        path = ROOT / file_name
        if path.exists():
            return read_text(path), file_name
    raise FileNotFoundError("未找到 prompt.md 或 prompt.template.md")


def load_knowledge_docs() -> list[KnowledgeDoc]:
    docs: list[KnowledgeDoc] = []
    for path in sorted(KB_DIR.glob("*.md")):
        if path.name == "README.md":
            continue
        content = read_text(path)
        title = path.stem
        first_line = content.splitlines()[0].strip() if content else ""
        if first_line.startswith("#"):
            title = first_line.lstrip("# ").strip() or title
        docs.append(KnowledgeDoc(path=path, title=title, content=content))
    if not docs:
        raise FileNotFoundError("knowledge_base 目录下未找到可用的 .md 文档")
    return docs


def extract_terms(text: str) -> list[str]:
    terms: set[str] = set()

    for token in re.findall(r"[A-Za-z0-9_]+", text.lower()):
        if len(token) >= 2:
            terms.add(token)

    for chunk in re.findall(r"[\u4e00-\u9fff]{2,}", text):
        terms.add(chunk)
        for index in range(len(chunk) - 1):
            terms.add(chunk[index : index + 2])

    return sorted(terms, key=len, reverse=True)


def score_document(doc: KnowledgeDoc, terms: Iterable[str]) -> int:
    haystack = "\n".join((doc.path.name, doc.title, doc.content)).lower()
    score = 0
    for term in terms:
        normalized = term.lower()
        matches = haystack.count(normalized)
        if not matches:
            continue
        weight = max(1, len(term))
        score += matches * weight
        if normalized in doc.path.name.lower():
            score += weight * 2
    return score


def retrieve_docs(query: str, docs: list[KnowledgeDoc], top_k: int) -> list[KnowledgeDoc]:
    terms = extract_terms(query)
    ranked: list[KnowledgeDoc] = []

    for doc in docs:
        ranked.append(
            KnowledgeDoc(
                path=doc.path,
                title=doc.title,
                content=doc.content,
                score=score_document(doc, terms),
            )
        )

    ranked.sort(key=lambda item: item.score, reverse=True)
    selected = [doc for doc in ranked if doc.score > 0][:top_k]
    if selected:
        return selected

    fallback = {
        "00_总则_定位与边界.md",
        "01_输入规范_真太阳时与截图校验.md",
        "05_结构判断_旺衰判断流程.md",
        "11_风险控制_缺失信息与安全表达.md",
    }
    return [doc for doc in docs if doc.path.name in fallback][:top_k]


def build_system_prompt(base_prompt: str, docs: list[KnowledgeDoc], max_doc_chars: int) -> str:
    snippets: list[str] = []
    for doc in docs:
        excerpt = doc.content[:max_doc_chars].strip()
        snippets.append(f"[知识库来源: {doc.path.name}]\n{excerpt}")

    joined_snippets = "\n\n".join(snippets)
    return (
        f"{base_prompt}\n\n"
        "以下是从本地 knowledge_base 检索到的参考内容。"
        "回答时优先依赖这些内容；若信息不足，请直接说明不足，不要编造。\n\n"
        f"{joined_snippets}"
    )


def call_chat_api(system_prompt: str, user_query: str, model: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")

    if not api_key:
        raise RuntimeError("缺少 OPENAI_API_KEY 环境变量")

    payload = {
        "model": model,
        "temperature": 0.3,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_query},
        ],
    }

    req = request.Request(
        url=f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with request.urlopen(req) as response:
            body = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"API 请求失败: HTTP {exc.code} {detail}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"无法连接到 API: {exc}") from exc

    try:
        return body["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, AttributeError) as exc:
        raise RuntimeError(f"API 返回格式异常: {body}") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="简单的 LLM API 调用示例")
    parser.add_argument("query", nargs="?", help="用户问题，例如：男，公历 2003 年 1 月 5 日 19:24，出生地北京")
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), help="模型名称")
    parser.add_argument("--top-k", type=int, default=4, help="最多检索多少篇知识库文档")
    parser.add_argument("--max-doc-chars", type=int, default=1800, help="每篇知识库最多截取多少字符")
    parser.add_argument("--show-sources", action="store_true", help="在标准错误输出中显示命中的知识库来源")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    query = args.query or sys.stdin.read().strip()
    if not query:
        print("请提供问题文本，例如：python3 example_api.py \"帮我看事业财运\"", file=sys.stderr)
        return 1

    base_prompt, prompt_source = load_prompt()
    docs = load_knowledge_docs()
    selected_docs = retrieve_docs(query=query, docs=docs, top_k=args.top_k)
    system_prompt = build_system_prompt(
        base_prompt=base_prompt,
        docs=selected_docs,
        max_doc_chars=args.max_doc_chars,
    )

    if args.show_sources:
        print(f"使用提示词文件: {prompt_source}", file=sys.stderr)
        for doc in selected_docs:
            print(f"- {doc.path.name} (score={doc.score})", file=sys.stderr)

    answer = call_chat_api(system_prompt=system_prompt, user_query=query, model=args.model)
    print(answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())