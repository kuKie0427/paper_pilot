# LangGraph Agent MVP 实现总结

## ✅ 完成内容

本实现将 Paper-Pilot 从"固定流程的 QA/Search API"升级为**可多轮追问的智能 Agent 系统**，使用 LangGraph + LangChain。

### 1. Agent 核心模块 (`src/core/agent/`)

#### `state.py` - 状态定义
- **TaskType**：任务类型枚举（search/summarize/rag_qa/mixed）
- **ToolResult**：工具执行结果统一格式（包含 success/data/sources/error）
- **AgentState**：Agent 状态管理（messages/task_type/selected_papers/pending_clarification/plan/executed_steps/final_response）

#### `tools.py` - 工具封装
4 个首版 LangChain Tools（复用现有服务）：
- **paper_search_tool**：论文级相关性搜索（调用 `PaperService.search_papers_with_scores`）
- **paper_get_tool**：获取论文详情元数据
- **kb_rag_answer_tool**：知识库问答（调用 `RAGPipeline`）
- **paper_summarize_tool**：论文总结（调用 LLM 生成结构化总结）

所有工具输出都包含 `sources` 追溯信息。

#### `graph.py` - LangGraph 编排图
**5 层节点架构**（多轮追问支持）：
1. **route_intent**：识别意图（使用 LLM 分类）
2. **clarify**：检查是否需要澄清关键信息
   - 缺少论文 ID → 发出澄清问题并中断
   - 有足够信息 → 继续计划
3. **plan**：根据意图生成工具调用计划
4. **act**：按计划执行工具（支持循环多步）
5. **finalize**：整合结果生成最终回复文本

**会话持久化**：使用 LangGraph 的内存 Checkpointer，支持按 session_id 恢复状态。

### 2. API 层

#### `src/api/routers/agent.py` - Agent API 路由
两个端点：
- **`POST /api/agent/chat`**：同步聊天接口，直接返回最终/澄清响应
- **`POST /api/agent/stream`**：SSE 流式输出接口，实时输出 token/工具调用事件

#### `src/api/schemas.py` - Agent 数据模型
- `AgentChatRequest`：{session_id?, message}
- `AgentChatResponse`：{session_id, response_type(final|clarify), text, sources[]}
- `AgentStreamEvent`：SSE 事件类型

### 3. 依赖注入

#### `src/api/dependencies.py` - 新增函数
- **`get_llm()`**：创建 ChatOpenAI 实例（读取环境变量 `OPENAI_API_KEY`/`OPENAI_MODEL`）
- **`get_agent_graph()`**：创建并缓存 Agent 编排图（单例）

### 4. 测试

#### `tests/test_agent_integration.py` - 集成测试脚本
验证关键场景：
- ✅ **多轮追问**：第一轮发出澄清问题，第二轮补充信息后完成任务
- ✅ **工具调用**：正确调用各工具并聚合结果
- ✅ **SSE 流式**：事件生成逻辑验证
- ✅ **会话持久化**：同一 session_id 状态恢复

## 🏗️ 架构亮点

```
用户请求
  ↓
┌─────────────────────────┐
│ Agent Chat API          │  ← `/api/agent/chat` 或 `/api/agent/stream`
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ LangGraph Orchestrator  │  ← 5 层节点编排
├─────────────────────────┤
│ route_intent            │  ① 识别任务
│ clarify                 │  ② 检查信息完整性 → 多轮追问点
│ plan                    │  ③ 生成执行计划
│ act                     │  ④ 循环执行工具
│ finalize                │  ⑤ 生成最终回复
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ LangChain Tools         │
├─────────────────────────┤
│ paper_search_tool       │
│ paper_get_tool          │
│ kb_rag_answer_tool      │
│ paper_summarize_tool    │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ Services & Storage      │
├─────────────────────────┤
│ PaperService            │
│ RAGPipeline             │
│ VectorDB + Django ORM   │
└─────────────────────────┘
```

## 📋 使用示例

### 同步调用
```bash
curl -X POST http://localhost:8000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "请帮我总结一篇论文"
  }'
```

**第一轮响应（澄清）**：
```json
{
  "session_id": "uuid-xxx",
  "response_type": "clarify",
  "text": "你想总结哪一篇或哪几篇论文？请提供论文 ID 或描述。",
  "sources": []
}
```

**第二轮请求**（用同一 session_id）：
```bash
curl -X POST http://localhost:8000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "uuid-xxx",
    "message": "paper_id 是 test_paper_001"
  }'
```

**第二轮响应（最终）**：
```json
{
  "session_id": "uuid-xxx",
  "response_type": "final",
  "text": "✅ 总结论文 test_paper_001\n[总结内容]",
  "sources": [{"paper_id": "test_paper_001", "source_type": "paper_summarize"}]
}
```

### SSE 流式调用
```bash
curl -X POST http://localhost:8000/api/agent/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "搜索关于机器学习的论文"}'
```

实时接收事件流：
```
data: {"event_type": "session_start", "session_id": "xxx"}
data: {"event_type": "tool_call", "tool": "paper_search_tool"}
data: {"event_type": "token", "content": "搜索"}
data: {"event_type": "token", "content": "到"}
...
data: {"event_type": "final", "text": "搜索结果..."}
data: {"event_type": "done"}
```

## 🔄 多轮追问工作流

1. **用户** → API：提交不完整的请求（如"总结论文"但无 paper_id）
2. **Agent** → **route_intent** 节点：识别为 `SUMMARIZE` 任务
3. **Agent** → **clarify** 节点：检测缺少 `selected_paper_ids`，设置 `pending_clarification`
4. **API** → **用户**：返回 `response_type=clarify` + 问题文本
5. **用户** → **API**：同一 session_id 补充信息（"使用 paper_id XXX"）
6. **Agent** → **clarify** 节点：检测信息已完整，继续
7. **Agent** → **plan** 节点：生成工具调用计划
8. **Agent** → **act** 节点：执行 `paper_summarize_tool`
9. **Agent** → **finalize** 节点：整合结果文本
10. **API** → **用户**：返回 `response_type=final` + 总结内容

## 🎯 设计原则

✅ **高内聚低耦合**
- Agent 仅依赖工具接口，不直接接触 DB/向量库
- 现有 `PaperService`/`RAGPipeline` 完全复用

✅ **多轮交互**
- `pending_clarification` 机制实现追问
- 会话状态通过 Checkpointer 自动持久化

✅ **可扩展性**
- 新工具只需添加到 `tools.py` 再注册
- 新任务类型在 `route_intent` 中添加路由逻辑

✅ **可观测性**
- 所有结果都包含 sources 追溯
- SSE 事件可用于 UI 实时反馈

## 🚀 后续演进方向

1. **报告落库**：将生成的报告/总结保存到数据库（便于下载/版本化）
2. **工具预算**：限制最大工具调用次数、token 消耗等
3. **权限控制**：按用户/组织限制可调用的工具
4. **更强的澄清**：LLM 生成多选选项而非开放问题
5. **工具结果缓存**：减少重复检索
6. **生产级持久化**：将 Checkpointer 替换为 Redis/DB

## 📝 环境变量配置

```bash
# .env 或容器环境变量
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4          # 或 gpt-3.5-turbo
OPENAI_TEMPERATURE=0.7
```

## ✨ 总结

通过本实现，Paper-Pilot 已从单一能力接口升级为**可自主规划、多轮对话、工具调用的智能 Agent**，同时保持与现有模块的兼容性。MVP 版本已支持核心场景（论文搜索、总结、QA），后续可在此基础上迭代更复杂的任务编排。

