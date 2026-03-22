"""
Verisurf Batch CATIA-to-STEP Converter with Validation
========================================================
For each CATIA file:
  1. Open CATIA file
  2. Save as STEP (.stp)
  3. Open new empty file
  4. Run Validate (compare STEP check vs CATIA source)
  5. Screenshot the result
  6. Move to next file

Prerequisites:
  - Verisurf running with TCP API enabled (port 33666)
  - Python 3.x

Usage:
  python verisurf_batch_convert.py                          (uses INPUT_FOLDER below)
  python verisurf_batch_convert.py "C:\path\to\folder"      (drag folder onto .bat)
"""

import socket
import time
import os
import subprocess
import shutil
import sys
import re
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================
INPUT_FOLDER = r"C:\Users\khanhv\Desktop\2WBH02397-0003\CATPART_TEST"
OUTPUT_FOLDER = r"C:\Users\khanhv\Desktop\2WBH02397-0003\CATPART_TEST_OUTPUT"
VALIDATE_WAIT = 30       # Seconds to wait for validation to finish

HOST = "localhost"
PORT = 33666
RECV_SIZE = 65536

CATIA_EXTENSIONS = {".catpart"}


# ============================================================
# Keyboard & Mouse via PowerShell (no extra installs needed)
# ============================================================

def send_keys(keys):
    """Send keystrokes using PowerShell and WScript.Shell.

    Special keys:
      {TAB}    = Tab
      {ENTER}  = Enter
      ^v       = Ctrl+V
      n        = letter N
    See: https://learn.microsoft.com/en-us/dotnet/api/system.windows.forms.sendkeys
    """
    ps_cmd = f'(New-Object -ComObject WScript.Shell).SendKeys("{keys}")'
    subprocess.run(['powershell', '-command', ps_cmd],
                   capture_output=True, timeout=5)
    time.sleep(0.3)


def focus():
    """Switch focus to Verisurf (and its topmost dialog) using AppActivate, then click."""
    # AppActivate focuses the topmost dialog belonging to the matched window
    subprocess.run(
        ['powershell', '-command',
         '(New-Object -ComObject WScript.Shell).AppActivate("Verisurf")'],
        capture_output=True, timeout=5
    )
    time.sleep(0.3)
    # Click as backup to make sure the dialog accepts input
    ps_script = """
Add-Type -MemberDefinition '[DllImport("user32.dll")] public static extern void mouse_event(int f,int x,int y,int d,int i);' -Name U -Namespace W
[W.U]::mouse_event(2,0,0,0,0)
Start-Sleep -Milliseconds 50
[W.U]::mouse_event(4,0,0,0,0)
"""
    subprocess.run(['powershell', '-command', ps_script],
                   capture_output=True, timeout=5)
    time.sleep(0.3)


def set_clipboard(text):
    """Set Windows clipboard text."""
    subprocess.run(['powershell', '-command', f'Set-Clipboard -Value "{text}"'],
                   capture_output=True, timeout=5)
    time.sleep(0.2)


def tab(n=1):
    """Press Tab n times."""
    for _ in range(n):
        send_keys("{TAB}")
        time.sleep(0.2)


def enter():
    """Press Enter."""
    send_keys("{ENTER}")


def press_n():
    """Press N."""
    send_keys("n")


# ============================================================
# Verisurf API Client
# ============================================================

