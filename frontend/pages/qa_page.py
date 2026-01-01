"""
智能问答页面
"""

import streamlit as st
import sys
import os
from pathlib import Path
import requests

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# 获取 API 基础 URL，优先使用环境变量，然后是 secrets，最后是默认值
try:
    API_BASE_URL = st.secrets.get("API_BASE_URL", os.getenv("API_BASE_URL", "http://localhost:8000"))
except:
    API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def show():
    """显示问答页面"""
    st.title("💬 智能问答")
    
    # 初始化会话状态
    if "qa_history" not in st.session_state:
        st.session_state.qa_history = []
    
    # 论文选择
    st.sidebar.header("选择论文")
    
    # 获取论文列表
    paper_options = ["全部论文"]
    try:
        response = requests.get(f"{API_BASE_URL}/api/papers/")
        if response.status_code == 200:
            data = response.json()
            papers = data.get("papers", [])
            paper_options.extend([f"{p.get('paper_id')} - {p.get('title', '')[:50]}" for p in papers])
    except:
        pass
    
    selected_papers = st.sidebar.multiselect(
        "选择要查询的论文",
        options=paper_options,
        default=["全部论文"],
    )
    
    # 提取论文ID
    paper_ids = None
    if selected_papers and "全部论文" not in selected_papers:
        paper_ids = [p.split(" - ")[0] for p in selected_papers]
    
    # 检索模式选择
    retrieval_mode = st.sidebar.selectbox(
        "检索模式",
        ["hybrid", "keyword_only", "vector_only"],
        help="hybrid: 混合检索, keyword_only: 仅关键词, vector_only: 仅向量"
    )
    
    k = st.sidebar.slider("检索文档数量", 1, 20, 5)
    
    # 问题输入
    st.header("提问")
    question = st.text_area(
        "输入你的问题",
        placeholder="例如：这篇论文的主要贡献是什么？",
        height=100,
    )
    
    col1, col2 = st.columns([1, 4])
    with col1:
        ask_button = st.button("提问", type="primary", use_container_width=True)
    with col2:
        clear_button = st.button("清空历史", use_container_width=True)
    
    if clear_button:
        st.session_state.qa_history = []
        st.rerun()
    
    if ask_button and question:
        with st.spinner("正在思考..."):
            try:
                payload = {
                    "question": question,
                    "paper_ids": paper_ids,
                    "retrieval_mode": retrieval_mode,
                    "k": k,
                }
                
                response = requests.post(
                    f"{API_BASE_URL}/api/qa/ask",
                    json=payload,
                )
                
                if response.status_code == 200:
                    result = response.json()
                    
                    # 添加到历史
                    st.session_state.qa_history.append({
                        "question": question,
                        "answer": result.get("answer"),
                        "sources": result.get("sources", []),
                    })
                    
                    # 显示答案
                    st.subheader("答案")
                    st.write(result.get("answer", ""))
                    
                    # 显示来源
                    if result.get("sources"):
                        st.subheader("来源")
                        for i, source in enumerate(result.get("sources", []), 1):
                            with st.expander(f"来源 {i}: {source.get('title', '未知')}"):
                                st.write(f"**论文ID:** {source.get('paper_id')}")
                                st.write(f"**类型:** {source.get('chunk_type')}")
                                st.write(f"**内容预览:**")
                                st.write(source.get('content_preview', ''))
                else:
                    st.error(f"提问失败: {response.text}")
            except Exception as e:
                st.error(f"提问失败: {str(e)}")
    
    # 显示历史
    if st.session_state.qa_history:
        st.divider()
        st.header("问答历史")
        
        for i, item in enumerate(reversed(st.session_state.qa_history), 1):
            with st.expander(f"Q{i}: {item['question']}"):
                st.write("**答案:**")
                st.write(item['answer'])
                
                if item.get('sources'):
                    st.write("**来源:**")
                    for j, source in enumerate(item['sources'], 1):
                        st.write(f"{j}. {source.get('title', '未知')}")

