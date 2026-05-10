"""PyInstaller hook for eventlet - collect all Windows-compatible submodules."""
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

hiddenimports = collect_submodules('eventlet')
datas = collect_data_files('eventlet')
