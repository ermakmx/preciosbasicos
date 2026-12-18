# -*- coding: utf-8 -*-
"""Servidor local: corre la misma app Flask de app.py en el puerto 8765."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app import app

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8765, debug=False)
