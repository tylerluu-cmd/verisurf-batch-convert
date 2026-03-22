"""
Verisurf API Live Test Script
==============================
Run this on the Verisurf machine with Verisurf open and API enabled.
No configuration needed - it auto-discovers what works.

Usage:
  python verisurf_live_test.py

Prerequisites:
  1. Verisurf is running
  2. API is enabled: Preferences -> API/SDK -> Enable TCP on port 33666
"""

import socket
import time
import os
import sys
import xml.etree.ElementTree as ET

HOST = "localhost"
PORT = 33666
RECV_SIZE = 65536

# ============================================================
# Connection & Communication
# ============================================================

class VerisurfConnection:
    def __init__(self):
        self.sock = None
        self.request_id = 0

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(30)
        try:
            self.sock.connect((HOST, PORT))
            welcome = self._recv(timeout=5)
            return True, welcome.strip()
        except ConnectionRefusedError:
            return False, "Connection refused - is Verisurf running with API enabled?"
        except socket.timeout:
            return False, "Connection timed out"
        except Exception as e:
            return False, str(e)

    def send(self, cmd, wait=2, extra_wait=0):
        """Send XML command, return (raw_response, parsed_xml_or_None)."""
        self.request_id += 1
        self.sock.send(f"{cmd}\n".encode("ascii"))
        time.sleep(wait)
        raw = self._recv(timeout=3 + extra_wait)
        # Try to parse XML
        parsed = None
        try:
            # Response may have multiple <response> blocks; wrap in root
            wrapped = f"<root>{raw}</root>"
            root = ET.fromstring(wrapped)
            parsed = root
        except ET.ParseError:
            pass
        return raw, parsed

    def _recv(self, timeout=5):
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
        self.sock.settimeout(30)
        return data.decode("ascii", errors="replace")

    def close(self):
        if self.sock:
            self.sock.close()


def check_success(raw):
    """Check if response contains <success>."""
    return "<success>" in raw.lower()


def extract_data(raw):
    """Pull text from <data>...</data> tag."""
    try:
        wrapped = f"<root>{raw}</root>"
        root = ET.fromstring(wrapped)
        for data_el in root.iter("data"):
            text = data_el.text
            if text:
                return text.strip()
            # data might contain child elements (like command_list)
            children = list(data_el)
            if children:
                return ", ".join(c.tag for c in children)
    except ET.ParseError:
        pass
    return None


def extract_error(raw):
    """Pull error info from response."""
    try:
        wrapped = f"<root>{raw}</root>"
        root = ET.fromstring(wrapped)
        for err in root.iter("error"):
            code = err.find("error_code")
            msg = err.find("error_message")
            parts = []
            if code is not None and code.text:
                parts.append(f"Code {code.text}")
            if msg is not None and msg.text:
                parts.append(msg.text)
            if parts:
                return " - ".join(parts)
            return ET.tostring(err, encoding="unicode")
    except ET.ParseError:
        pass
    return None


# ============================================================
# Test Runner
# ============================================================

