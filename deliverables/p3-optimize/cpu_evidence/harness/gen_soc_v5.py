#!/usr/bin/env python3
"""Deterministically derive soc_macro_v5.v from soc_macro_pincmp.v (leaving source/ and
historical soc_macro_pincmp.v untouched):
  1. Instantiate student_mini_native_dma_bridge instead of litex_native_dma_bridge
     so invalid/unaligned DMA requests raise hardware BUS_ERROR (status=5).
  2. Restore build_soc_cpu_traffic_dma_count/dma_snapshot + csrbank1_dma_bytes0/1 CSRs
     (matching sim.v and source Baseline physical/cpu/top/6_final.v).
"""
import os
from pathlib import Path

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SRC = SOC_ROOT / "deliverables/p3-optimize/synth/pincmp/soc_macro_pincmp.v"
DST = SOC_ROOT / "deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/soc_macro_v5.v"


def sub1(txt: str, old: str, new: str, tag: str) -> str:
    n = txt.count(old)
    assert n == 1, f"Expected 1 occurrence for {tag}, found {n}"
    return txt.replace(old, new, 1)


def main():
    s = SRC.read_text(encoding="utf-8")

    # 1. Wire/reg decls for cpu_traffic dma_bytes
    s = sub1(
        s,
        "reg    [63:0] build_soc_cpu_traffic_dbus_snapshot = 64'd0;\n",
        "reg    [63:0] build_soc_cpu_traffic_dbus_snapshot = 64'd0;\n"
        "reg           build_soc_cpu_traffic_dma_bytes_re = 1'd0;\n"
        "wire   [63:0] build_soc_cpu_traffic_dma_bytes_status;\n"
        "wire          build_soc_cpu_traffic_dma_bytes_we;\n"
        "reg    [63:0] build_soc_cpu_traffic_dma_count = 64'd0;\n"
        "reg     [4:0] build_soc_cpu_traffic_dma_increment = 5'd0;\n"
        "reg    [63:0] build_soc_cpu_traffic_dma_snapshot = 64'd0;\n",
        "dma-decls",
    )

    s = sub1(
        s,
        "reg           build_soc_cpu_traffic_capture_q = 1'd0;\n",
        "reg           build_soc_cpu_traffic_capture_q = 1'd0;\n"
        "reg           build_soc_mem_req_write_zero = 1'd0;\n",
        "dma-mem-req-write",
    )

    # 2. csrbank1 dma_bytes0/1 wire decls
    s = sub1(
        s,
        "reg           builder_csr_bankarray_csrbank1_dbus_bytes1_we = 1'd0;\n",
        "reg           builder_csr_bankarray_csrbank1_dbus_bytes1_we = 1'd0;\n"
        "wire   [31:0] builder_csr_bankarray_csrbank1_dma_bytes0_r;\n"
        "reg           builder_csr_bankarray_csrbank1_dma_bytes0_re = 1'd0;\n"
        "wire   [31:0] builder_csr_bankarray_csrbank1_dma_bytes0_w;\n"
        "reg           builder_csr_bankarray_csrbank1_dma_bytes0_we = 1'd0;\n"
        "wire   [31:0] builder_csr_bankarray_csrbank1_dma_bytes1_r;\n"
        "reg           builder_csr_bankarray_csrbank1_dma_bytes1_re = 1'd0;\n"
        "wire   [31:0] builder_csr_bankarray_csrbank1_dma_bytes1_w;\n"
        "reg           builder_csr_bankarray_csrbank1_dma_bytes1_we = 1'd0;\n",
        "csrbank1-dma-decls",
    )

    # 3. Combinational dma_increment & snapshot status (matching sim.v lines 6634-6640)
    s = sub1(
        s,
        "assign build_soc_cpu_traffic_dbus_bytes_status = build_soc_cpu_traffic_dbus_snapshot;\n",
        "assign build_soc_cpu_traffic_dbus_bytes_status = build_soc_cpu_traffic_dbus_snapshot;\n"
        "always @(*) begin\n"
        "    build_soc_cpu_traffic_dma_increment <= 5'd16;\n"
        "    if (build_soc_mem_req_write) begin\n"
        "        build_soc_cpu_traffic_dma_increment <= ((((((((((((((((1'd0 + build_soc_mem_req_wstrb[0]) + build_soc_mem_req_wstrb[1]) + build_soc_mem_req_wstrb[2]) + build_soc_mem_req_wstrb[3]) + build_soc_mem_req_wstrb[4]) + build_soc_mem_req_wstrb[5]) + build_soc_mem_req_wstrb[6]) + build_soc_mem_req_wstrb[7]) + build_soc_mem_req_wstrb[8]) + build_soc_mem_req_wstrb[9]) + build_soc_mem_req_wstrb[10]) + build_soc_mem_req_wstrb[11]) + build_soc_mem_req_wstrb[12]) + build_soc_mem_req_wstrb[13]) + build_soc_mem_req_wstrb[14]) + build_soc_mem_req_wstrb[15]);\n"
        "    end\n"
        "end\n"
        "assign build_soc_cpu_traffic_dma_bytes_status = build_soc_cpu_traffic_dma_snapshot;\n",
        "dma-comb-status",
    )

    # 4. csrbank1 decode for adr 3'd6 (dma_bytes1) and 3'd7 (dma_bytes0)
    s = sub1(
        s,
        "assign build_soc_cpu_traffic_dbus_bytes_we = builder_csr_bankarray_csrbank1_dbus_bytes0_we;\n",
        "assign build_soc_cpu_traffic_dbus_bytes_we = builder_csr_bankarray_csrbank1_dbus_bytes0_we;\n"
        "assign builder_csr_bankarray_csrbank1_dma_bytes1_r = builder_csr_bankarray_interface1_bank_bus_dat_w;\n"
        "always @(*) begin\n"
        "    builder_csr_bankarray_csrbank1_dma_bytes1_re <= 1'd0;\n"
        "    if ((builder_csr_bankarray_csrbank1_sel & (builder_csr_bankarray_interface1_bank_bus_adr[8:0] == 3'd6))) begin\n"
        "        builder_csr_bankarray_csrbank1_dma_bytes1_re <= builder_csr_bankarray_interface1_bank_bus_we;\n"
        "    end\n"
        "end\n"
        "always @(*) begin\n"
        "    builder_csr_bankarray_csrbank1_dma_bytes1_we <= 1'd0;\n"
        "    if ((builder_csr_bankarray_csrbank1_sel & (builder_csr_bankarray_interface1_bank_bus_adr[8:0] == 3'd6))) begin\n"
        "        builder_csr_bankarray_csrbank1_dma_bytes1_we <= builder_csr_bankarray_interface1_bank_bus_re;\n"
        "    end\n"
        "end\n"
        "assign builder_csr_bankarray_csrbank1_dma_bytes0_r = builder_csr_bankarray_interface1_bank_bus_dat_w;\n"
        "always @(*) begin\n"
        "    builder_csr_bankarray_csrbank1_dma_bytes0_re <= 1'd0;\n"
        "    if ((builder_csr_bankarray_csrbank1_sel & (builder_csr_bankarray_interface1_bank_bus_adr[8:0] == 3'd7))) begin\n"
        "        builder_csr_bankarray_csrbank1_dma_bytes0_re <= builder_csr_bankarray_interface1_bank_bus_we;\n"
        "    end\n"
        "end\n"
        "always @(*) begin\n"
        "    builder_csr_bankarray_csrbank1_dma_bytes0_we <= 1'd0;\n"
        "    if ((builder_csr_bankarray_csrbank1_sel & (builder_csr_bankarray_interface1_bank_bus_adr[8:0] == 3'd7))) begin\n"
        "        builder_csr_bankarray_csrbank1_dma_bytes0_we <= builder_csr_bankarray_interface1_bank_bus_re;\n"
        "    end\n"
        "end\n"
        "assign builder_csr_bankarray_csrbank1_dma_bytes1_w = build_soc_cpu_traffic_dma_bytes_status[63:32];\n"
        "assign builder_csr_bankarray_csrbank1_dma_bytes0_w = build_soc_cpu_traffic_dma_bytes_status[31:0];\n"
        "assign build_soc_cpu_traffic_dma_bytes_we = builder_csr_bankarray_csrbank1_dma_bytes0_we;\n",
        "csrbank1-dma-comb",
    )

    # 5. Synchronous update & CSR read mux
    s = sub1(
        s,
        "    if ((build_soc_cpu_traffic_capture_storage & (~build_soc_cpu_traffic_capture_q))) begin\n"
        "        build_soc_cpu_traffic_ibus_snapshot <= build_soc_cpu_traffic_ibus_count;\n"
        "        build_soc_cpu_traffic_dbus_snapshot <= build_soc_cpu_traffic_dbus_count;\n"
        "    end\n",
        "    if ((build_soc_cpu_traffic_capture_storage & (~build_soc_cpu_traffic_capture_q))) begin\n"
        "        build_soc_cpu_traffic_ibus_snapshot <= build_soc_cpu_traffic_ibus_count;\n"
        "        build_soc_cpu_traffic_dbus_snapshot <= build_soc_cpu_traffic_dbus_count;\n"
        "        build_soc_cpu_traffic_dma_snapshot <= build_soc_cpu_traffic_dma_count;\n"
        "    end\n"
        "    if (build_soc_cpu_traffic_reset_storage) begin\n"
        "        build_soc_cpu_traffic_dma_count <= 64'd0;\n"
        "    end else begin\n"
        "        if ((build_soc_mem_req_valid & build_soc_mem_req_ready)) begin\n"
        "            build_soc_cpu_traffic_dma_count <= (build_soc_cpu_traffic_dma_count + build_soc_cpu_traffic_dma_increment);\n"
        "        end\n"
        "    end\n",
        "dma-sync-count",
    )

    s = sub1(
        s,
        "            3'd5: begin\n"
        "                builder_csr_bankarray_interface1_bank_bus_dat_r <= builder_csr_bankarray_csrbank1_dbus_bytes0_w;\n"
        "            end\n"
        "        endcase\n",
        "            3'd5: begin\n"
        "                builder_csr_bankarray_interface1_bank_bus_dat_r <= builder_csr_bankarray_csrbank1_dbus_bytes0_w;\n"
        "            end\n"
        "            3'd6: begin\n"
        "                builder_csr_bankarray_interface1_bank_bus_dat_r <= builder_csr_bankarray_csrbank1_dma_bytes1_w;\n"
        "            end\n"
        "            3'd7: begin\n"
        "                builder_csr_bankarray_interface1_bank_bus_dat_r <= builder_csr_bankarray_csrbank1_dma_bytes0_w;\n"
        "            end\n"
        "        endcase\n",
        "csrbank1-dma-mux",
    )

    s = sub1(
        s,
        "    build_soc_cpu_traffic_dbus_bytes_re <= builder_csr_bankarray_csrbank1_dbus_bytes0_re;\n",
        "    build_soc_cpu_traffic_dbus_bytes_re <= builder_csr_bankarray_csrbank1_dbus_bytes0_re;\n"
        "    build_soc_cpu_traffic_dma_bytes_re <= builder_csr_bankarray_csrbank1_dma_bytes0_re;\n",
        "dma-re-sync",
    )

    s = sub1(
        s,
        "        build_soc_cpu_traffic_dbus_snapshot <= 64'd0;\n",
        "        build_soc_cpu_traffic_dbus_snapshot <= 64'd0;\n"
        "        build_soc_cpu_traffic_dma_bytes_re <= 1'd0;\n"
        "        build_soc_cpu_traffic_dma_count <= 64'd0;\n"
        "        build_soc_cpu_traffic_dma_snapshot <= 64'd0;\n",
        "dma-reset",
    )

    # 6. Instantiate student_mini_native_dma_bridge instead of litex_native_dma_bridge
    s = sub1(
        s,
        "litex_native_dma_bridge #(\n"
        "\t// Parameters.\n"
        "\t.DEBUG             (1'd0),\n"
        "\t.NATIVE_ADDR_WIDTH (5'd24)\n"
        ") litex_native_dma_bridge (\n",
        "student_mini_native_dma_bridge #(\n"
        "\t// Parameters.\n"
        "\t.DEBUG             (1'd0),\n"
        "\t.NATIVE_ADDR_WIDTH (5'd24)\n"
        ") student_mini_native_dma_bridge (\n",
        "dma-bridge-inst",
    )

    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(s, encoding="utf-8")
    print(f"Wrote {DST} ({len(s)} bytes)")


if __name__ == "__main__":
    main()
