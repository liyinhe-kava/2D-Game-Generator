"""Entry point for Game Generator (development mode)."""
from app import app, socketio
from config import HOST, PORT, DEBUG

if __name__ == "__main__":
    print(r"""
╔══════════════════════════════════════════╗
║      Bigmake                             ║
║      Multiple AI Agents Collaboration    ║
║      MD2 Style Interface                 ║
╚══════════════════════════════════════════╝
    """)
    print(f"  Server: http://{HOST}:{PORT}")
    print()
    socketio.run(app, host=HOST, port=PORT, debug=DEBUG)