def header(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def result_line(name, passed, detail=""):
    icon = "PASS" if passed else "FAIL"
    color_start = "\033[92m" if passed else "\033[91m"
    color_end = "\033[0m"
    detail_str = f"  ({detail})" if detail else ""
    print(f"  {color_start}[{icon}]{color_end}  {name}{detail_str}")
    return (name, passed, detail)


def run_tests():
    results = []

    # ---- CONNECT ----
    header("CONNECTING TO VERISURF API")
    api = VerisurfConnection()
    ok, msg = api.connect()
    if not ok:
        print(f"\n  FAILED: {msg}")
        print("\n  Checklist:")
        print("    1. Is Verisurf running?")
        print("    2. Go to: Preferences -> API/SDK")
        print("    3. Enable TCP socket on port 33666")
        print("    4. Restart Verisurf if you just changed the setting")
        return
    print(f"  Connected! Server says: {msg[:120]}")

    # ---- PHASE 1: Safe read-only commands (no files needed) ----
    header("PHASE 1: Basic API Commands (safe, read-only)")

    # Test: version
    print("\n--- version ---")
    raw, _ = api.send("<version />")
    ok = check_success(raw)
    data = extract_data(raw)
    results.append(result_line("version", ok, f"v{data}" if data else ""))
    if not ok:
        print(f"    Raw: {raw[:300]}")

    # Test: command_list
    print("\n--- command_list ---")
    raw, _ = api.send("<command_list />")
    ok = check_success(raw)
    data = extract_data(raw)
    cmd_count = data.count(",") + 1 if data else 0
    results.append(result_line("command_list", ok, f"{cmd_count} commands" if cmd_count else ""))
    if ok and data:
        print(f"    Available: {data[:200]}...")

    # Test: system_get (install dir)
    print("\n--- system_get install ---")
    raw, _ = api.send('<system_get name="install" />')
    ok = check_success(raw)
    data = extract_data(raw)
    results.append(result_line("system_get(install)", ok, data or ""))
    install_dir = data

    # Test: system_get (user dir)
    print("\n--- system_get user ---")
    raw, _ = api.send('<system_get name="user" />')
    ok = check_success(raw)
    data = extract_data(raw)
    results.append(result_line("system_get(user)", ok, data or ""))
    user_dir = data

    # Test: system_get (shared dir)
    print("\n--- system_get shared ---")
    raw, _ = api.send('<system_get name="shared" />')
    ok = check_success(raw)
    data = extract_data(raw)
    results.append(result_line("system_get(shared)", ok, data or ""))

    # ---- PHASE 2: View commands ----
    header("PHASE 2: CAD View Commands")

    view_cmds = [
        ("cadview_iso", "<cadview_iso />"),
        ("cadview_front", "<cadview_front />"),
        ("cadview_top", "<cadview_top />"),
        ("cadview_shaded", "<cadview_shaded />"),
        ("cadview_wireframe", "<cadview_wireframe />"),
        ("cadview_fitscreen", "<cadview_fitscreen />"),
    ]
    for name, cmd in view_cmds:
        raw, _ = api.send(cmd, wait=0.5)
        ok = check_success(raw)
        results.append(result_line(name, ok))
        if not ok:
            err = extract_error(raw)
            if err:
                print(f"    Error: {err}")

    # ---- PHASE 3: Screenshot ----
    header("PHASE 3: Screenshot")
    print("  (screenshot returns 2 responses: ack + completed with file path)")
    raw, _ = api.send("<screenshot />", wait=3, extra_wait=5)
    ok = check_success(raw)
    data = extract_data(raw)
    results.append(result_line("screenshot", ok, data or ""))
    if ok:
        # Check if we can find the PNG path
        if data and ".png" in data.lower():
            print(f"    Screenshot saved to: {data}")
            if os.path.exists(data):
                size_kb = os.path.getsize(data) / 1024
                print(f"    File exists! Size: {size_kb:.1f} KB")
        else:
            print(f"    Response: {raw[:300]}")

    # ---- PHASE 4: Object listing ----
    header("PHASE 4: Object Database")

    print("\n--- object_list ---")
    raw, _ = api.send("<object_list />", wait=2)
    ok = check_success(raw)
    results.append(result_line("object_list", ok))
    if ok:
        # Count objects
        obj_count = raw.lower().count("<object")
        print(f"    Objects in scene: ~{obj_count}")

    print("\n--- inspect_plan_list ---")
    raw, _ = api.send("<inspect_plan_list />", wait=2)
    ok = check_success(raw)
    results.append(result_line("inspect_plan_list", ok))

    # ---- PHASE 5: File operations (interactive) ----
    header("PHASE 5: File Operations")
    print("  These tests require actual files on this machine.")
    print()

    # Look for any .mcam files in user dir to test file_open safely
    test_file = None
    if user_dir and os.path.isdir(user_dir):
        for f in os.listdir(user_dir):
            if f.lower().endswith(".mcam"):
                test_file = os.path.join(user_dir, f)
                break

    if test_file:
        print(f"  Found .mcam file to test with: {test_file}")
        print(f"  Testing file_open with this file...")
        raw, _ = api.send(f'<file_open filename="{test_file}" />', wait=8)
        ok = check_success(raw)
        results.append(result_line("file_open(.mcam)", ok))
        if not ok:
            err = extract_error(raw)
            print(f"    Error: {err or raw[:200]}")
    else:
        print("  No .mcam files found in user directory for auto-test.")
        results.append(result_line("file_open(.mcam)", None, "SKIPPED - no .mcam found"))

    # Ask about CATIA testing
    print()
    print("-" * 40)
    catia_path = input("  Enter path to a .CATPart file to test CATIA import\n  (or press Enter to skip): ").strip().strip('"')

    if catia_path and os.path.exists(catia_path):
        # THE BIG TEST: file_open with CATIA
        print(f"\n  Testing file_open with CATIA file...")
        raw, _ = api.send(f'<file_open filename="{catia_path}" />', wait=15)
        ok = check_success(raw)
        results.append(result_line("file_open(.CATPart)", ok, "THIS IS THE KEY TEST"))
        if not ok:
            err = extract_error(raw)
            print(f"    Error: {err or raw[:300]}")
            print(f"    NOTE: If error, we'll try command_passthrough mcxintf_Read next")

        # Screenshot the loaded model
        if ok:
            api.send("<cadview_iso />", wait=0.5)
            api.send("<cadview_shaded />", wait=0.5)
            api.send("<cadview_fitscreen />", wait=1)
            raw, _ = api.send("<screenshot />", wait=5)
            data = extract_data(raw)
            if data and ".png" in data.lower():
                print(f"    CATIA model screenshot: {data}")

        # Test file_save with .stp extension
        stp_dir = os.path.dirname(catia_path)
        stp_name = os.path.splitext(os.path.basename(catia_path))[0] + "_test_output.stp"
        stp_path = os.path.join(stp_dir, stp_name)

        print(f"\n  Testing file_save to STEP: {stp_path}")
        raw, _ = api.send(f'<file_save filename="{stp_path}" />', wait=15)
        ok = check_success(raw)
        results.append(result_line("file_save(.stp)", ok))
        if not ok:
            err = extract_error(raw)
            print(f"    Error: {err or raw[:300]}")

        if os.path.exists(stp_path):
            size_kb = os.path.getsize(stp_path) / 1024
            print(f"    STEP FILE CREATED! Size: {size_kb:.1f} KB")
            results.append(result_line("stp_file_exists", True, f"{size_kb:.1f} KB"))
        else:
            print(f"    STEP file was NOT created at {stp_path}")
            results.append(result_line("stp_file_exists", False))

    elif catia_path:
        print(f"  File not found: {catia_path}")
    else:
        print("  Skipping CATIA tests.")

    # ---- PHASE 6: command_passthrough tests ----
    header("PHASE 6: command_passthrough (may open dialogs!)")
    print("  WARNING: These commands may open dialog windows in Verisurf.")
    print("  You may need to close them manually.")
    print()

    run_passthrough = input("  Run command_passthrough tests? (y/n): ").strip().lower()

    if run_passthrough == "y":
        # Test m_Validate
        print("\n--- VS_TOOLS / m_Validate ---")
        print("  This should open the Validate dialog...")
        raw, _ = api.send('<command_passthrough category="VS_TOOLS" command="m_Validate" />', wait=5)
        ok = check_success(raw)
        results.append(result_line("passthrough(m_Validate)", ok))
        if not ok:
            err = extract_error(raw)
            print(f"    Error: {err or raw[:300]}")
        else:
            print("    CHECK VERISURF: Did the Validate dialog open?")

        input("  Press Enter when you've checked/closed any dialogs...")

        # Test MdpTranslator
        print("\n--- MDPTRANSLATOR / mcxintf_Read ---")
        print("  This should open the CATIA import dialog...")
        raw, _ = api.send('<command_passthrough category="MDPTRANSLATOR" command="mcxintf_Read" />', wait=5)
        ok = check_success(raw)
        results.append(result_line("passthrough(mcxintf_Read)", ok))
        if not ok:
            err = extract_error(raw)
            print(f"    Error: {err or raw[:300]}")
        else:
            print("    CHECK VERISURF: Did an import dialog open?")

        input("  Press Enter when you've checked/closed any dialogs...")

        # Test CD_Compare
        print("\n--- CD_Compare / Run ---")
        raw, _ = api.send('<command_passthrough category="CD_Compare" command="Run" />', wait=5)
        ok = check_success(raw)
        results.append(result_line("passthrough(CD_Compare)", ok))
        if not ok:
            err = extract_error(raw)
            print(f"    Error: {err or raw[:300]}")

        input("  Press Enter when you've checked/closed any dialogs...")

        # Test screenshot via VS_Draw
        print("\n--- VS_Draw / m_CreateScreenShotPng ---")
        raw, _ = api.send('<command_passthrough category="VS_Draw" command="m_CreateScreenShotPng" />', wait=5)
        ok = check_success(raw)
        results.append(result_line("passthrough(m_CreateScreenShotPng)", ok))

        # Test OnFileNew (safe - just creates empty file)
        print("\n--- Mastercam / OnFileNew ---")
        raw, _ = api.send('<command_passthrough category="Mastercam" command="OnFileNew" />', wait=3)
        ok = check_success(raw)
        results.append(result_line("passthrough(OnFileNew)", ok))

    else:
        print("  Skipping passthrough tests.")

    # ---- SUMMARY ----
    header("FINAL RESULTS")
    print()
    passes = 0
    fails = 0
    skips = 0
    for name, passed, detail in results:
        if passed is True:
            passes += 1
            print(f"  \033[92m[PASS]\033[0m  {name}  {detail}")
        elif passed is False:
            fails += 1
            print(f"  \033[91m[FAIL]\033[0m  {name}  {detail}")
        else:
            skips += 1
            print(f"  \033[93m[SKIP]\033[0m  {name}  {detail}")

    print(f"\n  Total: {passes} passed, {fails} failed, {skips} skipped")
    print()

    # Key findings
    header("KEY FINDINGS FOR YOUR WORKFLOW")
    print()

    catia_open_result = next((r for r in results if "CATPart" in r[0]), None)
    stp_save_result = next((r for r in results if "file_save(.stp)" in r[0]), None)
    validate_result = next((r for r in results if "m_Validate" in r[0]), None)

    if catia_open_result and catia_open_result[1] is True:
        print("  [+] file_open ACCEPTS CATIA files! Direct API import works.")
    elif catia_open_result and catia_open_result[1] is False:
        print("  [-] file_open REJECTED CATIA. Will need command_passthrough or translator.")
    else:
        print("  [?] CATIA import not tested. Run again with a .CATPart path.")

    if stp_save_result and stp_save_result[1] is True:
        print("  [+] file_save with .stp WORKS! Direct STEP export confirmed.")
    elif stp_save_result and stp_save_result[1] is False:
        print("  [-] file_save with .stp FAILED. May need Save As dialog via passthrough.")
    else:
        print("  [?] STEP export not tested.")

    if validate_result and validate_result[1] is True:
        print("  [+] m_Validate passthrough WORKS! Dialog should have opened.")
        print("      -> Next step: use PyAutoGUI to automate the Validate dialog.")
    elif validate_result and validate_result[1] is False:
        print("  [-] m_Validate passthrough FAILED. Check category/command names.")
    else:
        print("  [?] Validate not tested. Run again with passthrough tests enabled.")

    print()

    # Save results to file
    results_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_results.txt")
    try:
        with open(results_file, "w") as f:
            f.write(f"Verisurf API Live Test Results\n")
            f.write(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Host: {HOST}:{PORT}\n")
            f.write(f"{'='*50}\n\n")
            for name, passed, detail in results:
                status = "PASS" if passed is True else ("FAIL" if passed is False else "SKIP")
                f.write(f"  {status:6s}  {name}  {detail}\n")
            f.write(f"\n{'='*50}\n")
            f.write(f"Passes: {passes}  Fails: {fails}  Skips: {skips}\n")
        print(f"  Results saved to: {results_file}")
    except Exception as e:
        print(f"  Could not save results: {e}")

    api.close()
    print("\n  Done. Connection closed.\n")


if __name__ == "__main__":
    print()
    print("  Verisurf API Live Test")
    print("  " + "=" * 40)
    print("  Make sure Verisurf is running with TCP API enabled on port 33666")
    print()
    run_tests()
