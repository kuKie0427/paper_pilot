"""
Paper-Pilot 主入口文件
"""

import argparse
import uvicorn
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Paper-Pilot API Server")
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="服务器主机地址",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="服务器端口",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="启用自动重载（开发模式）",
    )
    
    args = parser.parse_args()
    
    # 运行服务器
    uvicorn.run(
        "src.api.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload, 
    )


if __name__ == "__main__":
    main()

