"""
Verisurf Batch CATIA-to-STEP Converter with Validation (TEST VERSION)
=====================================================================
TEST: Uses API response-based waiting instead of fixed timers.
      Waits for Verisurf to reply with <success> before moving on.

For each CATIA file:
  1. Open CATIA file
  2. Save as STEP (.stp)
  3. Open new empty file
  4. Run Validate (compare STEP check vs CATIA source)
  5. Move to next file

Prerequisites:
  - Verisurf running with TCP API enabled (port 33666)
  - Python 3.x

Usage:
  python verisurf_batch_convert_TEST.py                          (uses INPUT_FOLDER below)
  python verisurf_batch_convert_TEST.py "C:\path\to\folder"      (drag folder onto .bat)
"""

import socket
import time
import os
import subprocess
import sys
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================
INPUT_FOLDER = r"C:\Users\khanhv\Desktop\2WBH02397-0003\CATPART_TEST"
OUTPUT_FOLDER = r"C:\Users\khanhv\Desktop\2WBH02397-0003\CATPART_TEST_OUTPUT"
VALIDATE_WAIT = 15       # Seconds to wait for validation to finish

HOST = "localhost"
PORT = 33666
RECV_SIZE = 65536

CATIA_EXTENSIONS = {".catpart"}


# ============================================================
# Keyboard & Mouse via PowerShell (no extra installs needed)
# ============================================================

def send_keys(keys):
    """Send keystrokes using PowerShell and WScript.Shell."""
    ps_cmd = f'(New-Object -ComObject WScript.Shell).SendKeys("{keys}")'
    subprocess.run(['powershell', '-command', ps_cmd],
                   capture_output=True, timeout=5)
    time.sleep(0.3)


def focus():
    """Switch focus to Verisurf (and its topmost dialog) using AppActivate, then click."""
    subprocess.run(
        ['powershell', '-command',
         '(New-Object -ComObject WScript.Shell).AppActivate("Verisurf")'],
        capture_output=True, timeout=5
    )
    time.sleep(0.3)
    ps_script = """
Add-Type -MemberDefinition '[DllImport("user32.dll")] public static extern void mouse_event(int f,int x,int y,int d,int i);' -Name U -Namespace W
[W.U]::mouse_event(2,0,0,0,0)
Start-Sleep -Milliseconds 50
[W.U]::mouse_event(4,0,0,0,0)
"""
    subprocess.run(['powershell', '-command', ps_script],
                   capture_output=True, timeout=5)
    time.sleep(0.3)


def enter():
    """Press Enter."""
    send_keys("{ENTER}")


def press_n():
    """Press N."""
    send_keys("n")


# ============================================================
# Verisurf API Client (TEST: response-based waiting)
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

    def _recv(self, timeout=2):
        """Read whatever data is available right now (with short timeout)."""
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

    def _wait_for_response(self, max_timeout=120):
        """Block until Verisurf sends a response containing <response>.
        Returns the response text. Times out after max_timeout seconds."""
        data = b""
        self.sock.settimeout(max_timeout)
        start = time.time()
        try:
            while True:
                chunk = self.sock.recv(RECV_SIZE)
                if not chunk:
                    break
                data += chunk
                text = data.decode("ascii", errors="replace")
                # Check if we have a complete response
                if "</response>" in text.lower():
                    elapsed = time.time() - start
                    print(f"  [RESPONSE] received in {elapsed:.1f}s")
                    self.sock.settimeout(60)
                    time.sleep(1)  # short delay to let Verisurf settle
                    return text
        except socket.timeout:
            elapsed = time.time() - start
            print(f"  [TIMEOUT] no response after {elapsed:.1f}s")
        self.sock.settimeout(60)
        return data.decode("ascii", errors="replace")

    def is_success(self, resp):
        return "<success>" in resp.lower() or "<success" in resp.lower()

    def send(self, cmd, wait_for_response=True):
        """Send a command. If wait_for_response=True, block until Verisurf replies."""
        print(f"  [API] {cmd[:80]}")
        self.sock.send(f"{cmd}\n".encode("ascii"))
        if wait_for_response:
            return self._wait_for_response()
        else:
            time.sleep(1)
            return self._recv()

    def file_open(self, filepath, dismiss_save=False):
        """Open a file. Waits for API response instead of fixed timer."""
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

        # Wait for Verisurf to respond (blocks until file is loaded)
        resp = self._wait_for_response(max_timeout=120)
        ok = self.is_success(resp)
        print(f"  [{'OK' if ok else 'FAIL'}] file_open: {os.path.basename(filepath)}")
        return ok

    def file_save(self, filepath):
        """Save file. Waits for API response instead of fixed timer."""
        resp = self.send(f'<file_save filename="{filepath}" />')
        ok = self.is_success(resp)
        print(f"  [{'OK' if ok else 'FAIL'}] file_save: {os.path.basename(filepath)}")
        return ok

    def new_file(self):
        resp = self.send('<command_passthrough category="Mastercam" command="OnFileNew" />')
        return self.is_success(resp)

    def open_validate(self):
        resp = self.send('<command_passthrough category="VS_TOOLS" command="m_Validate" />')
        return self.is_success(resp)


# ============================================================
# Main Batch Workflow
# ============================================================

