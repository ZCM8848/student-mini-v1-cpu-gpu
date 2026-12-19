
const pages = [
  {
    part: "2 · 性能分析与优化",
    title: "瓶颈定位",
    toc: "2.0 瓶颈定位",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.0 / WHERE THE TIME GOES</div>
    <h1>瓶颈定位</h1>
    <p class="lead" style="margin-top:3.4mm">优化通常从瓶颈出发，而非从最想改动的模块出发。周期级 PC 采样显示，CPU 的 P3 中超过一半的周期用于软浮点、缩放与 64 位除法；GPU 的 P1/P2 中，__udivdi3 一项占近六成指令。</p>
    <table class="hotgrid">
      <tr>
        <td>
          <div class="hotcard cpu">
            <div class="large-label">CPU · A0 的 P3 周期去向</div>
            <div class="sub">P3 占全 1000 题总周期的 75.83%（25,277,336 / 33,335,324）；以下占比以 P3 内部周期为分母。</div>
            <table class="speedbars hots">
              <tr><td class="lab">student_mini_execute</td><td class="barcell"><div class="bar"><i style="width:27.26%"></i></div></td><td class="val">27.26%</td></tr>
              <tr><td class="lab">__mulsf3 / 软浮点</td><td class="barcell"><div class="bar"><i style="width:18.83%"></i></div></td><td class="val">18.83%</td></tr>
              <tr><td class="lab">q5.11 缩放</td><td class="barcell"><div class="bar"><i style="width:13.44%"></i></div></td><td class="val">13.44%</td></tr>
              <tr><td class="lab">q22 反量化</td><td class="barcell"><div class="bar"><i style="width:8.59%"></i></div></td><td class="val">8.59%</td></tr>
              <tr><td class="lab">__gtsf2 浮点比较</td><td class="barcell"><div class="bar"><i style="width:7.36%"></i></div></td><td class="val">7.36%</td></tr>
            </table>
          </div>
        </td>
        <td>
          <div class="hotcard gpu">
            <div class="large-label">GPU · 各算子内部的功能占比</div>
            <div class="sub">P1/P2 是 __udivdi3；P3 是 kernel 本身（64 位软除被内联）。</div>
            <table class="speedbars hots">
              <tr><td class="lab">P1 · __udivdi3</td><td class="barcell"><div class="bar"><i style="width:59.4%"></i></div></td><td class="val">59.4%</td></tr>
              <tr><td class="lab">P2 · __udivdi3</td><td class="barcell"><div class="bar"><i style="width:59.8%"></i></div></td><td class="val">59.8%</td></tr>
              <tr><td class="lab">P3 · student_mini_kernel</td><td class="barcell"><div class="bar"><i style="width:94.9%"></i></div></td><td class="val">94.9%</td></tr>
              <tr><td class="lab">P3 占 1000 题总周期</td><td class="barcell"><div class="bar"><i style="width:54.6%"></i></div></td><td class="val">54.6%</td></tr>
            </table>
          </div>
        </td>
      </tr>
    </table>
    <div class="note rust-line" style="margin-top:4mm">
      <span class="label">瓶颈定位的作用</span>
      若无这张剖面，最直接的方案是加入 16-MAC 加速器。但配置 A2（m2sPipe+dot16 硬件，未改软件）的 P3 正常用例加速只有 1.07×，因为软件侧 55% 的开销没有变化。瓶颈分析决定了后续实验的优先级，而非仅用于结果陈述。
    </div>
    <div class="grid3" style="margin-top:4mm">
      <div class="card accent"><div class="large-label">P3 总周期（profiling）</div><div class="bignumber" style="font-size:25pt;margin-top:1mm">25.28M → 5.00M</div><p class="small" style="margin:1mm 0 0">A0 → A4（profiling 采样，裸核，1000 题）；−80.2%，总比 5.05×。</p></div>
      <div class="card tealbar"><div class="large-label">软浮点占比</div><div class="bignumber" style="font-size:25pt;margin-top:1mm;color:var(--teal)">71.7% → 10.2%</div><p class="small" style="margin:1mm 0 0">P3 330 题的指令占比；A4 的 exec_p3_body 占 77.8% 的剩余周期。</p></div>
      <div class="card" style="border-top:2.2pt solid var(--gold)"><div class="large-label">I-bus 字节</div><div class="bignumber" style="font-size:25pt;margin-top:1mm;color:var(--gold)">17.6M → 1.08M</div><p class="small" style="margin:1mm 0 0">P3 取指字节，−93.85%；软浮点调用消失后，代码也小了很多。</p></div>
    </div>
    <div class="sidenote">重绘自 <code>deliverables/p3-optimize/cpu_evidence/results/cpu_profiling.json</code> 与 <code>deliverables/gpu-signoff/gpu_evidence/results/baseline/profiling/gpu_profiling.json</code>；原图见 <code>visualizations/figures/fig07_profiling_hotspots.png</code>。CPU 的分母是 A0 的 1000 题总周期；GPU 的 P1/P2/P3 函数占比各自以该算子为分母，P3 占总周期的 54.6% 是另一条独立读数，不能与前三根柱共分母。GPU 的 8 个线程槽利用率有限，原因是这些代码以标量控制流为主。P3 总周期与函数占比来自 cpu_profiling（A0 P3 25,277,336 → A4 5,003,195）；§2.2 主消融（cpu_ablation）的 A4 P3 为 4,617,439，两套构建不同，绝对周期不逐拍混用。</div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "CPU 优化的三项改动",
    toc: "2.1 CPU 优化的三项改动",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.1 / CPU: THREE CHANGES</div>
    <h1>CPU 优化的三项改动</h1>
    <p class="lead" style="margin-top:3.4mm">CPU 侧的优化集中在三处：一条 m2sPipe 气泡旁路、一个挂在 Wishbone 上的 16-MAC 加速器，以及 P3 固件中的 S1–S7。缓存结构、外设地址与 321 根信号引脚均未改动。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig19_arch_and_p3_dataflow.png" alt="CPU 微架构与 P3 数据流">
      <div class="cap"><span class="n">图 4</span><strong>CPU 的改动全部发生在既有边界之内：VexRiscv 旁路 m2sPipe 气泡，p3_dot4 在 0xF0001000 上接一条 MMIO 通路，固件把软浮点改成整数移位与 LUT；外部引脚与地址空间没有扩大。</strong></div>
      <div class="src">来源：visualizations/figures/fig19_arch_and_p3_dataflow.png；数据：deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/soc_macro_v5.v；p3_dot4.v</div>
    </figure>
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
    <div class="note" style="margin-top:4mm">
      <span class="label">面积代价</span>
      该加速器新增 <strong>79,516 µm²</strong> 逻辑，CPU 的设计实例面积从 8,915,120 µm² 增至 9,019,202 µm²（<strong>+1.17%</strong>）；裸片仍为 5.2 × 4.6 mm，引脚兼容 321/321，最大坐标偏移 0.0020 µm。新增面积占裸片的 0.332%，实例面积增加 1.17%，并非零面积代价。
    </div>
    <div class="sidenote">CPU 的 37 颗硬宏：25 颗 ROM bank + 12 颗 1R1W <code>vortex_sp_32x1024_w4</code> OpenRAM SRAM；后者替代了 signoff_v4 的 1RW 映射，修复了端口冲突与 dma_bytes CSR 缺失。内核是 VexRiscv_Full_4k，4 KiB I/D cache，RV32IM。</div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "硬件与软件的边际收益",
    toc: "2.2 硬件与软件的边际收益",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.2 / HARDWARE VS. SOFTWARE</div>
    <h1>硬件与软件的边际收益</h1>
    <p class="lead" style="margin-top:3.4mm">为量化各部分的独立贡献，本工作将 P3 的改动拆成三项：m2sPipe 旁路（F1）、16-MAC dot16（F2）、固件 S1–S7（F3），并在相同的 1000 题上分别启用其中一项、两项与三项。整体加速并不满足简单相加，而呈现“先解锁、后放大”的乘性关系。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig08_ablation_amdahl_synergy.png" alt="CPU A0 到 A4 消融与 Amdahl 协同">
      <div class="cap"><span class="n">图 5</span><strong>启用硬件组合（m2sPipe+dot16，A2）时，P3 正常用例为 1.07×，软浮点是主要限制；仅修改软件 S1–S7（A3）达到 3.21×；两者同时启用（A4）达到 5.54×。A2 与 A3 的 P3_ok 朴素相乘仅给出 3.44×，实测高 60.9%。</strong></div>
      <div class="src">来源：visualizations/figures/fig08_ablation_amdahl_synergy.png；数据：deliverables/p3-optimize/cpu_evidence/results/cpu_ablation.json</div>
    </figure>
    <table class="tbl-compact" style="margin-top:3.5mm">
      <thead><tr><th>配置</th><th>改动</th><th class="r">1000 题总周期</th><th class="r">全集几何平均</th><th class="r">P3 正常用例</th><th class="r">&gt;5% 回退</th></tr></thead>
      <tbody>
        <tr><td>A0</td><td>基线</td><td class="r">33,121,895</td><td class="r">1.0000×</td><td class="r">1.0000×</td><td class="r">0</td></tr>
        <tr><td>A1</td><td>+ m2sPipe 旁路</td><td class="r">33,080,535</td><td class="r">1.0022×</td><td class="r">1.0010×</td><td class="r">0</td></tr>
        <tr><td>A2</td><td>+ m2sPipe 旁路 + dot16（不加软件）</td><td class="r">31,375,501</td><td class="r">1.0459×</td><td class="r">1.0700×</td><td class="r"><strong>10</strong>（最大 1.3028×）</td></tr>
        <tr><td>A3</td><td>+ 软件 S1–S7（不加硬件）</td><td class="r">15,688,958</td><td class="r">1.3661×</td><td class="r">3.2149×</td><td class="r"><strong>1</strong>（最大 1.0541×）</td></tr>
        <tr><td><strong>A4</strong></td><td><strong>旁路 + dot16 + S1–S7</strong></td><td class="r"><strong>12,373,443</strong></td><td class="r"><strong>1.5591×</strong></td><td class="r"><strong>5.5359×</strong></td><td class="r"><strong>0</strong>（最大 1.0332×）</td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="note">
        <span class="label">单独启用硬件时的 10 题回退</span>
        配置 A2 的 10 个 &gt;5% 回退集中在短小的非法/边界 P3 用例上：这些用例原本在几十个周期内即可报错，却被 MMIO 读写与启动开销拖慢（最大 1.3028×）。当瓶颈不在 MAC 时，增加 MAC 能力会引入额外开销，因此 A2 被标记为 <strong>REJECTED_SOLO_HW</strong>。
      </div>
      <div class="note teal-line">
        <span class="label">单独启用软件时的 1 题回退</span>
        配置 A3 的 1 个 &gt;5% 回退（1.0541×）来自一次代码布局偏移。其 P3 正常用例已达到 3.21×，但剩余 42% 的 MAC 占比仍需由 dot16 承担；因此 A3 被标记为 <strong>HOLD_SW_ONLY</strong>，未作为最终版本。
      </div>
    </div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "GPU 优化：纯软件路径",
    toc: "2.3 GPU 优化：纯软件路径",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.3 / GPU: PURE SOFTWARE</div>
    <h1>GPU 优化：纯软件路径</h1>
    <p class="lead" style="margin-top:3.4mm">GPU 路径保持在软件层：RTL、网表与布局均未改动，复用已签核的 54.76 mm² 物理实现。改动集中在运行其上的 C++ 代码：64 位软除改为 32 位，重复的 scale 拆解外提，LUT 内联。P3 正常用例加速 2.3900×。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig37_gpu_p3_sw_opt_and_ablation.png" alt="GPU P3 纯软件优化与消融">
      <div class="cap"><span class="n">图 6</span><strong>同样的 54.76 mm² 网表、0 个硬件改动：1000 题几何平均 1.2358×，P3 正常用例 2.3900×，NanoChat 1.3228×；9 个消融变体里，关闭 Q22 让 P3 慢 57.09%，关闭 Q5.11 让它慢 69.06%，而 S4 的 16 次手动展开反而慢 0.48%。</strong></div>
      <div class="src">来源：visualizations/figures/fig37_gpu_p3_sw_opt_and_ablation.png；数据：deliverables/gpu-p3-optimize/results/summary.json；gpu_ablation.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">S1 · Q22：修正量化错误</div>
        <p class="small" style="margin-top:1.5mm">早期原型用 <code>mag &lt;&lt; shift</code> 做 32 位左移。当 <code>shift ≥ 32</code> 或幅度会溢出时，它会静默截断：一个 2²⁵ × 2⁻⁶ 的值本应饱和到 127，却被算成 0。这意味着 306 个边界里有 56 个会误量化，最大差 128 个 INT8 台阶。终版改成“先判断幅度是否必然越界，再决定移位或饱和”，用 32 位 <code>divu/remu</code> 做必要的除法。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">S2 · Q5.11：外提重复的 scale 拆解</div>
        <p class="small" style="margin-top:1.5mm">每个 expert 调用里，gate/up 的 FP32 scale 被拆成尾数与指数 32 次。终版把它外提到循环外，只做 2 次，再内联 <code>p3_q5_apply</code>。在 9 个变体的反向控制中，拿掉 Q5.11 外提会使 P3 相对 A4 慢 69.06%；这是留一影响，不能与 Q22 的 57.09% 相加。</p>
      </div>
    </div>
    <div class="note rust-line" style="margin-top:3.5mm">
      <span class="label">S4 的负结果</span>
      将 16 次 INT8 乘加手动展开（S4）在 330 道 P3 题上比配置 A2/A3 多出 196,294 个周期（约 +0.48%），原因是代码体积与 I-cache 压力增加。最终配置 A4 仍保留 S4，该负结果一并报告。
    </div>
    <div class="sidenote">GPU 的零改动边界：<code>vortex_physical_top</code> 的 2,062/2,062 个寄存器阵列与 source/ 一致，前端 0 处功能修改；因此复用了 <code>signoff_v3 + inc4</code> 的 100 MHz 网表与 SPEF，未作重新签核声明。</div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "算子级性能",
    toc: "2.4 算子级性能",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.4 / 1000 CASES</div>
    <h1>算子级性能</h1>
    <p class="lead" style="margin-top:3.4mm">算子级加速比按每道题计算“优化前周期 ÷ 优化后周期”，再对三个算子统一取几何平均。几何平均使每道题权重相同，避免单个大 P3 用例掩盖 900 道小题的表现。两个平台均超过 5% 的目标线，但加速分布并不均匀。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig01_ops_geomean_ci.png" alt="CPU 与 GPU 1000 题几何平均加速">
      <div class="cap"><span class="n">图 7</span><strong>CPU 门级 1000 题几何平均 1.8515×（P3 5.56×），GPU 1.2358×（P3 正常用例 2.39×）；总周期下降分别是 3.20× 与 1.45×。几何平均数值较温和，原因在于 P1/P2 几乎未变，加速主要集中于 P3。</strong></div>
      <div class="src">来源：visualizations/figures/fig01_ops_geomean_ci.png；数据：CPU summary.json；GPU summary.json；Paired Bootstrap N=2000, seed=42；Sign Test p=9.13e-252</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card">
        <div class="large-label">CPU 分算子结果</div>
        <table style="margin:1.5mm 0 0">
          <thead><tr><th>切片</th><th class="r">题数</th><th class="r">门级几何平均</th><th class="r">总周期比</th></tr></thead>
          <tbody>
            <tr><td>P1 (Attention QK)</td><td class="r">330</td><td class="r">1.080×</td><td class="r">1.07×</td></tr>
            <tr><td>P2 (Attention AV)</td><td class="r">340</td><td class="r">1.076×</td><td class="r">1.07×</td></tr>
            <tr><td>P3 (MoE FFN)</td><td class="r">330</td><td class="r">5.558×</td><td class="r">6.94×</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card tint">
        <div class="large-label">GPU 分算子结果</div>
        <table style="margin:1.5mm 0 0">
          <thead><tr><th>切片</th><th class="r">题数</th><th class="r">几何平均</th><th class="r">说明</th></tr></thead>
          <tbody>
            <tr><td>P1</td><td class="r">330</td><td class="r">0.9929×</td><td>代码布局微慢</td></tr>
            <tr><td>P2</td><td class="r">340</td><td class="r">0.9932×</td><td>代码布局微慢</td></tr>
            <tr><td>P3（全部 330）</td><td class="r">330</td><td class="r">1.9264×</td><td>含非法/边界</td></tr>
            <tr><td>P3（正常 250）</td><td class="r">250</td><td class="r">2.3900×</td><td>主要收益来源</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">几何平均 ≠ 总周期比</span>
      几何平均对每道题赋予相同权重；总周期比按周期规模自然加权。CPU 的 P3 合法用例平均从 140,156 周期降至 20,117 周期（逐题几何平均约 6.97×）；但全部 1000 题的总周期比为 3.20×，逐题几何平均为 1.85×。P3 子集与全集的权重差别解释了这组差异；总比和几何平均回答不同问题：<strong>典型题的加速幅度</strong>由几何平均刻画，<strong>整批工作量的总时间变化</strong>由总周期比刻画。
    </div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "分布、尾部与回归",
    toc: "2.5 分布、尾部与回归",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.5 / DISTRIBUTION &amp; TAIL</div>
    <h1>分布、尾部与回归</h1>
    <p class="lead" style="margin-top:3.4mm">仅报告平均加速比会掩盖逐题差异。本工作逐题计算“候选 / 基线”比值：CPU 门级仅 25 题略慢（最大 +0.95%），GPU 有 750 题略慢（最大 +2.00%）；没有一题超过 5%。这些回退与收益一并呈现。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig02_ops_1000_strip_cdf.png" alt="1000 题散点与 ECDF">
      <div class="cap"><span class="n">图 8</span><strong>1000 个点全部展示，未作抽样；CPU 与 GPU 的绝大部分题落在 1.0–2.4× 之间，尾部仅有轻微回退。GPU 的 750 个微慢点来自代码布局与 I-cache 偏移，未削减 P3 的输入规模。</strong></div>
      <div class="src">来源：visualizations/figures/fig02_ops_1000_strip_cdf.png；数据：visualizations/experiments/exp1_ops_stats.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">CPU：25 题微慢的来源</div>
        <p class="small" style="margin-top:1.5mm">CPU 门级的最大回退为 <strong>1.0095×</strong>（P2-MINI-12，629 → 635 周期）；RTL 有 574 题回退，最大 1.0346×（P1-MINI-25，1213 → 1255）。门级结果分布较均匀：m2sPipe 旁路对 P1/P2 均有小幅改善，P3 的收益足以使整体超过 1.0。</p>
        <p class="small" style="margin:0">RTL 的 574 题回退来自与门级不同的编译与布局，逐题最多 +3.46%，仍低于 5%；该结果与整体 1.85× 的几何平均一并报告。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">GPU：750 题微慢</div>
        <p class="small" style="margin-top:1.5mm">GPU 的 P1/P2 代码逐字未改，但新增的 <code>p3_execute_opt</code> 改变了整个 ELF 的代码地址排布与直接映射 I-cache 冲突，于是 750 道未改动路径上的题微慢（最大 1.0200×，P1-MINI-12，26,047 → 26,569 周期）。这是代码布局的副作用，而非算法变慢；本工作<strong>未</strong>做“空操作 ELF”对照来完全剥离该影响，因此将其列为测量缺口。</p>
      </div>
    </div>
    <div class="note rust-line" style="margin-top:3.5mm">
      <span class="label">5% 目标的报告口径</span>
      逐题比值超过 1.05 的用例需要单独说明；本工作没有此类用例。不过，未超过阈值并不意味着无需披露：文中给出了 GPU 750 题、CPU RTL 574 题、CPU Gate 25 题的微慢，包括最差题名与周期数。这些回退不改变几何平均的结论，但会影响对该优化适用范围的判断。
    </div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "分类结果与协议覆盖",
    toc: "2.6 分类结果与协议覆盖",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.6 / FOUR CATEGORIES &amp; PROTOCOL</div>
    <h1>分类结果与协议覆盖</h1>
    <p class="lead" style="margin-top:3.4mm">1000/1000 的通过结果可按用例类别拆解：360 道基本功能、360 道数值边界、180 道布局/非法输入、100 道协议/恢复。四类对应不同的正确性要求：数值结果需位精确，非法输入需返回正确状态，协议需保证握手不丢数据，反压与复位后需能重新执行。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig03_category_matrix_protocol.png" alt="四类题矩阵与协议资格">
      <div class="cap"><span class="n">图 9</span><strong>四类用例在两平台全部达到 100%；协议用例在 CPU 上为 RTL 90/90 + Gate 90/90，在 GPU 上为 90/90。图中每根柱子都来自逐题结果。</strong></div>
      <div class="src">来源：visualizations/figures/fig03_category_matrix_protocol.png；数据：visualizations/experiments/exp1_ops_stats.json</div>
    </figure>
    <h3 style="margin-top:3.5mm">四类用例的内容</h3>
    <div class="grid4" style="margin-top:1.5mm">
      <div class="card accent">
        <div class="eyebrow">01–12 · 基本</div>
        <p class="small" style="margin:0">三个算子、十种 split/page/topk 组合；含 5 个用例 ID × 10 seed = 50 条预期错误（BAD_LENGTH / BAD_DESCRIPTOR），逐位一致。CPU/GPU 均 <strong>360/360</strong>。</p>
      </div>
      <div class="card tealbar">
        <div class="eyebrow" style="color:var(--teal)">13–24 · 数值</div>
        <p class="small" style="margin:0">最大、最小、正好一半、0 附近、饱和边界；BF16 RNE 与 Q22 RNE 均在此组验证。CPU/GPU 均 <strong>360/360</strong>。</p>
      </div>
      <div class="card" style="border-top:2pt solid var(--gold)">
        <div class="eyebrow" style="color:var(--gold)">25–30 · 非法</div>
        <p class="small" style="margin:0">错误 scale、坏描述符、长度错误、错误对齐，以及 30 条真实 BUS_ERROR。CPU/GPU 均 <strong>180/180</strong>。</p>
      </div>
      <div class="card" style="border-top:2pt solid var(--blue)">
        <div class="eyebrow" style="color:var(--blue)">31–34 · 协议</div>
        <p class="small" style="margin:0">反向压力、延迟响应、复位重来；握手不丢数据且恢复可重跑。CPU/GPU 均 <strong>100/100</strong>。</p>
      </div>
    </div>
    <div class="grid2" style="margin-top:3mm">
      <div class="note" style="margin:0">
        <span class="label">BUS_ERROR 来自真实总线事务</span>
        CPU 上 30 条 BUS_ERROR 来自真实 DMA 事务，而非测试台直接写入 status=5：固件发起真实 DMA，读 <code>0x30000000</code>，桥接器回传 <code>status = 5</code>、<code>dma_bytes = 16</code>。GPU 上通过 <code>mem_rsp_error</code> sticky fault 位推导出 <code>BUS_ERROR</code>。错误状态由总线端口返回。
      </div>
      <div class="note teal-line" style="margin:0">
        <span class="label">GPU：30 条故障注入用例</span>
        标准 RTLSIM 原本只能覆盖 970 条；本工作在 fault-capable RTLSIM 上逐条执行真实 <code>0xE0000000</code> 读，让 sticky <code>fault_o</code> 给出 fault=1，再把 kernel 的 status=6 提升为 BUS_ERROR。合并后 1000/1000，0 数值失败、0 不支持。口径为“970 条标准用例 + 30 条故障注入用例”。
      </div>
    </div>
    <div class="sidenote">34 类题之外还有 90 道协议题：P1/P2/P3 × MINI-31/32/33 × seed 1..10。CPU 在 RTL 与 Gate 上各跑一遍（90+90），GPU 在 optimized RTL 上跑 90。稳定性违例均为 0。</div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "13 段会话的端到端性能",
    toc: "2.7 13 段会话的端到端性能",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.7 / THIRTEEN SESSIONS</div>
    <h1>13 段会话的端到端性能</h1>
    <p class="lead" style="margin-top:3.4mm">除算子级测试外，本工作将 12 道冻结对话与“根号5等于几？”组成 13 段端到端会话，每段从 Prefill 执行到 EOS，并逐 token 校验。CPU 门级的 13 段总时间从 1080.18 ms 降至 876.82 ms；GPU 从 1582.07 ms 降至 1204.57 ms。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig05_nano_13sessions_speedup.png" alt="13 段 NanoChat 逐题 E2E 加速">
      <div class="cap"><span class="n">图 10</span><strong>13 段会话、92 个输出 token，CPU 每段都缩短约 17–21%，整体 E2E 几何平均 1.2398×；逐题差异来自 P3 在每段中的占比与输出 token 数。</strong></div>
      <div class="src">来源：visualizations/figures/fig05_nano_13sessions_speedup.png；数据：visualizations/experiments/exp2_nano_llm.json；CPU/GPU 会话 evidences</div>
    </figure>
    <div class="grid3" style="margin-top:3.5mm">
      <div class="stat tealstat"><div class="tag">CPU · GATE</div><div class="num">1080.18 <small>→ 876.82 ms</small></div><div class="lab">13 段总 E2E；几何平均 1.2398×；总时间比 1.2319×</div></div>
      <div class="stat goldstat"><div class="tag">GPU · RTL</div><div class="num">1582.07 <small>→ 1204.57 ms</small></div><div class="lab">13 段总 E2E；几何平均 1.3228×；非门级，但门级逐周期校验通过</div></div>
      <div class="stat"><div class="tag">TOKENS</div><div class="num">92 <small> 个</small></div><div class="lab">含 EOS；不含 EOS 79 个。对所有版本，输出 token 序列完全一致</div></div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">端到端主指标的选取</span>
      P3（MoE FFN）在每个 decode token 中都会执行，其影响覆盖整次生成而非仅首个 token。按主要改动位置区分，P1 主要影响 TTFT，P2 主要影响每 token 延迟，P3 主要影响整次会话。因此本工作以 <strong>13 段会话的端到端时间</strong>为主指标，同时给出 TTFT、TPOT 与 ITL。
    </div>
    <div class="sidenote">CPU 13 段总周期 87,682,353（门级 candidate）vs 108,017,891（baseline Gate）；GPU 门级 13 段回放 120,530,008 周期，0 失配 / 0 竞争。会话含 12 段冻结题 + “根号5等于几？”。</div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "服务级指标",
    toc: "2.8 服务级指标",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.8 / SERVING METRICS</div>
    <h1>服务级指标</h1>
    <p class="lead" style="margin-top:3.4mm">在真实产品中，用户关心的是按下回车后多久看到第一个字，以及后续每个字的输出间隔；这些分别对应 TTFT、TPOT 与 ITL。它们与周期数描述的是同一执行过程的不同切面，分开统计才能定位收益来自哪一阶段。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig06_llm_serving_distributions.png" alt="13 会话 TTFT/TPOT/ITL 与吞吐">
      <div class="cap"><span class="n">图 11</span><strong>CPU candidate Gate 的 TTFT p50 为 23.30 ms、TPOT p50 为 6.43 ms、ITL p95 为 7.94 ms；输出吞吐从 85.2 tok/s 升到 104.9 tok/s。GPU 的绝对延迟更高，但相对自己的基线仍有 1.32× 的端到端提升。</strong></div>
      <div class="src">来源：visualizations/figures/fig06_llm_serving_distributions.png；数据：visualizations/experiments/exp2_nano_llm.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card">
        <div class="large-label">TTFT、TPOT 与 ITL 的定义</div>
        <div class="rowline"><div class="k">TTFT</div><div class="v">从提交到第一个输出 token 的时间；主要吃 Prefill（P1）。CPU candidate 的 <strong>平均值</strong>从 34.86 ms 降到 26.03 ms；p50 是 23.30 ms。</div></div>
        <div class="rowline"><div class="k">TPOT</div><div class="v">首 token 之后，每个输出 token 的平均间隔；主要吃 Decode（P2/P3）。CPU candidate 平均 7.72 → 6.60 ms；p50 是 6.43 ms。</div></div>
        <div class="rowline"><div class="k">ITL</div><div class="v">任意相邻两个 token 的实际间隔，能暴露尾延迟。CPU candidate 的 p50 / p95 是 6.71 / 7.94 ms。</div></div>
      </div>
      <div class="card tint">
        <div class="large-label">尾部指标与均值</div>
        <p class="small" style="margin-top:1.5mm">13 段会话既包含 4 个 token 的问候，也包含 11 个 token 的拒答；直接对 token 数取平均得到的“平均每 token 时间”缺乏明确的物理含义。本文分别报告 Prefill 与 Decode 吞吐、ITL 的 p50/p95/max，并注明 EOS 是否计入输出（92 与 79 两种口径）。</p>
        <p class="small" style="margin:0">口径统一后，CPU 候选的绝对时间为：13 段总 E2E 876.82 ms，输出 <strong>104.9 tok/s</strong>（含 EOS）/ 90.1 tok/s（去 EOS）。GPU 候选为 1204.57 ms、76.4 tok/s。</p>
      </div>
    </div>
    <div class="note rust-line" style="margin-top:3.5mm">
      <span class="label">GPU 的绝对时间与优化目标</span>
      GPU 的优化目标是相对自身的 1582.07 ms 基线，而非与 CPU 的 876.8 ms 比较。
    </div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "单题案例：√5 的执行路径",
    toc: "2.9 单题案例：√5 的执行路径",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.9 / THE 100.5 ms ANSWER</div>
    <h1>单题案例：√5 的执行路径</h1>
    <p class="lead" style="margin-top:3.4mm">以 13 段会话中的“根号5等于几？”为例：CPU 候选门级完成该题用时 100.54 ms，GPU 候选 RTL 用时 144.02 ms。两端输出的均为“我无法获知实时天气。”，而非数学答案。该输出的每个毫秒都对应可追溯的硬件周期。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig04_nano_sqrt5_timeline.png" alt="sqrt5 时间轴与硬件/墙钟分离">
      <div class="cap"><span class="n">图 12</span><strong>横轴为 100 MHz 下的芯片时间，而非主机耗时。CPU candidate Gate 的 11 个 token 在 100.5 ms 内完成；同一仿真在宿主机上耗时 390 s。两者相差 3,880 倍，度量对象不同。</strong></div>
      <div class="src">来源：visualizations/figures/fig04_nano_sqrt5_timeline.png；数据：visualizations/experiments/exp2_nano_llm.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">硬件时间 vs 仿真墙钟</div>
        <table style="margin:1.5mm 0 0">
          <thead><tr><th>对象</th><th class="r">芯片时间</th><th class="r">仿真墙钟</th></tr></thead>
          <tbody>
            <tr><td>CPU candidate RTL</td><td class="r">100.5 ms</td><td class="r">14.4 s</td></tr>
            <tr><td>CPU candidate Gate</td><td class="r">100.5 ms</td><td class="r">390.04 s（5 次中位）</td></tr>
            <tr><td>GPU baseline RTL</td><td class="r">185.9 ms</td><td class="r">428.68 s</td></tr>
            <tr><td>GPU optimized RTL</td><td class="r">144.02 ms</td><td class="r">231.94 s（5 次中位）</td></tr>
          </tbody>
        </table>
        <p class="small" style="margin-top:2mm">GPU 的 144.02 ms 对应 14,402,376 周期，CPU 的 100.54 ms 对应 10,054,160 周期。两者输入不同（是否带问号）、执行方式不同，不能把 144 与 100 直接作为“同一道题的同平台比较”。</p>
      </div>
      <div class="stack">
        <p class="takeaway"><strong>芯片时间与仿真墙钟相差 3,880 倍，两者度量对象不同，不能互换。</strong></p>
        <div class="note teal-line">
          <span class="label">口径控制规则</span>
          1. 所有图表的 x 轴/标题都写清“cycles @100 MHz”或“wall clock (s)”；<br>
          2. 报告正文仅在“仿真成本”语境提及墙钟，不将其放入吞吐/时延表；<br>
          3. 同一段对比必须来自同一类仿真边界（RTL vs RTL、Gate vs Gate）；<br>
          4. 输入不同时（9 token vs 10 token），注明输入写法，不通过相减构造“加速比”。
        </div>
      </div>
    </div>
    <div class="sidenote">墙钟数据：CPU Gate sqrt5 5 次 [399.50, 387.36, 388.85, 390.04, 390.18] s，中位 390.04 s；CPU baseline Gate 中位 526.06 s；GPU optimized RTL 5 次 [232.79, 234.01, 231.94, 229.04, 231.69] s，中位 231.94 s。</div>
    `
  },
  {
    part: "2 · 性能分析与优化",
    title: "性能与代价汇总",
    toc: "2.10 性能与代价汇总",
    tocGroup: "2 · 性能分析与优化",
    html: `
    <div class="kicker">2.10 / PERFORMANCE &amp; COST</div>
    <h1>性能与代价汇总</h1>
    <p class="lead" style="margin-top:3.4mm">本节汇总性能收益与相应代价，逐项给出 CPU 与 GPU 的加速比、面积、同口径功耗与总能量；具体依据在第 50–58 页展开。</p>
    <div class="receipt" style="margin-top:5mm">
      <div style="display:flex;justify-content:space-between;font-size:7pt;letter-spacing:.1em;color:#8d8270;margin-bottom:2mm"><span>STUDENT-MINI-V1 · 100 MHz · SKY130HD</span><span>SUMMARY · 64</span></div>
      <div class="rrow" style="font-weight:700;border-bottom:1pt solid #b9ad99;padding-bottom:1.8mm"><span>项目</span><span>CPU</span><span>GPU</span></div>
      <div class="rrow"><span>1000 题几何平均</span><span>1.8515×</span><span>1.2358×</span></div>
      <div class="rrow"><span>P3 正常用例</span><span>6.9737×</span><span>2.3900×</span></div>
      <div class="rrow"><span>13 段 NanoChat E2E</span><span>1.2398×</span><span>1.3228×</span></div>
      <div class="rrow"><span>13 段总时间</span><span>1080.18 → 876.82 ms</span><span>1582.07 → 1204.57 ms</span></div>
      <div class="rrow"><span>面积代价</span><span>+1.17%（实例）/ 裸片不变</span><span>+0.00%</span></div>
      <div class="rrow"><span>同口径功耗（SAIF）</span><span>181.70 → 195.93 mW（+7.8%）</span><span>1304.98 → 1305.52 mW（+0.04%）</span></div>
      <div class="rrow"><span>13 段总能量</span><span>196.27 → 171.80 mJ（−12.5%）</span><span>2064.56 → 1572.59 mJ（−23.8%）</span></div>
      <div class="rrow"><span>微慢的题</span><span>25（Gate）≤ +0.95%</span><span>750 ≤ +2.00%</span></div>
      <div class="rrow"><span>&gt;5% 回退</span><span>0</span><span>0</span></div>
      <div class="rrow total"><span>小结</span><span>用面积和功率换时间</span><span>用代码和指令换时间</span></div>
    </div>
    <div class="grid2" style="margin-top:4mm">
      <div class="note">
        <span class="label">汇总表的口径说明</span>
        CPU 的功率上升 7.8%，总能量下降 12.5%，原因是时间缩短幅度超过功率上升幅度（P3 周期降幅 85.6%）。GPU 的功率基本不变，总能量下降 23.8%，收益来自时间与指令数减少，而非降低电源电压。<strong>速度与能耗并不总是同向变化。</strong>
      </div>
      <div class="note teal-line">
        <span class="label">未计入“零代价”的项目</span>
        本工作没有将“0 面积增加”表述为“免费”。GPU 方案不改硬件，但其 CPU 侧代码体积、I-cache 与 DMA 指令流量的变化在第 55 页单独披露。CPU 的功率上升也如实列出：195.93 mW 高于基线的 181.70 mW。
      </div>
    </div>
    `
  }
];
export default pages;
