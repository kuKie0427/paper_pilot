"""
论文管理页面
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
    """显示论文管理页面"""
    st.title("📄 论文管理")
    
    tab1, tab2, tab3 = st.tabs(["上传论文", "论文列表", "论文详情"])
    
    with tab1:
        st.header("上传 PDF 论文")
        
        # 文件上传（支持批量）
        uploaded_files = st.file_uploader(
            "选择 PDF 文件",
            type=["pdf"],
            help="支持选择多个 PDF 格式的学术论文进行批量上传",
            accept_multiple_files=True
        )

        if uploaded_files:
            st.info(f"已选择 {len(uploaded_files)} 个文件")

            # 显示选择的文件列表
            with st.expander("查看选择的文件"):
                for i, file in enumerate(uploaded_files, 1):
                    st.write(f"{i}. {file.name} ({file.size} bytes)")

            if st.button("批量上传并解析", type="primary"):
                with st.spinner("正在批量上传和解析论文..."):
                    try:
                        # 准备批量上传的文件数据
                        files_data = []
                        for file in uploaded_files:
                            files_data.append(
                                ("files", (file.name, file.getvalue(), "application/pdf"))
                            )

                        # 发送批量上传请求
                        response = requests.post(
                            f"{API_BASE_URL}/api/papers/upload-files",
                            files=files_data,
                        )

                        if response.status_code == 200:
                            batch_result = response.json()

                            # 显示总体统计
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("总文件数", batch_result["total_count"])
                            with col2:
                                st.metric("成功", batch_result["success_count"])
                            with col3:
                                st.metric("失败", batch_result["failure_count"])

                            # 显示详细结果
                            st.subheader("处理结果详情")

                            # 成功的结果
                            if batch_result["success_count"] > 0:
                                st.success(f"✅ {batch_result['success_count']} 篇论文上传成功")
                                success_items = [item for item in batch_result["results"] if item["success"]]

                                for item in success_items:
                                    with st.expander(f"📄 {item['filename']} - 成功"):
                                        paper = item["paper"]
                                        st.write(f"**论文ID:** {paper['paper_id']}")
                                        st.write(f"**标题:** {paper['title']}")
                                        st.write(f"**作者:** {', '.join(paper['authors'])}")
                                        st.write(f"**页数:** {paper['page_count']}")

                            # 失败的结果
                            if batch_result["failure_count"] > 0:
                                st.error(f"❌ {batch_result['failure_count']} 篇论文上传失败")
                                failure_items = [item for item in batch_result["results"] if not item["success"]]

                                for item in failure_items:
                                    with st.expander(f"❌ {item['filename']} - 失败"):
                                        st.write(f"**错误信息:** {item['error']}")

                        else:
                            st.error(f"批量上传失败: {response.text}")
                    except Exception as e:
                        st.error(f"批量上传失败: {str(e)}")

    
    with tab2:
        st.header("论文列表")
        
        if st.button("刷新列表"):
            try:
                response = requests.get(f"{API_BASE_URL}/api/papers/")
                if response.status_code == 200:
                    data = response.json()
                    papers = data.get("papers", [])
                    
                    if papers:
                        for paper in papers:
                            with st.expander(f"📄 {paper.get('title', '未知标题')}"):
                                st.write(f"**ID:** {paper.get('paper_id')}")
                                st.write(f"**作者:** {', '.join(paper.get('authors', []))}")
                                st.write(f"**页数:** {paper.get('page_count', 0)}")
                                st.write(f"**语言:** {paper.get('language', 'en')}")
                                
                                if st.button(f"查看详情", key=f"view_{paper.get('paper_id')}"):
                                    st.session_state['selected_paper_id'] = paper.get('paper_id')
                    else:
                        st.info("暂无论文")
                else:
                    st.error(f"获取列表失败: {response.text}")
            except Exception as e:
                st.error(f"获取列表失败: {str(e)}")
    
    with tab3:
        st.header("论文详情")
        
        paper_id = st.text_input("论文 ID", value=st.session_state.get('selected_paper_id', ''))
        
        if st.button("查询") and paper_id:
            with st.spinner("正在加载论文详情..."):
                try:
                    response = requests.get(f"{API_BASE_URL}/api/papers/{paper_id}")
                    if response.status_code == 200:
                        paper = response.json()
                        
                        st.subheader(paper.get('title', '未知标题'))
                        st.write(f"**作者:** {', '.join(paper.get('authors', []))}")
                        st.write(f"**年份:** {paper.get('year', '未知')}")
                        st.write(f"**来源:** {paper.get('source', '未知')}")
                        st.write(f"**DOI:** {paper.get('doi', '未知')}")
                        st.write(f"**页数:** {paper.get('page_count', 0)}")
                        st.write(f"**语言:** {paper.get('language', 'en')}")
                        
                        st.subheader("摘要")
                        st.write(paper.get('abstract', '无摘要'))
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("图片数量", paper.get('figures_count', 0))
                        with col2:
                            st.metric("表格数量", paper.get('tables_count', 0))
                        
                        if st.button("删除论文", type="primary"):
                            delete_response = requests.delete(f"{API_BASE_URL}/api/papers/{paper_id}")
                            if delete_response.status_code == 200:
                                st.success("论文已删除")
                            else:
                                st.error(f"删除失败: {delete_response.text}")
                    else:
                        st.error(f"查询失败: {response.text}")
                except Exception as e:
                    st.error(f"查询失败: {str(e)}")

