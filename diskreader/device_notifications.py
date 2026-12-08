"""Native Windows notifications for USB disk arrival and removal."""

from __future__ import annotations

import ctypes
import os
import uuid
from ctypes import wintypes
from typing import Callable


_WM_DEVICECHANGE = 0x0219
_DBT_DEVICEARRIVAL = 0x8000
_DBT_DEVICEREMOVECOMPLETE = 0x8004
_DBT_DEVTYP_VOLUME = 0x00000002
_DBT_DEVTYP_DEVICEINTERFACE = 0x00000005
_DEVICE_NOTIFY_WINDOW_HANDLE = 0x00000000
_GWL_WNDPROC = -4
_GUID_DEVINTERFACE_DISK = "53f56307-b6bf-11d0-94f2-00a0c91efb8b"


class _DeviceBroadcastHeader(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("device_type", wintypes.DWORD),
        ("reserved", wintypes.DWORD),
    ]


class _Guid(ctypes.Structure):
    _fields_ = [
        ("data1", ctypes.c_uint32),
        ("data2", ctypes.c_uint16),
        ("data3", ctypes.c_uint16),
        ("data4", ctypes.c_ubyte * 8),
    ]


class _DeviceBroadcastInterface(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("device_type", wintypes.DWORD),
        ("reserved", wintypes.DWORD),
        ("class_guid", _Guid),
        ("name", wintypes.WCHAR * 1),
    ]


class WindowsDiskChangeListener:
    """Subscribe to disk-interface events and forward them from the Tk HWND."""

    def __init__(self, hwnd: int, callback: Callable[[str], None]) -> None:
        if os.name != "nt":
            raise OSError("Windows device notifications are only available on Windows.")

        self._hwnd = wintypes.HWND(hwnd)
        self._callback = callback
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._notification = None
        self._original_wndproc = None
        self._wndproc_callback = None

        if ctypes.sizeof(ctypes.c_void_p) == 8:
            get_window_long = self._user32.GetWindowLongPtrW
            set_window_long = self._user32.SetWindowLongPtrW
        else:
            get_window_long = self._user32.GetWindowLongW
            set_window_long = self._user32.SetWindowLongW

        get_window_long.argtypes = [wintypes.HWND, ctypes.c_int]
        get_window_long.restype = ctypes.c_void_p
        set_window_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
        set_window_long.restype = ctypes.c_void_p
        self._get_window_long = get_window_long
        self._set_window_long = set_window_long

        self._call_window_proc = self._user32.CallWindowProcW
        self._call_window_proc.argtypes = [
            ctypes.c_void_p,
            wintypes.HWND,
            wintypes.UINT,
            ctypes.c_size_t,
            ctypes.c_ssize_t,
        ]
        self._call_window_proc.restype = ctypes.c_ssize_t

        self._unregister_notification = self._user32.UnregisterDeviceNotification
        self._unregister_notification.argtypes = [wintypes.HANDLE]
        self._unregister_notification.restype = wintypes.BOOL

        self._register_notification = self._user32.RegisterDeviceNotificationW
        self._register_notification.argtypes = [
            wintypes.HANDLE,
            ctypes.c_void_p,
            wintypes.DWORD,
        ]
        self._register_notification.restype = wintypes.HANDLE

        self._original_wndproc = self._get_window_long(self._hwnd, _GWL_WNDPROC)
        if not self._original_wndproc:
            raise ctypes.WinError(ctypes.get_last_error())

        wndproc_type = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t,
            wintypes.HWND,
            wintypes.UINT,
            ctypes.c_size_t,
            ctypes.c_ssize_t,
        )
        self._wndproc_callback = wndproc_type(self._handle_message)
        ctypes.set_last_error(0)
        self._set_window_long(
            self._hwnd,
            _GWL_WNDPROC,
            ctypes.cast(self._wndproc_callback, ctypes.c_void_p),
        )
        if ctypes.get_last_error():
            error = ctypes.get_last_error()
            self.close()
            raise ctypes.WinError(error)

        device_filter = _DeviceBroadcastInterface()
        device_filter.size = ctypes.sizeof(device_filter)
        device_filter.device_type = _DBT_DEVTYP_DEVICEINTERFACE
        device_filter.reserved = 0
        device_filter.class_guid = _Guid.from_buffer_copy(uuid.UUID(_GUID_DEVINTERFACE_DISK).bytes_le)
        self._device_filter = device_filter

        self._notification = self._register_notification(
            self._hwnd,
            ctypes.byref(self._device_filter),
            _DEVICE_NOTIFY_WINDOW_HANDLE,
        )
        if not self._notification:
            error = ctypes.get_last_error()
            self.close()
            raise ctypes.WinError(error)

    def _handle_message(self, hwnd, message, wparam, lparam):
        if message == _WM_DEVICECHANGE and int(wparam) in (_DBT_DEVICEARRIVAL, _DBT_DEVICEREMOVECOMPLETE) and lparam:
            try:
                header = ctypes.cast(
                    lparam,
                    ctypes.POINTER(_DeviceBroadcastHeader),
                ).contents
                if header.device_type in (_DBT_DEVTYP_DEVICEINTERFACE, _DBT_DEVTYP_VOLUME):
                    event = "connected" if int(wparam) == _DBT_DEVICEARRIVAL else "removed"
                    self._callback(event)
            except Exception:
                # Device notifications must never interrupt Tk's window procedure.
                pass

        return self._call_window_proc(
            self._original_wndproc,
            hwnd,
            message,
            wparam,
            lparam,
        )

    def close(self) -> None:
        if self._notification:
            self._unregister_notification(self._notification)
            self._notification = None
        if self._original_wndproc:
            self._set_window_long(
                self._hwnd,
                _GWL_WNDPROC,
                ctypes.c_void_p(self._original_wndproc),
            )
            self._original_wndproc = None
        self._wndproc_callback = None

