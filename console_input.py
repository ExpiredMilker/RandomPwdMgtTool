# -*- coding: utf-8 -*-
"""控制台输入模块：真实控制台星号回显，管道环境自动降级为普通输入，菜单前清屏"""

import os
import sys


def is_real_console():
    """判断 stdin 是否为真实控制台

    PyCharm 运行窗口的 stdin 是管道，isatty 返回 False；
    用户双击 exe 打开的是真实控制台，返回 True
    """
    try:
        return sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def _read_password_with_star():
    """真实控制台环境下逐键读取密码并以星号回显"""
    import msvcrt

    password_chars = []
    while True:
        char = msvcrt.getwch()
        # 回车结束输入
        if char in ("\r", "\n"):
            print()
            return "".join(password_chars)
        # Ctrl+C 保持标准中断行为
        if char == "\x03":
            raise KeyboardInterrupt
        # 退格：删除上一位密码并同步擦掉一个星号
        if char in ("\b", "\x08"):
            if password_chars:
                password_chars.pop()
                print("\b \b", end="", flush=True)
            continue
        # 方向键、功能键会产生两个字符的扫描码，跳过随后的扫描码字符
        if char in ("\x00", "\xe0"):
            msvcrt.getwch()
            continue
        password_chars.append(char)
        print("*", end="", flush=True)


def clear_screen():
    """清空 CMD 屏幕，使随后的输出从窗口第一行开始

    管道环境没有可清的屏幕（IDE 运行窗口、自动化喂输入），保持原样顺序输出
    """
    try:
        if not sys.stdout.isatty():
            return
    except (AttributeError, ValueError):
        return
    os.system("cls")


def input_password(prompt):
    """读取密码

    真实控制台：星号回显，防止旁观者看到内容；
    管道环境（IDE 运行/自动化）：降级为普通输入，调用方需提前给出明文提示
    """
    print(prompt, flush=True)
    if is_real_console():
        return _read_password_with_star()
    return input()
