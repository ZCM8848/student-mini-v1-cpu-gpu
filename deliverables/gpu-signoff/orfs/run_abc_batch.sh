#!/usr/bin/env bash
YOSYS_ABC="${YOSYS_ABC_BIN:-$(command -v yosys-abc 2>/dev/null || echo /home/soclab/.local/yosys/bin/yosys-abc)}"
exec "$YOSYS_ABC" "$@"
