@echo off
echo ========================================
echo   桑丘桌宠 - 一键安装部署
echo ========================================
echo.

echo [1/3] 安装Python依赖库...
pip install PyQt5==5.15.9
pip install openai-agents==0.6.4
pip install httpx==0.28.1
pip install huggingface_hub==0.36.0
pip install langchain==1.2.0
pip install langchain_chroma==1.1.0
pip install langchain_classic==1.0.1
pip install langchain_community==0.4.1
pip install langchain_core==1.2.6
pip install langchain_huggingface==1.2.0
pip install langchain_mcp_adapters==0.2.1
pip install langchain_openai==1.1.6
pip install langchain_text_splitters==1.1.0
pip install langgraph==1.0.5
pip install langsmith==0.5.0
pip install mcp==1.25.0
pip install nest_asyncio==1.6.0
pip install openai==2.14.0
pip install pydantic==2.12.5
pip install python-dotenv==1.2.1
pip install requests==2.32.5
pip install setuptools==80.9.0
pip install streamlit==1.52.2

echo.
echo [2/3] 检查关键文件...
if exist "agentpetpet\s01_tools.py" (echo   ✓ s01_tools.py) else (echo   ✗ s01_tools.py 缺失)
if exist "agentpetpet\s02_agent.py" (echo   ✓ s02_agent.py) else (echo   ✗ s02_agent.py 缺失)
if exist "agentpetpet\normal1.png" (echo   ✓ normal1.png) else (echo   ✗ normal1.png 缺失)
if exist "agentpetpet\normal2.png" (echo   ✓ normal2.png) else (echo   ✗ normal2.png 缺失)

echo.
echo [3/3] 验证环境变量...
if exist ".env" (echo   ✓ .env 配置文件存在) else (echo   ⚠ .env 配置文件不存在，请复制.env.example并配置API Key)

echo.
echo ========================================
echo   安装完成！
echo   请确保已配置 .env 文件中的 API Key
echo   运行 run.bat 启动桌宠
echo ========================================
pause