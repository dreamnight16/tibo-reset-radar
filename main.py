"""部署入口：`python main.py` 等价于 `python -m app.main`。

云沙箱会注入 PORT 环境变量，服务会自动绑定 0.0.0.0 并监听该端口。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
