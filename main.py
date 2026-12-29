"""Sandbox entrypoint for predicted-crypto-week-02.

The make.fun sandbox runs this file offline with the repository mounted
at /bot. Its only scored job is to copy the bind receipt
/bot/PREDICTED.json into /output/PREDICTED.json, byte for byte, so the
grader can verify the predicted.gg agent bound to this entry. Nothing
else written by the sandbox program is scored, and this file never
writes beside the script.
"""

import os
import shutil
import sys


def copy_receipt(source="/bot/PREDICTED.json", output_dir="/output"):
    """Copy the bind receipt to output_dir; return the dest path or None.

    In the sandbox the repository is mounted at /bot, so the receipt is
    read from /bot/PREDICTED.json. For a local run (no /bot mount) the
    copy beside this script is read instead; either way the only write
    is /output/PREDICTED.json, never beside the script.
    """
    if source == "/bot/PREDICTED.json" and not os.path.exists(source):
        beside = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "PREDICTED.json")
        if os.path.exists(beside):
            source = beside
    dest = os.path.join(output_dir, "PREDICTED.json")
    try:
        os.makedirs(output_dir, exist_ok=True)
        shutil.copyfile(source, dest)
        os.chmod(dest, 0o644)
        return dest
    except Exception as exc:  # never crash the sandbox run
        print(f"receipt copy skipped: {exc}")
        return None


def main():
    dest = copy_receipt()
    if dest:
        print(f"PREDICTED.json copied to {dest}")
    else:
        print("PREDICTED.json not copied; continuing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
