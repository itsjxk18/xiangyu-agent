#!/bin/bash
# 象屿智运车货匹配智能体 - 启动脚本
# 使用方法: 在终端中运行 bash start.sh

cd "$(dirname "$0")"

echo "========================================="
echo "  象屿智运车货匹配智能体"
echo "  启动中..."
echo "========================================="
echo ""

# 检查依赖
python3 -c "import streamlit" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "正在安装依赖..."
    pip3 install streamlit pandas -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com
fi

echo ""
echo "启动 Web 服务..."
echo "启动后请在浏览器中访问: http://127.0.0.1:8501"
echo "按 Ctrl+C 停止服务"
echo ""

# 启动 Streamlit
python3 -m streamlit run app.py --server.port 8501 --server.address 127.0.0.1 --browser.gatherUsageStats false