
const pages = [
  {
    part: "5 · 代价、物理实现与应用",
    title: "芯片内部：金属堆叠与天线效应",
    toc: "5.0 芯片内部：金属堆叠与天线效应",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.0 / SILICON INTERIOR</div>
    <h1>芯片内部：金属堆叠与天线效应</h1>
    <p class="lead" style="margin-top:3.4mm">在讨论面积、功耗与签核之前，先回到连接器件的金属本身。图 20 给出 SKY130HD 的纵向层序，图 21 说明制造过程中长金属线为何会收集电荷，以及天线二极管或上层金属跳线如何提供放电路径。两图均为机制示意，不按比例，也不对应某一张版图的提取结果。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-new/metal-stack-clean.png" alt="SKY130HD 金属层堆叠与通孔栈" style="width:140mm;margin:0 auto">
      <div class="cap"><span class="n">图 20</span><strong>硅片之上的互连堆叠：p 衬底、n 阱、扩散、多晶硅、li1 与 met1–met5；右上为 met5 到栅极的通孔栈。</strong></div>
      <div class="src">依据 SkyWater SKY130 PDK 的 Layers Reference、Criteria &amp; Assumptions 与 sky130_fd_sc_hd 技术文件重绘 [21]；纵向厚度为定性示意。</div>
    </figure>
    <figure class="fig" style="margin-top:3.5mm">
      <img src="assets/figures-new/antenna-effect-clean.png" alt="天线效应与天线二极管保护机制" style="width:140mm;margin:0 auto">
      <div class="cap"><span class="n">图 21</span><strong>天线效应及保护：长金属线在等离子体刻蚀中收集电荷；若没有到衬底的放电路径，电荷会在栅氧化层上建立电压。天线二极管提供就近泄放，上层金属跳线缩短低层刻蚀时连接栅极的金属长度。</strong></div>
      <div class="src">机制示意，不代表本项目版图一定插入二极管或跳线；依据 SkyWater SKY130 天线规则重绘 [21]，机制参考 [22]、[23]。</div>
    </figure>
    <div class="note" style="margin-top:3mm">
      <span class="label">从机制到本项目</span>
      GPU 终版门级网表与 DEF 保留了 51,983 个 <code>sky130_fd_sc_hd__diode_2</code>，结构 LVS 中与 DEF 逐一匹配，最终 ANT=0。CPU v5 经过 5 轮增量天线消零（438 → 43 → 8 → 4 → 2 → 0），并替换唯一探针单元 <code>place21863</code>，最终 DRC/ANT 均为 0。图 21 解释的是这些检查所针对的物理机制，不代替版图提取与检查结果。
    </div>
        
`
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "算子快了多少",
    toc: "5.1 算子级结果",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.1 / OPERATOR SPEEDUP</div>
    <h1>算子级结果</h1>
    <p class="lead" style="margin-top:3.4mm">算子级加速比按每道题计算“优化前周期 ÷ 优化后周期”，再对三类算子取几何平均。报告同时给出总周期比与 95% 置信区间，分别用于反映典型单题与整体工作负载。</p>
    <div class="grid2" style="margin-top:5mm">
      <div class="card accent">
        <div class="tag" style="font-size:6.3pt;color:var(--rust);font-weight:700;letter-spacing:.13em">CPU · GATE vs GATE</div>
        <div class="bignumber" style="margin-top:2mm">1.8515<small style="font-size:16pt">×</small></div>
        <p class="small" style="margin-top:1.5mm">95% Paired Bootstrap CI：[1.759, 1.951]；Sign Test p = 9.13e-252。1000 题总周期 44,655,332 → 13,944,257（3.2024×）。</p>
        <table style="margin-top:2mm">
          <thead><tr><th>切片</th><th class="r">题</th><th class="r">几何平均</th></tr></thead>
          <tbody>
            <tr><td>P1</td><td class="r">330</td><td class="r">1.080×</td></tr>
            <tr><td>P2</td><td class="r">340</td><td class="r">1.076×</td></tr>
            <tr><td>P3</td><td class="r">330</td><td class="r">5.558×</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card tealbar">
        <div class="tag" style="font-size:6.3pt;color:var(--teal);font-weight:700;letter-spacing:.13em">GPU · RTL / GATE</div>
        <div class="bignumber" style="margin-top:2mm;color:var(--teal)">1.2358<small style="font-size:16pt">×</small></div>
        <p class="small" style="margin-top:1.5mm">RTL 121,050,601 周期；门级 124,457,401 周期；两处逐题 0 失配 / 0 竞争。总周期 175,122,348 → 121,050,601（1.4468×）。</p>
        <table style="margin-top:2mm">
          <thead><tr><th>切片</th><th class="r">题</th><th class="r">几何平均</th></tr></thead>
          <tbody>
            <tr><td>P1</td><td class="r">330</td><td class="r">0.9929×</td></tr>
            <tr><td>P2</td><td class="r">340</td><td class="r">0.9932×</td></tr>
            <tr><td>P3</td><td class="r">330</td><td class="r">1.9264×</td></tr>
            <tr><td>P3 正常</td><td class="r">250</td><td class="r">2.3900×</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="note" style="margin-top:4mm">
      <span class="label">分布的集中程度</span>
      CPU 的 1.85× 主要来自 P3；P1/P2 约为 1.08×。dot16 与 S1–S7 均作用于 P3，m2sPipe 旁路主要为这些改动让路。GPU 的 1.24× 也主要集中在 P3；P1/P2 因代码布局略慢，P3 正常用例达到 2.39×。两个平台都没有减少 P1/P2 的题目或随机种子，1000 题的每个 seed 均保留。
    </div>
    <div class="note teal-line" style="margin-top:3.5mm">
      <span class="label">为什么同时报告总周期比</span>
      总周期比受 P3 的大工作量影响：CPU 为 3.20×，GPU 为 1.45×；几何平均则反映典型单题：CPU 1.85×、GPU 1.24×。两个指标回答不同问题，报告同时给出。
    </div>
    <div class="sidenote">数据：CPU <code>summary.json → soc_4grid.candidate_gate.ops_speedup_geomean</code>；GPU <code>results/optimized/{rtl,gate}/gpu.json</code>；Bootstrap 与 Sign Test 在 <code>exp1_ops_stats.json</code>。没有一条题被排除出 1000 题；>5% 回退为 0。</div>
    `
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "提速算不算数",
    toc: "5.2 晋升条件与签核",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.2 / PROMOTION</div>
    <h1>晋升条件与签核</h1>
    <p class="lead" style="margin-top:3.4mm">优化结果能否被采纳，需要同时满足功能正确、比较条件一致和物理实现可接受等条件。GPU 未改硬件，因而沿用原有物理签核；CPU 改动了 dot16 与 1R1W 映射，重新完成了综合、布局布线、RC 提取与 STA。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig21_candidate_genealogy.png" alt="CPU 候选演进与失败淘汰">
      <div class="cap"><span class="n">图 22</span><strong>CPU 候选链的取舍：A2（m2sPipe+dot16，未改软件）未晋级，A3（仅软件）暂缓，v4（1RW SRAM）归档；A0→A4→signoff_v5_1r1w 的版本链完整，16 项检查全部通过。</strong></div>
      <div class="src">来源：visualizations/figures/fig21_candidate_genealogy.png；数据：deliverables/p3-optimize/cpu_evidence/results/candidates.json</div>
    </figure>
    <div class="split" style="margin-top:3.5mm">
      <div>
        <table class="tbl-compact">
          <thead><tr><th>检查项</th><th>CPU v5</th><th>GPU P3 SW</th></tr></thead>
          <tbody>
            <tr><td>改了硬件？</td><td>是（dot16 + 1R1W 映射）</td><td><strong>否（0 处 RTL）</strong></td></tr>
            <tr><td>重新签核？</td><td>是；100MHz 目标下收敛</td><td>复用 <code>signoff_v3 + inc4</code>；无需重签</td></tr>
            <tr><td>RTL + Gate 通过</td><td>各 1000/1000</td><td>各 1000/1000；门级 0 失配</td></tr>
            <tr><td>协议 / 恢复</td><td>RTL 90/90 + Gate 90/90</td><td>90/90</td></tr>
            <tr><td>Nano 13 会话</td><td>52/52 轮 0 token 失配</td><td>13/13 RTL + 门级 0 失配</td></tr>
            <tr><td>提速 ≥0.1%</td><td>1.8515×</td><td>1.2358×</td></tr>
            <tr><td>时序 / DRC</td><td>Setup +0.3122 / Hold +0.3219 ns；DRC=0；ANT=0</td><td>沿用 +0.0459/+0.0623 ns；DRC=0；ANT=0</td></tr>
            <tr><td>检查结果</td><td><strong>16/16 PASS</strong></td><td><strong>14/14 PASS</strong></td></tr>
          </tbody>
        </table>
        <div class="table-note">硬件改动必须重新签核；CPU 的 dot16 与 1R1W 映射均属于硬件改动，因此 v5 重新经过综合、布局布线、RC 提取与 STA。GPU 没有 RTL 改动，物理实现与 SPEF 完全复用；这并非跳过签核，而是没有新的硬件需要签核。</div>
      </div>
      <div class="stack">
        <div class="note">
          <span class="label">GPU 为什么不算“没有签核”</span>
          GPU 用的是已经通过 100MHz 物理签核的 <code>vortex_physical_top</code>；P3 纯软件只改运行在它上面的二进制。物理对象没有变，因此原签核的 Setup/Hold/DRC/ANT 继续适用。如果软件改了硬件（例如曾经考虑的 dot16 MMIO），就必须重签——这条边界我们守住了。
        </div>
        <div class="note rust-line">
          <span class="label">CPU 的“重新签核”到底做了什么</span>
          v5 不是 v4 改个名：恢复了 12 颗原生 1R1W SRAM、25 颗 ROM、<code>student_mini_native_dma_bridge</code> 与 <code>dma_bytes</code> CSR；重新做了 Yosys/OpenROAD/OpenRCX、5 轮天线清零、1 颗探针单元替换，最后 Setup +0.312 ns、Hold +0.322 ns、DRC/ANT 0、结构 LVS 67,302/67,302。
        </div>
      </div>
    </div>
    `
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "为什么快",
    toc: "5.3 速度来源与贡献分解",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.3 / ATTRIBUTION</div>
    <h1>速度来源与贡献分解</h1>
    <p class="lead" style="margin-top:3.4mm">性能来源需要用逐一关闭改动、计数器和对照实验来支持。CPU 侧有 5 档消融、8 个正交实验组合以及一个 Amdahl 分析；GPU 侧有 9 个变体，其中包含 4 个只关闭单一改动的对照。</p>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">CPU · 开/关的最小对照</div>
        <table style="margin-top:1.5mm">
          <thead><tr><th>打开</th><th class="r">全集几何</th><th class="r">P3_ok</th><th class="r">回退 &gt;5%</th></tr></thead>
          <tbody>
            <tr><td>A0 基线</td><td class="r">1.0000×</td><td class="r">1.0000×</td><td class="r">0</td></tr>
            <tr><td>A1 +m2s</td><td class="r">1.0022×</td><td class="r">1.0010×</td><td class="r">0</td></tr>
            <tr><td>A2 +m2sPipe+dot16</td><td class="r">1.0459×</td><td class="r">1.0700×</td><td class="r">10</td></tr>
            <tr><td>A3 +S1–S7</td><td class="r">1.3661×</td><td class="r">3.2149×</td><td class="r">1</td></tr>
            <tr><td><strong>A4 全部</strong></td><td class="r"><strong>1.5591×</strong></td><td class="r"><strong>5.5359×</strong></td><td class="r"><strong>0</strong></td></tr>
          </tbody>
        </table>
        <p class="small" style="margin-top:2mm">2³ 因子实验进一步把 F1（m2s）、F2（dot16）、F3（软件）拆成 8 个角：F3 主效应 −54.99%，F2 主效应 −7.49%，唯一显著交互 F2×F3 −2.35%。这和 Amdahl 的解释一致：**硬件只有在软件解除标量瓶颈后，才获得真正的边际。**</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">GPU · 逐一关闭的对照</div>
        <table style="margin-top:1.5mm">
          <thead><tr><th>变体</th><th class="r">P3 330 题</th><th class="r">相对 A4 差值</th></tr></thead>
          <tbody>
            <tr><td>A0 基线</td><td class="r">95.66M</td><td class="r">+54.39M（+131.8%）</td></tr>
            <tr><td>A1 +Q22</td><td class="r">69.56M</td><td class="r">+28.29M（+68.6%）</td></tr>
            <tr><td>A2 +Q22+Q5</td><td class="r">41.07M</td><td class="r">−0.20M（−0.48%）</td></tr>
            <tr><td>A4 全开</td><td class="r">41.27M</td><td class="r">0</td></tr>
            <tr><td>L1 drop Q22</td><td class="r">64.83M</td><td class="r"><strong>+23.56M（+57.1%）</strong></td></tr>
            <tr><td>L2 drop Q5</td><td class="r">69.77M</td><td class="r"><strong>+28.50M（+69.1%）</strong></td></tr>
            <tr><td>L4 drop dot16</td><td class="r">41.07M</td><td class="r">−0.20M（−0.48%）</td></tr>
          </tbody>
        </table>
        <p class="small" style="margin-top:2mm">L4 关闭 dot16 后反而略快 0.48%，原因是 16 次标量展开带来的 I-cache 压力。负贡献也保留在表中，而不仅列出正贡献。</p>
      </div>
    </div>
    <div class="note" style="margin-top:4mm">
      <span class="label">机制与计数器</span>
      CPU：指令数 15.83M → 6.90M（−56.4%）；I-bus 字节 17.6MB → 1.08MB（P3，−93.85%）；CPI 2.092 → 1.792。GPU：指令数 8.63M → 3.53M（−59.1%）；DCache 14,849,544 → 13,764,776 B（−7.31%）；DMA 28,639,232 → 29,631,744 B（+3.47%）。<strong>CPU 的收益来自减少数据转换与指令，GPU 的收益来自减少除法与缩放；两者都未减少题目数量。</strong>
    </div>
    <div class="sidenote">CPU 的 2³ 实验与 A0–A4 是同一批 1000 题，所有 0 失配；GPU 的 9 个变体是同一批 330 道 P3，330/330 位精确。GPU 的 A1/A2/L1/L2 均以 A4 为参照，而非基线；A4 为终版。来源：<code>cpu_ablation.json</code>、<code>exp6_factorial_2x3.json</code>、<code>gpu_ablation.json</code>。</div>
    `
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "小模型快了多少",
    toc: "5.4 会话与小模型结果",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.4 / NANOCHAT</div>
    <h1>会话与小模型结果</h1>
    <p class="lead" style="margin-top:3.4mm">对 P3 的优化以<strong>整次会话时间</strong>为主指标，同时报告首 token（TTFT）与每 token（TPOT）延迟。两个平台还必须满足逐 token 一致，否则加速结果不成立。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>指标</th><th class="r">CPU baseline Gate</th><th class="r">CPU candidate Gate</th><th class="r">GPU baseline</th><th class="r">GPU optimized</th></tr></thead>
      <tbody>
        <tr><td>13 段总 E2E</td><td class="r">1080.18 ms</td><td class="r"><strong>876.82 ms</strong></td><td class="r">1582.07 ms</td><td class="r"><strong>1204.57 ms</strong></td></tr>
        <tr><td>端到端几何平均</td><td class="r">1.0000×</td><td class="r"><strong>1.2398×</strong></td><td class="r">1.0000×</td><td class="r"><strong>1.3228×</strong></td></tr>
        <tr><td>总时间比</td><td class="r">1.0000×</td><td class="r">1.2319×</td><td class="r">1.0000×</td><td class="r">1.3134×</td></tr>
        <tr><td>平均 TTFT</td><td class="r">34.86 ms</td><td class="r">26.03 ms</td><td class="r">52.45 ms</td><td class="r">35.97 ms</td></tr>
        <tr><td>平均 TPOT</td><td class="r">7.72 ms</td><td class="r">6.60 ms</td><td class="r">11.10 ms</td><td class="r">9.03 ms</td></tr>
        <tr><td>sqrt5 单题 E2E</td><td class="r">121.7 ms</td><td class="r"><strong>100.54 ms</strong></td><td class="r">185.89 ms</td><td class="r"><strong>144.02 ms</strong></td></tr>
        <tr><td>token 失配</td><td class="r">—</td><td class="r"><strong>0</strong></td><td class="r">—</td><td class="r"><strong>0</strong></td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">CPU：主指标快 23.98%</div>
        <p class="small" style="margin-top:1.5mm">13 段 E2E 几何平均 <strong>1.2398×</strong>（总时间比 1.2319×）；门级 13 段 92 个输出 token 全部逐位一致。主指标选择整次会话时间，是因为 P3 在每个 decode token 中都会执行，而不只影响首个 token。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">GPU：主指标快 32.28%</div>
        <p class="small" style="margin-top:1.5mm">13 段 E2E 几何平均 <strong>1.3228×</strong>；RTL 1,204.57 ms、门级 120,530,008 周期 0 失配。sqrt5 从 185.89 ms 到 144.02 ms（1.2907×）；TTFT/TPOT 也都变快，但主指标仍是整句。</p>
      </div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">NanoChat 的模型规模与边界</span>
      NanoChat 只有 11,344 个冻结参数、1 层、hidden 16、1 head；它的对话只有 12 道冻结题 + “根号5等于几？”（测试 11 个输出 token）。优化对象是模型在 SoC 上的执行时间；模型权重、tokenizer 与输出长度均未改变，token 序列逐位一致。因此这里的加速来自执行效率，而不是更换模型或缩短输出。
    </div>
    <div class="sidenote">CPU：<code>CPU_FINAL_REPORT.md §07</code>；GPU：<code>OPTIMIZATION_REPORT.md §六</code>。GPU 的 13 段门级回放 120,530,008 周期，CPU 的 13 段门级总周期 87,682,353；E2E 均按 100 MHz 换算。GPU 的 baseline 绝对时间为 1582.07 ms（RTL），不是门级。</div>
    `
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "代价报全",
    toc: "5.5 代价与边界条件",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.5 / COSTS</div>
    <h1>代价与边界条件</h1>
    <p class="lead" style="margin-top:3.4mm">面积、功耗、能量、访存流量以及变慢的题，均属于优化的实际代价。未测项应明确标注为未测；本表汇总当前能够提供的全部代价数据。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig11_energy_per_op_and_token.png" alt="单次算子能耗与每 token 能耗">
      <div class="cap"><span class="n">图 23</span><strong>虽然 CPU 的平均功率上升 7.8%，但 P3 全 330 题平均的单次算子能量从 195.9 µJ 降到 30.9 µJ（−84.2%），13 段会话总能量下降 12.5%；GPU 的功率几乎不变，sqrt5 单次能量下降 22.49%。</strong></div>
      <div class="src">来源：visualizations/figures/fig11_energy_per_op_and_token.png；数据：visualizations/experiments/exp4_ppa_energy.json；<code>cpu_workload.json</code>；<code>gpu_workload.json</code></div>
    </figure>
    <table class="tbl-compact" style="margin-top:3.5mm">
      <thead><tr><th>代价</th><th>CPU</th><th>GPU</th></tr></thead>
      <tbody>
        <tr><td>裸片 / 实例面积</td><td>23.92 mm² 不变；实例 +1.17%；dot16 0.332% 裸片</td><td>54.76 mm² 不变；<strong>+0.00%</strong></td></tr>
        <tr><td>同口径功耗（30-SAIF）</td><td>181.70 → 195.93 mW（<strong>+7.8%</strong>）</td><td>1304.98 → 1305.52 mW（+0.04%）</td></tr>
        <tr><td>13 段总能量</td><td>196.27 → <strong>171.80 mJ</strong>（−12.5%）；EDP −28.9%</td><td>2064.56 → <strong>1572.59 mJ</strong>（−23.8%）</td></tr>
        <tr><td>sqrt5 单题能量</td><td><strong>19.70 mJ</strong></td><td>242.59 → <strong>188.03 mJ</strong>（−22.49%）</td></tr>
        <tr><td>访存流量（1000 题）</td><td>I-bus 20.55M → 3.75M B（−81.7%）；D-bus 3.49M → 2.45M B（−29.9%）</td><td>DCache 14.85M → 13.76M B（−7.31%）；DMA 28.64M → 29.63M B（<strong>+3.47%</strong>）</td></tr>
        <tr><td>变慢的题</td><td>Gate 25（最大 +0.95%）；RTL 574（最大 +3.46%）</td><td><strong>750</strong>（最大 +2.00%，P1-MINI-12）</td></tr>
        <tr><td>&gt;5% 回退</td><td>0</td><td>0</td></tr>
      </tbody>
    </table>
    <div class="note" style="margin-top:3mm">
      <span class="label">DMA 流量为什么增加了 3.47%</span>
      GPU 的优化代码段变长，取指/参数搬运的冷启动随之增加，DMA 字节从 28.64M 到 29.63M。这不是“访存优化”，但必须报；同样，CPU 的 I-bus 降 81.7% 来自代码更紧凑与软浮点调用消失，并不代表计算量减少。方向相反的代价在同一张表中列出。
    </div>
    <div class="sidenote">CPU 功率：30-SAIF 平均 195.93 mW；baseline 181.70 mW 来自 exp4 的同口径冻结 SAIF；Vectorless 是 163.00→188.92 mW，另一种口径，不能混。GPU 30-SAIF 1304.98→1305.52；PT Vectorless 1,645 mW 与 OpenROAD 1,381.48 mW 也未混。来源：<code>exp4_ppa_energy.json</code>、<code>cpu_power.json</code>、<code>gpu_workload.json</code>。</div>
    `
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "CPU 的物理签核",
    toc: "5.6 CPU 物理实现与签核",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.6 / CPU PHYSICAL SIGNOFF</div>
    <h1>CPU 物理实现与签核</h1>
    <p class="lead" style="margin-top:3.4mm">CPU 是唯一修改了硬件的平台，因此需要重新签核。本节给出最差路径的裕量分布、修正后的 Setup/Hold 数值和物理检查结果；它们共同支持对加速结果物理可信性的判断。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig15_sta_slack_critical_path.png" alt="CPU Post-RCX STA 与关键路径">
      <div class="cap"><span class="n">图 24</span><strong>Top-1000 Setup/Hold 路径的裕量分布全为正；最差 Setup 路径 12.27 ns 到达时间、+0.312 ns 裕量，路径中包含 3.26 ns 时钟树、3.57 ns 缓冲/线、0.80 ns RCX 线延迟。100 MHz 在 TT 下闭合。</strong></div>
      <div class="src">来源：visualizations/figures/fig15_sta_slack_critical_path.png；数据：visualizations/experiments/exp5_physical_sta.json；<code>sta_signoff.rpt</code></div>
    </figure>
    <table class="tbl-compact" style="margin-top:3.5mm">
      <thead><tr><th>检查</th><th>CPU signoff_v5_1r1w</th></tr></thead>
      <tbody>
        <tr><td>Setup / Hold WNS（OpenSTA, Post-RCX）</td><td><strong>+0.3122 / +0.3219 ns</strong>，TNS 0.0 / 0.0</td></tr>
        <tr><td>PrimeTime 复核</td><td>Setup +0.385 / Hold +0.279 ns（TNS 0）</td></tr>
        <tr><td>DRC / Antenna / set_false_path</td><td><strong>0 / 0 / 0 条</strong></td></tr>
        <tr><td>结构 LVS / PDN</td><td>67,302 / 67,302（DEF↔Verilog）；VDD &amp; VSS PASS</td></tr>
        <tr><td>封装引脚</td><td>321 signal + 2 PG；对基线最大偏差 0.0020 µm</td></tr>
        <tr><td>裸片 / 利用率</td><td>23.92 mm² / 38%；设计实例 9,019,202 µm²（+1.17%）</td></tr>
        <tr><td>多角 PVT</td><td>TT/FF 可过 100MHz；ss_100C_1v60 下 Fmax ≈ 51.6 MHz（宏库仍 TT）</td></tr>
      </tbody>
    </table>
    <div class="note" style="margin-top:3mm">
      <span class="label">签核的边界</span>
      这次签核是 <strong>OpenSTA + OpenRCX SPEF 在 TT 25°C / 1.8V / 100MHz</strong> 下的结果，不是全芯片 SDF 后仿。p3_dot4 另外做了 200 个向量的 SDF 反标（200/200 PASS，最慢 5.713ns）；但全芯片 67,301 单元只生成了 SDF，没有跑全芯片 SDF 后仿。这个边界写在第 46 页与第 60 页。
    </div>
    <div class="sidenote">CPU 的 16 项检查包括：RTL 1000/1000、Gate 1000/1000、RTL/Gate 等价、Nano 逐位、RTL/Gate 0 题 &gt;5% 回退、Setup/Hold ≥0、DRC/ANT=0、PDN、false_path=0、SAIF 0 失配、覆盖率 98.34% &gt;90%、RTL 90/90 与 Gate 90/90 协议。流程：OpenROAD [16]。来源：<code>candidates.json</code>。</div>
    `
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "GPU 的物理签核",
    toc: "5.7 GPU 物理复用与商业工具复核",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.7 / GPU SIGNOFF &amp; CROSSVAL</div>
    <h1>GPU 物理复用与商业工具复核</h1>
    <p class="lead" style="margin-top:3.4mm">GPU 没有 RTL 改动，因此沿用 <code>signoff_v3 + inc4</code> 的 100 MHz 物理实现。该实现在 OpenSTA 中具有正裕量，在 PrimeTime 中则为负；两组结果必须同时报告。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig35_commercial_crossval.png" alt="商业 EDA 交叉验证">
      <div class="cap"><span class="n">图 25</span><strong>CPU v5 被 Synopsys PrimeTime（+0.385/+0.279 ns）、Formality 与 Cadence Conformal 双重确认；GPU 基线在 OpenSTA 为 +0.0459/+0.0623 ns，但 PrimeTime TT 给出 −0.102/−0.177 ns。两套工具的差异不是“谁错了”，而是签核余量只有 45.9 ps 时的真实不确定性。</strong></div>
      <div class="src">来源：visualizations/figures/fig35_commercial_crossval.png；数据：deliverables/commercial-crossval/；<code>pt_gpu/PT_STA_REPORT.md</code>；<code>pt/PT_STA_REPORT.md</code></div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">GPU 物理签核的数字</div>
        <p class="small" style="margin-top:1.5mm">OpenSTA Setup/Hold WNS <strong>+0.0459 / +0.0623 ns</strong>；TNS 0；0 条 false_path；DRC 0、ANT 0；结构 LVS 426,928/426,928；37 个 OpenRAM 宏、4,356 条信号布线；2366 个引脚；54.76 mm²、30% 利用率。PrimeTime 同网表 TT 下为 <strong>−0.102 / −0.177 ns</strong>。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">商业工具的独立结论</div>
        <p class="small" style="margin-top:1.5mm">CPU：PrimeTime 复核通过；Formality 17,257 个功能点全通过（20+30 个 ROM PG 伪影）；Conformal 16,327/16,327 可达点 Equivalent，0 Non-eq。GPU：PT 3 角 PVT 给出 FF Setup MET / SS Setup −9.61ns（~51MHz）、Hold 问题；GPU LEC 因 <code>sv2v</code> 跨模块层次引用与缺少 IP 原源码，未达成有效比对。</p>
      </div>
    </div>
    <div class="note rust-line" style="margin-top:3.5mm">
      <span class="label">对物理复用的含义</span>
      只有硬件改动才触发重新签核，GPU 的基线物理实现因此被复用。但 OpenSTA 中的 45.9 ps 余量在 PrimeTime 中变为 −102 ps，这意味着<strong>不能将该 GPU 版图表述为“100 MHz 一定可用”的签核结论。</strong>报告同时给出两种工具的结果，不以其中一组覆盖另一组。
    </div>
    <div class="sidenote">CPU 的 OpenSTA/PT 数值差异为 +0.312 vs +0.385；GPU 为 +0.0459 vs −0.102。两个方向的差异说明：不能简单说“PT 更悲观”；它是工具、约束、RC 注解与时钟不确定性的综合结果。来源：<code>report_tables.md</code> 表 12；<code>commercial-crossval</code>。</div>
    `
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "硅片上的面积与功率",
    toc: "5.8 面积、功耗与能耗",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.8 / SILICON AREA &amp; POWER</div>
    <h1>面积、功耗与能耗</h1>
    <p class="lead" style="margin-top:3.4mm">速度、面积与功耗需要放在同一口径下比较。CPU 在 +1.17% 的实例面积与 +7.8% 的同口径功耗下取得 1.85×；其中 13,892 门 dot16 占裸片 0.332%，硬件单改（A2，m2sPipe+dot16）的 RTL P3 正常用例为 1.07×，门级 P3（330 题）5.56×（正常 250 题 6.97×）需要完整 A4（含 S1–S7）。GPU 以零面积增量取得 1.24×，但其 54.76 mm² 的基底面积是 CPU 的 2.29 倍。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig28_cpu_gds_and_area_breakdown.png" alt="CPU GDS 与面积拆解">
      <div class="cap"><span class="n">图 26</span><strong>CPU 的 37 颗硬宏占 7.806 mm²（32.6% 裸片），有效标准单元只有 0.991 mm²；dot16 占 79,516 µm²（裸片 0.332% / 有效逻辑 8.02%）；硬件单改（A2，m2sPipe+dot16）的 P3 正常用例为 1.07×，完整 A4 才达到 P3 5.56×。</strong></div>
      <div class="src">来源：visualizations/figures/fig28_cpu_gds_and_area_breakdown.png；数据：visualizations/experiments/exp11_cpu_gds_and_area.json</div>
    </figure>
    <div class="split" style="margin-top:3.5mm">
      <div>
        <table class="tbl-compact">
          <thead><tr><th>PPA</th><th class="r">CPU 基线 Gate</th><th class="r">CPU 候选 v5</th><th class="r">GPU 签核</th></tr></thead>
          <tbody>
            <tr><td>Die</td><td class="r">23.92 mm²</td><td class="r">23.92 mm²</td><td class="r">54.76 mm²</td></tr>
            <tr><td>实例面积</td><td class="r">8.915M µm²</td><td class="r">9.019M µm²</td><td class="r">16.287M µm²</td></tr>
            <tr><td>30-SAIF 功耗</td><td class="r">181.70 mW</td><td class="r">195.93 mW</td><td class="r">1304.98 mW</td></tr>
            <tr><td>13 段能量</td><td class="r">196.27 mJ</td><td class="r">171.80 mJ</td><td class="r">2064.56 mJ</td></tr>
            <tr><td>EDP</td><td class="r">212,009 mJ·ms</td><td class="r">150,637 mJ·ms</td><td class="r">3,266,272 mJ·ms</td></tr>
            <tr><td>tok/s/W</td><td class="r">468.7</td><td class="r">535.5</td><td class="r">44.6</td></tr>
          </tbody>
        </table>
        <div class="table-note">EDP 与 tok/s/W 来自同口径 13 段 Nano；GPU 的 13 段值按 2,064.56 mJ 与 1582.07 ms 算。CPU 候选 EDP 降 28.9%。</div>
      </div>
      <div class="note">
        <span class="label">我们得到与付出了什么</span>
        CPU 用 +1.17% 的实例面积、+7.8% 的功耗，换来门级 P3（330 题）5.56×、整机 1.85×、13 段能量 −12.5%、EDP −28.9%；GPU 用 +0% 的面积、+0.04% 的功耗，换来 1.24×、13 段能量 −23.8%。<strong>CPU 是把“面积”换成“时间”；GPU 是把“时间”换成“零面积”。</strong>两种都对，但它们适合的产品不同。
      </div>
    </div>
    <div class="note teal-line" style="margin-top:3mm">
      <span class="label">为何 0.332% 的面积不是全部答案</span>
      p3_dot4 只处理 P3 中 768 次 INT8 MAC 的窄热点，占裸片 0.332%。硬件单改（A2，m2sPipe+dot16）的 RTL P3 正常用例为 1.07×；A4 的门级 P3（330 题）5.56×（正常 250 题 6.97×）还需要 S1–S7 软件清除软浮点与除法。0.332% 是加速器的面积份额，5.56× 是软硬协同的结果，不能单独归因到 dot16。
    </div>
    <div class="sidenote">静态 IR-Drop：C4 供电 0.462 mV、8-Pad 打线 23.36 mV（低于 5% 的 90mV 门限）；QFN-48 稳态下 T_max 32.35°C（假设 θ_JA=35°C/W）。这些是附加的物理健康检查，不是签核主指标。来源：<code>exp10</code>、<code>exp12</code>、<code>exp13</code>。</div>
    `
  },
  {
    part: "5 · 代价、物理实现与应用",
    title: "如果把它做成产品",
    toc: "5.9 应用场景（一）：可穿戴与边缘终端",
    tocGroup: "5 · 代价、物理实现与应用",
    html: `
    <div class="kicker">5.9 / APPLICATION SCENARIOS</div>
    <h1>应用场景（一）：可穿戴与边缘终端</h1>
    <p class="lead" style="margin-top:3.4mm">本节把周期与能量换算成响应时间、可完成会话数与电池续航，以讨论该 SoC 在可穿戴与边缘终端中的适用边界。以下数值均为模型与仿真结果，不是产品实测。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig34_edge_hci_and_battery_autonomy.png" alt="边缘产品的 HCI 与电池续航">
      <div class="cap"><span class="n">图 27</span><strong>CPU 候选的 TTFT p50 为 23.3 ms，低于 Nielsen 100 ms 的“瞬时感知”线 4.3 倍；输出 104.9 tok/s，高于人类快速阅读线 18 tok/s 的 5.8 倍；500 mAh 电池的连续活动能量可折算约 42.8 万轮（不含待机）；若按 10 问/小时并计入 0.422 mW 待机，约可维持 142.9 天（约 34,286 问）。两种口径不能合并。</strong></div>
      <div class="src">来源：visualizations/figures/fig34_edge_hci_and_battery_autonomy.png；数据：visualizations/experiments/exp15_edge_battery_hci.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">换算的假设</div>
        <p class="small" style="margin-top:1.5mm">本页把已有的 100 MHz 时延与 30-SAIF 能量换算为人类可感知的指标。换算假设：30-SAIF 活动、85% DC-DC 效率、10 问/小时间歇使用并计入 0.422 mW 待机、不含外部 DRAM 刷新与 IO；500 mAh 电池为 3.7 V。它们不是实测续航，不能作为产品规格。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">对优化方向的影响</div>
        <p class="small" style="margin-top:1.5mm">如果只看速度，CPU 的 +7.8% 瞬时功耗容易被忽略；在电池供电的产品中，<strong>能量</strong>而非瞬时功率决定续航。CPU 的 13 段会话能量下降 12.5%，尽管其瞬时功率上升了 7.8%。因此，报告同时给出面积、功率、能量与访存流量的变化。</p>
      </div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">从厂商页面到本页</span>
      在本次检索的消费产品官方页面中，Xiaomi XRING O1 与 Samsung Exynos 2500 主要给出工艺与峰值 NPU TOPS，Huawei Mate 70 Pro 页面强调 AI 功能、电池与充电 [5]–[7]。这些峰值数据不能替代 TTFT/TPOT 或会话能量，也没有说明持续 AI 负载下的功耗与散热。本页的 23.3 ms、104.9 tok/s 与电池估算是工作负载级的模型换算，不是产品规格；要进入整机，还需要音频前端、外部存储与 IO、PMIC、热设计与睡眠/保持功耗。
    </div>
    <div class="sidenote">Nielsen 100 ms 与阅读速度是 HCI 文献里的参考线，不是本芯片的签核条件；CR2032（220mAh）、300mAh 手表、500mAh 终端三种电池的估算在同一张图里。来源：<code>exp15_edge_battery_hci.json</code>。</div>
    `
  }
];
export default pages;
