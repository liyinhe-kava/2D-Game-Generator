"""PyInstaller runtime hook - patches eventlet hub detection for Windows."""
import os
import sys

os.environ["EVENTLET_HUB"] = "selects"

# Patch eventlet's hub list to only include Windows-compatible hubs
# before eventlet is imported
import eventlet.hubs
eventlet.hubs._hub_names = ['selects', 'poll']
