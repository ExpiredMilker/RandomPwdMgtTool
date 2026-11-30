# RandomPwdMgtTool（Password Manager）

[简体中文](#简体中文) | [繁體中文](#繁體中文) | [English](#english) | [日本語](#日本語)

---

## 简体中文

一个 Windows 命令行密码管理器。密码记录使用 Fernet 加密保存：本地模式下密钥由 Windows DPAPI 绑定当前用户；便携模式下改用主密码（PBKDF2）派生密钥。

### 功能

- 生成密码：可设置长度、各类字符最低数量、禁用字符、首尾字符规则、是否排除易混淆字符
- 新增、查看、修改、删除密码记录
- 记录加密落盘，直接打开数据文件只能看到密文
- 简体中文 / 繁體中文 / English / 日本語

### 运行环境

- Windows 10 / 11
- Python 3.10+（在 3.12 上测试）
- 依赖：`cryptography`

### 从源码运行

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### 数据位置

- 源码运行：脚本旁边的 `data\` 目录（`config.json`、`vault.dat`）
- 安装版：`%APPDATA%\PwdTool\`
- 便携模式：在程序目录放一个名为 `portable` 的空文件，数据保存在程序目录的 `data\`，首次启动需设置主密码

> 本地模式的密钥由 Windows DPAPI 保护，换电脑或更换 Windows 用户后无法解密。需要跨电脑使用请用便携模式。

### 安装包

不想配置 Python 时，可以在 [Releases](https://github.com/ExpiredMilker/RandomPwdMgtTool/releases) 下载安装包。

---

## 繁體中文

一個 Windows 命令列密碼管理員。密碼紀錄使用 Fernet 加密儲存：本機模式下金鑰由 Windows DPAPI 綁定目前使用者；可攜式模式下改用主密碼（PBKDF2）派生金鑰。

### 功能

- 產生密碼：可設定長度、各類字元最低數量、停用字元、開頭與結尾字元規則、是否排除易混淆字元
- 新增、檢視、修改、刪除密碼紀錄
- 紀錄加密寫入磁碟，直接開啟資料檔只會看到密文
- 简体中文 / 繁體中文 / English / 日本語

### 執行環境

- Windows 10 / 11
- Python 3.10+（在 3.12 上測試）
- 相依套件：`cryptography`

### 從原始碼執行

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### 資料位置

- 從原始碼執行：腳本旁的 `data\`（`config.json`、`vault.dat`）
- 安裝版：`%APPDATA%\PwdTool\`
- 可攜式模式：在程式目錄放一個名為 `portable` 的空檔案，資料保存在程式目錄的 `data\`，首次啟動需設定主密碼

> 本機模式的金鑰由 Windows DPAPI 保護，換電腦或更換 Windows 使用者後將無法解密。需要跨電腦使用請用可攜式模式。

### 安裝檔

不想設定 Python 時，可以在 [Releases](https://github.com/ExpiredMilker/RandomPwdMgtTool/releases) 下載安裝檔。

---

## English

A Windows command-line password manager. Records are encrypted with Fernet: in local mode the key is bound to the current Windows user via DPAPI; in portable mode a master password (PBKDF2) derives the key.

### Features

- Generate passwords with configurable length, minimum counts per character type, excluded characters, first/last character rules, and ambiguous-character exclusion
- Add, view, edit, and delete records
- Records are encrypted on disk; opening the data file directly shows only ciphertext
- 简体中文 / 繁體中文 / English / 日本語

### Requirements

- Windows 10 / 11
- Python 3.10+ (tested on 3.12)
- Dependency: `cryptography`

### Run from source

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Data location

- From source: `data\` next to the scripts (`config.json`, `vault.dat`)
- Installed version: `%APPDATA%\PwdTool\`
- Portable mode: place an empty file named `portable` in the program directory; data is stored in `data\` there, and a master password is set on first launch

> In local mode the key is protected by Windows DPAPI, so the vault cannot be decrypted on another computer or under another Windows user. Use portable mode to move it between computers.

### Installer

If you do not want to set up Python, download the installer from [Releases](https://github.com/ExpiredMilker/RandomPwdMgtTool/releases).

---

## 日本語

Windows 向けのコマンドライン パスワード管理ツールです。レコードは Fernet で暗号化して保存します。ローカルモードでは鍵を Windows DPAPI で現在のユーザーに紐付け、ポータブルモードではマスターパスワード（PBKDF2）から鍵を導出します。

### 機能

- パスワード生成：長さ、各文字種の最低個数、使用禁止文字、先頭・末尾の文字ルール、紛らわしい文字の除外を設定可能
- レコードの追加・表示・編集・削除
- レコードは暗号化して保存され、データファイルを直接開いても暗号文しか表示されない
- 简体中文 / 繁體中文 / English / 日本語

### 動作環境

- Windows 10 / 11
- Python 3.10 以上（3.12 で動作確認）
- 依存関係：`cryptography`

### ソースから実行

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### データの保存場所

- ソースから実行：スクリプトと同じ場所の `data\`（`config.json`、`vault.dat`）
- インストール版：`%APPDATA%\PwdTool\`
- ポータブルモード：プログラムのディレクトリに `portable` という名前の空ファイルを置くと、同じ場所の `data\` に保存されます。初回起動時にマスターパスワードを設定します。

> ローカルモードの鍵は Windows DPAPI で保護されるため、別のコンピューターや別の Windows ユーザーでは復号できません。持ち運ぶ場合はポータブルモードを使用してください。

### インストーラー

Python を設定したくない場合は、[Releases](https://github.com/ExpiredMilker/RandomPwdMgtTool/releases) からインストーラーをダウンロードできます。