class VerisurfAPI:
    def __init__(self, host=HOST, port=PORT):
        self.host = host
        self.port = port
        self.sock = None

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(60)
        try:
            self.sock.connect((self.host, self.port))
            welcome = self._recv()
            print(f"[CONNECTED] {welcome.strip()[:100]}")
            return True
        except ConnectionRefusedError:
            print("[ERROR] Cannot connect to Verisurf API.")
            print("  Is Verisurf running with API enabled on port 33666?")
            return False

    def disconnect(self):
        if self.sock:
            self.sock.close()
            self.sock = None
            print("[DISCONNECTED]")

    def send(self, cmd, wait=2):
        print(f"  [API] {cmd[:80]}")
        self.sock.send(f"{cmd}\n".encode("ascii"))
        time.sleep(wait)
        return self._recv()

    def _recv(self, timeout=2):
        data = b""
        self.sock.settimeout(timeout)
        try:
            while True:
                chunk = self.sock.recv(RECV_SIZE)
                if not chunk:
                    break
                data += chunk
        except socket.timeout:
            pass
        self.sock.settimeout(60)
        return data.decode("ascii", errors="replace")

    def is_success(self, resp):
        return "<success>" in resp.lower() or "<success" in resp.lower()

    def file_open(self, filepath, wait=15, dismiss_save=False):
        """Open a file. If dismiss_save=True, press N during load to handle Save dialog."""
        print(f"  [API] <file_open filename=\"{filepath}\" />")
        self.sock.send(f'<file_open filename="{filepath}" />\n'.encode("ascii"))

        if dismiss_save:
            # Give Verisurf a moment to show the Save dialog
            time.sleep(2)
            # Focus Verisurf and press N to dismiss "Save changes?"
            ps_script = """
$wsh = New-Object -ComObject WScript.Shell
$wsh.AppActivate('Verisurf')
Start-Sleep -Milliseconds 500
$wsh.SendKeys('n')
"""
            subprocess.run(['powershell', '-command', ps_script],
                           capture_output=True, timeout=10)
            # Wait for file to actually load
            time.sleep(wait - 2)
        else:
            time.sleep(wait)

        resp = self._recv()
        ok = self.is_success(resp)
        print(f"  [{'OK' if ok else 'FAIL'}] file_open: {os.path.basename(filepath)}")
        return ok

    def file_save(self, filepath, wait=15):
        resp = self.send(f'<file_save filename="{filepath}" />', wait=wait)
        ok = self.is_success(resp)
        print(f"  [{'OK' if ok else 'FAIL'}] file_save: {os.path.basename(filepath)}")
        return ok

    def new_file(self, wait=3):
        resp = self.send('<command_passthrough category="Mastercam" command="OnFileNew" />', wait=wait)
        return self.is_success(resp)

    def open_validate(self, wait=3):
        resp = self.send('<command_passthrough category="VS_TOOLS" command="m_Validate" />', wait=wait)
        return self.is_success(resp)

    def screenshot(self, wait=5):
        resp = self.send("<screenshot />", wait=wait)
        match = re.search(r'[A-Za-z]:\\[^<>"]+\.png', resp, re.IGNORECASE)
        if match:
            return match.group(0)
        return None

    def set_view(self):
        self.send("<cadview_iso />", wait=0.2)
        self.send("<cadview_shaded />", wait=0.2)
        self.send("<cadview_fitscreen />", wait=0.5)


# ============================================================
# Main Batch Workflow
# ============================================================

