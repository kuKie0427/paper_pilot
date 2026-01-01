"""
LangGraph 编排图定义
负责意图路由、澄清、计划、执行、最终化等节点
"""
from typing import Dict, Any, List, Optional
import json
import uuid
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .state import AgentState, TaskType, ClarificationReason, ClarificationRequest, PlanStep
from .tools import create_agent_tools


class AgentGraphBuilder:
    """LangGraph 编排图构建器"""
    
    def __init__(self, llm: Any, paper_service: Any, rag_pipeline: Any):
        """
        初始化图构建器
        
        Args:
            llm: ChatOpenAI 实例
            paper_service: PaperService 实例
            rag_pipeline: RAGPipeline 实例
        """
        self.llm = llm
        self.paper_service = paper_service
        self.rag_pipeline = rag_pipeline
        self.tools = create_agent_tools(paper_service, rag_pipeline, llm)
        self.checkpointer = MemorySaver()
    
    def build(self) -> Any:
        """构建并返回 LangGraph 编排图"""
        
        workflow = StateGraph(dict)
        
        # 定义节点
        workflow.add_node("route_intent", self.route_intent)
        workflow.add_node("clarify", self.clarify)
        workflow.add_node("plan", self.plan)
        workflow.add_node("act", self.act)
        workflow.add_node("finalize", self.finalize)
        
        # 定义边（条件分支）
        workflow.set_entry_point("route_intent")
        
        # route_intent -> clarify（总是先检查是否需要澄清）
        workflow.add_edge("route_intent", "clarify")
        
        # clarify 的分支：需要澄清则返回到用户，否则继续计划
        workflow.add_conditional_edges(
            "clarify",
            lambda state: "END_CLARIFY" if state.get("pending_clarification") else "plan",
            {
                "END_CLARIFY": END,
                "plan": "plan",
            }
        )
        
        # plan -> act
        workflow.add_edge("plan", "act")
        
        # act 可能循环（如果还有计划中的步骤）或继续 finalize
        workflow.add_conditional_edges(
            "act",
            lambda state: "act" if len(state.get("plan", [])) > len(state.get("executed_steps", [])) else "finalize",
            {
                "act": "act",
                "finalize": "finalize",
            }
        )
        
        # finalize -> END
        workflow.add_edge("finalize", END)
        
        graph = workflow.compile(checkpointer=self.checkpointer)
        return graph
    
    def route_intent(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        节点 1：意图路由
        根据最后一条用户消息识别任务类型
        """
        messages = state.get("messages", [])
        if not messages:
            state["task_type"] = TaskType.MIXED
            return state
        
        # 取最后一条用户消息（假设消息交替，最新的是用户消息）
        last_user_message = None
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                last_user_message = msg.content
                break
        
        if not last_user_message:
            state["task_type"] = TaskType.MIXED
            return state
        
        # 使用 LLM 识别意图
        intent_prompt = f"""根据以下用户消息，识别任务类型。
可选类型：search（论文搜索）、summarize（论文总结）、rag_qa（知识库问答）、mixed（混合）。
只返回一个单词作为答案。

用户消息：{last_user_message}

任务类型："""
        
        result = self.llm.invoke([HumanMessage(content=intent_prompt)])
        task_text = result.content.strip().lower()
        
        try:
            state["task_type"] = TaskType(task_text)
        except ValueError:
            state["task_type"] = TaskType.MIXED
        
        return state
    
    def clarify(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        节点 2：澄清
        检查是否缺少关键信息；缺则生成澄清问题
        """
        task_type = state.get("task_type", TaskType.MIXED)
        messages = state.get("messages", [])
        selected_papers = state.get("selected_paper_ids", [])
        
        # 根据任务类型检查必需信息
        if task_type == TaskType.SUMMARIZE:
            if not selected_papers:
                state["pending_clarification"] = {
                    "reason": "missing_paper_ids",
                    "question": "你想总结哪一篇或哪几篇论文？请提供论文 ID 或描述。"
                }
                return state
        
        elif task_type == TaskType.RAG_QA:
            # RAG 问答通常问题已在消息中，但可检查是否选了特定论文
            pass
        
        elif task_type == TaskType.SEARCH:
            # 搜索通常需要在消息中体现，这里可以在 plan 阶段再检查
            pass
        
        # 如无待澄清，则清空该字段
        state["pending_clarification"] = None
        return state
    
    def plan(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        节点 3：计划
        根据意图生成执行计划（工具调用序列）
        """
        task_type = state.get("task_type", TaskType.MIXED)
        messages = state.get("messages", [])
        selected_papers = state.get("selected_paper_ids", [])
        
        plan_steps = []
        
        if task_type == TaskType.SEARCH:
            # 提取查询文本
            last_msg = None
            for msg in reversed(messages):
                if isinstance(msg, HumanMessage):
                    last_msg = msg.content
                    break
            
            if last_msg:
                plan_steps.append(PlanStep(
                    tool_name="paper_search_tool",
                    args={"query": last_msg, "k": 10, "mode": "hybrid"},
                    description="搜索相关论文"
                ))
        
        elif task_type == TaskType.SUMMARIZE:
            # 对每篇选中的论文生成总结
            for paper_id in selected_papers:
                plan_steps.append(PlanStep(
                    tool_name="paper_summarize_tool",
                    args={"paper_id": paper_id, "style": "structured", "length": "medium"},
                    description=f"总结论文 {paper_id}"
                ))
        
        elif task_type == TaskType.RAG_QA:
            # 调用知识库问答
            last_msg = None
            for msg in reversed(messages):
                if isinstance(msg, HumanMessage):
                    last_msg = msg.content
                    break
            
            if last_msg:
                plan_steps.append(PlanStep(
                    tool_name="kb_rag_answer_tool",
                    args={
                        "question": last_msg,
                        "paper_ids": selected_papers if selected_papers else None,
                        "k": 5
                    },
                    description="使用知识库回答问题"
                ))
        
        state["plan"] = plan_steps
        state["executed_steps"] = []
        return state
    
    def act(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        节点 4：执行
        按计划调用工具
        """
        plan = state.get("plan", [])
        executed = state.get("executed_steps", [])
        
        if len(executed) >= len(plan):
            return state  # 所有步骤已执行
        
        # 执行下一步
        step = plan[len(executed)]
        tool_name = step.tool_name
        args = step.args
        
        # 找到对应的工具并执行
        for tool in self.tools:
            if tool.name == tool_name:
                try:
                    result = tool.invoke(args)
                    executed.append({
                        "step": step.description,
                        "tool": tool_name,
                        "result": result
                    })
                except Exception as e:
                    executed.append({
                        "step": step.description,
                        "tool": tool_name,
                        "error": str(e)
                    })
                break
        
        state["executed_steps"] = executed
        return state
    
    def finalize(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        节点 5：最终化
        整合所有工具结果为最终回复文本
        """
        executed_steps = state.get("executed_steps", [])
        messages = state.get("messages", [])
        
        # 根据结果生成最终回复
        final_response = self._synthesize_response(executed_steps)
        final_sources = self._extract_sources(executed_steps)
        
        state["final_response"] = final_response
        state["final_sources"] = final_sources
        
        # 将 AI 回复添加到消息历史
        messages.append(AIMessage(content=final_response))
        state["messages"] = messages
        
        return state
    
    def _synthesize_response(self, executed_steps: List[Dict]) -> str:
        """根据工具执行结果合成最终回复"""
        if not executed_steps:
            return "未能执行任何操作。"
        
        responses = []
        for step in executed_steps:
            step_desc = step.get("step", "")
            result = step.get("result")
            error = step.get("error")
            
            if error:
                responses.append(f"❌ {step_desc}：{error}")
            elif result:
                # 根据工具类型提取重要信息
                if isinstance(result, dict) and result.get("success"):
                    data = result.get("data", {})
                    
                    # paper_search 结果
                    if isinstance(data, dict) and "papers" in data:
                        papers = data["papers"]
                        responses.append(f"✅ {step_desc}\n搜索到 {len(papers)} 篇论文：")
                        for p in papers[:5]:  # 显示前 5 篇
                            responses.append(f"- {p['title']} (相关度: {p['relevance_score']:.2f})")
                    
                    # kb_rag_answer 结果
                    elif "answer" in data:
                        responses.append(f"✅ {step_desc}\n{data['answer']}")
                    
                    # paper_summarize 结果
                    elif "summary" in data:
                        responses.append(f"✅ {step_desc}\n{data['summary']}")
                    
                    else:
                        responses.append(f"✅ {step_desc}\n{json.dumps(data, ensure_ascii=False, indent=2)}")
        
        return "\n\n".join(responses)
    
    def _extract_sources(self, executed_steps: List[Dict]) -> List[Dict]:
        """从工具结果中提取来源信息"""
        sources = []
        for step in executed_steps:
            result = step.get("result")
            if isinstance(result, dict) and result.get("sources"):
                for src in result["sources"]:
                    if isinstance(src, dict):
                        sources.append(src)
        return sources


def create_agent_graph(llm: Any, paper_service: Any, rag_pipeline: Any) -> Any:
    """
    工厂函数：创建 Agent 编排图
    
    Args:
        llm: ChatOpenAI 实例
        paper_service: PaperService 实例
        rag_pipeline: RAGPipeline 实例
    
    Returns:
        编译后的 LangGraph 图
    """
    builder = AgentGraphBuilder(llm, paper_service, rag_pipeline)
    return builder.build()

