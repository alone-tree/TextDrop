# Clipboard preservation for TextDrop, contributed under GNU AGPLv3.
# Modified 2026-12-17.

"""Temporarily publish paste data on the Windows clipboard."""

from __future__ import annotations

import ctypes
import time
from contextlib import ExitStack, contextmanager
from ctypes import wintypes as win
from dataclasses import dataclass


class ClipboardUnavailable(RuntimeError):
    """The original clipboard cannot be safely set aside."""


class ClipboardRestoreError(RuntimeError):
    """The paste keys were sent, but Windows rejected clipboard restoration."""


def _bind(dll, name, result, *args):
    function = getattr(dll, name)
    function.restype = result
    function.argtypes = args
    return function


user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
ole32 = ctypes.WinDLL("ole32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

_create_window = _bind(user32, "CreateWindowExW", win.HWND, win.DWORD, win.LPCWSTR, win.LPCWSTR,
                       win.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                       win.HWND, win.HMENU, win.HINSTANCE, win.LPVOID)
_destroy_window = _bind(user32, "DestroyWindow", win.BOOL, win.HWND)
_open = _bind(user32, "OpenClipboard", win.BOOL, win.HWND)
_close = _bind(user32, "CloseClipboard", win.BOOL)
_empty = _bind(user32, "EmptyClipboard", win.BOOL)
_enum_formats = _bind(user32, "EnumClipboardFormats", win.UINT, win.UINT)
_format_name = _bind(user32, "GetClipboardFormatNameW", ctypes.c_int, win.UINT, win.LPWSTR, ctypes.c_int)
_get = _bind(user32, "GetClipboardData", win.HANDLE, win.UINT)
_set = _bind(user32, "SetClipboardData", win.HANDLE, win.UINT, win.HANDLE)
_sequence = _bind(user32, "GetClipboardSequenceNumber", win.DWORD)
_owner = _bind(user32, "GetClipboardOwner", win.HWND)
_register_format = _bind(user32, "RegisterClipboardFormatW", win.UINT, win.LPCWSTR)
_alloc = _bind(kernel32, "GlobalAlloc", win.HANDLE, win.UINT, ctypes.c_size_t)
_lock = _bind(kernel32, "GlobalLock", ctypes.c_void_p, win.HANDLE)
_unlock = _bind(kernel32, "GlobalUnlock", win.BOOL, win.HANDLE)
_free = _bind(kernel32, "GlobalFree", win.HANDLE, win.HANDLE)
_duplicate = _bind(ole32, "OleDuplicateData", win.HANDLE, win.HANDLE, win.WORD, win.UINT)
_copy_enh_metafile = _bind(gdi32, "CopyEnhMetaFileW", win.HANDLE, win.HANDLE, win.LPCWSTR)
_delete_enh_metafile = _bind(gdi32, "DeleteEnhMetaFile", win.BOOL, win.HANDLE)
_delete_metafile = _bind(gdi32, "DeleteMetaFile", win.BOOL, win.HANDLE)
_delete_gdi_object = _bind(gdi32, "DeleteObject", win.BOOL, win.HANDLE)

_CF_BITMAP = 2
_CF_METAFILEPICT = 3
_CF_PALETTE = 9
_CF_UNICODETEXT = 13
_CF_ENHMETAFILE = 14
_DISPLAY_FORMATS = {0x0082: _CF_BITMAP, 0x0083: _CF_METAFILEPICT, 0x008E: _CF_ENHMETAFILE}
_GMEM_MOVEABLE = 0x0002
_GMEM_ZEROINIT = 0x0040
_OLE_TRANSPORT_FORMATS = {"DataObject", "Ole Private Data"}
_VIRTUAL_FILE_FORMATS = {"FileContents", "FileGroupDescriptor", "FileGroupDescriptorW"}
_IGNORE_HISTORY = "ExcludeClipboardContentFromMonitorProcessing"
_OPEN_TIMEOUT = 0.4
_RESTORE_TIMEOUT = 1.0
_PASTE_SETTLE_TIME = 0.25


class _MetafilePicture(ctypes.Structure):
    _fields_ = [("mapping_mode", win.LONG), ("width", win.LONG), ("height", win.LONG), ("metafile", win.HANDLE)]


@dataclass
class _FormatData:
    format_id: int
    handle: int | None

    def install(self) -> bool:
        if not _set(self.format_id, self.handle):
            return False
        self.handle = None  # The Windows clipboard now owns the handle.
        return True

    def release(self) -> None:
        if self.handle is None:
            return
        format_id = _DISPLAY_FORMATS.get(self.format_id, self.format_id)
        if format_id == _CF_ENHMETAFILE:
            _delete_enh_metafile(self.handle)
        elif format_id in (_CF_BITMAP, _CF_PALETTE):
            _delete_gdi_object(self.handle)
        else:
            if format_id == _CF_METAFILEPICT:
                view = _lock(self.handle)
                if view:
                    _delete_metafile(_MetafilePicture.from_address(view).metafile)
                    _unlock(self.handle)
            _free(self.handle)


@contextmanager
def _opened_clipboard(window, timeout: float = _OPEN_TIMEOUT):
    deadline = time.monotonic() + timeout
    while not _open(window):
        if time.monotonic() >= deadline:
            raise ClipboardUnavailable("The Windows clipboard is busy.")
        time.sleep(0.02)
    try:
        yield
    finally:
        _close()


def _data_from_bytes(format_id: int, data: bytes, resources: ExitStack) -> _FormatData:
    handle = _alloc(_GMEM_MOVEABLE | _GMEM_ZEROINIT, len(data))
    if not handle:
        raise ClipboardUnavailable("Could not allocate clipboard data.")
    item = _FormatData(format_id, handle)
    resources.callback(item.release)
    view = _lock(handle)
    if not view:
        raise ClipboardUnavailable("Could not access clipboard data.")
    try:
        ctypes.memmove(view, data, len(data))
    finally:
        _unlock(handle)
    return item


def _snapshot(resources: ExitStack) -> list[_FormatData]:
    items = []
    format_id = 0
    saw_transport = False
    while True:
        ctypes.set_last_error(0)
        format_id = _enum_formats(format_id)
        if not format_id:
            if ctypes.get_last_error() or (saw_transport and not items):
                raise ClipboardUnavailable("Could not enumerate clipboard data.")
            return items

        name = ctypes.create_unicode_buffer(256)
        _format_name(format_id, name, len(name))
        if name.value in _OLE_TRANSPORT_FORMATS:
            saw_transport = True
            continue  # Windows creates fresh OLE transport metadata for a different owner.
        if format_id == 0x0080 or 0x0200 <= format_id <= 0x03FF or name.value in _VIRTUAL_FILE_FORMATS:
            raise ClipboardUnavailable("This clipboard format depends on its original owner.")

        handle = _get(format_id)
        if not handle:
            raise ClipboardUnavailable("The original clipboard data could not be read.")
        underlying_format = _DISPLAY_FORMATS.get(format_id, format_id)
        if underlying_format == _CF_ENHMETAFILE:
            copy = _copy_enh_metafile(handle, None)
        else:
            copy = _duplicate(handle, underlying_format, _GMEM_MOVEABLE)
        if not copy:
            raise ClipboardUnavailable("The original clipboard data could not be copied.")
        item = _FormatData(format_id, copy)
        resources.callback(item.release)
        items.append(item)


def _install(formats: list[_FormatData]) -> None:
    if not _empty():
        raise ClipboardUnavailable("Windows could not replace the clipboard contents.")
    installed = [item.install() for item in formats]
    if not all(installed):
        raise ClipboardUnavailable("Windows refused a clipboard format.")


@contextmanager
def temporary_clipboard_text(text: str):
    """Expose text until the target app has had time to start pasting it."""
    with ExitStack() as resources:
        window = _create_window(0, "STATIC", None, 0x80000000, 0, 0, 0, 0, None, None, None, None)
        if not window:
            raise ClipboardUnavailable("Could not open a window for clipboard ownership.")
        resources.callback(_destroy_window, window)

        exclusion_format = _register_format(_IGNORE_HISTORY)
        if not exclusion_format:
            raise ClipboardUnavailable("Could not register clipboard privacy metadata.")
        temporary = [
            _data_from_bytes(_CF_UNICODETEXT, text.encode("utf-16-le") + b"\0\0", resources),
            _data_from_bytes(exclusion_format, b"\0\0\0\0", resources),
        ]
        with _opened_clipboard(window):
            previous = _snapshot(resources)
            if previous and not any(item.format_id == exclusion_format for item in previous):
                previous.append(_data_from_bytes(exclusion_format, b"\0\0\0\0", resources))
            try:
                _install(temporary)
            except ClipboardUnavailable:
                if _owner() == window:
                    _install(previous)
                raise

        sequence = _sequence()

        def still_current() -> bool:
            return _owner() == window and _sequence() == sequence

        keys_sent = False
        try:
            yield still_current
            keys_sent = True
        finally:
            time.sleep(_PASTE_SETTLE_TIME)
            try:
                if still_current():
                    with _opened_clipboard(window, _RESTORE_TIMEOUT):
                        if still_current():
                            _install(previous)
            except ClipboardUnavailable as error:
                if keys_sent:
                    raise ClipboardRestoreError("Windows did not restore the original clipboard.") from error
