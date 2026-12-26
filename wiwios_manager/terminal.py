"""Continuar una operación en una terminal, donde pacman puede preguntar."""

import os
import shutil
import subprocess

# terminal -> argumentos que preceden al comando
TERMINALS = {
    "kitty": [], "foot": [], "alacritty": ["-e"], "ghostty": ["-e"],
    "wezterm": ["start", "--"], "konsole": ["-e"], "gnome-terminal": ["--"],
    "xterm": ["-e"],
}
# Los argumentos llegan como "$@": la shell nunca los interpreta.
SCRIPT = 'sudo "$@"; printf "\\n[Enter] "; read -r _'


def find():
    preferred = os.path.basename(os.environ.get("TERMINAL", ""))
    for name in [preferred, *TERMINALS]:
        if name in TERMINALS and shutil.which(name):
            return name
    return None


def pacman_args(command):
    """Convierte el comando con pkexec en uno interactivo (sin --noconfirm)."""
    return [a for a in command[1:] if a != "--noconfirm"]


def command_line(terminal, args):
    return [terminal, *TERMINALS[terminal], "sh", "-c", SCRIPT, "sh", *args]


def open_terminal(args):
    terminal = find()
    if not terminal:
        return False
    subprocess.Popen(command_line(terminal, args), start_new_session=True)
    return True
