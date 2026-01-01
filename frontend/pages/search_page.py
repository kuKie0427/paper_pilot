"""
语义检索页面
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
    """显示检索页面"""
    st.title("🔍 语义检索")
    
    # 检索配置
    col1, col2 = st.columns([3, 1])
    
    with col1:
        query = st.text_input(
            "搜索查询",
            placeholder="输入关键词或问题",
        )
    
    with col2:
        k = st.number_input("返回数量", min_value=1, max_value=50, value=10)
    
    retrieval_mode = st.selectbox(
        "检索模式",
        ["hybrid", "keyword_only", "vector_only"],
        help="hybrid: 混合检索, keyword_only: 仅关键词, vector_only: 仅向量"
    )
    
    if st.button("搜索", type="primary"):
        if query:
            with st.spinner("正在搜索..."):
                try:
                    payload = {
                        "query": query,
                        "k": k,
                        "retrieval_mode": retrieval_mode,
                    }
                    
                    response = requests.post(
                        f"{API_BASE_URL}/api/search/semantic",
                        json=payload,
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        results = result.get("results", [])
                        
                        st.subheader(f"找到 {result.get('total', 0)} 篇相关论文")
                        
                        if results:
                            for i, paper in enumerate(results, 1):
                                with st.container():
                                    st.markdown(f"### {i}. {paper.get('title', '未知标题')}")
                                    
                                    col1, col2 = st.columns([3, 1])
                                    with col1:
                                        st.write(f"**作者:** {', '.join(paper.get('authors', []))}")
                                        st.write(f"**论文ID:** {paper.get('paper_id')}")
                                    with col2:
                                        score = paper.get('relevance_score', 0.0)
                                        st.metric("相关性", f"{score:.3f}")
                                    
                                    if paper.get('content_preview'):
                                        with st.expander("内容预览"):
                                            st.write(paper.get('content_preview'))
                                    
                                    st.divider()
                        else:
                            st.info("没有找到相关论文")
                    else:
                        st.error(f"搜索失败: {response.text}")
                except Exception as e:
                    st.error(f"搜索失败: {str(e)}")
        else:
            st.warning("请输入搜索查询")