def process_file(api, catia_path, step_path, screenshot_dir):
    """Process one CATIA file: convert to STEP, validate, screenshot."""
    basename = os.path.splitext(os.path.basename(catia_path))[0]

    # Step 1: Open CATIA file (dismiss "Save changes?" if it appears)
    print("\n  Step 1: Opening CATIA file...")
    if not api.file_open(catia_path, dismiss_save=True):
        return False, "Could not open CATIA file"

    # Step 2: Screenshot the CATIA model
    print("\n  Step 2: Screenshot CATIA model...")
    api.set_view()
    png = api.screenshot()
    if png and os.path.exists(png):
        dst = os.path.join(screenshot_dir, f"{basename}_01_CATIA.png")
        shutil.copy2(png, dst)
        print(f"  [OK] Saved: {dst}")

    # Step 3: Save as STEP
    print("\n  Step 3: Saving as STEP...")
    api.file_save(step_path)
    if os.path.exists(step_path):
        size_kb = os.path.getsize(step_path) / 1024
        print(f"  [OK] STEP created: {size_kb:.1f} KB")
    else:
        return False, "STEP file was not created"

    # Step 4: Open new empty file (triggers "Save changes?" dialog)
    print("\n  Step 4: Opening new file...")
    api.new_file(wait=2)
    time.sleep(1)

    # Step 5: Click on Verisurf and press N to dismiss "Save changes?"
    print("  Step 5: Dismissing save prompt (click + N)...")
    focus()
    time.sleep(0.5)
    press_n()
    time.sleep(2)

    # Step 6: Open Validate dialog
    print("\n  Step 6: Opening Validate dialog...")
    api.open_validate(wait=3)
    time.sleep(1)

    # Steps 7-9: Fill Validate dialog and start validation
    # Done in ONE PowerShell call so focus never leaves Verisurf
    print("  Step 7: Setting Check file (STEP)...")
    print("  Step 8: Setting Source file (CATIA)...")
    print(f"  Step 9: Starting validation (waiting {VALIDATE_WAIT}s)...")

    # Escape backslashes and quotes for PowerShell
    step_escaped = step_path.replace("'", "''")
    catia_escaped = catia_path.replace("'", "''")

    # SendKeys treats certain chars as special: +^%~(){}
    # Must escape them. Backslash is NOT special in SendKeys.
    # Braces: {{ = literal {, }} = literal }
    # Others: {(} = literal (, {)} = literal ), {+} = literal +, etc.
    # IMPORTANT: escape { and } FIRST, then the others — so the {X} wrappers
    # added for ()+^%~ don't get double-escaped.
    step_sendkeys = step_escaped.replace('{', '{{').replace('}', '}}').replace('(', '{(}').replace(')', '{)}').replace('+', '{+}').replace('^', '{^}').replace('%', '{%}').replace('~', '{~}')
    catia_sendkeys = catia_escaped.replace('{', '{{').replace('}', '}}').replace('(', '{(}').replace(')', '{)}').replace('+', '{+}').replace('^', '{^}').replace('%', '{%}').replace('~', '{~}')

    ps_script = f"""
$wsh = New-Object -ComObject WScript.Shell
$wsh.AppActivate('Verisurf')
Start-Sleep -Milliseconds 500

# Tab Tab to Check file field
$wsh.SendKeys('{{TAB}}')
Start-Sleep -Milliseconds 300
$wsh.SendKeys('{{TAB}}')
Start-Sleep -Milliseconds 300

# Clear field - select all and delete before typing
$wsh.SendKeys('^a')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{{DELETE}}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{{HOME}}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('+{{END}}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{{DELETE}}')
Start-Sleep -Milliseconds 300

# Type STEP path
$wsh.SendKeys('{step_sendkeys}')
Start-Sleep -Milliseconds 500

# Tab Tab to Source file field
$wsh.SendKeys('{{TAB}}')
Start-Sleep -Milliseconds 500
$wsh.SendKeys('{{TAB}}')
Start-Sleep -Milliseconds 1000

# Clear field - try multiple methods to select all
$wsh.SendKeys('^a')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{{DELETE}}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{{HOME}}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('+{{END}}')
Start-Sleep -Milliseconds 200
$wsh.SendKeys('{{DELETE}}')
Start-Sleep -Milliseconds 300

# Type CATIA path
$wsh.SendKeys('{catia_sendkeys}')
Start-Sleep -Milliseconds 500

# Press Enter to start validation
$wsh.SendKeys('{{ENTER}}')
"""
    subprocess.run(['powershell', '-command', ps_script],
                   capture_output=True, timeout=30)

    # Step 10: Wait for validation to finish
    print(f"  Step 10: Waiting {VALIDATE_WAIT}s for validation to complete...")
    for sec in range(VALIDATE_WAIT):
        time.sleep(1)
        if (sec + 1) % 10 == 0:
            print(f"  ... {sec + 1}s / {VALIDATE_WAIT}s")
    print(f"  [OK] Waited {VALIDATE_WAIT}s for validation")

    # Dismiss the completion dialog (press Enter)
    time.sleep(1)
    ps_dismiss = """
$wsh = New-Object -ComObject WScript.Shell
$wsh.AppActivate('Verisurf')
Start-Sleep -Milliseconds 500
$wsh.SendKeys('{ENTER}')
"""
    subprocess.run(['powershell', '-command', ps_dismiss],
                   capture_output=True, timeout=10)
    time.sleep(2)

    # Step 11: Screenshot the validation result
    print("\n  Step 11: Screenshot validation result...")
    api.set_view()
    png = api.screenshot()
    if png and os.path.exists(png):
        dst = os.path.join(screenshot_dir, f"{basename}_02_VALIDATED.png")
        shutil.copy2(png, dst)
        print(f"  [OK] Saved: {dst}")

    return True, step_path


