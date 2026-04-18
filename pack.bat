@echo off
chcp 65001 >nul
echo ========================================
echo   桑丘桌宠 - 一键打包EXE
echo ========================================
echo.

echo [1/5] 安装缺失依赖...
pip install rfc3987

echo.
echo [2/5] 安装/升级PyInstaller...
pip install --upgrade pyinstaller

echo.
echo [3/5] 清理旧打包文件...
if exist "dist" rmdir /s /q dist
if exist "build" rmdir /s /q build
if exist "*.spec" del /q "*.spec"

echo.
echo [4/5] 开始打包（排除大型库，包含数据文件）...
pyinstaller --noconfirm --onefile --windowed ^
    --name "SanchoPet" ^
    --icon "agentpetpet\normal1.png" ^
    --add-data "agentpetpet\normal1.png;agentpetpet" ^
    --add-data "agentpetpet\normal2.png;agentpetpet" ^
    --add-data "agentpetpet\s01_tools.py;agentpetpet" ^
    --add-data "agentpetpet\s02_agent.py;agentpetpet" ^
    --add-data "config.py;." ^
    --hidden-import "PyQt5" ^
    --hidden-import "PyQt5.QtCore" ^
    --hidden-import "PyQt5.QtGui" ^
    --hidden-import "PyQt5.QtWidgets" ^
    --hidden-import "agents" ^
    --hidden-import "agents.run" ^
    --hidden-import "agents.tracing" ^
    --hidden-import "agents.tool" ^
    --hidden-import "agents.agent" ^
    --hidden-import "agents.models.openai_chatcompletions" ^
    --hidden-import "openai" ^
    --hidden-import "langchain_core" ^
    --hidden-import "langchain_mcp_adapters" ^
    --hidden-import "mcp" ^
    --hidden-import "dotenv" ^
    --hidden-import "rfc3987" ^
    --collect-data "rfc3987_syntax" ^
    --exclude-module "onnxruntime" ^
    --exclude-module "torch" ^
    --exclude-module "tensorflow" ^
    --exclude-module "numpy" ^
    --exclude-module "scipy" ^
    --exclude-module "pandas" ^
    --exclude-module "matplotlib" ^
    --exclude-module "PIL" ^
    --exclude-module "cv2" ^
    --exclude-module "jupyter" ^
    --exclude-module "notebook" ^
    --exclude-module "IPython" ^
    --exclude-module "sympy" ^
    --collect-all "PyQt5" ^
    agentpetpet\s03_main.py

if errorlevel 1 (
    echo.
    echo 打包失败，请检查错误信息。
    pause
    exit /b 1
)

echo.
echo [5/5] 复制配置文件...
if exist ".env" copy ".env" "dist\.env"
if exist ".env.example" copy ".env.example" "dist\.env.example"

echo.
echo ========================================
echo   打包完成！
echo   输出位置: dist\SanchoPet.exe
echo   运行前请确保 dist 目录下有 .env 配置文件
echo ========================================
pause