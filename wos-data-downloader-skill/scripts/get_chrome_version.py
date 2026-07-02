import ctypes
import sys
from ctypes import wintypes

# Windows 终端默认 gbk，强制使用 utf-8 输出中文
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

def get_file_version(path):
    wapi = ctypes.windll.version
    
    # 获取版本信息大小
    dummy = wintypes.DWORD(0)
    size = wapi.GetFileVersionInfoSizeW(path, ctypes.byref(dummy))
    if size == 0:
        return None
    
    # 分配缓冲区
    buf = ctypes.create_string_buffer(size)
    
    # 获取版本信息
    if not wapi.GetFileVersionInfoW(path, 0, size, buf):
        return None
    
    # 查询翻译信息
    uLen = wintypes.UINT(0)
    lpBuf = ctypes.c_void_p(0)
    
    if not wapi.VerQueryValueW(buf, r'\VarFileInfo\Translation', ctypes.byref(lpBuf), ctypes.byref(uLen)):
        return None
    
    # 读取语言代码页
    trans = ctypes.cast(lpBuf, ctypes.POINTER(wintypes.DWORD)).contents.value
    lang = trans & 0xFFFF
    codepage = (trans >> 16) & 0xFFFF
    
    # 查询 FileVersion
    sub_block = f'\\StringFileInfo\\{lang:04x}{codepage:04x}\\FileVersion'
    
    if not wapi.VerQueryValueW(buf, sub_block, ctypes.byref(lpBuf), ctypes.byref(uLen)):
        return None
    
    return ctypes.wstring_at(lpBuf.value)

version = get_file_version(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
print(version)
