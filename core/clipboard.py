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
    result = subprocess.run(
        ["wl-copy", "--type", "text/plain;charset=utf-8"], input=value,
        text=True, capture_output=True, timeout=5
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Clipboard write failed.")

def get_selected_text():
    return read_primary_selection() or read_clipboard()
