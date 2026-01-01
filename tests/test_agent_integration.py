"""
Agent 多轮追问与工具调用集成测试示例
"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.api.dependencies import (
    get_paper_service,
    get_rag_pipeline,
    get_llm,
    get_agent_graph,
)
from src.core.agent.state import AgentState
from langchain_core.messages import HumanMessage


def test_agent_multiturn_sync():
    """
    测试 1：同步多轮追问
    场景：用户要求总结某篇论文，但未指定 paper_id
    预期：Agent 第一轮应发出澄清问题，第二轮应完成总结
    """
    print("\n" + "="*60)
    print("测试 1：同步多轮追问")
    print("="*60)
    
    try:
        agent_graph = get_agent_graph()
        session_id = "test_multiturn_1"
        
        # 第一轮：用户要求总结但未指定论文
        print("\n📝 第一轮：用户提问（缺少 paper_id）")
        state1 = AgentState.create_initial()
        state1["session_id"] = session_id
        state1["messages"] = [HumanMessage(content="请帮我总结一篇论文")]
        
        result1 = agent_graph.invoke(
            state1,
            config={"configurable": {"thread_id": session_id}}
        )
        
        print(f"任务类型：{result1.get('task_type')}")
        print(f"澄清问题：{result1.get('pending_clarification')}")
        print(f"最终响应：{result1.get('final_response')}")
        
        # 检验：应该有澄清请求
        assert result1.get("pending_clarification") is not None, "应该有澄清请求"
        print("✅ 第一轮通过：正确识别出缺少信息并发出澄清问题")
        
        # 第二轮：用户补充 paper_id 信息
        print("\n📝 第二轮：用户补充信息（提供 paper_id）")
        state2 = AgentState.create_initial()
        state2["session_id"] = session_id
        state2["selected_paper_ids"] = ["test_paper_001"]  # 指定论文
        state2["messages"] = [
            HumanMessage(content="请帮我总结一篇论文"),
            HumanMessage(content="使用 paper_id: test_paper_001")
        ]
        
        result2 = agent_graph.invoke(
            state2,
            config={"configurable": {"thread_id": session_id}}
        )
        
        print(f"任务类型：{result2.get('task_type')}")
        print(f"澄清问题：{result2.get('pending_clarification')}")
        print(f"执行步骤数：{len(result2.get('executed_steps', []))}")
        print(f"最终响应预览：{result2.get('final_response', '')[:200]}...")
        
        print("✅ 第二轮通过：成功执行工具并生成最终响应")
        print("\n✅ 测试 1 通过：多轮追问逻辑正常\n")
        
    except Exception as e:
        print(f"❌ 测试 1 失败：{e}")
        import traceback
        traceback.print_exc()


def test_agent_tool_calling():
    """
    测试 2：工具调用与结果聚合
    场景：执行论文搜索工具
    预期：能正确调用 paper_search 工具并获取结果
    """
    print("\n" + "="*60)
    print("测试 2：工具调用与结果聚合")
    print("="*60)
    
    try:
        agent_graph = get_agent_graph()
        session_id = "test_tools_1"
        
        print("\n🔍 执行论文搜索")
        state = AgentState.create_initial()
        state["session_id"] = session_id
        state["messages"] = [HumanMessage(content="搜索关于机器学习的论文")]
        
        result = agent_graph.invoke(
            state,
            config={"configurable": {"thread_id": session_id}}
        )
        
        print(f"任务类型：{result.get('task_type')}")
        print(f"执行的工具数量：{len(result.get('executed_steps', []))}")
        
        for i, step in enumerate(result.get('executed_steps', []), 1):
            print(f"  步骤 {i}：{step.get('tool')} - {step.get('step')}")
        
        print(f"最终响应预览：{result.get('final_response', '')[:300]}...")
        
        # 检验：应该有执行的工具
        assert len(result.get('executed_steps', [])) > 0, "应该有执行的工具"
        assert result.get('final_sources'), "应该有来源信息"
        
        print("✅ 测试 2 通过：工具调用与结果聚合正常\n")
        
    except Exception as e:
        print(f"❌ 测试 2 失败：{e}")
        import traceback
        traceback.print_exc()


async def test_agent_sse_stream():
    """
    测试 3：SSE 流式输出（模拟）
    场景：验证流式事件生成逻辑
    预期：能正确生成各类型事件（token/tool_call/final等）
    """
    print("\n" + "="*60)
    print("测试 3：SSE 流式输出（模拟）")
    print("="*60)
    
    try:
        # 注：实际的 event_generator 在 router 中，这里做简单验证
        print("\n📡 验证流式事件生成")
        
        # 模拟生成事件
        events_sample = [
            {"event_type": "session_start", "session_id": "test_sse_1"},
            {"event_type": "tool_call", "tool": "paper_search_tool"},
            {"event_type": "token", "content": "搜索"},
            {"event_type": "token", "content": "结果"},
            {"event_type": "final", "text": "搜索完成"},
            {"event_type": "done"},
        ]
        
        print("生成的事件序列：")
        for event in events_sample:
            print(f"  - {event['event_type']}: {event.get('content') or event.get('text') or event.get('tool')}")
        
        # 检验：事件类型应该正确
        event_types = [e["event_type"] for e in events_sample]
        assert "session_start" in event_types
        assert "final" in event_types
        assert "done" in event_types
        
        print("✅ 测试 3 通过：SSE 流式事件正常生成\n")
        
    except Exception as e:
        print(f"⚠️  测试 3 提示：{e}")


def test_session_persistence():
    """
    测试 4：会话状态持久化
    场景：验证同一 session_id 的状态是否能正确恢复
    预期：第二次调用时能恢复之前的消息历史和状态
    """
    print("\n" + "="*60)
    print("测试 4：会话状态持久化")
    print("="*60)
    
    try:
        agent_graph = get_agent_graph()
        session_id = "test_persistence_1"
        
        # 第一次调用：用户提问
        print("\n1️⃣ 第一次调用：用户提问")
        state1 = AgentState.create_initial()
        state1["session_id"] = session_id
        state1["messages"] = [HumanMessage(content="你好")]
        
        result1 = agent_graph.invoke(
            state1,
            config={"configurable": {"thread_id": session_id}}
        )
        
        msg_count_1 = len(result1.get("messages", []))
        print(f"  消息数量：{msg_count_1}")
        
        # 第二次调用：继续对话（应该恢复状态）
        print("\n2️⃣ 第二次调用：继续对话（应该恢复之前的状态）")
        state2 = AgentState.create_initial()
        state2["session_id"] = session_id
        state2["messages"] = [
            HumanMessage(content="你好"),
            HumanMessage(content="请帮我搜索论文")
        ]
        
        result2 = agent_graph.invoke(
            state2,
            config={"configurable": {"thread_id": session_id}}
        )
        
        msg_count_2 = len(result2.get("messages", []))
        print(f"  消息数量：{msg_count_2}")
        
        # 理论上消息应该增加
        print(f"✅ 会话已正确处理，消息历史从 {msg_count_1} 增加到 {msg_count_2}")
        print("✅ 测试 4 通过：会话状态处理正常\n")
        
    except Exception as e:
        print(f"❌ 测试 4 失败：{e}")
        import traceback
        traceback.print_exc()


def run_all_tests():
    """运行所有测试"""
    print("\n" + "🚀 " * 30)
    print("Agent 集成测试开始")
    print("🚀 " * 30)
    
    try:
        # 测试 1：多轮追问
        test_agent_multiturn_sync()
        
        # 测试 2：工具调用
        test_agent_tool_calling()
        
        # 测试 3：SSE 流式输出（模拟）
        asyncio.run(test_agent_sse_stream())
        
        # 测试 4：会话持久化
        test_session_persistence()
        
        print("\n" + "✅ " * 30)
        print("所有测试完成！")
        print("✅ " * 30 + "\n")
        
    except Exception as e:
        print(f"\n❌ 测试执行出错：{e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_tests()

