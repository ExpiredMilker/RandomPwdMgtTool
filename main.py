# -*- coding: utf-8 -*-
"""密码管理器入口：命令行菜单，支持本地免密/便携主密码双模式、丰富密码规则与四语言切换"""

import subprocess
import sys

import i18n
from config import AppConfig, FIRST_LAST_RULES, RULE_LIMITS
from console_input import clear_screen, input_password, is_real_console
from password_generator import (
    CATEGORY_I18N_KEYS,
    CATEGORY_KEYS,
    generate_password,
    validate_password,
)
from paths import vault_file, is_portable
from vault import Vault, MASTER_PASSWORD_MIN_LENGTH

# Windows 控制台默认可能是 GBK 编码，统一调整为 UTF-8，避免中文菜单乱码
for _stream in (sys.stdin, sys.stdout):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def pause():
    """暂停等待用户回车，方便用户看清输出结果"""
    input(i18n.t("common.enter_to_continue"))


# 清屏前暂存的一行提示，下一屏画在菜单上方，避免结果被 cls 冲掉
_pending_notice = ""


def queue_notice(message):
    """记下一条短提示，留给下一次 begin_screen 显示在屏幕最上方"""
    global _pending_notice
    _pending_notice = message


def begin_screen():
    """清屏后从 CMD 第一行重画。若有上一步提示，先印提示再空一行"""
    global _pending_notice
    clear_screen()
    if _pending_notice:
        print(_pending_notice)
        print()
        _pending_notice = ""


def copy_to_clipboard(text):
    """调用 Windows 自带 clip 命令把文本写入剪贴板，成功返回 True"""
    try:
        result = subprocess.run(["clip"], input=text, text=True)
        return result.returncode == 0
    except OSError:
        return False


def ask_master_password(prompt):
    """读取主密码并做最短长度校验，用于便携模式首次设置与改密"""
    while True:
        password = input_password(prompt)
        if len(password) >= MASTER_PASSWORD_MIN_LENGTH:
            return password
        print(i18n.t("startup.master_too_short", min_len=MASTER_PASSWORD_MIN_LENGTH))


def ask_confirmed_master_password(prompt):
    """读取主密码并要求二次确认，两次一致才返回"""
    while True:
        first = ask_master_password(prompt)
        second = input_password(i18n.t("startup.portable_confirm_prompt"))
        if first == second:
            return first
        print(i18n.t("startup.master_mismatch"))


def ask_length(rules):
    """询问生成密码的长度，直接回车使用当前规则默认值"""
    low, high = RULE_LIMITS["length"]
    while True:
        raw = input(i18n.t(
            "generator.length_prompt",
            default=rules["length"], min_len=low, max_len=high,
        )).strip()
        if raw == "":
            return rules["length"]
        try:
            length = int(raw)
        except ValueError:
            print(i18n.t("generator.length_invalid", min_len=low, max_len=high))
            continue
        if not (low <= length <= high):
            print(i18n.t("generator.length_invalid", min_len=low, max_len=high))
            continue
        return length


def generate_one_password(vault, config, allow_save):
    """生成器子流程：生成密码、展示规则校验结果，并支持保存/复制/重新生成"""
    while True:
        begin_screen()
        rules = config.rules
        length = ask_length(rules)
        effective_rules = dict(rules)
        effective_rules["length"] = length
        try:
            password = generate_password(effective_rules)
        except ValueError:
            queue_notice(i18n.t("generator.rule_conflict"))
            continue
        is_valid, counts = validate_password(password, effective_rules)

        detail = i18n.t("common.list_separator").join(
            i18n.t("generator.cat_count", name=i18n.t(name_key), count=count)
            for name_key, count in zip(CATEGORY_I18N_KEYS, counts)
        )
        begin_screen()
        print(i18n.t("generator.result_title"))
        print(password)
        print(
            (i18n.t("generator.rule_pass") if is_valid else i18n.t("generator.rule_fail"))
            + i18n.t("generator.rule_detail", detail=detail)
        )

        print()
        print(i18n.t("generator.option_title"))
        print(i18n.t("generator.opt1"))
        print(i18n.t("generator.opt2"))
        print(i18n.t("generator.opt3"))
        print(i18n.t("generator.opt0"))
        choice = input(i18n.t("menu.choice")).strip()

        if choice == "1":
            if not allow_save:
                continue
            save_generated_record(vault, password)
            return
        if choice == "2":
            if copy_to_clipboard(password):
                print(i18n.t("generator.copied"))
            else:
                print(i18n.t("generator.copy_failed"))
            pause()
            return
        if choice == "3":
            continue
        if choice == "0":
            return
        queue_notice(i18n.t("common.invalid_choice"))


