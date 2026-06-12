# Mini Agent Runtime MVP

这是一个最小可用 Agent Runtime 项目。项目使用 Python 实现 CLI 命令行交互，接入真实 LLM API，并从零实现 Agent 主循环。

本项目没有使用 LangChain、OpenHands 等现成 Agent 框架来完成主流程。核心流程由 `agent/runtime.py` 自行实现，包括 LLM 决策、工具调用、工具结果回填、trace 记录和 session 维护。

## 功能特性

- 自研 `AgentRuntime` 主循环
- 真实 LLM API 调用，支持 OpenAI 兼容接口
- LLM JSON 输出解析
- 工具注册与统一分发
- 内置四个工具：
  - `calculator`
  - `mock_search`
  - `read_docs`
  - `todo`
- 多轮对话和 session 维护
- JSON 文件持久化
- 工具调用 trace 记录
- 最大步数限制
- 基础异常处理
- 跨轮次 todo 场景
- CLI 命令行交互
- fake LLM 端到端测试
- real LLM 端到端测试

## 项目结构

```text
mini-agent-mvp/
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── PROMPTS.md
├── agent/
│   ├── __init__.py
│   ├── runtime.py
│   ├── llm_client.py
│   ├── prompts.py
│   ├── parser.py
│   ├── memory.py
│   └── trace.py
├── tools/
│   ├── __init__.py
│   ├── base.py
│   ├── registry.py
│   ├── calculator.py
│   ├── mock_search.py
│   ├── read_docs.py
│   └── todo.py
├── data/
│   ├── docs/
│   │   ├── agent_intro.txt
│   │   └── project_notes.txt
│   ├── .gitkeep
│   ├── sessions.example.json
│   ├── todos.example.json
│   └── traces.example.json
├── test_memory.py
├── test_parser.py
├── test_tools.py
├── test_read_docs.py
├── test_runtime_e2e.py
├── test_llm_client.py
├── test_llm_parser.py
└── test_runtime_real_llm.py
```

## 安装依赖

建议使用虚拟环境：

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

安装依赖：

```bash
pip install -r requirements.txt
```

当前依赖：

```text
requests
python-dotenv
```

## 环境变量配置

复制 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

Windows PowerShell 可以手动复制：

```powershell
Copy-Item .env.example .env
```

`.env.example` 示例：

```env
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=your_api_key_here
LLM_MODEL=deepseek-chat
MAX_STEPS=5
```

说明：

- `LLM_BASE_URL`：OpenAI 兼容接口的 base URL
- `LLM_API_KEY`：真实 LLM API Key，不要提交到代码仓库
- `LLM_MODEL`：模型名称
- `MAX_STEPS`：单轮 Agent 最多执行步数

如果使用 OpenAI 官方接口，可以配置为：

```env
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

如果使用 DeepSeek 兼容接口，可以配置为：

```env
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

## 运行方式

启动 CLI：

```bash
python main.py --session s1
```

如果不传 `--session`，默认使用：

```text
default
```

显示工具调用 trace：

```bash
python main.py --session s1 --show-trace
```

退出命令：

```text
exit
quit
q
```

启动后示例：

```text
Mini Agent Runtime started.
Session: s1
Type exit / quit / q to stop.

User:
```

## 使用示例

### 普通问答

```text
User: 你好，你能做什么？
Agent: 我可以直接回答问题，也可以调用 calculator、mock_search、read_docs 和 todo 工具。
```

### calculator 工具调用

```text
User: 帮我计算 1 + 2 * 3
Agent: 计算结果是 7。
```

对应工具调用大致为：

```json
{
  "type": "tool_call",
  "tool_name": "calculator",
  "arguments": {
    "expression": "1 + 2 * 3"
  }
}
```

### mock_search 工具调用

```text
User: 搜索一下 Agent 是什么
Agent: Agent 是能够根据目标自主决策、调用工具并完成任务的系统。
```

对应工具调用大致为：

