#!/usr/bin/env python3
"""Convert the sky130 KLayout layer map into a Cadence streamOut map.

KLayout map lines look like:
    met1  NET,SPNET,VIA  68  20
Cadence streamOut expects:
    met1  68  20
Prefer the NET/SPNET mapping of each layer (routing), fall back to the first
mapping seen for layers that have no routing purpose (nwell, diff, ...).
"""
import os
import sys

PROJ = os.environ.get("PROJ", "/home/stu3/Desktop/student-mini-v1-cpu-gpu")
SRC = os.path.join(PROJ, "pdk/sky130A/libs.tech/klayout/tech/sky130A.map")
DST = os.path.join(PROJ, "build/innovus/sky130A_cadence.map")


def main() -> int:
    best = {}
    order = []
    with open(SRC, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 4:
                continue
            layer, purposes, gds_l, gds_d = parts[0], parts[1], parts[2], parts[3]
            if layer not in best:
                best[layer] = (gds_l, gds_d, False)
                order.append(layer)
            if not best[layer][2] and any(p in purposes.split(",") for p in ("NET", "SPNET")):
                best[layer] = (gds_l, gds_d, True)
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "w", encoding="utf-8", newline="") as fh:
        fh.write("# Cadence streamOut layer map generated from sky130A.map\n")
        for layer in order:
            gds_l, gds_d, _ = best[layer]
            fh.write("%s %s %s\n" % (layer, gds_l, gds_d))
    print("wrote %s (%d layers)" % (DST, len(order)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
