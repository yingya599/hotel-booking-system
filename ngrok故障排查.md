# ngrok 故障排查指南

## 错误 ERR_NGROK_3200: "The endpoint is offline"

这个错误表示 ngrok 无法连接到你的本地服务（Flask应用）。

## 常见原因和解决方案

### 1. Flask 应用未运行或已停止
**症状**：ngrok显示连接，但访问时显示offline

**解决**：
- 检查 Flask 应用是否正在运行
- 查看 Flask 应用窗口是否有错误信息
- 重新启动 Flask 应用：`python app.py`

### 2. 端口不匹配
**症状**：ngrok转发到错误的端口

**解决**：
- 确保 Flask 运行在 8080 端口
- 确保 ngrok 转发到 8080：`ngrok http 8080`
- 检查 Flask 启动信息，确认端口号

### 3. 防火墙阻止
**症状**：本地可以访问，但ngrok无法连接

**解决**：
- Windows防火墙：允许 Python 通过防火墙
- 临时关闭防火墙测试
- 检查杀毒软件是否阻止

### 4. 端口被占用
**症状**：Flask启动失败或端口冲突

**解决**：
```bash
# 检查8080端口是否被占用
netstat -ano | findstr :8080

# 如果被占用，可以：
# 1. 关闭占用端口的程序
# 2. 或修改Flask端口（同时修改ngrok端口）
```

### 5. ngrok 连接中断
**症状**：之前可以访问，突然不行了

**解决**：
- 重启 ngrok：停止后重新运行 `ngrok http 8080`
- 检查网络连接
- ngrok免费版有时会断开，需要重新连接

### 6. ngrok 免费版限制
**症状**：连接数过多或流量超限

**解决**：
- ngrok免费版有连接数和流量限制
- 等待一段时间后重试
- 考虑升级到付费版

## 快速检查清单

1. ✅ Flask 应用是否正在运行？
2. ✅ Flask 是否运行在 8080 端口？
3. ✅ ngrok 是否转发到 8080 端口？
4. ✅ 防火墙是否允许连接？
5. ✅ 本地能否访问 http://localhost:8080？

## 推荐启动流程

1. **先启动 Flask**：
   ```bash
   python app.py
   ```
   等待看到 "Running on http://0.0.0.0:8080"

2. **再启动 ngrok**：
   ```bash
   ngrok http 8080
   ```

3. **验证连接**：
   - 访问 http://localhost:8080（本地测试）
   - 使用 ngrok 提供的公网地址测试

## 使用启动脚本（推荐）

使用 `start_with_ngrok.bat` 可以自动按正确顺序启动。