```json
{
  "type": "tool_call",
  "tool_name": "mock_search",
  "arguments": {
    "query": "Agent 是什么"
  }
}
```

### todo 创建任务

```text
User: 帮我创建一个任务：明天阅读 SVRG 论文
Agent: 已为你创建任务：明天阅读 SVRG 论文。
```

对应工具调用大致为：

```json
{
  "type": "tool_call",
  "tool_name": "todo",
  "arguments": {
    "action": "create",
    "title": "明天阅读 SVRG 论文"
  }
}
```

### read_docs 文档读取

```text
User: 读取 agent_intro.txt 文档
Agent: 文档 agent_intro.txt 的内容是：Agent 是一种能够根据目标进行推理、调用工具并完成任务的软件系统。
```

对应工具调用大致为：

```json
{
  "type": "tool_call",
  "tool_name": "read_docs",
  "arguments": {
    "action": "read",
    "filename": "agent_intro.txt"
  }
}
```

### 跨轮次追问

第一轮：

```text
User: 帮我创建一个任务：明天阅读 SVRG 论文
Agent: 已为你创建任务：明天阅读 SVRG 论文。
```

第二轮：

```text
User: 刚才那个任务怎么样？
Agent: 你刚才创建的任务是“明天阅读 SVRG 论文”，当前状态是 pending。
```

这个场景依赖 `session.state.last_task_id`。当 `todo create` 成功后，runtime 会把新任务 ID 写入当前 session state，下一轮构造 LLM messages 时会把 state 一并放入上下文。

## Agent Runtime 工作流程

核心逻辑位于 `agent/runtime.py`。

单轮流程：

```text
接收用户输入
↓
加载 session
↓
保存用户消息
↓
构造 LLM messages
↓
调用真实 LLM API
↓
parser 解析 JSON
↓
如果 type = final：
    保存 assistant 消息
    返回最终 answer

如果 type = tool_call：
    调用 ToolRegistry
    执行对应工具
    记录 trace
    必要时更新 session.state
    将工具结果作为 observation 回填给 LLM
    继续下一步
↓
达到 MAX_STEPS 后停止
```

`AgentRuntime` 不直接实现工具细节，也不直接解析模型 JSON。它只负责编排流程。

## LLM JSON 输出协议

项目要求 LLM 只能输出 JSON。`agent/parser.py` 会解析模型返回文本，并校验动作格式。

### final

用于直接回答用户：

```json
{
  "type": "final",
  "answer": "最终回答内容"
}
```

### tool_call

用于请求调用工具：

```json
{
  "type": "tool_call",
  "tool_name": "todo",
  "arguments": {
    "action": "create",
    "title": "明天阅读论文"
  }
}
```

如果模型输出 Markdown 代码块或前后有少量解释文本，parser 会尽量提取其中的 JSON。

## 工具系统说明

工具系统位于 `tools/`。

`ToolRegistry` 提供统一入口：

```python
tool_registry.execute(tool_name, arguments)
```

所有工具遵守约定：

- 输入为 `dict`
- 输出为 `dict`
- 失败时返回 `{"error": "..."}`

### calculator

文件：`tools/calculator.py`

输入：

```json
{
  "expression": "1 + 2 * 3"
}
```

输出：

```json
{
  "result": 7
}
```

为了避免不安全执行，calculator 不使用无限制 `eval`，只支持数字、空格、加减乘除、括号和小数点。

### mock_search

文件：`tools/mock_search.py`

输入：

```json
{
  "query": "Agent 是什么"
}
```

输出：

```json
{
  "query": "Agent 是什么",
  "results": [
    "Agent 是能够根据目标自主决策、调用工具并完成任务的系统。"
  ]
}
```

这是本地模拟搜索，不联网。

### read_docs

文件：`tools/read_docs.py`

支持操作：

- `list`
- `read`
- `search`

列出文档：

```json
{
  "action": "list"
}
```

