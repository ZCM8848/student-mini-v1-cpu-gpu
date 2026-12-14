import re, sys
pat = re.compile(r'(sky130_fd_sc_hd__udp[A-Za-z0-9_]*\$[A-Za-z0-9_$]*)')
for f in sys.argv[1:]:
    s = open(f, 'r').read()
    n = len(pat.findall(s))
    s2 = pat.sub(lambda m: '\\' + m.group(1) + ' ', s)
    # drop `default_nettype none (conflicts with VCS UDP port parsing)
    s2 = re.sub(r'`default_nettype\s+none\s*', '`default_nettype wire ', s2)
    out = f + '.esc'
    open(out, 'w').write(s2)
    print("processed %s: escaped %d ids -> %s" % (f, n, out))
