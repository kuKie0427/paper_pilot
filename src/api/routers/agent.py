"""
Agent API 路由
提供多轮追问的 Agent 接口（同步 + SSE 流式）
"""
import uuid
from typing import Optional, AsyncGenerator
from fastapi import APIRouter, Depends, HTTPException
from langchain_core.messages import HumanMessage
import json
import asyncio

from ..schemas import (
    AgentChatRequest,
    AgentChatResponse,
    AgentStreamEvent,
    AgentSourceInfo,
)
from ..dependencies import get_agent_graph, get_paper_service, get_rag_pipeline, get_llm
from ...core.agent.state import AgentState

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/chat", response_model=AgentChatResponse)
async def agent_chat(
    request: AgentChatRequest,
    agent_graph = Depends(get_agent_graph),
):
    """
    Agent 同步聊天接口
    
    Args:
        request: 聊天请求
        agent_graph: LangGraph 编排图
    
    Returns:
        聊天响应（最终答案或澄清问题）
    """
    try:
        # 生成或使用提供的 session_id
        session_id = request.session_id or str(uuid.uuid4())
        
        # 创建初始状态或恢复现有状态
        initial_state = AgentState.create_initial()
        initial_state["session_id"] = session_id
        initial_state["messages"] = [HumanMessage(content=request.message)]
        
        # 执行 Agent 图
        # 注：这里使用 invoke（同步），LangGraph 会自动保存 checkpointer 状态
        result = agent_graph.invoke(
            initial_state,
            config={"configurable": {"thread_id": session_id}}
        )
        
        # 检查是否有澄清需求
        if result.get("pending_clarification"):
            clarif = result["pending_clarification"]
            return AgentChatResponse(
                session_id=session_id,
                response_type="clarify",
                text=clarif.get("question", "请补充信息"),
            )
        
        # 返回最终结果
        sources = [
            AgentSourceInfo(**src) if isinstance(src, dict) else AgentSourceInfo(
                paper_id=src.paper_id,
                page=src.page,
                chunk_index=src.chunk_index,
                score=src.score,
                source_type=src.source_type,
            )
            for src in result.get("final_sources", [])
        ]
        
        return AgentChatResponse(
            session_id=session_id,
            response_type="final",
            text=result.get("final_response", "处理完成"),
            sources=sources,
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def agent_stream(
    request: AgentChatRequest,
    agent_graph = Depends(get_agent_graph),
):
    """
    Agent SSE 流式聊天接口
    
    实时流式输出 token、工具调用事件、最终结果等
    
    Args:
        request: 聊天请求
        agent_graph: LangGraph 编排图
    
    Returns:
        SSE 事件流
    """
    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            session_id = request.session_id or str(uuid.uuid4())
            
            # 首先返回 session_id
            yield f"data: {json.dumps({'event_type': 'session_start', 'session_id': session_id})}\n\n"
            
            # 创建初始状态
            initial_state = AgentState.create_initial()
            initial_state["session_id"] = session_id
            initial_state["messages"] = [HumanMessage(content=request.message)]
            
            # 执行 Agent 图并流式返回
            # 注：LangGraph 可以返回中间步骤
            for event in agent_graph.stream(
                initial_state,
                config={"configurable": {"thread_id": session_id}}
            ):
                # event 通常是 (node_name, node_result) 的元组
                if isinstance(event, dict):
                    node_result = event
                    
                    # 检查是否有中间步骤信息
                    if node_result.get("executed_steps"):
                        for step in node_result.get("executed_steps", []):
                            yield f"data: {json.dumps({'event_type': 'tool_call', 'tool': step.get('tool'), 'description': step.get('step')})}\n\n"
                    
                    # 流式返回文本（模拟流式输出）
                    if node_result.get("final_response"):
                        text = node_result["final_response"]
                        for chunk in text.split():
                            yield f"data: {json.dumps({'event_type': 'token', 'content': chunk})}\n\n"
                            await asyncio.sleep(0.01)  # 模拟延迟
            
            # 再执行一次同步调用取最终结果
            final_result = agent_graph.invoke(
                initial_state,
                config={"configurable": {"thread_id": session_id}}
            )
            
            # 返回最终响应
            response_type = "clarify" if final_result.get("pending_clarification") else "final"
            response_text = (
                final_result["pending_clarification"].get("question")
                if response_type == "clarify"
                else final_result.get("final_response", "")
            )
            
            sources = [src if isinstance(src, dict) else src.__dict__ for src in final_result.get("final_sources", [])]
            
            yield f"data: {json.dumps({'event_type': response_type, 'text': response_text, 'sources': sources})}\n\n"
            
            # 发送结束信号
            yield f"data: {json.dumps({'event_type': 'done'})}\n\n"
        
        except Exception as e:
            yield f"data: {json.dumps({'event_type': 'error', 'error': str(e)})}\n\n"
    
    return event_generator()

