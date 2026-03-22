# Verisurf Batch Convert - Line by Line Explanation

This explains every single line of `verisurf_batch_convert.py` in plain English.
No programming knowledge required.

---

## Lines 1-19: The Big Comment at the Top

```python
"""
Verisurf Batch CATIA-to-STEP Converter with Validation
...
"""
```

Everything between the triple quotes `"""` is a **comment** — the computer completely ignores it. It's just a note for humans reading the code. This particular comment explains what the script does at a high level:

- Opens each CATIA file
- Saves it as a STEP file
- Runs validation (comparing the STEP against the original CATIA)
- Takes a screenshot of the result
- Moves on to the next file

---

## Lines 21-28: Loading Toolkits

```python
import socket
import time
import os
import subprocess
import shutil
import sys
import re
from pathlib import Path
```

Think of these like opening a toolbox before you start a job. Python comes with a bunch of built-in tools, but you have to tell it which ones you need. Here's what each one does:

| Line | What it loads | What it's for |
|------|--------------|---------------|
| `import socket` | Network communication tool | Lets the script talk to Verisurf over the network (like a walkie-talkie between two programs) |
| `import time` | Clock/timer tool | Lets the script pause and wait (e.g., "wait 5 seconds for this to finish") |
| `import os` | Operating system tool | Lets the script work with files and folders (check if a file exists, get file sizes, etc.) |
| `import subprocess` | Program launcher tool | Lets the script run other programs (specifically PowerShell commands) |
| `import shutil` | File copying tool | Lets the script copy files from one place to another |
| `import sys` | System info tool | Lets the script read command-line arguments (like when you drag a folder onto the .bat file) |
| `import re` | Pattern matching tool | Lets the script search text for patterns (used to find file paths in Verisurf's responses) |
| `from pathlib import Path` | Advanced folder tool | Lets the script search through folders and subfolders for files |

---

## Lines 30-41: Settings You Can Change

```python
INPUT_FOLDER = r"C:\Users\khanhv\Desktop\2WBH02397-0003\CATPART_TEST"
```
This is the folder where your CATIA files live. The `r` before the quotes means "raw string" — it tells Python to treat backslashes `\` as literal backslashes instead of special characters.

```python
OUTPUT_FOLDER = r"C:\Users\khanhv\Desktop\2WBH02397-0003\CATPART_TEST_OUTPUT"
```
This is where the converted STEP files, screenshots, and summary will be saved.

```python
VALIDATE_WAIT = 30
```
How many seconds to wait for validation to finish. (Note: the script also has a smarter polling system that checks every 2 seconds, so this number isn't heavily used anymore.)

```python
HOST = "localhost"
```
`"localhost"` means "this computer." The script talks to Verisurf on the same machine it's running on.

```python
PORT = 33666
```
The specific "channel" to talk to Verisurf on. Think of it like a radio frequency — Verisurf listens on channel 33666.

```python
RECV_SIZE = 65536
```
How many bytes (characters) to read at once when receiving a response from Verisurf. 65536 is 64 KB — plenty for any response.

```python
CATIA_EXTENSIONS = {".catpart"}
```
The file types to look for. The curly braces `{}` make this a "set" — a list of unique items. Right now it only looks for `.catpart` files. You could add `".catproduct"` here to also process those.

---

## Lines 44-61: The `send_keys` Function (Simulating Keyboard Input)

```python
def send_keys(keys):
```
`def` means "define a function" — it's like creating a reusable recipe. This recipe is called `send_keys` and it takes one ingredient: `keys` (the keystrokes you want to simulate).

```python
    ps_cmd = f'(New-Object -ComObject WScript.Shell).SendKeys("{keys}")'
```
This builds a PowerShell command as text. The `f` before the quotes means "formatted string" — Python will replace `{keys}` with whatever you passed in. The command tells Windows to simulate pressing those keys, as if a person typed them on the keyboard.

```python
    subprocess.run(['powershell', '-command', ps_cmd],
                   capture_output=True, timeout=5)
```
This actually runs that PowerShell command. `capture_output=True` means "don't show the output on screen." `timeout=5` means "give up if it takes more than 5 seconds."

```python
    time.sleep(0.3)
```
Wait 0.3 seconds (300 milliseconds). This gives the application time to process the keystroke before the script does anything else.

---

## Lines 64-82: The `focus` Function (Clicking on the Verisurf Window)

```python
def focus():
```
This function brings the Verisurf window to the front and clicks on it, making sure it's the active window that will receive keyboard input.

```python
    subprocess.run(
        ['powershell', '-command',
         '(New-Object -ComObject WScript.Shell).AppActivate("Verisurf")'],
        capture_output=True, timeout=5
    )
```
Runs a PowerShell command that says "find the window with 'Verisurf' in its title and bring it to the front." This is like clicking on Verisurf in the taskbar.

```python
    time.sleep(0.3)
```
Wait a moment for the window to actually come to the front.

```python
    ps_script = """
Add-Type -MemberDefinition '[DllImport("user32.dll")] public static extern void mouse_event(int f,int x,int y,int d,int i);' -Name U -Namespace W
[W.U]::mouse_event(2,0,0,0,0)
Start-Sleep -Milliseconds 50
[W.U]::mouse_event(4,0,0,0,0)
"""
```
This is a multi-line PowerShell script (everything between the triple quotes). It directly calls a Windows system function (`mouse_event`) to simulate a mouse click at the current cursor position. The `2` is "left button down" and `4` is "left button up" — together they make a click. This is why the script warns you to keep your cursor over the Verisurf window.

```python
    subprocess.run(['powershell', '-command', ps_script],
                   capture_output=True, timeout=5)
    time.sleep(0.3)
```
Run that click script, then wait 0.3 seconds.

---

## Lines 85-89: The `set_clipboard` Function

```python
def set_clipboard(text):
    subprocess.run(['powershell', '-command', f'Set-Clipboard -Value "{text}"'],
                   capture_output=True, timeout=5)
    time.sleep(0.2)
```
Copies text to your clipboard (just like Ctrl+C). This function isn't actually used in the current code, but it's there if needed. The PowerShell command `Set-Clipboard` puts whatever text you give it onto the Windows clipboard.

---

## Lines 92-106: Shortcut Functions for Common Keys

```python
def tab(n=1):
    for _ in range(n):
        send_keys("{TAB}")
        time.sleep(0.2)
```
Presses the Tab key `n` times. The `n=1` means "if you don't specify how many, press it once." The `for _ in range(n)` means "repeat this `n` times." The underscore `_` is a throwaway variable — we don't care about the loop counter, we just want to repeat.

```python
def enter():
    send_keys("{ENTER}")
```
Presses the Enter key once.

```python
def press_n():
    send_keys("n")
```
Presses the letter N once. Used to answer "No" to "Save changes?" dialogs.

---

## Lines 109-213: The `VerisurfAPI` Class (Talking to Verisurf)

A **class** is like a blueprint for a thing. This blueprint describes a "Verisurf communicator" — an object that knows how to connect to Verisurf, send it commands, and understand its responses.

### Lines 113-117: Setting Up

```python
class VerisurfAPI:
    def __init__(self, host=HOST, port=PORT):
        self.host = host
        self.port = port
        self.sock = None
```

`class VerisurfAPI:` starts defining the blueprint.

`def __init__` is a special function that runs when you create a new VerisurfAPI object. Think of it as the "initial setup." It stores:
- `self.host` — the computer to connect to (localhost = this computer)
- `self.port` — the channel to use (33666)
- `self.sock` — the actual connection, starts as `None` (nothing) until we connect

The word `self` means "this particular object." It's how the object refers to its own data.

### Lines 119-130: Connecting to Verisurf

```python
    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
```
Creates a new network socket (think of it as picking up a phone). `AF_INET` means "use internet-style addressing" and `SOCK_STREAM` means "use a reliable connection" (TCP).

```python
        self.sock.settimeout(60)
```
If Verisurf doesn't respond within 60 seconds, give up.

```python
        try:
            self.sock.connect((self.host, self.port))
```
`try:` means "attempt the following, and if something goes wrong, handle it gracefully instead of crashing." This line dials Verisurf's number (connects to localhost on port 33666).

```python
            welcome = self._recv()
            print(f"[CONNECTED] {welcome.strip()[:100]}")
            return True
```
Read Verisurf's welcome message, print the first 100 characters of it, and return `True` (meaning "success").

```python
        except ConnectionRefusedError:
            print("[ERROR] Cannot connect to Verisurf API.")
            print("  Is Verisurf running with API enabled on port 33666?")
            return False
```
If the connection fails (Verisurf isn't running or the API isn't enabled), print an error message and return `False` (meaning "failed").

### Lines 132-136: Disconnecting

```python
    def disconnect(self):
        if self.sock:
            self.sock.close()
            self.sock = None
            print("[DISCONNECTED]")
```
Hangs up the phone. `if self.sock:` checks that we actually have a connection before trying to close it.

### Lines 138-142: Sending a Command

```python
    def send(self, cmd, wait=2):
        print(f"  [API] {cmd[:80]}")
        self.sock.send(f"{cmd}\n".encode("ascii"))
        time.sleep(wait)
        return self._recv()
```
Sends a command to Verisurf:
1. Prints the command (first 80 characters) so you can see what's happening
2. Converts the command text to bytes (computers send bytes over networks, not text) and sends it, with a newline `\n` at the end
3. Waits `wait` seconds (default 2) for Verisurf to process it
4. Reads and returns Verisurf's response

### Lines 144-156: Receiving a Response

```python
    def _recv(self, timeout=2):
        data = b""
```
The `_` prefix is a convention meaning "this is an internal helper function." `b""` is an empty bytes object — think of it as an empty container to collect the response.

```python
        self.sock.settimeout(timeout)
        try:
            while True:
                chunk = self.sock.recv(RECV_SIZE)
                if not chunk:
                    break
                data += chunk
```
Sets a 2-second timeout, then loops: read up to 65536 bytes at a time, add them to our container. If we get nothing back (`not chunk`), stop. The `while True` means "keep doing this forever" — it only stops when `break` is hit or the timeout occurs.

```python
        except socket.timeout:
            pass
```
When the timeout happens (no more data coming), just move on. `pass` means "do nothing" — it's fine that we timed out, it just means we've read all the data.

```python
        self.sock.settimeout(60)
        return data.decode("ascii", errors="replace")
```
Reset the timeout back to 60 seconds for future operations, then convert the raw bytes back into readable text and return it.

### Lines 158-159: Checking if a Command Succeeded

```python
    def is_success(self, resp):
        return "<success>" in resp.lower() or "<success" in resp.lower()
```
Checks if Verisurf's response contains the word "success" (in XML tags). `.lower()` converts everything to lowercase so we don't miss it if Verisurf writes "SUCCESS" or "Success."

### Lines 161-186: Opening a File

```python
    def file_open(self, filepath, wait=15, dismiss_save=False):
```
Opens a file in Verisurf. Takes three parameters:
- `filepath` — the file to open
- `wait=15` — wait up to 15 seconds for it to load
- `dismiss_save=False` — whether to handle a "Save changes?" popup

```python
        self.sock.send(f'<file_open filename="{filepath}" />\n'.encode("ascii"))
```
Sends the open-file command to Verisurf in XML format.

```python
        if dismiss_save:
            time.sleep(2)
```
If we expect a "Save changes?" dialog, wait 2 seconds for it to appear.

```python
            ps_script = """
$wsh = New-Object -ComObject WScript.Shell
$wsh.AppActivate('Verisurf')
Start-Sleep -Milliseconds 500
$wsh.SendKeys('n')
"""
            subprocess.run(['powershell', '-command', ps_script],
                           capture_output=True, timeout=10)
```
Run a PowerShell script that:
1. Creates a keyboard/window control object (`WScript.Shell`)
2. Brings Verisurf to the front
3. Waits half a second
4. Presses N (for "No, don't save")

```python
            time.sleep(wait - 2)
```
Wait the remaining time for the file to load (15 - 2 = 13 seconds).

```python
        resp = self._recv()
        ok = self.is_success(resp)
        print(f"  [{'OK' if ok else 'FAIL'}] file_open: {os.path.basename(filepath)}")
        return ok
```
Read Verisurf's response, check if it succeeded, print the result, and return True or False. `os.path.basename(filepath)` extracts just the filename (e.g., `part.CATPart`) from the full path.

### Lines 188-192: Saving a File

```python
    def file_save(self, filepath, wait=15):
        resp = self.send(f'<file_save filename="{filepath}" />', wait=wait)
        ok = self.is_success(resp)
        print(f"  [{'OK' if ok else 'FAIL'}] file_save: {os.path.basename(filepath)}")
        return ok
```
Same pattern as file_open, but sends a save command instead. The file path determines the format — if it ends in `.stp`, Verisurf saves it as a STEP file.

### Lines 194-196: Creating a New Empty File

```python
    def new_file(self, wait=3):
        resp = self.send('<command_passthrough category="Mastercam" command="OnFileNew" />', wait=wait)
        return self.is_success(resp)
```
Tells Verisurf to start a new empty file (like clicking File > New). Uses `command_passthrough` because this goes through Verisurf's internal command system.

### Lines 198-200: Opening the Validate Dialog

```python
    def open_validate(self, wait=3):
        resp = self.send('<command_passthrough category="VS_TOOLS" command="m_Validate" />', wait=wait)
        return self.is_success(resp)
```
Opens Verisurf's Validate tool dialog box, which is used to compare two files.

### Lines 202-207: Taking a Screenshot

```python
    def screenshot(self, wait=5):
        resp = self.send("<screenshot />", wait=wait)
        match = re.search(r'[A-Za-z]:\\[^<>"]+\.png', resp, re.IGNORECASE)
        if match:
            return match.group(0)
        return None
```
Tells Verisurf to take a screenshot. Verisurf responds with the file path where it saved the screenshot. The `re.search(...)` line uses a pattern to find a Windows file path ending in `.png` within the response text. If found, return that path. If not, return `None` (nothing).

The pattern `r'[A-Za-z]:\\[^<>"]+\.png'` means: "A letter, then `:\`, then any characters that aren't `< > "`, then `.png`" — which matches paths like `C:\Users\...\screenshot.png`.

### Lines 209-212: Setting the Camera View

```python
    def set_view(self):
        self.send("<cadview_iso />", wait=0.2)
        self.send("<cadview_shaded />", wait=0.2)
        self.send("<cadview_fitscreen />", wait=0.5)
```
Sends three quick commands to Verisurf:
1. Switch to isometric view (3D angled view)
2. Turn on shaded rendering
3. Fit the model to fill the screen

This ensures screenshots look consistent.

---

## Lines 215-379: The `process_file` Function (Processing One CATIA File)

This is the main workhorse — it handles all the steps for converting and validating a single file.

### Line 219-221: Setup

```python
def process_file(api, catia_path, step_path, screenshot_dir):
    basename = os.path.splitext(os.path.basename(catia_path))[0]
```
The function takes four inputs:
- `api` — the VerisurfAPI connection
- `catia_path` — full path to the CATIA file
- `step_path` — where to save the STEP file
- `screenshot_dir` — folder for screenshots

`basename` extracts just the name without extension. For example, `C:\folder\part.CATPart` becomes `part`.

### Lines 223-226: Step 1 - Open the CATIA File

```python
    if not api.file_open(catia_path, dismiss_save=True):
        return False, "Could not open CATIA file"
```
Opens the CATIA file in Verisurf. `dismiss_save=True` means handle the "Save changes?" popup if it appears (which it will after the first file, since the previous file was modified). If opening fails, stop and report the error.

### Lines 228-235: Step 2 - Screenshot the CATIA Model

```python
    api.set_view()
    png = api.screenshot()
    if png and os.path.exists(png):
        dst = os.path.join(screenshot_dir, f"{basename}_01_CATIA.png")
        shutil.copy2(png, dst)
```
Sets up the camera view, takes a screenshot, then copies the screenshot file to the output folder with a name like `partname_01_CATIA.png`. `shutil.copy2` copies the file and preserves its timestamps.

### Lines 237-244: Step 3 - Save as STEP

```python
    api.file_save(step_path)
    if os.path.exists(step_path):
        size_kb = os.path.getsize(step_path) / 1024
        print(f"  [OK] STEP created: {size_kb:.1f} KB")
    else:
        return False, "STEP file was not created"
```
Saves the currently open file as STEP format (the file path ends in `.stp`). Then checks if the file was actually created on disk. If it exists, prints its size in kilobytes. If not, stops and reports failure. `:.1f` means "show 1 decimal place."

### Lines 246-256: Steps 4-5 - New File and Dismiss Save Dialog

```python
    api.new_file(wait=2)
    time.sleep(1)
```
Creates a new empty file in Verisurf (File > New). This triggers a "Save changes?" dialog because the current file was modified when we saved it as STEP.

```python
    focus()
    time.sleep(0.5)
    press_n()
    time.sleep(2)
```
Clicks on the Verisurf window to make sure it's active, then presses N to dismiss the "Save changes?" dialog (choosing "No, don't save"). Waits 2 seconds for the dialog to close and the new file to load.

### Lines 258-261: Step 6 - Open the Validate Dialog

```python
    api.open_validate(wait=3)
    time.sleep(1)
```
Opens Verisurf's Validate dialog box via the API, then waits 1 second for it to fully appear.

### Lines 263-277: Steps 7-9 Setup - Preparing the File Paths for Keyboard Input

```python
    step_escaped = step_path.replace("'", "''")
    catia_escaped = catia_path.replace("'", "''")
```
PowerShell uses single quotes `'` in strings. If the file path contains a single quote, we need to double it up `''` so PowerShell doesn't get confused (this is called "escaping").

```python
    step_sendkeys = step_escaped.replace('{', '{{').replace('}', '}}') ...
    catia_sendkeys = catia_escaped.replace('{', '{{').replace('}', '}}') ...
```
The `SendKeys` function treats certain characters as special commands. For example:
- `+` means Shift
- `^` means Ctrl
- `%` means Alt
- `~` means Enter
- `()` group keys
- `{}` wrap special key names

If any of these characters appear in a file path, we need to wrap them in `{{}}` so SendKeys treats them as literal characters, not commands. For example, a `+` in a folder name would be escaped to `{+}`.

### Lines 279-332: Steps 7-9 - The Big PowerShell Script (Filling Out the Validate Dialog)

This entire block is one PowerShell script that types file paths into the Validate dialog. It's done as one script so the focus stays on Verisurf the entire time. Let's go through it:

```powershell
$wsh = New-Object -ComObject WScript.Shell
$wsh.AppActivate('Verisurf')
Start-Sleep -Milliseconds 500
```
Create a keyboard controller, bring Verisurf to front, wait half a second.

```powershell
# Tab Tab to Check file field
$wsh.SendKeys('{TAB}')
Start-Sleep -Milliseconds 300
$wsh.SendKeys('{TAB}')
Start-Sleep -Milliseconds 300
```
Press Tab twice to move the cursor to the "Check file" text box in the Validate dialog.

```powershell
# Clear field - select all and delete before typing
$wsh.SendKeys('^a')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{DELETE}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{HOME}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('+{END}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{DELETE}')
Start-Sleep -Milliseconds 300
```
Clears whatever is currently in the text box using multiple methods to make sure it's completely empty:
1. `Ctrl+A` — select everything in the field
2. `Delete` — delete the selection
3. `Home` — move cursor to the very beginning (just in case)
4. `Shift+End` — select from cursor to end of field
5. `Delete` — delete again (catches anything left over)

```powershell
# Type STEP path
$wsh.SendKeys('{step_sendkeys}')
Start-Sleep -Milliseconds 500
```
Types the STEP file path into the now-empty "Check file" field character by character, as if someone is typing it on the keyboard.

```powershell
# Tab Tab to Source file field
$wsh.SendKeys('{TAB}')
Start-Sleep -Milliseconds 500
$wsh.SendKeys('{TAB}')
Start-Sleep -Milliseconds 1000
```
Press Tab twice to move to the "Source file" text box. Waits a full second because this field might take longer to become ready.

```powershell
# Clear field - try multiple methods to select all
$wsh.SendKeys('^a')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{DELETE}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{HOME}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('+{END}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{DELETE}')
Start-Sleep -Milliseconds 300
```
Same clearing process as above — select all, delete, home, shift+end, delete.

```powershell
# Type CATIA path
$wsh.SendKeys('{catia_sendkeys}')
Start-Sleep -Milliseconds 500
```
Types the CATIA file path into the "Source file" field.

```powershell
# Press Enter to start validation
$wsh.SendKeys('{ENTER}')
```
Presses Enter to click the OK/Start button and begin the validation process.

```python
    subprocess.run(['powershell', '-command', ps_script],
                   capture_output=True, timeout=30)
```
This line actually executes that entire PowerShell script. Gives it up to 30 seconds to finish.

### Lines 334-356: Step 10 - Waiting for Validation to Complete

```python
    max_wait = 300  # 5 minutes max
    poll_interval = 2
    waited = 0
```
Sets up a polling loop: check every 2 seconds, give up after 5 minutes (300 seconds).

```python
    while waited < max_wait:
        time.sleep(poll_interval)
        waited += poll_interval
```
`while` means "keep doing this as long as the condition is true." So: keep checking as long as we haven't exceeded 5 minutes. Each time through the loop, wait 2 seconds and add 2 to our counter.

```python
        try:
            api.sock.send(b"<version />\n")
            api.sock.settimeout(1)
            resp = api.sock.recv(RECV_SIZE).decode("ascii", errors="replace")
            api.sock.settimeout(60)
            if "<success>" in resp.lower():
                print(f"  [OK] Validation complete after ~{waited}s")
                break
```
Sends a simple "what version are you?" command to Verisurf. This is a lightweight way to check if Verisurf is done — while it's busy validating, it won't respond. If it does respond with "success," the validation is done and `break` exits the loop.

```python
        except socket.timeout:
            api.sock.settimeout(60)
            print(f"  ... still validating ({waited}s)")
            continue
```
If Verisurf doesn't respond within 1 second (timeout), it's still busy. Print a status message and `continue` back to the top of the loop to check again.

```python
    else:
        print(f"  [WARN] Timed out after {max_wait}s")
```
The `else` on a `while` loop is special in Python — it runs only if the loop finished normally (didn't `break`). So this only prints if we waited the full 5 minutes without getting a response.

### Lines 358-368: Dismissing the "OK" Dialog

```python
    ps_dismiss = """
$wsh = New-Object -ComObject WScript.Shell
$wsh.AppActivate('Verisurf')
Start-Sleep -Milliseconds 500
$wsh.SendKeys('{ENTER}')
"""
    subprocess.run(['powershell', '-command', ps_dismiss],
                   capture_output=True, timeout=10)
    time.sleep(2)
```
After validation completes, Verisurf shows an "OK" dialog. This brings Verisurf to the front and presses Enter to dismiss it.

### Lines 370-379: Step 11 - Screenshot the Validation Result

```python
    api.set_view()
    png = api.screenshot()
    if png and os.path.exists(png):
        dst = os.path.join(screenshot_dir, f"{basename}_02_VALIDATED.png")
        shutil.copy2(png, dst)
        print(f"  [OK] Saved: {dst}")

    return True, step_path
```
Sets up the camera view, takes a screenshot of the validation result, copies it to the output folder with a name like `partname_02_VALIDATED.png`. Then returns `True` (success) and the path to the STEP file.

---

## Lines 382-495: The `main` Function (Running the Whole Batch)

This is the "conductor" that orchestrates everything.

### Lines 382-386: Welcome Message

```python
def main():
    print()
    print("  Verisurf Batch CATIA-to-STEP Converter + Validation")
    print("  " + "=" * 50)
    print()
```
Prints a header. `"=" * 50` creates a line of 50 equal signs (like `==================================================`). `print()` with nothing prints a blank line.

### Lines 388-395: Figuring Out Which Folders to Use

```python
    if len(sys.argv) > 1:
        input_folder = sys.argv[1].strip().strip('"')
        output_folder = input_folder.rstrip("\\/") + "_OUTPUT"
    else:
        input_folder = INPUT_FOLDER
        output_folder = OUTPUT_FOLDER
```
`sys.argv` is a list of arguments passed to the script. `sys.argv[0]` is always the script name itself. If there's a second argument (`sys.argv[1]`), it means you dragged a folder onto the .bat file — use that folder. `.strip()` removes extra spaces, `.strip('"')` removes quotes that Windows sometimes adds.

If no folder was dragged, use the hardcoded `INPUT_FOLDER` and `OUTPUT_FOLDER` from the settings at the top.

The output folder name is created by taking the input folder and adding `_OUTPUT` to the end. `.rstrip("\\/")` removes any trailing slashes first.

### Lines 397-402: Checking the Input Folder Exists

```python
    if not os.path.isdir(input_folder):
        print(f"[ERROR] Input folder not found: {input_folder}")
        print("  Drag a folder onto the .bat file, or update INPUT_FOLDER in the script.")
        input("  Press Enter to exit...")
        return
```
If the input folder doesn't exist, print an error and wait for the user to press Enter before closing. `return` exits the function (ends the script).

### Lines 404-409: Creating Output Folders

```python
    os.makedirs(output_folder, exist_ok=True)
    step_dir = os.path.join(output_folder, "STEP_Files")
    screenshot_dir = os.path.join(output_folder, "Screenshots")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(screenshot_dir, exist_ok=True)
```
Creates the output folder structure:
```
OUTPUT_FOLDER/
  STEP_Files/      (converted STEP files go here)
  Screenshots/     (screenshots go here)
```
`os.makedirs` creates folders (and any parent folders needed). `exist_ok=True` means "don't complain if the folder already exists."

`os.path.join` puts folder paths together with the correct separator. For example, `os.path.join("C:\output", "STEP_Files")` becomes `C:\output\STEP_Files`.

### Lines 411-416: Finding All CATIA Files

```python
    catia_files = []
    for f in Path(input_folder).rglob("*"):
        if f.suffix.lower() in CATIA_EXTENSIONS:
            catia_files.append(str(f))
    catia_files.sort()
```
Creates an empty list, then searches through the input folder **and all its subfolders** (`rglob` = "recursive glob"). For every file found, checks if its extension (like `.catpart`) is in our list of CATIA extensions. If yes, adds it to the list. Finally, sorts the list alphabetically.

### Lines 418-422: Error If No Files Found

```python
    if not catia_files:
        print(f"[ERROR] No .CATPart/.CATProduct files found in: {input_folder}")
        print("  (searched all subfolders too)")
        input("  Press Enter to exit...")
        return
```
If the list is empty (no CATIA files found), print an error and exit.

### Lines 424-429: Listing What Was Found

```python
    print(f"  Found {len(catia_files)} CATIA file(s)")
    for f in catia_files:
        print(f"    - {os.path.basename(f)}")
    print(f"\n  Input:  {input_folder}")
    print(f"  Output: {output_folder}")
```
Prints how many files were found and lists each one. `len()` counts how many items are in a list.

### Lines 431-435: Connecting to Verisurf

```python
    api = VerisurfAPI()
    if not api.connect():
        input("  Press Enter to exit...")
        return
```
Creates a new VerisurfAPI object (using that blueprint we defined earlier) and tries to connect. If connection fails, exit.

### Lines 437-443: Warning the User

```python
    print("  WARNING: Leave your cursor over the Verisurf window!")
    print("  Do not touch mouse or keyboard while this runs.")
    input("  Press Enter to start batch processing...")
```
Warns the user and waits for them to press Enter before starting. This is important because the script simulates mouse clicks and keyboard input — if you move the mouse or type, it'll interfere.

### Lines 445-459: Processing Each File

```python
    results = []
```
Creates an empty list to track results (pass/fail for each file).

```python
    try:
        for i, catia_path in enumerate(catia_files, 1):
```
`for ... in enumerate(catia_files, 1)` loops through each CATIA file, with `i` being the count (starting at 1) and `catia_path` being the file path. `try:` sets up error handling.

```python
            basename = os.path.splitext(os.path.basename(catia_path))[0]
            step_path = os.path.join(step_dir, f"{basename}.stp")
```
Gets the file name without extension, then builds the output STEP file path. For example, `part.CATPart` becomes `STEP_Files\part.stp`.

```python
            print(f"{'='*60}")
            print(f"  [{i}/{len(catia_files)}] {os.path.basename(catia_path)}")
            print(f"{'='*60}")
```
Prints a header for each file, like `[1/5] part.CATPart`.

```python
            ok, detail = process_file(api, catia_path, step_path, screenshot_dir)
            status = "OK" if ok else "FAIL"
            results.append((basename, status, detail))
            print(f"\n  [{status}] {basename}")
```
Calls `process_file` (the big function we explained earlier) and stores the result. `ok, detail = ...` splits the two return values into separate variables.

### Lines 461-467: Error Handling

```python
    except KeyboardInterrupt:
        print("\n\n  [INTERRUPTED] Stopped by user.")
    except Exception as e:
        print(f"\n  [ERROR] {e}")
        raise
    finally:
        api.disconnect()
```
Three safety nets:
- `KeyboardInterrupt` — if you press Ctrl+C to cancel, print a message instead of crashing
- `Exception` — if anything else goes wrong, print the error and then `raise` it (show the full error details)
- `finally` — this ALWAYS runs, even if there was an error. It makes sure we disconnect from Verisurf no matter what.

### Lines 469-488: Printing and Saving the Summary

```python
    passed = sum(1 for _, s, _ in results if s == "OK")
    failed = sum(1 for _, s, _ in results if s == "FAIL")
    print(f"  Passed: {passed}  Failed: {failed}  Total: {len(results)}")
```
Counts how many files passed and failed. `sum(1 for ... if ...)` counts items in a list that match a condition.

```python
    summary = os.path.join(output_folder, "summary.txt")
    with open(summary, "w") as f:
        f.write(f"Verisurf Batch Conversion Summary\n")
        f.write(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Input: {input_folder}\n")
        f.write(f"Output: {output_folder}\n\n")
        for name, status, detail in results:
            f.write(f"  {status:6s}  {name}  ->  {detail}\n")
```
Creates a text file called `summary.txt` in the output folder with a record of what happened. `with open(...) as f` opens the file for writing and automatically closes it when done. `time.strftime(...)` gets the current date and time formatted nicely.

### Lines 490-495: The Very End

```python
    print()
    input("  Press Enter to exit...")


if __name__ == "__main__":
    main()
```
Waits for the user to press Enter before closing the window (so you can read the summary).

The last two lines are a Python convention: `if __name__ == "__main__"` means "if this script is being run directly (not imported by another script), call the `main()` function." It's the starting point — everything begins here.

---

## Overall Flow Summary

1. Read settings (input folder, output folder)
2. Find all `.CATPart` files in the input folder
3. Connect to Verisurf's API on port 33666
4. For each CATIA file:
   - Open it in Verisurf
   - Screenshot the 3D model
   - Save it as a STEP file
   - Open a new blank file (dismiss "save changes?" popup)
   - Open the Validate dialog
   - Type the STEP path into the "Check file" field
   - Type the CATIA path into the "Source file" field
   - Press Enter to start validation
   - Wait for validation to finish (checking every 2 seconds)
   - Dismiss the "OK" dialog
   - Screenshot the validation result
5. Disconnect from Verisurf
6. Print and save a summary of all results