def save_generated_record(vault, password):
    """把生成的密码补充名称、账号等信息后存入密码库"""
    name = input(i18n.t("record.name_prompt")).strip()
    if not name:
        queue_notice(i18n.t("record.name_empty"))
        return
    account = input(i18n.t("record.account_prompt")).strip()
    if not account:
        queue_notice(i18n.t("record.account_empty"))
        return
    note = input(i18n.t("record.note_prompt")).strip()
    vault.add_record(name=name, account=account, password=password, note=note)
    queue_notice(i18n.t("record.save_ok"))


def input_new_password(config):
    """新增记录时的密码录入方式：手动输入两次确认，或调用生成器"""
    while True:
        begin_screen()
        print(i18n.t("record.add_method_title"))
        print(i18n.t("record.add_method_1"))
        print(i18n.t("record.add_method_2"))
        choice = input(i18n.t("menu.choice")).strip()
        if choice == "1":
            while True:
                if not is_real_console():
                    print(i18n.t("security.plain_warning"))
                first = input_password(i18n.t("record.manual_prompt"))
                if not first:
                    print(i18n.t("security.password_empty"))
                    continue
                second = input_password(i18n.t("record.manual_confirm_prompt"))
                if first == second:
                    return first
                print(i18n.t("security.password_mismatch"))
        if choice == "2":
            try:
                return generate_password(
                    dict(config.rules, length=ask_length(config.rules))
                )
            except ValueError:
                queue_notice(i18n.t("generator.rule_conflict"))
                continue
        queue_notice(i18n.t("common.invalid_choice"))


def add_record_flow(vault, config):
    """新增一条密码记录"""
    begin_screen()
    name = input(i18n.t("record.name_prompt")).strip()
    if not name:
        queue_notice(i18n.t("record.name_empty"))
        return
    account = input(i18n.t("record.account_prompt")).strip()
    if not account:
        queue_notice(i18n.t("record.account_empty"))
        return
    password = input_new_password(config)
    note = input(i18n.t("record.note_prompt")).strip()
    vault.add_record(name=name, account=account, password=password, note=note)
    queue_notice(i18n.t("record.add_ok"))


def list_records_flow(vault):
    """仅展示全部记录的列表信息，不引导选择，查看后直接返回主菜单"""
    records = vault.records
    if not records:
        queue_notice(i18n.t("record.empty"))
        return

    begin_screen()
    print(i18n.t("record.list_title", count=len(records)))
    for index, record in enumerate(records, start=1):
        print(i18n.t(
            "record.line",
            index=index, name=record["name"],
            account=record["account"], updated=record["updated_at"],
        ))
    pause()


def choose_record(vault):
    """展示记录列表并让用户按序号选择，返回选中的记录；库为空或放弃时返回 None"""
    records = vault.records
    if not records:
        queue_notice(i18n.t("record.empty"))
        return None

    begin_screen()
    print(i18n.t("record.list_title", count=len(records)))
    for index, record in enumerate(records, start=1):
        print(i18n.t(
            "record.line",
            index=index, name=record["name"],
            account=record["account"], updated=record["updated_at"],
        ))

    while True:
        raw = input(i18n.t("record.select_prompt")).strip()
        if raw == "0":
            return None
        try:
            index = int(raw)
        except ValueError:
            print(i18n.t("common.input_number"))
            continue
        if 1 <= index <= len(records):
            return records[index - 1]
        print(i18n.t("record.select_invalid"))


