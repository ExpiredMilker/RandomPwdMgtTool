# -*- coding: utf-8 -*-
"""路径解析模块：区分开发运行、安装版运行与便携版运行三种场景"""

import os
import sys

# 便携版标记文件名：程序目录下存在该文件即进入便携模式（U 盘场景）
PORTABLE_MARKER = "portable"
# 安装版在用户目录下使用的应用文件夹名
APP_DIR_NAME = "PwdTool"


def app_dir():
    """程序自身所在目录

    打包成 exe 后取 exe 所在目录；脚本开发运行时取本模块所在目录
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def is_portable():
    """是否为便携模式：程序目录下存在 portable 标记文件"""
    return os.path.exists(os.path.join(app_dir(), PORTABLE_MARKER))


def is_frozen():
    """是否为 PyInstaller 打包后的运行环境"""
    return bool(getattr(sys, "frozen", False))


def data_dir():
    """数据目录（密码库与配置文件所在位置）

    - 便携模式：程序目录下的 data，整个文件夹拷走即可换电脑使用
    - 安装版（exe）：%APPDATA%\\PwdTool，避免解压临时目录导致数据丢失
    - 开发脚本运行：项目目录下的 data，数据不越出项目文件夹
    """
    if is_portable():
        target = os.path.join(app_dir(), "data")
    elif is_frozen():
        appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
        target = os.path.join(appdata, APP_DIR_NAME)
    else:
        target = os.path.join(app_dir(), "data")

    os.makedirs(target, exist_ok=True)
    return target


def vault_file():
    """密码库数据文件完整路径"""
    return os.path.join(data_dir(), "vault.dat")


def config_file():
    """应用配置文件完整路径（规则偏好与语言设置，不含敏感信息）"""
    return os.path.join(data_dir(), "config.json")
