"""wsgi.py - entry point for PythonAnywhere (or any WSGI server).

PythonAnywhere's own WSGI file (Web tab) only needs to set REVIEWER_PIN,
add this folder to sys.path and import `application` from here.
See DEPLOY.md for the exact text.

Debug mode is never switched on here: app.run() is not called, and the
LONBRIDGE_DEBUG setting is only used when you run `python app.py` locally.
"""
import sys
from pathlib import Path

# Make sure Python can find app.py, database.py, ... in this folder.
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import database                      # noqa: E402
from app import app as application   # noqa: E402  (the name the server looks for)

# Create lonbridge.db with its tables, words and lessons on first start.
database.init_db().close()
