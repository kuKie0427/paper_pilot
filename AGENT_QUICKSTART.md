# LangGraph Agent 快速参考

## 📁 新增/修改文件清单

### 新建文件
```
src/core/agent/
├── __init__.py              # 模块导出
├── state.py                 # Agent 状态、工具结果、任务类型定义
├── tools.py                 # 4 个 LangChain Tools 的封装
└── graph.py                 # LangGraph 编排图（5 层节点）

src/api/routers/
└── agent.py                 # /api/agent/chat 和 /api/agent/stream 端点

tests/
└── test_agent_integration.py  # 集成测试脚本
```

### 修改文件
```
src/api/main.py
  - 导入 agent router
  - 注册 agent router

src/api/schemas.py
  - 增加 Agent 相关 schema（AgentChatRequest/Response 等）

src/api/dependencies.py
  - 增加 get_llm()：创建 ChatOpenAI 实例
  - 增加 get_agent_graph()：创建 Agent 编排图
  - 更新 clear_all_caches()
```

## 🚀 快速开始

### 1. 配置环境变量
```bash
export OPENAI_API_KEY="sk-..."
export OPENAI_MODEL="gpt-4"
export OPENAI_TEMPERATURE="0.7"
```

### 2. 启动服务
```bash
cd paper-pilot
python main.py --reload
```

### 3. 测试 Agent
```bash
# 同步聊天
curl -X POST http://localhost:8000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "搜索关于深度学习的论文"}'

# SSE 流式
curl -X POST http://localhost:8000/api/agent/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "请总结一篇论文"}' \
  --stream
```

### 4. 运行测试
```bash
cd paper-pilot
python -m pytest tests/test_agent_integration.py -v
# 或
python tests/test_agent_integration.py
```

## 🔧 Agent 工作流速览

```
用户提问
  ↓
[route_intent] → 识别任务类型
  ↓
[clarify] → 需要澄清？
  ├─ 是 → 返回澄清问题，等待下一轮
  └─ 否 → 继续
       ↓
    [plan] → 生成工具调用计划
       ↓
    [act] → 循环执行工具
       ↓
    [finalize] → 生成最终响应
       ↓
返回结果 + 来源
```

## 🛠️ 添加新工具

在 `src/core/agent/tools.py` 中：

```python
@tool
def my_custom_tool(param1: str, param2: int) -> Dict[str, Any]:
    """工具文档"""
    try:
        # 实现逻辑
        result = ...
        return ToolResult(
            success=True,
            data=result,
            sources=[SourceInfo(paper_id="xxx", source_type="my_tool")]
        ).to_dict()
    except Exception as e:
        return ToolResult(success=False, error=str(e)).to_dict()
```

然后在 `AgentToolsFactory.get_tools()` 中添加：
```python
def get_tools(self) -> List:
    return [
        self.paper_search_tool,
        # ...
        self.my_custom_tool,  # ← 新工具
    ]
```

## 📊 API 接口速参

### `/api/agent/chat` 同步聊天
**请求**：
```json
{
  "session_id": "optional-uuid",
  "message": "用户消息"
}
```

**响应**（澄清）：
```json
{
  "session_id": "uuid",
  "response_type": "clarify",
  "text": "澄清问题内容",
  "sources": []
}
```

**响应**（最终）：
```json
{
  "session_id": "uuid",
  "response_type": "final",
  "text": "最终答案",
  "sources": [
    {
      "paper_id": "xxx",
      "page": 1,
      "chunk_index": 0,
      "score": 0.95,
      "source_type": "paper_search"
    }
  ]
}
```

### `/api/agent/stream` SSE 流式
同请求格式，响应为 SSE 事件流：
```
data: {"event_type": "session_start", "session_id": "xxx"}
data: {"event_type": "tool_call", "tool": "paper_search_tool"}
data: {"event_type": "token", "content": "搜索"}
...
data: {"event_type": "final", "text": "..."}
data: {"event_type": "done"}
```

## 🔍 调试技巧

1. **查看完整的状态**：
   ```python
   result = agent_graph.invoke(state, config={...})
   print(json.dumps(result, indent=2, default=str))
   ```

2. **跟踪工具调用**：
   查看 `result['executed_steps']` 中的工具执行记录

3. **检查澄清触发**：
   ```python
   if result.get('pending_clarification'):
       print("触发澄清：", result['pending_clarification'])
   ```

4. **验证 session 恢复**：
   相同 session_id 的两次调用应该恢复消息历史

## 📚 相关文档

- `AGENT_IMPLEMENTATION.md`：详细实现说明
- `src/core/agent/`：源代码注释
- `tests/test_agent_integration.py`：测试用例

## ⚡ 性能提示

- Agent 图使用内存 Checkpointer（MVP 适用）
- 生产环境可替换为 Redis/PostgreSQL Checkpointer
- 工具结果缓存可减少重复调用（TODO）
- SSE 流式更新频率可在 `agent.py` 中调整

## 🎓 学习资源

- [LangGraph 官方文档](https://langchain-ai.github.io/langgraph/)
- [LangChain Tools](https://python.langchain.com/docs/modules/tools/)
- Paper-Pilot 现有代码：`PaperService`、`RAGPipeline`、检索器等

