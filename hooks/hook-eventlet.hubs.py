"""PyInstaller hook for eventlet.hubs - excludes non-Windows hub modules."""
from PyInstaller.utils.hooks import collect_submodules

# Only collect Windows-compatible hub modules
hiddenimports = collect_submodules('eventlet.hubs', filter=lambda name: name in [
    'eventlet.hubs.selects',
    'eventlet.hubs.poll',
    'eventlet.hubs.hub',
])
