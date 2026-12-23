import faulthandler, runpy, sys, threading, time
from pathlib import Path
def watch():
    n = 0
    while True:
        time.sleep(.1)
        p = Path('dump')
        if p.exists():
            try: p.unlink()
            except OSError: continue
            n += 1
            with open(f'stacks{n}.txt', 'w') as f: faulthandler.dump_traceback(f, all_threads=True)
threading.Thread(target=watch, daemon=True).start()
d = sys.argv[1]; sys.argv = [d + '/hands.py', '--mcp']; runpy.run_path(sys.argv[0], run_name='__main__')
