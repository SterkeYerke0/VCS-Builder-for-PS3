"""Command line version: cli.py PSP.iso OUT.iso [--ps2=PS2.iso] [--pack=pack.zip] [--no-cut] [--no-music] [--debug]"""
import sys
import time

from vcsbuild.build import Builder

a = [x for x in sys.argv[1:] if x[:2] != '--']
v = {x[2:].split('=', 1)[0]: x.split('=', 1)[1] for x in sys.argv[1:] if x[:2] == '--' and '=' in x}
if len(a) != 2:
    sys.exit(__doc__)
t = time.time()
Builder(a[0], v.get('ps2'), a[1], pack=v.get('pack'), cut='--no-cut' not in sys.argv, music='--no-music' not in sys.argv, debug='--debug' in sys.argv,
        log=lambda s: print('%6.1f %s' % (time.time() - t, s), flush=True)).run()