读取文档：

```json
{
  "action": "read",
  "filename": "agent_intro.txt"
}
```

搜索文档：

```json
{
  "action": "search",
  "query": "Agent"
}
```

`read_docs` 只能读取 `data/docs/` 目录下的直接文件，不允许使用 `../` 访问项目外部文件。

### todo

文件：`tools/todo.py`

支持操作：

- `create`
- `get`
- `list`
- `update`

创建任务：

```json
{
  "action": "create",
  "title": "明天阅读论文"
}
```

返回：

```json
{
  "task_id": "todo_001",
  "title": "明天阅读论文",
  "status": "pending"
}
```

## Session / Memory 设计

记忆模块位于 `agent/memory.py`，使用 JSON 文件保存数据。

运行时会自动创建：

```text
data/sessions.json
data/todos.json
data/traces.json
```

session 基本结构：

```json
{
  "session_id": "s1",
  "messages": [
    {
      "role": "user",
      "content": "帮我创建一个任务：明天阅读 SVRG 论文"
    },
    {
      "role": "assistant",
      "content": "已为你创建任务：明天阅读 SVRG 论文。"
    }
  ],
  "state": {
    "last_task_id": "todo_001"
  },
  "created_at": "...",
  "updated_at": "..."
}
```

memory 的召回时机：

- 每轮开始时通过 `session_id` 加载 session
- 构造 LLM messages 时注入 `session.state`
- 最近历史对话会加入 messages
- todo 创建成功后，runtime 更新 `session.state.last_task_id`

## Trace 记录设计

每次工具调用都会写入 `data/traces.json`。

trace item 示例：

```json
{
  "step": 1,
  "tool_name": "todo",
  "arguments": {
    "action": "create",
    "title": "明天阅读 SVRG 论文"
  },
  "result": {
    "task_id": "todo_001",
    "title": "明天阅读 SVRG 论文",
    "status": "pending"
  },
  "error": null
}
```

CLI 中可以使用 `--show-trace` 查看本轮工具调用 trace。

## 测试方式

基础模块测试：

```bash
python test_memory.py
python test_parser.py
python test_tools.py
python test_read_docs.py
```

fake LLM 端到端测试：

```bash
python test_runtime_e2e.py
```

真实 LLM 客户端测试：

```bash
python test_llm_client.py
```

真实 LLM 输出解析测试：

```bash
python test_llm_parser.py
```

真实 LLM AgentRuntime 端到端测试：

```bash
python test_runtime_real_llm.py
```

运行真实 LLM 测试前，需要先配置 `.env`。

## 关于 Agent 框架依赖

本项目没有使用 LangChain、OpenHands 等现成 Agent 框架来完成 Agent 主流程。

自研部分包括：

- Agent 主循环
- LLM 输出解析
- 工具注册与分发
- 工具结果 observation 回填
- session 状态维护
- trace 记录
- 最大步数限制

项目仅使用 `requests` 调用真实 LLM API。

## 已知限制

- 真实 LLM 偶尔可能不输出严格 JSON，导致 parser 解析失败。
- 当前 parser 只做轻量 JSON 提取，不是完整的容错解析系统。
- `mock_search` 是本地模拟搜索，不联网。
- `read_docs` 只读取 `data/docs/` 下的本地文本文件，不接入向量数据库。
- `todo` 使用 JSON 文件持久化，不适合并发写入场景。
- 当前 CLI 是最小交互版本，没有 Web UI。
- 当前没有复杂权限控制或用户隔离。
- calculator 只支持基础四则运算。

## AI Prompt 与问题解决记录

AI 辅助开发过程、关键 prompt 和问题解决记录放在：

```text
PROMPTS.md
```

建议记录内容包括：

- 项目需求拆解
- runtime 主循环设计
- memory / parser / tools / llm_client 实现过程
- fake LLM 和 real LLM 测试过程
- `.env` 加载问题
- LLM JSON 输出约束问题
