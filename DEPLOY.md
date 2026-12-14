# Put LonBridge online (PythonAnywhere, free plan)

These steps put LonBridge on a free public link:

```
https://YOURNAME.pythonanywhere.com
```

`YOURNAME` is the username you choose in step 1. Everywhere below,
**replace `YOURNAME` with your own username** (lower-case, exactly as you chose it).

The code is already prepared for the server. Nothing needs to be changed in it:

| What | Where |
|---|---|
| File paths work from any folder | `app.py`, `database.py` (based on the folder of `app.py`) |
| Debug mode off online | only on when `LONBRIDGE_DEBUG=1` (set by `run.bat`, `run.sh` and VS Code on your laptop) |
| Database created on the first start | `wsgi.py` calls `init_db()` |
| Reviewer PIN | read from `REVIEWER_PIN` (you set it in step 7) |
| Audio uploads | max 1 MB, real audio files only |
| Entry point for the server | `wsgi.py` |

---

## 1. Create a free account

1. Open <https://www.pythonanywhere.com> and click **Pricing & signup**.
2. Under the free plan, click **Create a Beginner account**.
3. Choose a **username**. It becomes your link (`https://YOURNAME.pythonanywhere.com`),
   so pick something short, e.g. `wasimkhan` or `lonbridge`.
4. Enter your email and a password, accept the terms, click **Register**.
5. Open the email from PythonAnywhere and click the confirmation link.

## 2. Open a Bash console and download the code

1. In the top menu, click **Consoles**.
2. Under *Start a new console*, click **Bash**. A black terminal opens in the browser.
3. Type this and press Enter (it copies your project from GitHub):

   ```bash
   git clone https://github.com/Wasimgtm/project-translator-.git
   ```

4. Check that it worked:

   ```bash
   ls project-translator-
   ```

   You should see `app.py`, `wsgi.py`, `requirements.txt`, `static`, `templates` ...

## 3. Create a virtualenv and install the requirements

Still in the same Bash console:

```bash
mkvirtualenv --python=/usr/bin/python3.12 lonbridge-venv
```

* This makes a separate Python 3.12 box called `lonbridge-venv`. When it is
  ready, the prompt starts with `(lonbridge-venv)`.
* If it says `python3.12` does not exist, use `/usr/bin/python3.13` instead,
  and choose **3.13** in step 4 too. Both work.

Then install Flask and the other packages (exact versions from `requirements.txt`):

```bash
cd ~/project-translator-
pip install -r requirements.txt
```

Wait until it says `Successfully installed ...`. You can leave the console open.

## 4. Add the web app (Web tab)

1. Click the **☰ menu → Web** (top right), or open <https://www.pythonanywhere.com/user/YOURNAME/webapps/>.
2. Click **Add a new web app**.
3. "Your web app's domain name": it shows `YOURNAME.pythonanywhere.com`. Click **Next**.
4. "Select a Python Web framework": click **Manual configuration**.
   (Not "Flask": that option would create a new empty app.)
5. "Select a Python version": click **Python 3.12** (the same version as step 3).
6. Click **Next**. The web app is created and you are on its settings page.

## 5. Set the code folder and the virtualenv

On the same Web tab page, scroll to the section **Code**:

1. **Source code:** click the path, type and press ✓:

   ```
   /home/YOURNAME/project-translator-
   ```

2. **Working directory:** set the same path:

   ```
   /home/YOURNAME/project-translator-
   ```

Scroll to the section **Virtualenv**:

3. Click **Enter path to a virtualenv, if desired**, type and press ✓:

   ```
   /home/YOURNAME/.virtualenvs/lonbridge-venv
   ```

## 6. Set static files

Scroll to the section **Static files** and click **Enter URL** / **Enter path**:

| URL | Directory |
|---|---|
| `/static/` | `/home/YOURNAME/project-translator-/static` |

Press ✓ after each one. (This lets PythonAnywhere send the CSS, JavaScript,
icons and recordings directly, which is faster.)

## 7. Edit the WSGI file (and set your reviewer PIN)

1. In the **Code** section, click the link next to **WSGI configuration file**.
   It looks like `/var/www/YOURNAME_pythonanywhere_com_wsgi.py`. An editor opens.
