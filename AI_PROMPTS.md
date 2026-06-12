# AI Prompt 与问题解决记录

本文档记录本项目开发过程中使用 AI 辅助编程的关键 Prompt、AI 给出的建议，以及我最终采用的处理方式。本文档不是完整聊天记录，只保留对项目设计、实现、测试和交付有帮助的关键阶段。

## 1. 需求分析与 MVP 收缩

关键 Prompt 摘要：

```text
请阅读笔试题，根据要求设计一个最小可用 Agent。
要求支持多轮对话、session 维护、自研 runtime、工具调用循环、
至少三个工具、最大步数限制、trace、跨轮次继续执行和真实 LLM API。
请先收缩成 MVP，不要一次性设计复杂系统。
```

AI 建议：

- 将项目收缩为 CLI 版本，不先做 Web UI。
- 使用 JSON 文件作为第一版持久化方案，不引入数据库。
- 自研 `AgentRuntime`，避免使用 LangChain / OpenHands 的 Agent 主流程。
- 工具先实现三个：`calculator`、`mock_search`、`todo`。
- 使用 `todo` 工具支撑跨轮次场景，通过 `session.state.last_task_id` 记录最近任务。

我的处理方式：

- 采用了 CLI + JSON 文件 + 自研 runtime 的 MVP 方案。
- 暂缓实现 FastAPI、SQLite、向量数据库、网页界面等扩展功能。
- 明确第一版目标是满足笔试核心要求，而不是构建完整生产级 Agent 系统。

## 2. 项目结构设计

关键 Prompt 摘要：

```text
请根据 MVP 设计生成项目代码骨架。
重点搭好 main.py、agent/runtime.py、agent/llm_client.py、
agent/parser.py、agent/memory.py、agent/trace.py、
tools/registry.py、tools/calculator.py、tools/mock_search.py、tools/todo.py。
每个 Python 文件先写类名、函数名、docstring 和 TODO。
```

AI 建议：

- 将 Agent 核心逻辑放在 `agent/`。
- 将工具统一放在 `tools/`，通过 `ToolRegistry` 分发。
- 将运行数据放在 `data/`。
- 将验证脚本作为 `test_*.py` 临时脚本保留在项目根目录，便于运行。

我的处理方式：

- 采用如下核心结构：

```text
main.py
agent/
  runtime.py
  llm_client.py
  parser.py
  memory.py
  prompts.py
  trace.py
tools/
  base.py
  registry.py
  calculator.py
  mock_search.py
  todo.py
data/
```

- 先生成骨架，再逐个模块实现，避免一次性写完整项目导致接口混乱。

## 3. AgentRuntime 主循环实现

关键 Prompt 摘要：

```text
请优先实现 AgentRuntime 的主循环。
要求加载 session、保存用户输入、构造 messages、调用 llm_client、
解析 LLM 返回 JSON、判断 final 或 tool_call、调用工具、
把工具结果加入 messages、记录 trace、限制最大步数并捕获异常。
```

AI 建议：

- `runtime.py` 只做流程编排，不实现 LLM 请求、JSON 解析、存储细节和工具细节。
- 对外依赖固定为：
  - `llm_client.chat(messages) -> str`
  - `parser.parse(text) -> ParseResult`
  - `memory.load_session(session_id) -> dict`
  - `memory.save_session(session) -> None`
  - `memory.append_trace(session_id, trace_item) -> None`
  - `tool_registry.execute(tool_name, arguments) -> dict`
- 将工具结果作为 observation 追加回 messages，再次调用 LLM 得到 final。

我的处理方式：

- 实现了 `AgentRuntime.run_turn(session_id, user_input)`。
- 在每轮中执行：
  - 加载 session；
  - 保存用户消息；
  - 构造 LLM messages；
  - 调用 LLM；
  - 解析 JSON；
  - 根据 `type` 判断 `final` 或 `tool_call`；
  - 调用工具并记录 trace；
  - 达到 `MAX_STEPS` 后停止。
- 对 LLM 调用失败、parser 解析失败、工具执行失败、memory 写入失败都做了基础异常处理。

## 4. memory / parser / tools 模块实现

关键 Prompt 摘要：

```text
请在不修改 runtime.py 的前提下，实现 memory.py、parser.py 和 tools。
要求严格遵守 runtime.py 当前接口约定。
```

