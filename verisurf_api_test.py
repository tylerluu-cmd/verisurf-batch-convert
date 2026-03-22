"""
Verisurf API Test Script
========================
Run this on the Verisurf machine with Verisurf open and API enabled.
Tests which commands work for CATIA-to-STEP conversion workflow.

Prerequisites:
  1. Verisurf is running
  2. API is enabled in Preferences (TCP port 33666)
  3. Update CATIA_TEST_FILE below to point to an actual .CATPart file
"""

import socket
import time
import os

# ============================================================
# CONFIGURATION - UPDATE THESE PATHS
# ============================================================
CATIA_TEST_FILE = r"C:\path\to\your\test.CATPart"  # <-- UPDATE THIS
STEP_OUTPUT_FILE = r"C:\path\to\output\test.stp"    # <-- UPDATE THIS
SCREENSHOT_DIR = r"C:\path\to\output"                # <-- UPDATE THIS

HOST = "localhost"
PORT = 33666
RECV_SIZE = 65536
DELAY = 2  # seconds between commands


def connect():
    """Connect to Verisurf API and return socket."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(30)
    try:
        s.connect((HOST, PORT))
        welcome = s.recv(RECV_SIZE).decode("ascii", errors="replace")
        print(f"[CONNECTED] {welcome.strip()}")
        return s
    except ConnectionRefusedError:
        print("[ERROR] Could not connect. Is Verisurf running with API enabled?")
        print("        Check: Preferences -> API/SDK -> Enable TCP on port 33666")
        return None


def send_cmd(sock, cmd, wait=None):
    """Send an XML command and return the response."""
    if wait is None:
        wait = DELAY
    label = cmd[:80] + ("..." if len(cmd) > 80 else "")
    print(f"\n[SEND] {label}")
    sock.send(f"{cmd}\n".encode("ascii"))
    time.sleep(wait)

    # Read response (may need multiple reads for large responses)
    response = b""
    sock.settimeout(5)
    try:
        while True:
            chunk = sock.recv(RECV_SIZE)
            if not chunk:
                break
            response += chunk
    except socket.timeout:
        pass
    sock.settimeout(30)

    text = response.decode("ascii", errors="replace")
    # Truncate very long responses for display
    if len(text) > 2000:
        print(f"[RECV] {text[:2000]}... (truncated, {len(text)} total chars)")
    else:
        print(f"[RECV] {text}")
    return text


def run_tests():
    """Run all API tests and log results."""
    results = []

    sock = connect()
    if not sock:
        return

    # ---- TEST 1: Verify connection with command_list ----
    print("\n" + "=" * 60)
    print("TEST 1: Get command list")
    print("=" * 60)
    resp = send_cmd(sock, '<command_list />')
    results.append(("command_list", "success" in resp.lower()))

    # ---- TEST 2: Get API version ----
    print("\n" + "=" * 60)
    print("TEST 2: Get API version")
    print("=" * 60)
    resp = send_cmd(sock, '<version />')
    results.append(("version", "success" in resp.lower()))

    # ---- TEST 3: Get system install path ----
    print("\n" + "=" * 60)
    print("TEST 3: Get install directory")
    print("=" * 60)
    resp = send_cmd(sock, '<system_get name="install" />')
    results.append(("system_get", "success" in resp.lower()))

    # ---- TEST 4: Try File_Open with CATIA file ----
    print("\n" + "=" * 60)
    print("TEST 4: File_Open with CATIA file (.CATPart)")
    print("  This is the KEY test - does File_Open accept CATIA files?")
    print("=" * 60)
    if os.path.exists(CATIA_TEST_FILE):
        resp = send_cmd(sock, f'<file_open filename="{CATIA_TEST_FILE}" />', wait=10)
        results.append(("file_open_catia", "success" in resp.lower() or "error" not in resp.lower()))
    else:
        print(f"  [SKIP] File not found: {CATIA_TEST_FILE}")
        print(f"  UPDATE the CATIA_TEST_FILE variable at the top of this script!")
        results.append(("file_open_catia", "SKIPPED"))

    # ---- TEST 5: Try File_Save with .stp extension ----
    print("\n" + "=" * 60)
    print("TEST 5: File_Save with .stp extension")
    print("  Does saving with .stp trigger STEP export?")
    print("=" * 60)
    if os.path.exists(CATIA_TEST_FILE):
        resp = send_cmd(sock, f'<file_save filename="{STEP_OUTPUT_FILE}" />', wait=10)
        results.append(("file_save_stp", "success" in resp.lower()))
        if os.path.exists(STEP_OUTPUT_FILE):
            size = os.path.getsize(STEP_OUTPUT_FILE)
            print(f"  [CHECK] Output file exists! Size: {size} bytes")
            results.append(("stp_file_created", True))
        else:
            print(f"  [CHECK] Output file NOT created at {STEP_OUTPUT_FILE}")
            results.append(("stp_file_created", False))
    else:
        print(f"  [SKIP] No file loaded to save")
        results.append(("file_save_stp", "SKIPPED"))

    # ---- TEST 6: Screenshot ----
    print("\n" + "=" * 60)
    print("TEST 6: Screenshot")
    print("=" * 60)
    resp = send_cmd(sock, '<cadview_iso />', wait=1)
    resp = send_cmd(sock, '<cadview_shaded />', wait=1)
    resp = send_cmd(sock, '<cadview_fitscreen />', wait=1)
    resp = send_cmd(sock, '<screenshot />', wait=5)
    results.append(("screenshot", "success" in resp.lower() or ".png" in resp.lower()))

    # ---- TEST 7: command_passthrough - MdpTranslator Read ----
    print("\n" + "=" * 60)
    print("TEST 7: command_passthrough - MdpTranslator mcxintf_Read")
    print("  Does this open a CATIA import dialog?")
    print("  WARNING: This may open a dialog you need to close manually!")
    print("=" * 60)
    resp = send_cmd(sock, '<command_passthrough category="MDPTRANSLATOR" command="mcxintf_Read" />', wait=5)
    results.append(("passthrough_mdp_read", "error" not in resp.lower()))

    # ---- TEST 8: command_passthrough - CD_Compare Run ----
    print("\n" + "=" * 60)
    print("TEST 8: command_passthrough - CD_Compare Run")
    print("  Does this open the comparison tool?")
    print("=" * 60)
    resp = send_cmd(sock, '<command_passthrough category="CD_Compare" command="Run" />', wait=5)
    results.append(("passthrough_cd_compare", "error" not in resp.lower()))

    # ---- TEST 9: Report generation ----
    print("\n" + "=" * 60)
    print("TEST 9: Report Create + Generate")
    print("=" * 60)
    resp = send_cmd(sock, '<report_create />', wait=3)
    results.append(("report_create", "error" not in resp.lower()))
    resp = send_cmd(sock, '<report_generate />', wait=5)
    results.append(("report_generate", "success" in resp.lower() or ".html" in resp.lower()))

    # ---- SUMMARY ----
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    for name, result in results:
        status = "PASS" if result is True else ("SKIP" if result == "SKIPPED" else "FAIL")
        print(f"  {status:6s}  {name}")

    print("\n" + "=" * 60)
    print("IMPORTANT: Check the Verisurf window!")
    print("  - Did any dialog boxes pop up?")
    print("  - Did the CATIA file load in the viewport?")
    print("  - Was a .stp file created?")
    print("  - Was a screenshot saved?")
    print("=" * 60)

    # Save results to file
    results_file = os.path.join(SCREENSHOT_DIR, "api_test_results.txt") if os.path.isdir(SCREENSHOT_DIR) else "api_test_results.txt"
    try:
        with open(results_file, "w") as f:
            f.write("Verisurf API Test Results\n")
            f.write(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 40 + "\n")
            for name, result in results:
                status = "PASS" if result is True else ("SKIP" if result == "SKIPPED" else "FAIL")
                f.write(f"{status:6s}  {name}\n")
        print(f"\nResults saved to: {results_file}")
    except Exception as e:
        print(f"\nCould not save results file: {e}")

    sock.close()
    print("\n[DONE] Connection closed.")


if __name__ == "__main__":
    run_tests()
