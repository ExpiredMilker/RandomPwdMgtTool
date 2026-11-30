# -*- coding: utf-8 -*-
"""密码库模块：支持本地 DPAPI 免密与便携主密码两种加密模式"""

import base64
import json
import os
import uuid
from datetime import datetime

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from dpapi import dpapi_encrypt, dpapi_decrypt
from paths import vault_file, is_portable

# PBKDF2 参数：便携模式主密码派生使用，迭代次数取 OWASP 推荐量级
KDF_ITERATIONS = 480000
SALT_SIZE = 16
VAULT_VERSION = 3

# 便携模式主密码最短长度
MASTER_PASSWORD_MIN_LENGTH = 8


def _derive_key(master_password, salt, iterations=KDF_ITERATIONS):
    """由主密码和盐值派生 Fernet 所需的 urlsafe base64 密钥（32 字节）"""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    raw_key = kdf.derive(master_password.encode("utf-8"))
    return base64.urlsafe_b64encode(raw_key)


class Vault:
    """密码库：本地模式用 DPAPI 保护随机密钥，便携模式用主密码 PBKDF2 派生密钥"""

    def __init__(self, portable=None):
        # 未显式指定时跟随 paths 模块的便携标记判断
        self.portable = is_portable() if portable is None else portable
        self._fernet = None
        self._salt = None
        self._iterations = KDF_ITERATIONS
        self._protected_key = None
        self._records = []

    @staticmethod
    def exists():
        """判断密码库数据文件是否已经存在"""
        return os.path.exists(vault_file())

    def create(self, master_password=None):
        """创建空密码库并加密落盘

        本地模式：随机密钥经 DPAPI 绑定当前用户，无需主密码；
        便携模式：主密码经 PBKDF2 派生密钥，可随 U 盘在其他电脑解密
        """
        self._records = []
        if self.portable:
            if not master_password or len(master_password) < MASTER_PASSWORD_MIN_LENGTH:
                raise ValueError(
                    "便携模式主密码至少 %d 位" % MASTER_PASSWORD_MIN_LENGTH
                )
            self._salt = os.urandom(SALT_SIZE)
            self._iterations = KDF_ITERATIONS
            key = _derive_key(master_password, self._salt, self._iterations)
        else:
            key = Fernet.generate_key()
            self._protected_key = dpapi_encrypt(key)

        self._fernet = Fernet(key)
        self._persist()

    def unlock(self, master_password=None):
        """解锁密码库

        本地模式无参数，DPAPI 失败抛出 OSError，密文损坏抛出 RuntimeError；
        便携模式需传主密码，密码错误返回 False，成功返回 True
        """
        with open(vault_file(), "r", encoding="utf-8") as file:
            payload = json.load(file)

        if self.portable:
            if not master_password:
                return False
            salt = base64.b64decode(payload["salt"])
            iterations = payload["iterations"]
            fernet = Fernet(
                _derive_key(master_password, salt, iterations)
            )
            try:
                plaintext = fernet.decrypt(payload["token"].encode("utf-8"))
            except InvalidToken:
                return False
            self._salt = salt
            self._iterations = iterations
        else:
            # 本地模式：DPAPI 还原密钥，机器或用户不匹配时抛出 OSError
            key = dpapi_decrypt(payload["protected_key"])
            try:
                fernet = Fernet(key)
                plaintext = fernet.decrypt(payload["token"].encode("utf-8"))
            except (ValueError, InvalidToken):
                raise RuntimeError("密码库密文损坏或与密钥不匹配，无法解锁")
            self._protected_key = payload["protected_key"]

        self._fernet = fernet
        self._records = json.loads(plaintext.decode("utf-8"))
        return True

    def _persist(self):
        """把当前内存中的记录重新加密后写入数据文件"""
        os.makedirs(os.path.dirname(vault_file()), exist_ok=True)
        plaintext = json.dumps(self._records, ensure_ascii=False).encode("utf-8")
        token = self._fernet.encrypt(plaintext).decode("utf-8")

        if self.portable:
            # 便携模式文件内只保存盐值、派生参数和密文，不保存主密码
            payload = {
                "version": VAULT_VERSION,
                "mode": "portable",
                "kdf": "PBKDF2HMAC-SHA256",
                "iterations": self._iterations,
                "salt": base64.b64encode(self._salt).decode("utf-8"),
                "token": token,
            }
        else:
            # 本地模式文件内只保存 DPAPI 保护后的密钥与记录密文
            payload = {
                "version": VAULT_VERSION,
                "mode": "local",
                "key_protection": "Windows-DPAPI",
                "protected_key": self._protected_key,
                "token": token,
            }

        with open(vault_file(), "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)

    @property
    def records(self):
        """返回全部记录（仅解锁后可用）"""
        return self._records

    def add_record(self, name, account, password, note=""):
        """新增一条密码记录并立即加密落盘"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        record = {
            "id": uuid.uuid4().hex[:8],
            "name": name,
            "account": account,
            "password": password,
            "note": note,
            "created_at": now,
            "updated_at": now,
        }
        self._records.append(record)
        self._persist()
        return record

    def update_record(self, record_id, **kwargs):
        """按记录 id 修改字段，支持 name/account/password/note，值为 None 或未传入则保持原样"""
        for record in self._records:
            if record["id"] == record_id:
                for key in ("name", "account", "password", "note"):
                    if kwargs.get(key) is not None:
                        record[key] = kwargs[key]
                record["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self._persist()
                return record
        return None

    def delete_record(self, record_id):
        """按记录 id 删除，返回被删除的记录；不存在则返回 None"""
        for index, record in enumerate(self._records):
            if record["id"] == record_id:
                removed = self._records.pop(index)
                self._persist()
                return removed
        return None

    def clear_records(self):
        """清空全部记录并重新加密落盘，返回被清空的记录数量"""
        removed_count = len(self._records)
        self._records = []
        self._persist()
        return removed_count

    def change_master_password(self, new_master_password):
        """便携模式专用：重新派生密钥并用新主密码重新加密全部记录"""
        if not self.portable:
            raise RuntimeError("本地模式没有主密码，不支持该操作")
        if len(new_master_password) < MASTER_PASSWORD_MIN_LENGTH:
            raise ValueError(
                "主密码长度至少 %d 位" % MASTER_PASSWORD_MIN_LENGTH
            )
        self._salt = os.urandom(SALT_SIZE)
        self._iterations = KDF_ITERATIONS
        self._fernet = Fernet(
            _derive_key(new_master_password, self._salt, self._iterations)
        )
        self._persist()