2. **Delete everything** in that file (Ctrl+A, then Delete).
3. Paste this text, then change **two things**: `YOURNAME`, and the PIN
   `change-this-pin` (choose your own PIN, e.g. 6 digits):

   ```python
   # PythonAnywhere WSGI file for LonBridge
   import os
   import sys

   # Reviewer PIN: needed to approve words and upload recordings.
   # It is written only here, never on GitHub.
   os.environ["REVIEWER_PIN"] = "change-this-pin"

   # The folder with app.py
   path = "/home/YOURNAME/project-translator-"
   if path not in sys.path:
       sys.path.insert(0, path)

   # wsgi.py creates the database (first start) and gives the Flask app
   from wsgi import application
   ```

4. Click **Save** (top right of the editor).

Keep the PIN secret: tell it only to the elder reviewers. Visitors do not need it.
To change it later, edit this line, Save, and Reload (step 9).

## 8. Turn on HTTPS

Back on the **Web** tab, scroll to the section **Security** and switch
**Force HTTPS** on. Now `http://` links are sent to `https://` automatically.
The microphone (recording) only works on `https://`.

## 9. Reload and open the link

1. Scroll to the top of the **Web** tab and click the big green button
   **Reload YOURNAME.pythonanywhere.com**.
2. Click the link `YOURNAME.pythonanywhere.com` at the top (or open
   `https://YOURNAME.pythonanywhere.com` in a new tab).
3. You should see the LonBridge home screen with *Khurumjari!*.
4. Test: Translate *thank you*. Then Contribute → *Approve* on a word: the PIN
   box appears; enter your PIN.
5. Tap **ⓘ** (top right): the About screen shows a QR code of your online link.

**If something is wrong** (e.g. "Something went wrong :-("), go to the Web tab,
section **Log files**, and open the **Error log**. The last lines say what failed.
The most common mistakes: `YOURNAME` not replaced, a different Python version in
step 3 and step 4, or a typing mistake in a path.

## 10. Update the site later

After you push new code to GitHub from your laptop:

1. **Consoles** → open your Bash console (or start a new **Bash** console).
2. Type:

   ```bash
   cd ~/project-translator-
   git pull
   ```

3. If `requirements.txt` changed, also run:

   ```bash
   workon lonbridge-venv
   pip install -r requirements.txt
   ```

4. **Web** tab → click **Reload YOURNAME.pythonanywhere.com**.

Your words database (`lonbridge.db`) and the recordings in `static/audio/` stay
on the server: `git pull` does not touch them (they are not in GitHub). New words
added to `data/words.csv` are added to the database automatically on the next start.

## 11. Keep the site running: renew every month

On the free plan the web app **stops after 1 month** unless you renew it.

* Once a month, log in, go to the **Web** tab, and click the button near the top
  that extends the expiry date, e.g. **"Run until 1 month from today"**. (The
  exact words can change. It is next to the text that shows the expiry date.)
* PythonAnywhere sends an email a few days before it expires.
* If you miss it, the site is switched off (your files are kept). Click the same
  button and it runs again.

Tip: put a monthly reminder in your phone calendar, e.g. on the 1st of each month.

## 12. Free plan limits

From PythonAnywhere's free-plan help page (checked December 2026):

| Limit | What it means for LonBridge |
|---|---|
| 1 web app, 1 web worker | One site. Requests are handled one at a time, so it can be slow if many people use it at once. Fine for a class demo. |
| 1-month expiry | Click the renew button every month (section 11). |
| 512 MiB disk | Plenty for the code and the database. Each recording is at most 1 MB. |
| 100 CPU-seconds per day for consoles | Only counts what you run in the Bash console (e.g. `pip install`), not visitors. |
| 2 consoles | Close old consoles if it says you have too many. |
| Restricted outgoing internet | The server can reach GitHub and PyPI only. LonBridge does not need anything else. (The Meetei Mayek font is loaded by the visitor's browser, not the server.) |
| Address `YOURNAME.pythonanywhere.com` | A custom domain needs a paid plan. |
| New accounts (since January 2026) | No MySQL and no scheduled tasks. LonBridge uses SQLite, so this does not matter. |

Sources: <https://help.pythonanywhere.com/pages/FreeAccountsFeatures/>,
<https://blog.pythonanywhere.com/221/>, <https://help.pythonanywhere.com/pages/Flask/>,
<https://help.pythonanywhere.com/pages/ForcingHTTPS/>, <https://help.pythonanywhere.com/pages/StaticFiles/>.

## Good to know

* **All visitors share one learner.** The prototype has no log-in, so every
  visitor's "Got it" taps count for the same "Demo Learner". The weekly chart is
  kept in each browser.
* **Words added by anyone are "pending"** until a reviewer approves them with the PIN.
* **Too many wrong PINs** from one address: that address must wait 10 minutes.
