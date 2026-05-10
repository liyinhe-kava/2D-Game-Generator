"""PyInstaller hook for dns (dnspython) - collect all submodules."""
from PyInstaller.utils.hooks import collect_submodules

hiddenimports = collect_submodules('dns')
