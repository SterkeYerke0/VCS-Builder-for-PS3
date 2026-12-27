import os
import sys

r = os.path.join(os.path.dirname(sys.executable), 'tcl')
if os.path.isdir(r):                                              # the Windows package brings its own Tcl/Tk
    os.environ['TCL_LIBRARY'] = os.path.join(r, 'tcl8.6')
    os.environ['TK_LIBRARY'] = os.path.join(r, 'tk8.6')
if len(sys.argv) > 3 and sys.argv[1] == '--test':                 # without a window: --test PSP OUT [PS2] [PACK.zip]
    import time
    from vcsbuild.build import Builder
    a = sys.argv[2:] + [''] * 2
    f = open(a[1] + '.log', 'w', encoding='utf-8')
    t = time.time()
    try:
        Builder(a[0], a[2] or None, a[1], pack=a[3] or None, log=lambda s: print('%6.1f %s' % (time.time() - t, s), file=f, flush=True)).run()
    except BaseException:
        import traceback
        traceback.print_exc(file=f)
        f.close()
        sys.exit(1)
else:
    from vcsbuild.gui import main
    main()
