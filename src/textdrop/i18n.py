# Copyright (C) 2026  alone-tree
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

from __future__ import annotations


LANGUAGE_OPTIONS = [("zh", "中文"), ("en", "English")]

TEXT = {
    "zh": {
        "window_title": "TextDrop",
        "product_name": "TextDrop",
        "status_label": "状态",
        "status_running": "正在运行",
        "status_connected": "已连接",
        "status_disconnected": "未连接",
        "status_closed": "已关闭",
        "language_label": "语言",
        "address_choice_label": "地址",
        "copy_address": "复制地址",
        "refresh_token": "刷新 Token",
        "exit": "退出",
        "confirm_refresh_title": "确认刷新 Token",
        "confirm_refresh_message": "刷新后旧链接将失效，请再次扫码连接。",
        "address_refreshed": "手机访问地址已刷新，请重新扫码连接。",
        "service_restarted": "本地服务已恢复，请重新扫码连接。",
        "clear": "清空",
        "wake_lock": "常亮",
        "wake_lock_failed": "当前浏览器或非安全连接不支持常亮，请调高锁屏时间，或在电脑端开启 HTTPS 再次扫码访问。",
        "use_https_label": "HTTPS",
        "security_tip": "💡 提示：首次扫码时，手机端可能会提示安全警告。这是局域网自签名证书的正常现象。请在手机浏览器点击「高级/显示详情」并选择「继续访问」即可，数据传输完全安全且只在本地局域网进行。",
        "send": "发送到电脑",
        "drop": "投递",
        "drop_and_send": "投递并发送",
        "sending": "投递中...",
        "connected": "已连接",
        "disconnected": "未连接",
        "placeholder": "在这里输入文字...",
        "send_failed": "发送失败，请确认电脑端正在运行",
        "clipboard_unavailable": "电脑剪贴板正忙或包含暂时无法保留的内容，手机草稿已保留。",
        "clipboard_restore_failed": "已触发投递。Windows 剪贴板恢复失败。",
        "token_invalid": "连接已失效，请重新扫码",
        "too_large": "内容过长，请分段发送",
        "auto_enter_label": "自动发送",
        "auto_enter_none": "不自动发送",
        "auto_enter_enter": "Enter",
        "auto_enter_ctrl_enter": "Ctrl + Enter",
        "auto_enter_shift_enter": "Shift + Enter",
        "auto_enter_alt_enter": "Alt + Enter",
    },
    "en": {
        "window_title": "TextDrop",
        "product_name": "TextDrop",
        "status_label": "Status",
        "status_running": "Running",
        "status_connected": "Connected",
        "status_disconnected": "Disconnected",
        "status_closed": "Closed",
        "language_label": "Language",
        "address_choice_label": "Address",
        "copy_address": "Copy URL",
        "refresh_token": "Refresh Token",
        "exit": "Exit",
        "confirm_refresh_title": "Refresh Token",
        "confirm_refresh_message": "Old links will stop working. Scan the QR code again after refreshing.",
        "address_refreshed": "Phone URL refreshed. Scan the QR code again.",
        "service_restarted": "Local service recovered. Scan the QR code again.",
        "clear": "Clear",
        "wake_lock": "Awake",
        "wake_lock_failed": "This browser or HTTP connection cannot keep the screen awake. Increase phone auto-lock time, or enable HTTPS on the PC and scan again.",
        "use_https_label": "HTTPS",
        "security_tip": "💡 Note: The phone may show a security warning on first access due to local self-signed HTTPS. It is 100% safe. Just tap 'Advanced' / 'Show Details' and select 'Proceed/Trust' to continue.",
        "send": "Send to computer",
        "drop": "Drop",
        "drop_and_send": "Drop & Send",
        "sending": "Dropping...",
        "connected": "Connected",
        "disconnected": "Offline",
        "placeholder": "Type text here...",
        "send_failed": "Send failed. Check that TextDrop is running on the computer.",
        "clipboard_unavailable": "The PC clipboard is busy or its contents could not be preserved. Your phone draft is still here.",
        "clipboard_restore_failed": "Paste was triggered. Windows could not restore the clipboard.",
        "token_invalid": "Connection expired. Scan the QR code again.",
        "too_large": "Text is too long. Send it in smaller parts.",
        "auto_enter_label": "Auto Send",
        "auto_enter_none": "No auto send",
        "auto_enter_enter": "Enter",
        "auto_enter_ctrl_enter": "Ctrl + Enter",
        "auto_enter_shift_enter": "Shift + Enter",
        "auto_enter_alt_enter": "Alt + Enter",
    },
}


def normalize_language(language: str | None) -> str:
    return language if language in TEXT else "zh"


def tr(language: str | None, key: str) -> str:
    lang = normalize_language(language)
    return TEXT[lang][key]


def mobile_labels(language: str | None) -> dict[str, str]:
    lang = normalize_language(language)
    keys = [
        "clear",
        "wake_lock",
        "wake_lock_failed",
        "send",
        "drop",
        "drop_and_send",
        "sending",
        "connected",
        "disconnected",
        "placeholder",
        "send_failed",
        "clipboard_unavailable",
        "clipboard_restore_failed",
        "token_invalid",
        "too_large",
    ]
    return {key: TEXT[lang][key] for key in keys}