def process_file(api, catia_path, step_path):
    """Process one CATIA file: convert to STEP, then validate."""
    basename = os.path.splitext(os.path.basename(catia_path))[0]

    # Step 1: Open CATIA file (dismiss "Save changes?" if it appears)
    print("\n  Step 1: Opening CATIA file...")
    if not api.file_open(catia_path, dismiss_save=True):
        return False, "Could not open CATIA file"

    # Step 2: Save as STEP (waits for API response, then waits for file on disk)
    print("\n  Step 2: Saving as STEP...")
    api.file_save(step_path)

    # Wait for the STEP file to actually appear and finish writing
    max_file_wait = 60  # seconds
    waited = 0
    last_size = -1
    while waited < max_file_wait:
        if os.path.exists(step_path):
            size = os.path.getsize(step_path)
            if size > 0 and size == last_size:
                # File exists and size stopped changing — done
                size_kb = size / 1024
                print(f"  [OK] STEP created: {size_kb:.1f} KB (after {waited}s)")
                break
            last_size = size
        time.sleep(1)
        waited += 1
        if waited % 10 == 0:
            print(f"  ... waiting for STEP file ({waited}s)")
    else:
        if os.path.exists(step_path):
            size_kb = os.path.getsize(step_path) / 1024
            print(f"  [WARN] STEP file may still be writing: {size_kb:.1f} KB")
        else:
            return False, "STEP file was not created"

    # Step 3: Open new empty file (waits for API response)
    print("\n  Step 3: Opening new file...")
    api.new_file()
    time.sleep(1)

    # Step 4: Click on Verisurf and press N to dismiss "Save changes?"
    print("  Step 4: Dismissing save prompt (click + N)...")
    focus()
    time.sleep(0.5)
    press_n()
    time.sleep(2)

    # Step 5: Open Validate dialog (waits for API response)
    print("\n  Step 5: Opening Validate dialog...")
    api.open_validate()
    time.sleep(1)

    # Snapshot existing PDFs in the STEP folder before validation starts
    step_dir = os.path.dirname(step_path)
    pdfs_before = set(f for f in os.listdir(step_dir) if f.lower().endswith('.pdf'))

    # Steps 6-8: Fill Validate dialog and start validation
    print("  Step 6: Setting Check file (STEP)...")
    print("  Step 7: Setting Source file (CATIA)...")
    print("  Step 8: Starting validation...")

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

    # Step 9: Wait for validation to finish by polling for a new PDF report.
    # Verisurf outputs a PDF in the STEP folder when validation completes.
    # While waiting, periodically press N to dismiss any "corrupt surface"
    # dialog that may pop up.
    print("  Step 9: Waiting for validation PDF report...")
    max_validate_wait = 300  # 5 minutes max
    waited = 0
    poll_interval = 3
    new_pdf = None

    while waited < max_validate_wait:
        time.sleep(poll_interval)
        waited += poll_interval

        # Check for a new PDF in the STEP folder
        pdfs_now = set(f for f in os.listdir(step_dir) if f.lower().endswith('.pdf'))
        new_pdfs = pdfs_now - pdfs_before
        if new_pdfs:
            new_pdf = new_pdfs.pop()
            print(f"  [OK] Validation complete! Report: {new_pdf} (after {waited}s)")
            break

        # Every poll, list ALL visible windows belonging to the Verisurf
        # process so we can find and dismiss dialog boxes.
        # DEBUG: prints window info so we can see what's there.
        ps_try_dismiss = """
Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;
using System.Collections.Generic;
public class WinInfo {
    public delegate bool ECB(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern bool EnumWindows(ECB cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int pid);
    [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr hDlg, int nID);
    [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    public static int targetPid = 0;
    public static int dismissed = 0;
    public static List<string> windows = new List<string>();
    public static bool CB(IntPtr h, IntPtr l) {
        if (!IsWindowVisible(h)) return true;
        int pid = 0;
        GetWindowThreadProcessId(h, out pid);
        if (pid != targetPid) return true;
        StringBuilder cls = new StringBuilder(256);
        GetClassName(h, cls, 256);
        StringBuilder ttl = new StringBuilder(256);
        GetWindowText(h, ttl, 256);
        string info = "class=" + cls.ToString() + " title=" + ttl.ToString();
        windows.Add(info);
        // Try to click No button (IDNO=7) on any window that has one
        IntPtr noBtn = GetDlgItem(h, 7);
        if (noBtn != IntPtr.Zero) {
            SendMessage(noBtn, 0x00F5, IntPtr.Zero, IntPtr.Zero);
            dismissed++;
            windows.Add("  -> CLICKED NO on this window");
        }
        return true;
    }
}
"@
$vs = Get-Process | Where-Object { $_.MainWindowTitle -like '*Verisurf*' } | Select-Object -First 1
if ($vs) {
    [WinInfo]::targetPid = $vs.Id
    [WinInfo]::dismissed = 0
    [WinInfo]::windows.Clear()
    [WinInfo]::EnumWindows([WinInfo+ECB]::CreateDelegate([WinInfo+ECB],[WinInfo],'CB'), [IntPtr]::Zero) | Out-Null
    foreach ($w in [WinInfo]::windows) { Write-Host $w }
    if ([WinInfo]::dismissed -gt 0) {
        Write-Host "DISMISSED:$([WinInfo]::dismissed)"
    }
} else {
    Write-Host "NO_PROCESS"
}
"""
        result = subprocess.run(['powershell', '-command', ps_try_dismiss],
                       capture_output=True, text=True, timeout=10)
        output = result.stdout.strip()
        if output:
            for line in output.split('\n'):
                line = line.strip()
                if line:
                    print(f"  [DEBUG] {line}")

        if waited % 15 == 0:
            print(f"  ... still validating ({waited}s)")
    else:
        print(f"  [WARN] No PDF detected after {max_validate_wait}s, continuing anyway")

    # Dismiss any final completion dialog (press Enter)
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

    return True, step_path


def main():
    print()
    print("  Verisurf Batch CATIA-to-STEP Converter + Validation")
    print("  (TEST VERSION: response-based waiting)")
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
    os.makedirs(step_dir, exist_ok=True)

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

            ok, detail = process_file(api, catia_path, step_path)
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
