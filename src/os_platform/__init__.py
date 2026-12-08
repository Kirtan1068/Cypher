"""Platform module initialization"""
from .os_adapter import OSAdapter, WindowsAdapter, MacOSAdapter, LinuxAdapter

__all__ = ['OSAdapter', 'WindowsAdapter', 'MacOSAdapter', 'LinuxAdapter']
