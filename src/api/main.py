"""
FastAPI 主应用
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from .routers import papers, qa, search, agent
from .schemas import MessageResponse

# 创建 FastAPI 应用
app = FastAPI(
    title="Paper-Pilot API",
    description="智能论文阅读助手 API",
    version="0.1.0",
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(papers.router, prefix="/api/papers", tags=["papers"])
app.include_router(qa.router, prefix="/api/qa", tags=["qa"])
app.include_router(search.router, prefix="/api/search", tags=["search"])
app.include_router(agent.router)  # Agent 路由已定义前缀


@app.get("/", response_model=MessageResponse)
async def root():
    """根路径"""
    return MessageResponse(message="Paper-Pilot API is running")


@app.get("/health", response_model=MessageResponse)
async def health_check():
    """健康检查"""
    return MessageResponse(message="OK")


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    return JSONResponse(
        status_code=500,
        content={"error": str(exc), "detail": "Internal server error"},
    )


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """运行服务器"""
    uvicorn.run(
        "src.api.main:app",
        host=host,
        port=port,
        reload=reload,
    )


if __name__ == "__main__":
    run_server()

