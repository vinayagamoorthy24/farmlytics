"""
Farmlytics — Easy Development Runner
Starts the Farmlytics FastAPI backend server with live file reloading.
Run:
    python run.py
"""

import os
import uvicorn

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = int(os.getenv("PORT", "8000"))
    reload_enabled = os.getenv("RELOAD", "true").strip().lower() in ("1", "true", "yes")

    print("\n" + "=" * 70)
    print("🌾 Starting Farmlytics Decision Support & Market Intelligence System")
    print(f"🌐 Dashboard URL : http://{host}:{port}/analyzer.html")
    print(f"📖 API Docs URL  : http://{host}:{port}/docs")
    print(f"🔄 Live Reload   : {'Enabled (watching Python, HTML, JS, CSS, JSON)' if reload_enabled else 'Disabled'}")
    print("=" * 70 + "\n")

    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=reload_enabled,
        reload_includes=["*.html", "*.js", "*.css", "*.json"] if reload_enabled else None,
    )
