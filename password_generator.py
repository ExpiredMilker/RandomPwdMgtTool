# -*- coding: utf-8 -*-
"""密码生成模块：secrets 密码学安全随机，字符规则由外部配置驱动"""

import secrets
import string

# 四类基础字符集合
LOWER_CHARS = string.ascii_lowercase   # 小写字母 a-z
UPPER_CHARS = string.ascii_uppercase   # 大写字母 A-Z
DIGIT_CHARS = string.digits            # 数字 0-9
# 特殊字符选取常见且兼容性好的符号，避开空格、引号、反斜杠等容易被业务系统拒绝的字符
SPECIAL_CHARS = "!@#$%^&*()-_=+[]{};:,.?/~"

# 易混淆字符：数字 0 与字母 O、数字 1 与小写 l、大写 I 外形接近
AMBIGUOUS_CHARS = "0O1lI"

# 规则字段与字符集合的映射顺序，生成与校验共用
CATEGORY_KEYS = ("min_lower", "min_upper", "min_digit", "min_special")
CATEGORY_POOLS = (LOWER_CHARS, UPPER_CHARS, DIGIT_CHARS, SPECIAL_CHARS)
# 语言包中各类字符名称对应的取词 key
CATEGORY_I18N_KEYS = (
    "generator.cat_lower",
    "generator.cat_upper",
    "generator.cat_digit",
    "generator.cat_special",
)

# 首尾字符规则取值
FIRST_LAST_UNLIMITED = 0   # 不限制
FIRST_LAST_LETTER = 1      # 首尾必须为字母
FIRST_LAST_ALNUM = 2       # 首尾必须为字母或数字

# 首尾限制重试洗牌次数，超过仍不满足则判定规则冲突
_END_RETRY_LIMIT = 50


def _effective_pools(rules):
    """按禁用字符与易混淆排除配置，返回过滤后的四类字符池"""
    excluded = set(rules.get("excluded_chars", ""))
    if rules.get("avoid_ambiguous"):
        excluded |= set(AMBIGUOUS_CHARS)
    if not excluded:
        return list(CATEGORY_POOLS)
    return [
        "".join(char for char in pool if char not in excluded)
        for pool in CATEGORY_POOLS
    ]


def _is_letter(char):
    """判断字符是否为英文字母（含大小写）"""
    return char in LOWER_CHARS or char in UPPER_CHARS


def _ends_match(password, first_last_rule):
    """检查密码首尾字符是否符合指定规则"""
    first_char, last_char = password[0], password[-1]
    if first_last_rule == FIRST_LAST_LETTER:
        return _is_letter(first_char) and _is_letter(last_char)
    if first_last_rule == FIRST_LAST_ALNUM:
        return (
            (_is_letter(first_char) or first_char in DIGIT_CHARS)
            and (_is_letter(last_char) or last_char in DIGIT_CHARS)
        )
    return True


def generate_password(rules):
    """按规则字典生成随机密码

    规则字段：
    length 总长度，min_lower/min_upper/min_digit/min_special 各类最低数量，
    excluded_chars 禁用字符，first_last_rule 首尾限制，avoid_ambiguous 易混淆排除。
    策略：过滤字符池 -> 取各类必含字符 -> 并集补齐 -> 洗牌 -> 校验首尾限制。
    """
    length = rules["length"]
    minimums = [rules[key] for key in CATEGORY_KEYS]
    min_required = sum(minimums)
    if length < min_required:
        raise ValueError(
            "密码长度 %d 小于各类字符最低数量之和 %d" % (length, min_required)
        )

    pools = _effective_pools(rules)

    # 要求最少数量的字符类别不能被禁用规则清空
    for pool, count, key in zip(pools, minimums, CATEGORY_KEYS):
        if count > 0 and not pool:
            raise ValueError("字符类别 %s 已被禁用字符清空，无法满足最低数量要求" % key)

    password_chars = []

    # 第一步：每类字符先取最低数量，保证类别覆盖
    for pool, count in zip(pools, minimums):
        for _ in range(count):
            password_chars.append(secrets.choice(pool))

    # 第二步：用过滤后四类字符的并集随机补齐到目标长度
    all_chars = "".join(pools)
    if not all_chars:
        raise ValueError("所有字符均被禁用，无法生成密码")
    for _ in range(length - len(password_chars)):
        password_chars.append(secrets.choice(all_chars))

    # 第三步：首尾限制的前置可行性检查
    first_last_rule = rules.get("first_last_rule", FIRST_LAST_UNLIMITED)
    if first_last_rule == FIRST_LAST_LETTER:
        letter_count = sum(1 for char in password_chars if _is_letter(char))
        if letter_count < 2:
            raise ValueError("首尾要求为字母，但密码中字母不足 2 个")
    elif first_last_rule == FIRST_LAST_ALNUM:
        alnum_count = sum(
            1 for char in password_chars
            if _is_letter(char) or char in DIGIT_CHARS
        )
        if alnum_count < 2:
            raise ValueError("首尾要求为字母或数字，但符合条件的字符不足 2 个")

    # 第四步：密码学安全洗牌，并通过重试让首尾落在合规字符上
    system_random = secrets.SystemRandom()
    for _ in range(_END_RETRY_LIMIT):
        system_random.shuffle(password_chars)
        password = "".join(password_chars)
        if _ends_match(password, first_last_rule):
            return password
    raise ValueError("当前首尾限制与其他规则冲突，反复洗牌仍无法满足，请放宽规则")


def validate_password(password, rules):
    """按规则校验密码，返回 (是否通过, 各类字符实际数量列表)

    数量列表顺序与 CATEGORY_KEYS 一致；校验同时覆盖禁用字符、
    易混淆排除与首尾字符限制
    """
    counts = [
        sum(1 for char in password if char in pool)
        for pool in CATEGORY_POOLS
    ]
    is_valid = (
        len(password) == rules["length"]
        and all(count >= rules[key] for count, key in zip(counts, CATEGORY_KEYS))
    )

    excluded = set(rules.get("excluded_chars", ""))
    if rules.get("avoid_ambiguous"):
        excluded |= set(AMBIGUOUS_CHARS)
    if excluded and any(char in excluded for char in password):
        is_valid = False

    if not _ends_match(password, rules.get("first_last_rule", FIRST_LAST_UNLIMITED)):
        is_valid = False

    return is_valid, counts
