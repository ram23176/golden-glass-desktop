"""লগিং সেটআপ — Error হলে কারণ খুঁজে পেতে লগ ফাইল খুব কাজে লাগে।
লগ ফাইল: %LOCALAPPDATA%\\GoldenGlassDesktop\\logs\\goldenglass.log"""

import logging
import sys
from logging.handlers import RotatingFileHandler

from app.core.paths import LOG_DIR


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()

    # সর্বোচ্চ ১ MB × ৩টি ফাইল — ডিস্ক ভরে যাবে না
    file_handler = RotatingFileHandler(
        LOG_DIR / "goldenglass.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    # EXE (উইন্ডো মোড) বা pythonw-তে কনসোল থাকে না — তখন শুধু ফাইলে লেখা
    if sys.stderr is not None:
        console = logging.StreamHandler()
        console.setFormatter(fmt)
        root.addHandler(console)

    return logging.getLogger("goldenglass")