def view_record_flow(vault):
    """查看单条记录的完整明文信息"""
    record = choose_record(vault)
    if record is None:
        return

    begin_screen()
    print(i18n.t("record.view_title"))
    print(i18n.t("record.view_name", value=record["name"]))
    print(i18n.t("record.view_account", value=record["account"]))
    print(i18n.t("record.view_password", value=record["password"]))
    note_text = record["note"] if record["note"] else i18n.t("record.view_note_empty")
    print(i18n.t("record.view_note", value=note_text))
    print(i18n.t("record.view_created", value=record["created_at"]))
    print(i18n.t("record.view_updated", value=record["updated_at"]))
    print(i18n.t("record.view_line"))

    answer = input(i18n.t(
        "record.copy_ask", hint=i18n.t("common.yes_hint")
    )).strip().lower()
    if answer == "y":
        if copy_to_clipboard(record["password"]):
            queue_notice(i18n.t("generator.copied"))
        else:
            queue_notice(i18n.t("generator.copy_failed"))


def update_record_flow(vault, config):
    """修改记录，直接回车表示保持原值"""
    record = choose_record(vault)
    if record is None:
        return

    begin_screen()
    print(i18n.t("update.intro"))
    name = input(i18n.t("update.name_prompt", value=record["name"])).strip()
    account = input(i18n.t("update.account_prompt", value=record["account"])).strip()

    password = None
    password_choice = input(i18n.t("update.password_prompt")).strip()
    if password_choice.lower() == "g":
        try:
            password = generate_password(
                dict(config.rules, length=ask_length(config.rules))
            )
            print(i18n.t("update.generated", password=password))
        except ValueError:
            # 规则冲突时放弃本次改密，密码字段保持原值
            print(i18n.t("generator.rule_conflict"))
    elif password_choice != "":
        password = password_choice

    note_old = record["note"] if record["note"] else i18n.t("update.note_empty")
    note = input(i18n.t("update.note_prompt", value=note_old)).strip()

    vault.update_record(
        record["id"],
        name=name or None,
        account=account or None,
        password=password,
        note=note or None,
    )
    queue_notice(i18n.t("update.ok"))


def delete_single_record_flow(vault):
    """删除单条记录，删除前要求二次确认"""
    record = choose_record(vault)
    if record is None:
        return

    confirm = input(i18n.t(
        "delete.confirm_one",
        name=record["name"], hint=i18n.t("common.yes_hint"),
    )).strip().lower()
    if confirm == "y":
        vault.delete_record(record["id"])
        queue_notice(i18n.t("delete.deleted"))
    else:
        queue_notice(i18n.t("delete.cancelled"))


def clear_all_records_flow(vault):
    """清空全部记录，属于不可逆操作，要求二次确认并反馈清空数量"""
    records = vault.records
    if not records:
        queue_notice(i18n.t("delete.clear_empty"))
        return

    begin_screen()
    print(i18n.t("delete.clear_notice", count=len(records)))
    confirm = input(i18n.t("delete.clear_confirm")).strip().lower()
    if confirm == "y":
        removed_count = vault.clear_records()
        queue_notice(i18n.t("delete.clear_ok", count=removed_count))
    else:
        queue_notice(i18n.t("delete.clear_cancelled"))


def delete_record_flow(vault):
    """删除管理子菜单：删除单条记录、清空全部记录或返回主菜单"""
    while True:
        begin_screen()
        print(i18n.t("delete.title"))
        print(i18n.t("delete.opt1"))
        print(i18n.t("delete.opt2"))
        print(i18n.t("delete.opt0"))
        choice = input(i18n.t("menu.choice")).strip()

        if choice == "1":
            delete_single_record_flow(vault)
        elif choice == "2":
            clear_all_records_flow(vault)
        elif choice == "0":
            return
        else:
            queue_notice(i18n.t("common.invalid_choice"))


def show_current_rules(config):
    """打印当前密码生成规则，包含禁用字符、首尾字符规则与易混淆字符开关"""
    begin_screen()
    rules = config.rules
    print(i18n.t(
        "settings.current_rules",
        length=rules["length"],
        min_lower=rules["min_lower"],
        min_upper=rules["min_upper"],
        min_digit=rules["min_digit"],
        min_special=rules["min_special"],
    ))
    # 禁用字符为空时显示“（无）”等占位文案
    excluded_text = (
        rules["excluded_chars"]
        if rules["excluded_chars"]
        else i18n.t("settings.excluded_empty")
    )
    print(i18n.t("settings.rules_excluded", value=excluded_text))
    # 首尾字符规则按取值 0/1/2 复用菜单中的同文案
    fl_option_key = ("settings.fl_0", "settings.fl_1", "settings.fl_2")[
        rules["first_last_rule"]
    ]
    print(i18n.t("settings.rules_first_last", value=i18n.t(fl_option_key)))
    # 易混淆字符排除以开/关展示
    ambiguous_text = i18n.t(
        "common.on" if rules["avoid_ambiguous"] else "common.off"
    )
    print(i18n.t("settings.rules_ambiguous", value=ambiguous_text))


