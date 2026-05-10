"""Bigmake - EXE 启动器。

双击打包后的 EXE 即可启动服务并自动打开浏览器。
"""

import os
import sys
import time
import threading
import webbrowser

# 确保工作目录正确
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def open_browser():
    """等待服务器就绪后打开浏览器。"""
    import urllib.request
    url = "http://127.0.0.1:5520"
    for _ in range(30):
        try:
            urllib.request.urlopen(url, timeout=1)
            webbrowser.open(url)
            return
        except Exception:
            time.sleep(0.5)
    print("无法连接到服务器，请手动打开 http://127.0.0.1:5520")


def main():
    print(r"""
╔══════════════════════════════════════════╗
║      Bigmake                             ║
║      游戏生成器 AI                        ║
║      多智能体协作管线                      ║
╚══════════════════════════════════════════╝
    """)

    # 延迟打开浏览器，等服务器就绪
    threading.Thread(target=open_browser, daemon=True).start()

    from app import app, socketio
    from config import HOST, PORT

    print(f"  服务器启动中: http://{HOST}:{PORT}")
    print("  按 Ctrl+C 或关闭此窗口退出")
    print()
    socketio.run(app, host=HOST, port=PORT, debug=False)


if __name__ == "__main__":
    main()
