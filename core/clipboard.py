import shutil
import subprocess

def _run_clipboard(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=5)
    if result.returncode != 0:
        return ""
    return result.stdout

def read_primary_selection() -> str:
    if not shutil.which("wl-paste"):
        raise RuntimeError("wl-paste is missing. Install it with: sudo apt install wl-clipboard")
    return _run_clipboard(["wl-paste", "--primary", "--no-newline"]).strip()

def read_clipboard() -> str:
    if not shutil.which("wl-paste"):
        raise RuntimeError("wl-paste is missing. Install it with: sudo apt install wl-clipboard")
    return _run_clipboard(["wl-paste", "--no-newline"]).strip()

def copy_text(text: str) -> None:
    if not shutil.which("wl-copy"):
        raise RuntimeError("wl-copy is missing. Install it with: sudo apt install wl-clipboard")
    result = subprocess.run(
        ["wl-copy", "--type", "text/plain;charset=utf-8"],
        input=text,
        text=True,
        capture_output=True,
        timeout=5,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Could not write to the Wayland clipboard.")

def get_selected_text() -> str:
    """Read the primary selection first; fall back to the regular clipboard."""
    selected = read_primary_selection()
    if selected:
        return selected
    return read_clipboard()