AI 建议：

- `memory.py` 使用 JSON 文件保存：
  - `data/sessions.json`
  - `data/todos.json`
  - `data/traces.json`
- `load_session(session_id)` 必须永远返回 dict。
- `parser.py` 使用 `ParseResult`，并支持 `.ok`、`.action`、`.error` 属性访问。
- parser 需要兼容纯 JSON、Markdown JSON 代码块、前后带少量解释文字的 JSON。
- 工具统一接收 dict，统一返回 dict，失败时返回 `{"error": "..."}`。

我的处理方式：

- `memory.py` 实现了 JSON 文件初始化、session 读写、trace 追加和 todo 数据读写。
- `parser.py` 使用 `dataclass` 实现 `ParseResult`，并校验：
  - `final` 必须包含字符串 `answer`；
  - `tool_call` 必须包含字符串 `tool_name`；
  - `arguments` 缺失时默认为 `{}`，存在时必须是 dict。
- `tools/registry.py` 实现统一工具注册和分发。
- `calculator` 支持基础四则运算，并限制表达式字符范围。
- `mock_search` 使用本地模拟数据，不联网。
- `todo` 支持：
  - `create`
  - `get`
  - `list`
  - `update`
- `todo create` 返回顶层 `task_id`，便于 runtime 写入 `session.state.last_task_id`。

## 5. fake LLM 端到端测试

关键 Prompt 摘要：

```text
请先不要接真实 LLM API。
用 fake llm_client 测试 runtime + memory + parser + tools 是否能完成完整链路：
用户输入 -> tool_call(todo create) -> 工具执行 -> trace -> last_task_id -> final。
```

AI 建议：

- 先使用 `FakeLLMClient` 固定返回两次结果：
  - 第一次返回 `tool_call(todo create)`；
  - 第二次返回 `final`。
- 这样可以排除真实 LLM 输出不稳定、网络请求失败、API 配置错误等变量。

我的处理方式：

- 编写 `test_runtime_e2e.py`。
- 使用 fake LLM 验证：
  - runtime 能调用 todo 工具；
  - `todos.json` 能写入任务；
  - `traces.json` 能写入 trace；
  - `session.state.last_task_id` 能更新；
  - runtime 能最终返回 answer。
- fake 测试通过后，再继续接入真实 LLM。

## 6. 真实 LLM API 接入

关键 Prompt 摘要：

```text
请实现真实的 agent/llm_client.py。
要求支持 OpenAI 兼容接口，从环境变量读取 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL。
chat(messages) 输入 messages，返回模型原始文本，不负责解析 JSON。
```

AI 建议：

- 使用 `requests` 调用 OpenAI 兼容的 `/chat/completions` 接口。
- `llm_client.py` 只负责 API 调用，不参与 Agent 决策。
- 缺少配置时抛出清晰错误。
- API 请求失败时抛出异常，让 runtime 捕获。

我的处理方式：

- 实现 `LLMClient.chat(messages) -> str`。
- 从 `.env` 或系统环境变量读取：
  - `LLM_BASE_URL`
  - `LLM_API_KEY`
  - `LLM_MODEL`
- 发现 `os.getenv()` 不会自动读取 `.env` 后，补充了 `.env` 加载逻辑。
- 创建 `.env.example`，只提交示例配置，不提交真实 `.env`。

## 7. CLI 与跨轮次 todo 测试

关键 Prompt 摘要：

```text
请实现 main.py CLI。
支持 python main.py --session s1。
main.py 不要写 Agent 主逻辑，只负责初始化组件、读取用户输入、调用 runtime、打印回答。
```

AI 建议：

- `main.py` 初始化：
  - `LLMClient`
  - `LLMResponseParser`
  - `JsonMemory`
  - `ToolRegistry`
  - `AgentRuntime`
- 支持 `exit`、`quit`、`q` 退出。
- 可选支持 `--show-trace` 打印本轮工具 trace。

我的处理方式：

- 实现了 CLI 入口：

```bash
python main.py --session s1
```

- 手动测试跨轮次场景：

```text
User: 帮我创建一个任务：明天阅读 SVRG 论文
Agent: 已为你创建任务：明天阅读 SVRG 论文。

User: 刚才那个任务怎么样？
Agent: 你刚才创建的任务是“明天阅读 SVRG 论文”，当前状态是 pending。
```

