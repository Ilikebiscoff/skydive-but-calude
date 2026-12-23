"""Make the recording, then time it."""
import re, runpy, subprocess, sys
line = next(l for l in open('tests/e2e.py', encoding='utf-8') if l.strip().startswith('ps="Add-Type'))
ps = eval(line.strip()[3:]); subprocess.run(['powershell', '-NoProfile', '-Command', ps], check=True)
sys.argv = ['speed.py', sys.argv[1]]; runpy.run_path('tests/speed.py', run_name='__main__')
