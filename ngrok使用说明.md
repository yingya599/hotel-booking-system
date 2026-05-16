# ngrok 使用说明

## 1. 安装 ngrok

### 方法一：官网下载（推荐）
1. 访问 https://ngrok.com/download
2. 下载 Windows 版本
3. 解压到任意目录（例如：`C:\ngrok`）
4. 将 ngrok.exe 所在目录添加到系统 PATH 环境变量

### 方法二：使用 Chocolatey（如果已安装）
```bash
choco install ngrok
```

### 方法三：直接下载到项目目录
1. 下载 ngrok.exe 到项目目录
2. 使用完整路径运行

## 2. 注册 ngrok 账号（可选但推荐）

1. 访问 https://dashboard.ngrok.com/signup
2. 注册免费账号
3. 获取 authtoken
4. 运行命令配置：`ngrok config add-authtoken YOUR_TOKEN`

## 3. 使用方法

### 方法一：使用启动脚本（推荐）
直接双击运行 `start_with_ngrok.bat`

### 方法二：手动启动
1. 先启动 Flask 应用：
   ```bash
   python app.py
   ```

2. 打开新的命令行窗口，运行：
   ```bash
   ngrok http 8080
   ```

## 4. 获取访问地址

启动 ngrok 后，会显示类似以下信息：
```
Forwarding  https://xxxx-xx-xx-xx-xx.ngrok.io -> http://localhost:8080
```

使用 `https://xxxx-xx-xx-xx-xx.ngrok.io` 这个地址就可以在任何设备上访问你的应用了！

## 5. 注意事项

- ngrok 免费版每次启动的地址会变化
- 如果需要固定地址，需要付费版本
- 确保防火墙允许 ngrok 和 Python 通过
- 如果遇到问题，检查端口8080是否被占用

## 6. 停止服务

- 关闭 Flask 应用窗口
- 关闭 ngrok 窗口
- 或按 Ctrl+C 停止