def edit_length_flow(config):
    """设置子流程：修改密码长度"""
    low, high = RULE_LIMITS["length"]
    while True:
        begin_screen()
        raw = input(i18n.t("settings.set_length", low=low, high=high)).strip()
        try:
            value = int(raw)
        except ValueError:
            queue_notice(i18n.t("common.input_number"))
            continue
        try:
            config.update_rules(length=value)
            queue_notice(i18n.t("settings.rules_ok"))
            return
        except ValueError as exc:
            queue_notice(i18n.t("settings.rules_invalid", error=exc))


def edit_minimums_flow(config):
    """设置子流程：依次修改四类字符的最低数量，回车保持原值，整体校验通过才保存"""
    begin_screen()
    rules = config.rules
    new_values = {}
    low, high = RULE_LIMITS["min_lower"]
    for rule_key, name_key in zip(CATEGORY_KEYS, CATEGORY_I18N_KEYS):
        raw = input(i18n.t(
            "settings.set_min_prompt",
            cat_name=i18n.t(name_key), low=low, high=high, current=rules[rule_key],
        )).strip()
        if raw == "":
            new_values[rule_key] = rules[rule_key]
            continue
        try:
            new_values[rule_key] = int(raw)
        except ValueError:
            queue_notice(i18n.t("common.input_number"))
            return
    try:
        config.update_rules(**new_values)
        queue_notice(i18n.t("settings.rules_ok"))
    except ValueError as exc:
        queue_notice(i18n.t("settings.rules_invalid", error=exc))


def edit_excluded_chars_flow(config):
    """设置子流程：禁用字符管理，支持一次追加多个字符、移除指定字符与清空

    输入的整行文本按字符逐个处理，特殊字符按原样保存，不做任何转义解释；
    追加时保序去重，避免同一字符重复占用配置
    """
    while True:
        begin_screen()
        current = config.rules["excluded_chars"]
        current_text = current if current else i18n.t("settings.excluded_empty")
        print(i18n.t("settings.excluded_title"))
        print(i18n.t("settings.rules_excluded", value=current_text))
        print(i18n.t("settings.excluded_add"))
        print(i18n.t("settings.excluded_remove"))
        print(i18n.t("settings.excluded_clear"))
        print(i18n.t("settings.excluded_back"))
        choice = input(i18n.t("menu.choice")).strip()

        if choice == "1":
            # 追加：输入串中的每个字符并入现有禁用字符，保序去重
            chars = input(i18n.t("settings.excluded_add_prompt")).strip()
            if not chars:
                queue_notice(i18n.t("settings.excluded_input_empty"))
                continue
            merged = list(current)
            for char in chars:
                if char not in merged:
                    merged.append(char)
            try:
                config.update_rules(excluded_chars="".join(merged))
                queue_notice(i18n.t("settings.rules_ok"))
            except ValueError as exc:
                queue_notice(i18n.t("settings.rules_invalid", error=exc))
        elif choice == "2":
            # 移除：输入串中的每个字符都从现有禁用字符中删除
            if not current:
                queue_notice(i18n.t("settings.excluded_remove_none"))
                continue
            chars = input(i18n.t("settings.excluded_remove_prompt")).strip()
            if not chars:
                queue_notice(i18n.t("settings.excluded_input_empty"))
                continue
            remove_set = set(chars)
            remaining = "".join(char for char in current if char not in remove_set)
            try:
                config.update_rules(excluded_chars=remaining)
                queue_notice(i18n.t("settings.rules_ok"))
            except ValueError as exc:
                queue_notice(i18n.t("settings.rules_invalid", error=exc))
        elif choice == "3":
            # 清空全部禁用字符
            try:
                config.update_rules(excluded_chars="")
                queue_notice(i18n.t("settings.excluded_cleared"))
            except ValueError as exc:
                queue_notice(i18n.t("settings.rules_invalid", error=exc))
        elif choice == "0":
            return
        else:
            queue_notice(i18n.t("common.invalid_choice"))


