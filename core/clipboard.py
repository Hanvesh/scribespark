import shutil
import subprocess

def _run(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=5)
    return result.stdout if result.returncode == 0 else ""

def read_primary_selection():
    if not shutil.which("wl-paste"):
        raise RuntimeError("Install wl-clipboard: sudo apt install wl-clipboard")
    return _run(["wl-paste", "--primary", "--no-newline"]).strip()

def read_clipboard():
    if not shutil.which("wl-paste"):
        raise RuntimeError("Install wl-clipboard: sudo apt install wl-clipboard")
    return _run(["wl-paste", "--no-newline"]).strip()

def copy_text(value):
    if not shutil.which("wl-copy"):
        raise RuntimeError("Install wl-clipboard: sudo apt install wl-clipboard")
    try:
        result = subprocess.run(
            ["wl-copy", "--type", "text/plain;charset=utf-8"],
            input=value,
            text=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Clipboard write timed out.") from exc
    except OSError as exc:
        raise RuntimeError(f"Clipboard write failed: {exc}") from exc
    if result.returncode:
        raise RuntimeError("Clipboard write failed.")

def get_selected_text():
    return read_primary_selection() or read_clipboard()
