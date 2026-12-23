#!/bin/zsh
cd "$(dirname "$0")" || exit 1

PYTHON=""
if command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON="python"
fi

if [ -z "$PYTHON" ]; then
    echo "Python was not found."
    echo "Install Python 3.12 from python.org or with Homebrew:"
    echo "  brew install python"
    read -r "?Press Enter to close..."
    exit 1
fi

"$PYTHON" -c "import pygame" >/dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "Installing game dependencies..."
    "$PYTHON" -m pip install -r "$PWD/requirements.txt"
    if [ $? -ne 0 ]; then
        echo "Dependency installation failed."
        read -r "?Press Enter to close..."
        exit 1
    fi
fi

"$PYTHON" "$PWD/main.py"