def edit_first_last_flow(config):
    """设置子流程：选择首尾字符规则，0 不限制、1 字母、2 字母或数字"""
    begin_screen()
    print(i18n.t("settings.fl_title"))
    print(i18n.t("settings.fl_0"))
    print(i18n.t("settings.fl_1"))
    print(i18n.t("settings.fl_2"))
    choice = input(i18n.t("menu.choice")).strip()
    try:
        value = int(choice)
    except ValueError:
        queue_notice(i18n.t("common.input_number"))
        return
    if value not in FIRST_LAST_RULES:
        queue_notice(i18n.t("common.invalid_choice"))
        return
    try:
        config.update_rules(first_last_rule=value)
        queue_notice(i18n.t("settings.rules_ok"))
    except ValueError as exc:
        queue_notice(i18n.t("settings.rules_invalid", error=exc))


def edit_ambiguous_flow(config):
    """设置子流程：开启或关闭易混淆字符（0 O 1 l I）排除"""
    current_text = i18n.t(
        "common.on" if config.rules["avoid_ambiguous"] else "common.off"
    )
    begin_screen()
    print(i18n.t("settings.ambiguous_title"))
    print(i18n.t("settings.ambiguous_note", value=current_text))
    print(i18n.t("settings.ambiguous_enable"))
    print(i18n.t("settings.ambiguous_disable"))
    choice = input(i18n.t("menu.choice")).strip()
    if choice == "1":
        enable = True
    elif choice == "2":
        enable = False
    else:
        queue_notice(i18n.t("common.invalid_choice"))
        return
    try:
        config.update_rules(avoid_ambiguous=enable)
        queue_notice(i18n.t("settings.rules_ok"))
    except ValueError as exc:
        queue_notice(i18n.t("settings.rules_invalid", error=exc))


def switch_language_flow(config):
    """设置子流程：在简体中文、繁体中文、英语、日语之间切换并立即生效"""
    begin_screen()
    print(i18n.t("settings.language_title"))
    print(i18n.t("settings.language_zh_cn"))
    print(i18n.t("settings.language_zh_tw"))
    print(i18n.t("settings.language_en"))
    print(i18n.t("settings.language_ja"))
    choice = input(i18n.t("menu.choice")).strip()
    language_map = {
        "1": "zh-CN",
        "2": "zh-TW",
        "3": "en",
        "4": "ja",
    }
    language = language_map.get(choice)
    if language is None:
        queue_notice(i18n.t("common.invalid_choice"))
        return
    config.set_language(language)
    i18n.set_language(config.language)
    queue_notice(i18n.t("settings.language_changed"))


def change_master_password_flow(vault):
    """设置子流程：便携模式修改主密码，需先验证当前主密码"""
    if not vault.portable:
        queue_notice(i18n.t("settings.master_only_portable"))
        return

    begin_screen()
    current = input_password(i18n.t("settings.master_current"))
    if not vault.unlock(current):
        queue_notice(i18n.t("settings.master_current_wrong"))
        return
    new_password = ask_confirmed_master_password(
        i18n.t("settings.master_new", min_len=MASTER_PASSWORD_MIN_LENGTH)
    )
    vault.change_master_password(new_password)
    queue_notice(i18n.t("settings.master_change_ok"))


