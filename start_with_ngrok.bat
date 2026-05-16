@echo off
echo ========================================
echo Flask + ngrok 启动脚本
echo ========================================
echo.

REM 检查端口是否被占用
echo 检查8080端口...
netstat -ano | findstr :8080 >nul
if %errorlevel% == 0 (
    echo 警告：8080端口已被占用！
    echo 请先关闭占用该端口的程序
    pause
    exit
)

REM 启动Flask应用（后台运行）
echo [1/2] 正在启动Flask应用（端口8080）...
start "Flask App" cmd /k "python app.py"

REM 等待Flask完全启动
echo 等待Flask应用启动（5秒）...
timeout /t 5 /nobreak >nul

REM 测试本地连接
echo 测试本地连接...
curl -s http://localhost:8080 >nul 2>&1
if %errorlevel% == 0 (
    echo ✓ Flask应用已成功启动
) else (
    echo ⚠ 警告：无法连接到Flask应用，请检查是否有错误
)

REM 启动ngrok（使用8080端口，匹配Flask应用端口）
echo.
echo [2/2] 正在启动ngrok隧道（转发到8080端口）...
timeout /t 2 /nobreak >nul
start "ngrok" cmd /k "ngrok http 8080"

echo.
echo ========================================
echo 启动完成！
echo ========================================
echo.
echo Flask应用地址: http://localhost:8080
echo.
echo 请查看ngrok窗口，会显示公网访问地址
echo 格式类似: https://xxxx-xx-xx-xx-xx.ngrok-free.dev
echo.
echo 如果遇到 ERR_NGROK_3200 错误：
echo 1. 检查Flask应用是否正常运行
echo 2. 确认Flask运行在8080端口
echo 3. 检查防火墙设置
echo.
echo 按任意键退出...
pause

