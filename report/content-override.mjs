const overrides = {
  18: `
    <div class="kicker">2.1 / CPU: THREE CHANGES</div>
    <h1>CPU 优化的三项改动</h1>
    <p class="lead" style="margin-top:3.4mm">CPU 侧的优化集中在三处：一条 m2sPipe 气泡旁路、一个挂在 Wishbone 上的 16-MAC 加速器，以及 P3 固件中的 S1–S7。缓存结构、外设地址与 321 根信号引脚均未改动。</p>
    <div class="grid2" style="margin-top:4mm;gap:5mm">
      <figure class="fig" style="margin:0">
        <img src="assets/figures-report/fig4a_cpu_topology.svg" alt="CPU 优化后的微架构边界">
        <div class="cap"><span class="n">图 4(a)</span><strong>单一论点：CPU 的三项改动全部落在既有芯片边界内，外部 321 根信号引脚保持兼容。</strong>m2sPipe 旁路消除访存空拍，p3_dot4（13,892 门 / 79,516 µm²，占裸片 0.332%）以 MMIO 0xF0001000 接入 Wishbone；37 颗硬宏（12×1R1W SRAM + 25×ROM）保持不变。</div>
        <div class="src">依据 p3_dot4.v、soc_macro_v5.v 与现有报告数据重绘；结构示意。</div>
      </figure>
      <figure class="fig" style="margin:0">
        <img src="assets/figures-report/fig4b_p3_dataflow.svg" alt="P3 基线路径与优化路径">
        <div class="cap"><span class="n">图 4(b)</span><strong>单一论点：优化路径用整数移位、外提校验与硬件乘加替换软浮点与 64 位软除，将 standalone P3 从 48,745 拍压至 12,193 拍（−75.0%）。</strong>全过程不重结合 FP32、保留 Q22 精确除与 BF16-RNE，与 golden 逐位一致。</div>
        <div class="src">依据 p3_dot4.v 与 P3 固件路径重绘；算法路径示意。</div>
      </figure>
    </div>
    <div class="grid3" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">① m2sPipe 旁路</div>
        <p class="small" style="margin-top:1.5mm">VexRiscv 的存储响应寄存器级会在某些访存后制造一个空拍。旁路 <code>s2mPipe_rValid/rData</code> 后，取指与访存不再各等一拍。单看它只有 0.2% 的收益，但它为后面的 dot16 创造了无气泡的发射条件。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">② p3_dot4（dot16）</div>
        <p class="small" style="margin-top:1.5mm">Wishbone MMIO 0xF0001000，16 路并行 8×8 有符号 MAC + 4 级加法树，单周期给出 32-bit 累加和。13,892 门 / 79,516 µm²，只占裸片 0.332%；Yosys 对它单独统计，未走慢速 fa_ 链。</p>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--gold)">
        <div class="large-label">③ 固件 S1–S7</div>
        <p class="small" style="margin-top:1.5mm">外提常量与缩放、把 Q5.11 的 64 位除以 2 的幂换成 round-even 移位、预计算 Q22、SiLU LUT 内联、dot16 批调度，以及一个轻量快速入口消掉 memset 的 88 B 开销。硬件负责加速乘加，软件则减少格式转换与调用开销。</p>
      </div>
    </div>
    <p class="small" style="margin-top:3mm">p3_dot4 的寄存器窗口自 <code>0xF0001000</code> 展开：<code>0x00–0x0C</code> 预锁存 A[0..3]，<code>0x10–0x1C</code> 加载 B[0..3]，读 <code>0x20</code> 取回 16 路 MAC 之和。所有访问都在既有 MMIO 空间内完成，未新增外部引脚。</p>
    <div class="note" style="margin-top:4mm">
      <span class="label">面积代价</span>
      该加速器新增 <strong>79,516 µm²</strong> 逻辑，CPU 的设计实例面积从 8,915,120 µm² 增至 9,019,202 µm²（<strong>+1.17%</strong>）；裸片仍为 5.2 × 4.6 mm，引脚兼容 321/321，最大坐标偏移 0.0020 µm。新增面积占裸片的 0.332%，实例面积增加 1.17%，并非零面积代价。
    </div>
    <div class="sidenote">CPU 的 37 颗硬宏：25 颗 ROM bank + 12 颗 1R1W <code>vortex_sp_32x1024_w4</code> OpenRAM SRAM；后者替代了 signoff_v4 的 1RW 映射，修复了端口冲突与 dma_bytes CSR 缺失。内核是 VexRiscv_Full_4k，4 KiB I/D cache，RV32IM。</div>
`
};
export default overrides;