def settings_flow(vault, config):
    """设置子菜单：规则查看与修改、预设恢复、语言切换、便携模式改主密码"""
    while True:
        begin_screen()
        print(i18n.t("settings.title"))
        print(i18n.t("settings.opt1"))
        print(i18n.t("settings.opt2"))
        print(i18n.t("settings.opt3"))
        print(i18n.t("settings.opt4"))
        print(i18n.t("settings.opt5"))
        print(i18n.t("settings.opt6"))
        print(i18n.t("settings.opt7"))
        print(i18n.t("settings.opt8"))
        # 修改主密码仅便携模式可用，本地模式不显示该入口
        if vault.portable:
            print(i18n.t("settings.opt9"))
        print(i18n.t("settings.opt0"))
        choice = input(i18n.t("menu.choice")).strip()

        if choice == "1":
            show_current_rules(config)
            pause()
        elif choice == "2":
            edit_length_flow(config)
        elif choice == "3":
            edit_minimums_flow(config)
        elif choice == "4":
            edit_excluded_chars_flow(config)
        elif choice == "5":
            edit_first_last_flow(config)
        elif choice == "6":
            edit_ambiguous_flow(config)
        elif choice == "7":
            config.reset_rules()
            queue_notice(i18n.t("settings.reset_ok"))
        elif choice == "8":
            switch_language_flow(config)
        elif choice == "9" and vault.portable:
            change_master_password_flow(vault)
        elif choice == "0":
            return
        else:
            queue_notice(i18n.t("common.invalid_choice"))


def print_main_menu(vault, record_count):
    """清屏后打印主菜单，标题位于 CMD 窗口第一行"""
    begin_screen()
    print(i18n.t("menu.title"))
    print(i18n.t("menu.data_file", path=vault_file()))
    mode_key = "menu.mode_portable" if vault.portable else "menu.mode_local"
    print(i18n.t(mode_key))
    print(i18n.t("menu.record_count", count=record_count))
    print(i18n.t("menu.m1"))
    print(i18n.t("menu.m2"))
    print(i18n.t("menu.m3"))
    print(i18n.t("menu.m4"))
    print(i18n.t("menu.m5"))
    print(i18n.t("menu.m6"))
    print(i18n.t("menu.m7"))
    print(i18n.t("menu.m0"))


def open_vault():
    """启动流程：按模式创建或解锁密码库，失败返回 None"""
    vault = Vault()

    if not vault.exists():
        begin_screen()
        if vault.portable:
            print(i18n.t("startup.portable_first_title"))
            print(i18n.t("startup.portable_first_notice"))
            master_password = ask_confirmed_master_password(
                i18n.t(
                    "startup.portable_set_prompt",
                    min_len=MASTER_PASSWORD_MIN_LENGTH,
                )
            )
            vault.create(master_password)
        else:
            print(i18n.t("startup.first_local_title"))
            print(i18n.t("startup.first_local_notice"))
            print(i18n.t("startup.first_local_notice2"))
            vault.create()
        queue_notice(i18n.t("startup.vault_created", path=vault_file()))
        return vault

    if vault.portable:
        begin_screen()
        max_retry = 3
        for attempt in range(1, max_retry + 1):
            master_password = input_password(i18n.t(
                "startup.portable_unlock_prompt",
                attempt=attempt, max_attempts=max_retry,
            ))
            if vault.unlock(master_password):
                queue_notice(i18n.t("startup.unlock_ok"))
                return vault
            print(i18n.t("startup.portable_wrong"))
        print(i18n.t("startup.portable_retry_exhausted", max_attempts=max_retry))
        return None

    begin_screen()
    try:
        vault.unlock()
    except OSError as exc:
        print(i18n.t("startup.unlock_fail_local", error=exc))
        print(i18n.t("startup.unlock_fail_advice"))
        return None
    except RuntimeError as exc:
        print(i18n.t("startup.unlock_fail_corrupt", error=exc))
        return None
    queue_notice(i18n.t("startup.unlock_ok"))
    return vault


def main():
    """程序主流程：加载配置与语言，创建/解锁密码库后进入菜单循环"""
    config = AppConfig()
    i18n.set_language(config.language)

    vault = open_vault()
    if vault is None:
        return

    while True:
        print_main_menu(vault, len(vault.records))
        choice = input(i18n.t("menu.choice")).strip()

        if choice == "1":
            generate_one_password(vault, config, allow_save=True)
        elif choice == "2":
            add_record_flow(vault, config)
        elif choice == "3":
            list_records_flow(vault)
        elif choice == "4":
            view_record_flow(vault)
        elif choice == "5":
            update_record_flow(vault, config)
        elif choice == "6":
            delete_record_flow(vault)
        elif choice == "7":
            settings_flow(vault, config)
        elif choice == "0":
            print(i18n.t("menu.exit"))
            return
        else:
            queue_notice(i18n.t("common.invalid_choice"))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n" + i18n.t("menu.exit"))