def main():
    print()
    print("  Verisurf Batch CATIA-to-STEP Converter + Validation")
    print("  " + "=" * 50)
    print()

    # Use command-line argument if provided (drag-and-drop), else use config
    if len(sys.argv) > 1:
        input_folder = sys.argv[1].strip().strip('"')
        # Create output folder next to input folder
        output_folder = input_folder.rstrip("\\/") + "_OUTPUT"
    else:
        input_folder = INPUT_FOLDER
        output_folder = OUTPUT_FOLDER

    # Validate input
    if not os.path.isdir(input_folder):
        print(f"[ERROR] Input folder not found: {input_folder}")
        print("  Drag a folder onto the .bat file, or update INPUT_FOLDER in the script.")
        input("  Press Enter to exit...")
        return

    # Create output folders
    os.makedirs(output_folder, exist_ok=True)
    step_dir = os.path.join(output_folder, "STEP_Files")
    screenshot_dir = os.path.join(output_folder, "Screenshots")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(screenshot_dir, exist_ok=True)

    # Find CATIA files (recursively searches subfolders)
    catia_files = []
    for f in Path(input_folder).rglob("*"):
        if f.suffix.lower() in CATIA_EXTENSIONS:
            catia_files.append(str(f))
    catia_files.sort()

    if not catia_files:
        print(f"[ERROR] No .CATPart/.CATProduct files found in: {input_folder}")
        print("  (searched all subfolders too)")
        input("  Press Enter to exit...")
        return

    print(f"  Found {len(catia_files)} CATIA file(s)")
    for f in catia_files:
        print(f"    - {os.path.basename(f)}")
    print(f"\n  Input:  {input_folder}")
    print(f"  Output: {output_folder}")
    print()

    # Connect to Verisurf
    api = VerisurfAPI()
    if not api.connect():
        input("  Press Enter to exit...")
        return

    # Warn user
    print()
    print("  WARNING: Leave your cursor over the Verisurf window!")
    print("  Do not touch mouse or keyboard while this runs.")
    print()
    input("  Press Enter to start batch processing...")
    print()

    results = []

    try:
        for i, catia_path in enumerate(catia_files, 1):
            basename = os.path.splitext(os.path.basename(catia_path))[0]
            step_path = os.path.join(step_dir, f"{basename}.stp")

            print(f"{'='*60}")
            print(f"  [{i}/{len(catia_files)}] {os.path.basename(catia_path)}")
            print(f"{'='*60}")

            ok, detail = process_file(api, catia_path, step_path, screenshot_dir)
            status = "OK" if ok else "FAIL"
            results.append((basename, status, detail))
            print(f"\n  [{status}] {basename}")

    except KeyboardInterrupt:
        print("\n\n  [INTERRUPTED] Stopped by user.")
    except Exception as e:
        print(f"\n  [ERROR] {e}")
        raise
    finally:
        api.disconnect()

    # Summary
    print(f"\n{'='*60}")
    print("  BATCH COMPLETE")
    print(f"{'='*60}")
    passed = sum(1 for _, s, _ in results if s == "OK")
    failed = sum(1 for _, s, _ in results if s == "FAIL")
    print(f"  Passed: {passed}  Failed: {failed}  Total: {len(results)}")
    print(f"  STEP files:   {step_dir}")
    print(f"  Screenshots:  {screenshot_dir}")

    # Save summary
    summary = os.path.join(output_folder, "summary.txt")
    with open(summary, "w") as f:
        f.write(f"Verisurf Batch Conversion Summary\n")
        f.write(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Input: {input_folder}\n")
        f.write(f"Output: {output_folder}\n\n")
        for name, status, detail in results:
            f.write(f"  {status:6s}  {name}  ->  {detail}\n")
    print(f"  Summary:      {summary}")

    print()
    input("  Press Enter to exit...")


if __name__ == "__main__":
    main()
