"""অ্যাপ রিস্টার্ট (রিস্টোর বা Restore Default-এর পরে) এবং আগের কপি বন্ধ হওয়ার অপেক্ষা।"""

import logging
import time

from PySide6.QtCore import QCoreApplication, QProcess

from app.core.single_instance import send_to_running
from app.services.shell_integration import launcher_parts

log = logging.getLogger(__name__)


def restart_app() -> bool:
    """নতুন কপি চালু করে বর্তমানটি বন্ধ করে। নতুন কপি পুরনোটির বন্ধ হওয়ার অপেক্ষা করে।"""
    parts = launcher_parts()
    proc = QProcess()
    proc.setProgram(parts[0])
    proc.setArguments(parts[1:] + ["--restarted"])
    # নতুন কপি যেন এই প্রোগ্রামের কনসোল/পাইপ ধরে না রাখে
    proc.setStandardOutputFile(QProcess.nullDevice())
    proc.setStandardErrorFile(QProcess.nullDevice())
    ok = proc.startDetached()          # PySide6-এ শুধু True/False ফেরত দেয়
    if ok:
        log.info("অ্যাপ রিস্টার্ট হচ্ছে")
        QCoreApplication.quit()
    else:
        log.error("নতুন কপি চালু করা যায়নি")
    return bool(ok)


def wait_for_previous_instance(timeout_s: float = 8.0) -> None:
    """--restarted দিয়ে চালু হলে: আগের কপি পুরোপুরি বন্ধ না হওয়া পর্যন্ত অপেক্ষা।"""
    end = time.time() + timeout_s
    while time.time() < end and send_to_running("ping", timeout_ms=200):
        time.sleep(0.3)
