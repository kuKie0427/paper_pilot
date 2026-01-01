"""
Streamlit 主应用
"""

import streamlit as st
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 页面配置
st.set_page_config(
    page_title="Paper-Pilot",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 侧边栏导航
st.sidebar.title("📚 Paper-Pilot")
st.sidebar.markdown("智能论文阅读助手")

page = st.sidebar.selectbox(
    "选择页面",
    ["论文管理", "智能问答", "语义检索"],
)

# 根据选择显示对应页面
if page == "论文管理":
    from frontend.pages import papers_page
    papers_page.show()
elif page == "智能问答":
    from frontend.pages import qa_page
    qa_page.show()
elif page == "语义检索":
    from frontend.pages import search_page
    search_page.show()

