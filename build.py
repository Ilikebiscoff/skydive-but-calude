"""Build what people download, from src/.

  python build.py        Hands.bat (any computer), and Hands.exe too if this is Windows

Hands.bat is the installer AND the update feed: every installed copy reads it from the main
branch of GitHub, so never edit it by hand and never push an untested one to main.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
MARKER = "#==HANDS-APP=="  # everything after this line in Hands.bat is hands.py


def bat():
    code = (SRC / "hands.py").read_text(encoding="utf-8")
    compile(code, "hands.py", "exec")
    head = (SRC / "Hands.bat.template").read_text(encoding="utf-8")
    launcher = (SRC / "Launcher.cs").read_text(encoding="utf-8")
    for name, const in (("UV_FILE", "UvUrl"), ("UV_SHA256", "UvSha256")):  # both install the same uv
        assert re.search(rf'"{name}=(.+)"', head)[1] == re.search(rf'{const} = "(.+)"', launcher)[1]
    assert MARKER not in head and code.rstrip().endswith("main()")
    text = f"{head}\n{MARKER}\n{code}".replace("\r\n", "\n").replace("\n", "\r\n")
    (ROOT / "Hands.bat").write_bytes(text.encode("utf-8"))
    print("Hands.bat", re.search(r'^VERSION = "(.+)"', code, re.M)[1])


def exe():
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([str(csc), "/nologo", "/target:winexe", "/optimize", f"/out:{ROOT / 'Hands.exe'}",
                    f"/win32icon:{SRC / 'hands.ico'}", f"/resource:{SRC / 'hands.py'},hands.py",
                    f"/resource:{SRC / 'hands.ico'},hands.ico", "/r:System.Windows.Forms.dll",
                    "/r:System.Drawing.dll", "/r:System.IO.Compression.dll", str(SRC / "Launcher.cs")], check=True)
    print("Hands.exe")


bat()
if sys.platform == "win32":
    exe()