- 通过 `session.state.last_task_id` 支撑第二轮追问。

## 8. 关键问题与解决方式

### .env 不应该提交

问题：

真实 API Key 不能提交到代码仓库。

处理方式：

- `.gitignore` 中忽略 `.env`。
- 提交 `.env.example` 作为配置模板。
- README 中说明如何复制 `.env.example` 并填写本地配置。

### LLM 可能输出 Markdown JSON

问题：

真实 LLM 有时会输出：

````text
```json
{ ... }
```
````

或者在 JSON 前后添加解释文字。

处理方式：

- parser 支持纯 JSON。
- parser 支持 Markdown JSON 代码块。
- parser 会尽量从混合文本中提取第一个 JSON object。
- 如果解析失败，runtime 会把 parser error 反馈给 LLM，并继续下一步。

### todo create 必须返回顶层 task_id

问题：

runtime 需要根据工具结果写入：

```json
{
  "last_task_id": "todo_001"
}
```

如果 todo create 返回结构被包在其他字段里，runtime 就无法稳定读取。

处理方式：

- 约定 `todo create` 返回：

```json
{
  "task_id": "todo_001",
  "title": "明天阅读论文",
  "status": "pending"
}
```

- runtime 在 todo create 成功后读取顶层 `task_id` 并写入 session state。

### 运行数据和测试数据不应直接提交

问题：

`data/*.json`、`data_test_*`、`__pycache__` 都是运行生成物，不适合作为源码提交。

处理方式：

- `.gitignore` 忽略：
  - `data/*.json`
  - `data_test_*/`
  - `__pycache__/`
  - `*.pyc`
- 使用 `data/.gitkeep` 保留目录结构。
- 提供 `data/*.example.json` 作为示例文件。

### 不使用 LangChain / OpenHands 主流程

问题：

笔试要求不能直接依赖现成 Agent 框架完成主流程。

处理方式：

- 没有引入 LangChain / OpenHands。
- 自行实现 `AgentRuntime`：
  - LLM 决策；
  - JSON 解析；
  - 工具调用；
  - observation 回填；
  - trace 记录；
  - 最大步数限制；
  - session 状态更新。

## 9. read_docs 工具扩展

关键 Prompt 摘要：

```text
请在 MVP 跑通后补充 read_docs 工具。
要求不修改 runtime.py 主循环，只新增工具文件、注册到 ToolRegistry、
添加 data/docs 示例文档，并补充 list/read/search 测试。
```

AI 建议：

- 将 `read_docs` 作为普通工具接入现有 `ToolRegistry`。
- 不修改 `AgentRuntime`，继续复用已有 `tool_registry.execute(tool_name, arguments)` 接口。
- 使用 `data/docs/` 保存示例文档。
- 工具支持：
  - `list`
  - `read`
  - `search`
- 增加路径安全检查，避免通过 `../` 读取项目外部文件。

我的处理方式：

- 新增 `tools/read_docs.py`。
- 在 `tools/registry.py` 中注册 `read_docs`。
- 新增示例文档：
  - `data/docs/agent_intro.txt`
  - `data/docs/project_notes.txt`
- 新增 `test_read_docs.py`，验证：
  - 文档列表；
  - 读取文档；
  - 搜索文档；
  - 文件不存在；
  - 非法路径；
  - `ToolRegistry.execute("read_docs", {...})` 分发。
- 该扩展没有修改 runtime 主循环，属于在 MVP 跑通后的低风险功能补充。
- 扩展完成后，项目当前实际提供四个工具：`calculator`、`mock_search`、`todo`、`read_docs`。
- `read_docs` 用于展示 Agent 调用本地知识工具的能力，但不接入真实搜索 API，也不使用向量数据库。

## 10. 总结

AI 在本项目中主要用于辅助：

- 需求拆解；
- MVP 范围收缩；
- 模块边界设计；
- 代码骨架生成；
- 单模块实现；
- 测试脚本设计；
- 真实 LLM 接入问题排查；
- README 和交付材料整理。

项目的核心接口约束、Agent 主流程、工具协议、memory 设计和交付目标，都是围绕笔试要求逐步确认和验证的。开发过程中没有直接使用现成 Agent 框架，而是通过 AI 辅助完成分析、实现和测试，最终形成一个可运行、可验证的最小 Agent Runtime。
