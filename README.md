# 八字知识库开源模板

这是一个面向 Poe 或其他支持知识源检索的 Bot 平台的八字项目开源模板。
八字机器人示例：https://poe.com/Bazi-Suanming-Bot

仓库公开的重点是：

- 知识库文档结构
- 问候语示例
- 私有 Prompt 的占位说明
- 一个最小可运行的 Python API 调用示例

## 目录结构

```text
.
├── example_api.py
├── greeting_message.md
├── knowledge_base/
│   ├── README.md
│   └── *.md
├── prompt.template.md
└── .gitignore
```

## 文件说明

- [example_api.py](example_api.py)：最小示例，演示如何读取本地 prompt 和 knowledge_base，并调用兼容 OpenAI 的 Chat Completions API。
- [greeting_message.md](greeting_message.md)：可直接使用或继续改写的欢迎语示例。
- [prompt.template.md](prompt.template.md)：公开仓库中的占位说明，真实商用 Prompt 请自行保存在本地 `prompt.md`。
- [knowledge_base/README.md](knowledge_base/README.md)：知识库总索引与上传建议。
- [knowledge_base](knowledge_base)：按主题拆分的知识源文档，便于检索命中。

## 快速开始

1. 将 [knowledge_base](knowledge_base) 目录中的文档上传到你的 Bot 知识源。
2. 在本地维护你自己的私有 `prompt.md`；如果没有，该示例会退回读取 [prompt.template.md](prompt.template.md)。
3. 按你的平台设置欢迎语，可直接参考 [greeting_message.md](greeting_message.md)。
4. 设置环境变量：`OPENAI_API_KEY`，可选设置 `OPENAI_BASE_URL` 和 `OPENAI_MODEL`。
5. 运行示例：`python3 example_api.py "男，公历 2003 年 1 月 5 日 19:24，出生地北京市东城区，帮我看 2026 年事业财运"`
6. 用几组真实输入继续测试：完整出生信息、缺时辰输入、第三方排盘、排盘截图。

## Python API 示例说明

[example_api.py](example_api.py) 做了三件事：

- 优先读取本地 `prompt.md`，如果不存在则回退到 [prompt.template.md](prompt.template.md)
- 从 [knowledge_base](knowledge_base) 中读取文档，并按用户问题做一个简单关键词检索
- 将检索结果拼进 system prompt，再请求兼容 OpenAI 的 Chat Completions API

这个示例：

- 不依赖第三方 Python 包
- 检索策略是轻量关键词匹配，不是向量数据库
- 适合做开源演示，不等于生产级 RAG 架构

示例支持的环境变量：

- `OPENAI_API_KEY`：必填
- `OPENAI_BASE_URL`：可选，默认 `https://api.openai.com/v1`
- `OPENAI_MODEL`：可选，默认 `gpt-4.1-mini`

如果你想看命中的知识库文件，可以运行：

```bash
python3 example_api.py "帮我看感情和事业" --show-sources
```

## 为什么只公开模板

这个仓库的定位是提供一套可复用的知识库组织方式，而不是直接公开商用提示词。

因此这里保留的是：

- 结构化 Prompt 的写法
- 可替换的占位符
- 与知识库配套的工作流骨架

这样做的好处是：

- 开源仓库可以复用
- 商用版本可以继续私有维护
- 后续即使升级 Prompt，也不会影响公开仓库的可读性

## 关于 prompt.template.md

[prompt.template.md](prompt.template.md) 现在只保留开源占位说明，不再包含完整提示词骨架。

实际使用时，建议你：

- 在本地单独维护私有 `prompt.md`
- 在公开仓库里只保留模板说明
- 让示例代码优先读取私有 `prompt.md`，缺失时再回退到模板

## 开源维护建议

- 每年单独更新年度趋势文档，不要把年份内容混入基础规则。
- 私有 Prompt 只保留在本地，不要提交到公开仓库。
- 如果继续扩截图识别，优先沉淀真实截图样本与字段测试集。
- 如果继续扩专题问答，优先补高频问题的标题映射和降级分析范式。

## 关于 prompt.md

仓库中的 `.gitignore` 已默认忽略 `prompt.md`，用于避免误提交私有版本。

如果你之后已经把 `prompt.md` 加入过 Git 追踪，再补 `.gitignore` 是不够的，还需要手动执行一次：

```bash
git rm --cached prompt.md
```

然后再提交即可。