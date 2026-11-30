# RandomPwdMgtTool（密码管理器）

一个 Windows 命令行密码管理器。密码记录使用 Fernet 加密保存：本地模式下密钥由 Windows DPAPI 绑定当前用户；便携模式下改用主密码（PBKDF2）派生密钥。

## 功能

- 生成密码：可设置长度、各类字符最低数量、禁用字符、首尾字符规则、是否排除易混淆字符
- 新增、查看、修改、删除密码记录
- 记录加密落盘，直接打开数据文件只能看到密文
- 简体中文 / 繁体中文 / English / 日本語

## 运行环境

- Windows 10 / 11
- Python 3.10+（在 3.12 上测试）
- 依赖：`cryptography`

## 从源码运行

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## 数据位置

- 源码运行：脚本旁边的 `data\` 目录，内含 `config.json` 和 `vault.dat`
- 安装版：`%APPDATA%\PwdTool\`
- 便携模式：在程序目录放一个名为 `portable` 的空文件，数据保存在程序目录的 `data\`，首次启动需设置主密码

> 本地模式的密钥由 Windows DPAPI 保护，换电脑或换 Windows 用户后无法解密。需要跨电脑使用请用便携模式。

## 安装包

如果不想配置 Python，可以在 [Releases](https://github.com/ExpiredMilker/RandomPwdMgtTool/releases) 下载安装包。
