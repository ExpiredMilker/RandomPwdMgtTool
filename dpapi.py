# -*- coding: utf-8 -*-
"""Windows DPAPI 封装模块：调用系统 crypt32.dll，把密钥绑定到当前 Windows 登录用户"""

import base64
import ctypes
from ctypes import wintypes


class _DATA_BLOB(ctypes.Structure):
    """DPAPI 接口输入输出使用的字节块结构"""
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


# 固定附加熵，为本工具专属，使同一用户下的其他程序无法直接复用这份保护数据
_ENTROPY = b"PwdTool.Local.Vault"
# 禁止弹出系统交互界面，调用失败时直接返回错误码
_CRYPTPROTECT_UI_FORBIDDEN = 0x01

# use_last_error 便于失败时通过 GetLastError 取到准确的系统错误码
_crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_crypt32.CryptProtectData.argtypes = [
    ctypes.POINTER(_DATA_BLOB), wintypes.LPCWSTR, ctypes.POINTER(_DATA_BLOB),
    ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DATA_BLOB),
]
_crypt32.CryptProtectData.restype = wintypes.BOOL

_crypt32.CryptUnprotectData.argtypes = [
    ctypes.POINTER(_DATA_BLOB), ctypes.POINTER(wintypes.LPWSTR), ctypes.POINTER(_DATA_BLOB),
    ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DATA_BLOB),
]
_crypt32.CryptUnprotectData.restype = wintypes.BOOL

_kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
_kernel32.LocalFree.restype = wintypes.HLOCAL


def _make_blob(data):
    """把字节串包装成 DATA_BLOB，同时返回缓冲区引用以保证调用期间内存有效"""
    buffer = ctypes.create_string_buffer(data, len(data))
    blob = _DATA_BLOB()
    blob.cbData = len(data)
    blob.pbData = ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char))
    return blob, buffer


def dpapi_encrypt(raw_bytes):
    """加密字节串，返回 base64 字符串；仅当前 Windows 用户在本机可以解密"""
    in_blob, _in_buffer = _make_blob(raw_bytes)
    entropy_blob, _entropy_buffer = _make_blob(_ENTROPY)
    out_blob = _DATA_BLOB()

    ok = _crypt32.CryptProtectData(
        ctypes.byref(in_blob),
        None,
        ctypes.byref(entropy_blob),
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(out_blob),
    )
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        encrypted = ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        # DPAPI 返回的缓冲区需要调用方手动释放
        _kernel32.LocalFree(out_blob.pbData)
    return base64.b64encode(encrypted).decode("utf-8")


def dpapi_decrypt(encrypted_text):
    """解密 base64 字符串并还原原始字节串；机器或用户不匹配时抛出 OSError"""
    encrypted_bytes = base64.b64decode(encrypted_text)
    in_blob, _in_buffer = _make_blob(encrypted_bytes)
    entropy_blob, _entropy_buffer = _make_blob(_ENTROPY)
    out_blob = _DATA_BLOB()

    ok = _crypt32.CryptUnprotectData(
        ctypes.byref(in_blob),
        None,
        ctypes.byref(entropy_blob),
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(out_blob),
    )
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        _kernel32.LocalFree(out_blob.pbData)
