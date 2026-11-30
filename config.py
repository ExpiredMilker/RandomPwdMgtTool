# -*- coding: utf-8 -*-
"""应用配置模块：管理密码生成规则与语言设置，明文 JSON 落盘（不含任何密码）"""

import json

from paths import config_file

# 支持的语言代码：简体中文、繁体中文、英语、日语
SUPPORTED_LANGUAGES = ("zh-CN", "zh-TW", "en", "ja")
DEFAULT_LANGUAGE = "zh-CN"

# 默认规则预设：16 位，数字、大写、小写、特殊字符各 2 位以上，其余限制默认关闭
DEFAULT_PRESET = {
    "length": 16,
    "min_lower": 2,
    "min_upper": 2,
    "min_digit": 2,
    "min_special": 2,
    # 禁用字符，默认无；用户输入的字符将不会出现在生成的密码中
    "excluded_chars": "",
    # 首尾字符规则：0 不限制，1 首尾必须为字母，2 首尾必须为字母或数字
    "first_last_rule": 0,
    # 是否排除易混淆字符（0 O 1 l I），默认关闭
    "avoid_ambiguous": False,
}

# 配置项默认值
DEFAULT_CONFIG = {
    "language": DEFAULT_LANGUAGE,
    "rules": dict(DEFAULT_PRESET),
}

# 整数类规则字段允许的取值范围，设置菜单做输入校验时共用
RULE_LIMITS = {
    "length": (8, 128),
    "min_lower": (0, 16),
    "min_upper": (0, 16),
    "min_digit": (0, 16),
    "min_special": (0, 16),
}

# 各类字符最低数量字段，组合校验时只统计这四项
_MIN_KEYS = ("min_lower", "min_upper", "min_digit", "min_special")
# 首尾字符规则的合法取值
FIRST_LAST_RULES = (0, 1, 2)


class AppConfig:
    """应用配置的加载、校验与持久化"""

    def __init__(self):
        self._data = json.loads(json.dumps(DEFAULT_CONFIG))
        self.load()

    def load(self):
        """从配置文件读取，文件缺失或字段损坏时回退默认值并补写文件"""
        try:
            with open(config_file(), "r", encoding="utf-8") as file:
                raw = json.load(file)
            language = raw.get("language", DEFAULT_LANGUAGE)
            # 兼容旧版本配置：旧的 zh 代码迁移为 zh-CN
            if language == "zh":
                language = "zh-CN"
            self._data["language"] = (
                language if language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
            )

            rules = raw.get("rules", {})
            merged_rules = dict(DEFAULT_PRESET)
            for key in RULE_LIMITS:
                value = rules.get(key)
                if isinstance(value, int):
                    low, high = RULE_LIMITS[key]
                    merged_rules[key] = min(max(value, low), high)

            # 新增字段按类型分别兼容读取，缺失或类型错误时保持默认
            excluded = rules.get("excluded_chars", "")
            if isinstance(excluded, str):
                merged_rules["excluded_chars"] = excluded
            first_last = rules.get("first_last_rule", 0)
            if isinstance(first_last, int) and first_last in FIRST_LAST_RULES:
                merged_rules["first_last_rule"] = first_last
            if isinstance(rules.get("avoid_ambiguous"), bool):
                merged_rules["avoid_ambiguous"] = rules["avoid_ambiguous"]
            self._data["rules"] = merged_rules

            # 长度短于各类最小值之和时不合法，整体回退预设
            if merged_rules["length"] < sum(
                merged_rules[key] for key in _MIN_KEYS
            ):
                self._data["rules"] = dict(DEFAULT_PRESET)
        except (OSError, ValueError, TypeError):
            self._data = json.loads(json.dumps(DEFAULT_CONFIG))
        self.save()

    def save(self):
        """把当前配置写回文件"""
        with open(config_file(), "w", encoding="utf-8") as file:
            json.dump(self._data, file, ensure_ascii=False, indent=2)

    @property
    def language(self):
        return self._data["language"]

    def set_language(self, language):
        """切换语言，支持简中、繁中、英语、日语"""
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError("不支持的语言：%s" % language)
        self._data["language"] = language
        self.save()

    @property
    def rules(self):
        """返回规则字典的副本，避免外部直接修改内部状态"""
        return dict(self._data["rules"])

    def update_rules(self, **kwargs):
        """批量更新规则字段并做类型、范围与组合校验，校验失败抛出 ValueError"""
        new_rules = self.rules
        for key, value in kwargs.items():
            if key in RULE_LIMITS:
                low, high = RULE_LIMITS[key]
                if not isinstance(value, int) or not (low <= value <= high):
                    raise ValueError(
                        "字段 %s 取值必须在 %d 到 %d 之间" % (key, low, high)
                    )
            elif key == "excluded_chars":
                if not isinstance(value, str):
                    raise ValueError("禁用字符必须是字符串")
            elif key == "first_last_rule":
                if not isinstance(value, int) or value not in FIRST_LAST_RULES:
                    raise ValueError("首尾字符规则取值只能是 0、1、2")
            elif key == "avoid_ambiguous":
                if not isinstance(value, bool):
                    raise ValueError("易混淆字符开关必须是布尔值")
            else:
                raise ValueError("未知规则字段：%s" % key)
            new_rules[key] = value

        min_required = sum(new_rules[key] for key in _MIN_KEYS)
        if new_rules["length"] < min_required:
            raise ValueError(
                "密码长度 %d 不能小于各类字符最低数量之和 %d"
                % (new_rules["length"], min_required)
            )

        self._data["rules"] = new_rules
        self.save()

    def reset_rules(self):
        """恢复默认规则预设"""
        self._data["rules"] = dict(DEFAULT_PRESET)
        self.save()
