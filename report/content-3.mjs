
const pages = [
  {
    part: "4 · 架构理解与迁移",
    title: "三种算盘",
    toc: "4.0 三类算子的数值语义",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.0 / NUMERIC SEMANTICS</div>
    <h1>三类算子的数值语义</h1>
    <p class="lead" style="margin-top:3.4mm">仅列出“INT8、INT32、Q5.11、Q1.15、BF16”这些名称并不足够；更重要的是说明为何选择这五种格式、它们位于链路的哪一段，以及替换其中一种会产生什么影响。本文将该数值链路拆成四个转换关口。</p>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">P1 / P2：注意力的整数化</div>
        <p class="small" style="margin-top:1.5mm">Q、K、V 都是 INT8；Q·K 的点积在 INT32 里累加，因此不会在乘加过程中溢出。乘完之后才乘 scale，把结果压进 <strong>Q5.11</strong> 的 score delta（范围 [−16, 0]）。接下来 exp 不能直接算，因为 CPU 没有 FPU：用 <strong>Q1.15</strong> 的指数查表（1025 项，按 Q11→Q6 四舍五入到 index）。Top-K 是稳定的（分数降序，token id 升序，容量 ≤ 4）；split 1/2/4 的局部 (max, den, num) 按 split ID 升序合并，确保不因并行顺序改变结果。</p>
        <p class="small" style="margin:0">P1 处理整段 Prefill；P2 只处理一个 query，但对 KV cache 的全部 key/value 计算。两者的数值语义一样，I/O 形状不同。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">P3：两个大点积，中间一个软操作</div>
        <p class="small" style="margin-top:1.5mm">gate 与 up 都是 16×16 的 INT8 点积（INT32 累加），再乘以 scale 到 <strong>Q5.11</strong>；SiLU 用 Q11→Q6 的 LUT 变成 2049 项；<code>silu(g) × up</code> 得到 22 位小数的 <strong>Q22</strong>，再做 INT8 的 RNE + 饱和（这是唯一会把值夹到 [−128, 127] 的地方）；down 再做一次 16×16 的 INT32 点积，乘 scale 与 route weight，最后 <strong>BF16 RNE</strong> 输出。</p>
        <p class="small" style="margin:0">P3 的 768 次 MAC 并非主要难点；中间两个“非线性 + 再量化”步骤（SiLU 与 Q22→INT8）才是关键。它们决定误差是否会在下一次点积中被放大。</p>
      </div>
    </div>
    <div class="grid3" style="margin-top:4mm">
      <div class="card">
        <div class="large-label">四个关键转换</div>
        <div class="rowline"><div class="k">INT8→INT32</div><div class="v">防止 16 项点积溢出；不在中途饱和，保证精确累加。</div></div>
        <div class="rowline"><div class="k">INT32→Q5.11</div><div class="v">把动态范围压到 16 位有符号、11 位小数；分数与 gate/up 都在这里。</div></div>
        <div class="rowline"><div class="k">Q22→INT8</div><div class="v">SiLU·up 之后必须重新量化，否则下一次点积会越界。</div></div>
        <div class="rowline"><div class="k">FP32→BF16</div><div class="v">最终输出的动态范围靠 8 位指数，精度靠 7 位小数。</div></div>
      </div>
      <div class="card tint">
        <div class="large-label">稳定 Top-K 的必要性</div>
        <p class="small" style="margin-top:1.5mm">两个 token 的分数相同时，选择规则由基准 ABI 规定：分数降序，分数相同则 token id 升序。排序会改变输出 token 的集合，并非单纯的性能细节。同样，split 合并必须按 split ID 升序，否则浮点加法次序改变，低 16 位的 BF16 可能末位不同。</p>
        <p class="small" style="margin:0">因此，归约保持原始顺序，未让所有线程随意执行 <code>atomicAdd</code>。</p>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--gold)">
        <div class="large-label">未采用全程 FP32 的原因</div>
        <p class="small" style="margin-top:1.5mm">CPU 没有 FPU，一次 <code>__mulsf3</code> 需要几十条整数指令；若用 FP32 完成 768 次 MAC，大部分时间将耗在整数与浮点之间的转换上，而非乘加本身。P1/P2 采用 Q5.11/Q1.15 出于同一考虑：<strong>在精度满足要求的前提下，选择硬件开销更低的格式。</strong></p>
      </div>
    </div>
    <div class="sidenote">来源：<code>operator_scalar.h</code> / <code>operator_scalar.c</code>；<code>SPEC.json</code> numeric；<code>numeric_contract_top.sv</code>；Q1.15 表 <code>numeric_luts.h</code>（1025 exp / 2049 SiLU）；格式规范参考 [19]、[20]。</div>
    `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "同题不同手",
    toc: "4.1 CPU 与 GPU 的数值流水线对比",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.1 / PLATFORM PIPELINES</div>
    <h1>CPU 与 GPU 的数值流水线对比</h1>
    <p class="lead" style="margin-top:3.4mm">同一段 INT8 点积，CPU 由一条 Scalar 流水线执行，GPU 由 8 个线程槽分担。CPU 在 1000 题上的周期数反而更少，原因在于 GPU 的 SIMT 调度、内存协议与线程控制开销高于 CPU 的 4 KiB cache + 1R1W SRAM。两者适合的任务不同，简单比较强弱并不充分。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>维度</th><th>CPU · VexRiscv</th><th>GPU · Vortex</th><th>影响</th></tr></thead>
      <tbody>
        <tr><td>ISA / 浮点</td><td>RV32IM；<strong>无 FPU</strong></td><td>RV32IMAF；有硬件 FP（但 64 位除仍是软除）</td><td>CPU 的 Q5/Q22 是软浮点 + libgcc；GPU 的瓶颈转移到 __udivdi3 与 scale 拆解</td></tr>
        <tr><td>线程</td><td>1 hart</td><td>1 core / 2 warps / 4 threads（8 个执行槽）</td><td>GPU 的 P3 有大量标量控制；线程多不等于单线程更快</td></tr>
        <tr><td>缓存 / 存储</td><td>4 KiB I$ + 4 KiB D$；L2 8 KiB；12 个 SRAM + 25 个 ROM</td><td>无 L2；37 个 SRAM 宏（不同位宽）；D$ 是 16 个 <code>64x128_w8</code></td><td>工作集与布局对性能的影响远小于指令/除法开销，但仍会制造 ±2% 的布局噪声</td></tr>
        <tr><td>1000 题基线</td><td>Gate 44,655,332 cyc</td><td>RTL 175,122,348 cyc</td><td>GPU 约 3.9× 周期；这源于架构与任务差异，并不能直接说明 CPU 更强</td></tr>
        <tr><td>主要瓶颈</td><td>P3 的软浮点 / 64 位除法（&gt;55%）</td><td>P1/P2 的 __udivdi3（59.4%/59.8%）；P3 kernel 94.9%</td><td>CPU 要消掉转换；GPU 要消掉 64 位软除与重复拆解</td></tr>
        <tr><td>优化手段</td><td>m2sPipe 气泡旁路 + 16-MAC dot16 + S1–S7</td><td>纯软件：Q22 32 位化 + Q5 外提 + LUT 内联；不碰 RTL</td><td>一个改硬件，一个改软件；都能逐位对齐同一个 golden</td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">跨平台位精确的条件</div>
        <p class="small" style="margin-top:1.5mm">两个平台遵守同一套数值合同：同样的 RNE、同样的 saturation、同样的 stable Top-K、同样的 split 合并顺序、同样的 LUT。GPU 的 8 个线程不会把 P1/P2 的归约顺序打乱：RMSNorm 的 reduction 与 prefill Top-K 由 lane 0 做标量控制（功能模型中如此；RTL 代码保持同一实现）。浮点不重结合，整数 MAC 的顺序无关紧要，因为整数加法结合。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">GPU 的 8 线程未带来 8× 加速的原因</div>
        <p class="small" style="margin-top:1.5mm">这三个算子的大部分工作不构成“同一行数据切成 8 份”的规则 SIMD：P3 的 16 次乘加、Q22 的重新量化、Q5 的拆解都位于标量控制流中。8 个线程更多地承担不同 expert/行的任务，内层仍是较长的控制序列；64 位软除又被编译器内联，8 个槽无法将其变为一条指令。</p>
      </div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">GPU 线程数更多却周期更长</span>
      线程数属于吞吐资源，并不直接缩短单条执行链的延迟。这里的 1000 题是逐条执行的算子（每条有自己的输入/输出与 reset），并非“同一个 kernel 一千个并发”。在单条延迟链上，GPU 需要承担线程调度、共享存储访问与 64 位软除的开销；CPU 的单 hart 4 KiB cache 更贴近这条链。本文比较的是“单条算子”的周期，不涉及 GPU 的峰值吞吐。
    </div>
    <div class="sidenote">GPU 的 8 个执行槽：1 core / 2 warps / 4 threads。GPU 的“1 core”没有 L2；GPU 的 37 个 SRAM 宏是 16×64x128_w8、16×32x256_w1、1×80x64_w4、4×32x1024_w4。CPU 的 37 颗宏是 25 ROM + 12 SRAM。来源：SPEC.json memory_layout。</div>
    `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "换一种格式",
    toc: "4.2 格式变更的敏感性分析",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.2 / FORMAT SENSITIVITY</div>
    <h1>格式变更的敏感性分析</h1>
    <p class="lead" style="margin-top:3.4mm">仅解释当前格式的正确性并不足够，还需要<strong>从位宽与舍入定义先推出替换格式会产生什么偏差、在哪些输入上触发</strong>，再通过受控实验加以验证并界定适用范围。本文设置三组受控实验：每次只改一个数值规则，输入、seed、时钟与模型保持不变，然后统计发生变化的 bit 数。</p>
    <table class="tbl-verycompact" style="margin:2.5mm 0 3mm">
      <thead><tr><th>格式 / 规则变更</th><th>理论预期（由位宽与舍入定义推导）</th><th>验证范围与适用边界</th></tr></thead>
      <tbody>
        <tr><td><strong>BF16：RNE → RTZ</strong></td><td>截断丢弃低 16 位并放弃“恰好一半向偶数”进位：对正/负均向零偏差，任意非零低位即改变 LSB；预计在大量输出上触发 ≥1 ULP 偏移，且无法由后续量化抹平</td><td>可验证于任意 P3_OK（250 题 / 7,840 输出）；属 ABI 级硬约束，任何场景均不可改为 RTZ</td></tr>
        <tr><td><strong>Q5.11 → Q5.7</strong></td><td>丢失 4 位小数（分辨率从 2⁻¹¹ 粗化至 2⁻⁷，单步量化误差上界 15 个 Q11 LSB）；<strong>但</strong>若下游权重尺度极小，偏差可能被 BF16 舍入吸收，造成“输出看似不变、中间值已失真”的假象</td><td>中间 Q 值失真必然发生（15,680 项）；下游是否显现取决于权重尺度分布，不可据此宣称 Q5.7 对新权重安全</td></tr>
        <tr><td><strong>Q22：移位溢出保护</strong></td><td>无保护时，32 位有符号左移会在 |val| 过大时发生回绕（符号翻转或清零），最大偏差可达 INT8 全量程（≈128）；因此必须在移位前先判界饱和，顺序不可颠倒</td><td>覆盖 306 个构造边界组合；即使当前模型典型激活未触发，只要属于 SPEC 合法域就属必选逻辑</td></tr>
      </tbody>
    </table>
    <div class="grid3" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">BF16：RNE → RTZ</div>
        <div class="bignumber rust" style="font-size:36pt;margin-top:1.5mm">22.16%</div>
        <p class="small" style="margin-top:1mm">7,840 个 P3 输出中，<strong>1,737 个</strong> bit 不同。首例：P3-MINI-01#1，<code>0xbeed</code> → <code>0xbeec</code>。原因：向零截断在恰好半值时舍弃偶数规则，最低有效位开始偏移，随后被下一次量化放大。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">Q5.11 → Q5.7</div>
        <div class="bignumber" style="font-size:36pt;margin-top:1.5mm">16.33%</div>
        <p class="small" style="margin-top:1mm">15,680 个 gate/up 中间值中，<strong>2,560 个</strong> Q 值不同，最大 15 个 LSB；但在这一批小权重尺度下，下游 BF16 输出<strong>没有变化</strong>。该结果不能说明 Q5.7 安全：本次消融的权重尺度掩盖了差异。</p>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--gold)">
        <div class="large-label">Q22：有/无 32 位移位保护</div>
        <div class="bignumber" style="font-size:36pt;margin-top:1.5mm">56 / 306</div>
        <p class="small" style="margin-top:1mm">306 个边界组合中，<strong>56 个</strong>被误量化，最大差 128 个 INT8 台阶。例：val = 2²⁵、scale = 2⁻⁶ 时，正确结果应饱和为 127，早期原型却给出 0。</p>
      </div>
    </div>
    <div class="mini-chart" style="margin-top:5mm">
      <div class="mini-bar"><i style="height:100%"></i><span>BF16 RNE→RTZ 22.16%</span></div>
      <div class="mini-bar"><i style="height:73.7%"></i><span>Q5.11→Q5.7 16.33%</span></div>
      <div class="mini-bar"><i style="height:82.6%"></i><span>Q22 溢出 18.30%</span></div>
    </div>
    <div class="table-note">柱高按最大百分比（22.16%）归一化；三个实验的样本量分别为 7,840、15,680、306。数据：<code>visualizations/experiments/exp19_format_and_migration.json</code>。</div>
    <div class="split" style="margin-top:4mm">
      <div class="note rust-line">
        <span class="label">这三个实验各自的结论</span>
        <strong>BF16 RNE 不能改动：</strong>22% 的输出会变化，且该输出是下游所有层的输入；<strong>Q5.7 不能简单视为“安全”：</strong>下游 BF16 未变，只是因为小权重掩盖了误差，中间 Q 值已有 16% 发生变化；<strong>Q22 的位移保护属于必要逻辑：</strong>56 个边界中的每一个都对应一个可以构造出来的 SPEC 输入。
      </div>
      <div class="note teal-line">
        <span class="label">配置替换的连带影响</span>
        本文将 Q22 的 64 位乘法降为 32 位；在移除位移保护的原型中，该改动“更快”，但 306 个边界中有 56 个出错。因此“32 位化”只有在饱和检查先行的前提下才是正确的优化，这一顺序不可颠倒。
      </div>
    </div>
    <div class="sidenote">实验口径：同一个 P3_OK 向量集（250 题）、7,840 个输出；Q5 消融是 15,680 个 gate/up 中间值；Q22 是 306 个边界组合。所有源数据来自 <code>exp19_format_and_migration.json</code>，不是本报告新跑的。</div>
    `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "时间花在哪",
    toc: "4.3 指令构成与周期分解",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.3 / BOTTLENECK</div>
    <h1>指令构成与周期分解</h1>
    <p class="lead" style="margin-top:3.4mm">分析时间的去向，需要结合周期数与关键路径。本文按 PC 对每条退休指令分类，得到 P3 330 题的“指令 DNA”：软浮点 LUT 占比从 71.7% 降至 10.2%，剩余时间主要落在定点移位、dot16 访存与不可避免的 Wishbone 边界上。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig32_rv32im_instruction_dna.png" alt="RV32IM 指令级执行 DNA">
      <div class="cap"><span class="n">图 15</span><strong>P3 330 题的软浮点占比从 71.7% 降至 10.2%；Case #670 从 104,242 周期压缩到 19,261 周期（18.5%）。优化后剩余时间有 77.8% 位于 <code>exec_p3_body</code>，对应 dot16 与定点移位，软浮点已不占主导。</strong></div>
      <div class="src">来源：visualizations/figures/fig32_rv32im_instruction_dna.png；数据：visualizations/experiments/exp14_inst_dna_and_scaling.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">周期去向（baseline A0）</div>
        <p class="small" style="margin-top:1.5mm">P3 的 25.28M 周期中（profiling 采样），<code>student_mini_execute</code> 占 27.26%、<code>__mulsf3</code> 18.83%、<code>course_int32_scale_to_q5_11</code> 13.44%、<code>course_q22_requantize_int8</code> 8.59%、<code>__gtsf2</code> 7.36%。这五个函数主要承担转换、比较与除法，MAC 并非主导；<strong>因此先改软件的收益高于先加硬件。</strong></p>
        <p class="small" style="margin:0">关键路径提供了另一条证据：35 级、12.266 ns arrival、+0.312 ns slack。该路径能在“10 ns 时钟”下通过，原因在于 launch/capture 时钟树同步移动，并非路径本身足够短。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">周期去向（candidate A4）</div>
        <p class="small" style="margin-top:1.5mm">profiling 采样中，A4 的 P3 为 5.00M 周期（1000 题全集，裸核；与主消融的 4.62M 为不同构建）；<code>exec_p3_body</code> 占 77.81%，<code>__mulsf3</code> 仅剩 4.63%。I-bus 字节从 17.6MB 降至 1.08MB（−93.85%）。这一变化并非“指令变少即更快”的简单关系：去掉软浮点后，暴露出来的是 42% 的 INT8 MAC，这正是 dot16 得以发挥作用的前提。</p>
      </div>
    </div>
    <div class="note rust-line" style="margin-top:3.5mm">
      <span class="label">35 级路径仍保有 0.312 ns 裕量的原因</span>
      CPU 的 100 MHz 时序约束并不等同于“门延迟总和 ≤ 10 ns”。STA 的 arrival = launch clock 3.258 + data 9.008 = 12.266 ns；required = capture clock 12.681 − setup 0.103 = 12.578 ns；因此 +0.312 ns 的裕量是在<strong>时钟树已经偏移到 2.68 ns</strong> 之后才得到的。直接用 12.266 与 10 ns 比较是一种常见误读。
    </div>
    <div class="sidenote">来源：CPU summary 的 <code>profiling_summary</code> 与 <code>cpu_ablation</code>；<code>exp14_inst_dna_and_scaling.json</code>；<code>sta_signoff.rpt</code>。P3 330 题的指令 DNA 来自 Verilator 逐周期退休指令解码，不是采样估计。</div>
    `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "把瓶颈写成预言",
    toc: "4.4 从瓶颈到可验证预测",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.4 / PREDICT &amp; VERIFY</div>
    <h1>从瓶颈到可验证预测</h1>
    <p class="lead" style="margin-top:3.4mm">识别瓶颈本身并不足够；还需要据此预测改动带来的收益，并以实测核对。本文将总周期拆成“指令数 × CPI”，用门级 OLS 模型预测不同改动的收益，再通过 2³ 因子实验验证。模型的作用在于提出可反驳的预测，而非给出无法检验的判断。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig09_cpi_traffic_roofline.png" alt="CPI/流量归因、OLS 留出预测与 Roofline">
      <div class="cap"><span class="n">图 16</span><strong>周期降幅的 90% 来自指令数减少、10% 来自 CPI；总 I+D 字节降 75.8%。OLS 模型 80/20 留出 MAPE 为 P1 1.96% / P2 3.11% / P3 1.88%，R²≥0.9992；P3 在 Roofline 上向右上移动 5.6×。</strong></div>
      <div class="src">来源：visualizations/figures/fig09_cpi_traffic_roofline.png；数据：visualizations/experiments/exp3_arch_ablation.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">预测：硬件收益依赖软件先行</div>
        <p class="small" style="margin-top:1.5mm">若只加硬件组合（m2sPipe+dot16，A2），P3_ok 按 1.070×；只改软件，按 A3 的 3.215×；两者叠加，预期至少为两者乘积的 3.44×，实测为 5.536×。按“指令数 × CPI”拆解，A3 清除了 55% 的软浮点与 71.7% 的软浮点指令，A4 再由 dot16 接手 MAC。每一步的“剩余占比”均可预测，并在 8 个因子角上得到验证。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">验证：8 个角，0 失配</div>
        <p class="small" style="margin-top:1.5mm">完整 2³ 正交实验中，F3（软件）解释 −54.99%，F2（dot16）解释 −7.49%，F2×F3 交互为 −2.35%，其余交互均 &lt;0.02%。若硬件收益独立于软件，F2×F3 应接近 0，实际并非如此。Yates 分解的结果与机制解释方向一致。</p>
      </div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">模型的边界：并非通用性能预测器</span>
      OLS 用“指令数”与“总线字节”解释 P1/P2/P3 的周期（R²≥0.9992），但无法预测“将某个函数内联后，I-cache 会如何重新排布”。GPU 的 750 个微慢用例正落在这一盲区：指令数未变，地址排布却发生了变化。因此需要明确模型能够预测与不能预测的范围，避免将其视为通用性能预测器。
    </div>
    <div class="sidenote">来源：CPU <code>summary.json</code> 的 ablation；<code>exp6_factorial_2x3.json</code>；<code>exp3_arch_ablation.json</code> 的 OLS（80/20 留出）。Roofline 的坐标来自实测 CPI 与总字节，不是理论峰值。</div>
    `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "一次只变一个因素",
    toc: "4.5 控制变量与实验设计",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.5 / EXPERIMENT DESIGN</div>
    <h1>控制变量与实验设计</h1>
    <p class="lead" style="margin-top:3.4mm">控制变量要求每次只改变一个因素，并保持输入、时钟与种子相同；设置对照有助于排除其他解释。本文将 CPU 的三项改动组织为 2³ 完整因子实验：除 A0→A4 的路径外，还补齐了其间缺少的三个角。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig23_factorial_2x3_orthogonal.png" alt="2^3 正交全因子消融">
      <div class="cap"><span class="n">图 17</span><strong>8/8 个正交角全部实跑、0/1000 失配；Yates 分解显示 F3 主导 −54.99%，F2 贡献 −7.49%，唯一显著交互 F2×F3 为 −2.35%，其余交互 &lt;0.02%。该结果将“增加硬件”与“改变软件”两项效应分离开来。</strong></div>
      <div class="src">来源：visualizations/figures/fig23_factorial_2x3_orthogonal.png；数据：visualizations/experiments/exp6_factorial_2x3.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">因子设计</div>
        <p class="small" style="margin-top:1.5mm">F1 = m2sPipe bypass；F2 = dot16；F3 = 软件 S1–S7。8 个角全部从同一份 RTL/固件重编译，输入是同一批 1000 个向量、同 seed、同 100 MHz。每个角的结果均为 <strong>0/1000 bit-mismatch</strong>，因此速度变化并非由计算错误造成。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">统计检验</div>
        <p class="small" style="margin-top:1.5mm">本文对 1000 个逐题比值执行 Paired Bootstrap（2000 次有放回、seed 42）与 Sign Test；CPU Gate 的 95% CI 为 [1.759, 1.951]，Sign Test p = 9.13e-252。这些检验用于避免单个大 P3 用例对均值的影响过大，并非为了将 1.85 表述为“显著”。逐题点图（图 8）比均值更能呈现分布。</p>
      </div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">尚未完成的对照</span>
      完整的“代码布局控制”应在相同 ELF 下插入等长空操作，以测出纯布局噪声；本工作未完成这一对照。因此，GPU 的 750 个微慢用例只能判断为“与代码布局一致”，不能确定“布局是唯一原因”。这是明确的测量边界，并非被平均值掩盖的细节。
    </div>
    <div class="sidenote">因子实验的来源：<code>exp6_factorial_2x3.json</code>；A0–A4 的 5 档在 <code>cpu_ablation.json</code>；两者都用同一 1000 题。Sign Test 与 Bootstrap 的数值在 <code>exp1_ops_stats.json</code> 与图 7/2 的图注。</div>
    `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "测量边界",
    toc: "4.6 测量边界",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.6 / MEASUREMENT BOUNDARY</div>
    <h1>测量边界</h1>
    <p class="lead" style="margin-top:3.4mm">“1% 的加速”与“1% 的噪声”之间的区分取决于测量边界。本工作使用周期精确的 RTL/门级仿真、Post-RCX SPEF 与 30-SAIF；未使用全芯片 SDF 后仿、晶体管级 LVS 与实际硅片。这些未覆盖项构成了数据解读的约束，并非免责声明。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig26_sdf_timing_verification.png" alt="SDF 反标与时间余量">
      <div class="cap"><span class="n">图 18</span><strong>全芯片 67,301 单元的 Post-RCX SDF 已经生成（159,978 IOPATH + 167,260 RC 延迟），但实际完成 <code>$sdf_annotate</code> 的仅有 p3_dot4 的 200 个向量（200/200 PASS）。100 MHz 的全芯片时序结论来自 STA，未采用全芯片时序后仿。</strong></div>
      <div class="src">来源：visualizations/figures/fig26_sdf_timing_verification.png；数据：visualizations/experiments/exp9_sdf_timing_sim.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div>
        <h3 style="margin-top:0">已覆盖的项目</h3>
        <div class="rowline"><div class="k">周期</div><div class="v">RTL 与布线后门级逐周期；每个用例 10 个 seed；0 mismatch。功能仿真不依赖 STA 的 SDF，因此覆盖的是“逻辑 + 周期”，不包含“带延迟的时序”。</div></div>
        <div class="rowline"><div class="k">时序</div><div class="v">OpenSTA + OpenRCX SPEF 的 Setup/Hold；CPU 6 角、GPU 3 角；PrimeTime 复核。</div></div>
        <div class="rowline"><div class="k">功耗</div><div class="v">30-SAIF、门级活动、最终 SPEF、OpenROAD report_power；不涉及板级与硅片。</div></div>
        <div class="rowline"><div class="k">协议</div><div class="v">CPU UART 的真实 ready/valid 与 <code>asic_reset_i</code>；GPU 存储/主机响应端口；90+90 / 90。</div></div>
      </div>
      <div>
        <h3 style="margin-top:0">未覆盖的项目</h3>
        <div class="rowline"><div class="k">全芯片 SDF</div><div class="v">未跑（Icarus/VCS 的资源与原语限制）；只有 p3_dot4 200 向量 SDF 反标。</div></div>
        <div class="rowline"><div class="k">晶体管级 LVS</div><div class="v">只做了 DEF↔Verilog 的结构 LVS（CPU 67,302/67,302；GPU 426,928/426,928）。</div></div>
        <div class="rowline"><div class="k">GPU LEC</div><div class="v">Conformal/Formality 受 <code>sv2v</code> 跨模块层次引用（<code>Vortex.kmu_bus_in</code>）与缺少 IP 原源码所限，未达成有效比对；CPU 双商业 LEC 完成。</div></div>
        <div class="rowline"><div class="k">板级 / 硅片</div><div class="v">未包含板级、封装与实际硅片；一切“时间”都是仿真中的周期。</div></div>
      </div>
    </div>
    <div class="sidenote">SDF 规模：67,301 Cell、159,978 IOPATH、167,260 RC interconnect；p3_dot4 SDF 是 13,892 单元、200 个向量、100 MHz、0 X 传播。数据：<code>exp9_sdf_timing_sim.json</code>。</div>
    `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "手算模型失效的地方",
    toc: "4.7 手工模型的适用条件",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.7 / MODEL LIMITATIONS</div>
    <h1>手工模型的适用条件</h1>
    <p class="lead" style="margin-top:3.4mm">手工模型的分析需要说明其失效位置与原因，并进一步判断结论在更换设计或工艺后是否成立，给出可验证的预测。本文先将三个手算模型与 OLS 周期模型的失效边界写入一张表，再以一个可验证的外推加以检验。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>模型</th><th>它擅长什么</th><th>它在哪儿失效</th><th>为什么</th><th>什么时候还能用</th></tr></thead>
      <tbody>
        <tr><td><strong>Logical Effort</strong></td><td>早期、与工艺无关的相对比较；找“哪一级最该调尺寸”</td><td>逐级 MAPE 43.7%；高扇出 MUX 可偏 +170%</td><td>固定 τ、固定 p，忽略输入压摆率、导线电压降、MUX 的内部晶体管结构</td><td>线延迟占比 &lt;10%、输入 slew 不极端的 130nm 设计；只做方案初筛，不做签核</td></tr>
        <tr><td><strong>Elmore</strong></td><td>树形 RC 网的一阶矩；快速判断某条网是否“太长”</td><td>5 网平均 +9.46%，但 0.5RC 单网 −39%～+53%</td><td>一阶矩不含高阶波形；分支/耦合/驱动阻抗被简化</td><td>树形、低耦合的局部互连；用于定位，不用于 100MHz 签核</td></tr>
        <tr><td><strong>αCV²f</strong></td><td>估算外部开关功耗；对翻转率变化做敏感性</td><td>CPU 手算 63.8 mW，只占 SAIF 总功耗 32.5%</td><td>漏掉 Cell Internal（72.5%）；不包含短路电流、宏内部功耗、时钟树内部功耗</td><td>早期比较两类方案的 switching 量级；不能用于“整芯片功耗预算”</td></tr>
        <tr><td><strong>OLS 周期模型</strong></td><td>预测指令数/总线字节变化带来的周期变化；R²≥0.9992</td><td>不能预测 I-cache 重排与布局噪声（GPU 750 题微慢）</td><td>只用了指令数与字节两个特征；没有 PC 地址/缓存冲突特征</td><td>做“改算法”的收益预测；做“改代码布局”的预测会失效</td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <p class="takeaway"><strong>Logical Effort、Elmore、αCV²f 与 OLS 的偏差，均来自模型未显式写出的假设。</strong></p>
      <div class="note">
        <span class="label">偏差记录</span>
        逻辑努力将第 10 级 MUX 估算为 1.9ns，实际为 0.7ns；Elmore 对含分支的网络使用 0.693τ，系统性偏低 24%；αCV²f 未计入 72.5% 的 internal 功耗；OLS 无法描述代码布局；GPU 的 OpenSTA 与 PrimeTime 相差 148ps。每一项偏差都对应一个具体的物理量或工具假设。
      </div>
    </div>
    <div class="note teal-line" style="margin-top:3mm">
      <span class="label">由偏差形成的分析决定</span>
      由于逻辑努力不适合用于签核，其用途限于方案比较；由于 αCV²f 漏掉 internal，本文改用 30-SAIF 与 OpenROAD；由于 OLS 无法描述布局，GPU 的 750 个微慢用例另行单独分析；由于 OpenSTA 与 PrimeTime 存在 148ps 差异，GPU 的 45.9ps 余量未被视为稳定。<strong>这些偏差界定了各模型的适用范围与停用条件。</strong>
    </div>
    <div class="sidenote">数字来源：<code>exp17</code>、<code>fig36</code>、<code>cpu_sta</code>、<code>pt_gpu</code>、<code>gpu_p3</code> 消融。这里没有“经验常数”；每个偏差都对应一个可复算的差值。</div>
    `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "换工艺，换尺寸",
    toc: "4.8 跨工艺与跨尺寸的迁移",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.8 / TRANSFERABILITY</div>
    <h1>跨工艺与跨尺寸的迁移</h1>
    <p class="lead" style="margin-top:3.4mm">本设计的实测全部在 SKY130HD 130 nm。源数据中的 28/7 nm 外推以 180 nm 为锚点，其基准与本设计不同；本报告不把这些数字当作本设计的定量预测。这里只保留可以由下一代数据检验的判断：随着节点推进，线延迟与漏电占比上升，逻辑努力和 αCV²f 的适用范围会收窄。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig33_hidden_dim_scaling_dcache.png" alt="隐藏维度扩展与 D-Cache 拐点">
      <div class="cap"><span class="n">图 19</span><strong>把 hidden dimension 从 16 拉到 256，dot16 方案对 FP32 标量的加速从 9.51× 降到 4.94×，4 KiB D-cache 的拐点在 d=64 附近；但 dot16 的边际收益从 3.06× 升到 4.32×，说明“整数加速”在更大维度上仍然有效，只是被缓存墙部分抵消。</strong></div>
      <div class="src">来源：visualizations/figures/fig33_hidden_dim_scaling_dcache.png；数据：visualizations/experiments/exp14_inst_dna_and_scaling.json</div>
    </figure>
    <div class="split" style="margin-top:3.5mm">
      <div>
        <table class="tbl-compact">
          <thead><tr><th>指标（SKY130HD 130 nm 实测）</th><th class="r">数值</th></tr></thead>
          <tbody>
            <tr><td>Gate delay</td><td class="r">8.206 ns</td></tr>
            <tr><td>Wire delay</td><td class="r">0.800 ns</td></tr>
            <tr><td>Wire share</td><td class="r">8.88%</td></tr>
            <tr><td>Leakage share</td><td class="r">0.22%</td></tr>
          </tbody>
        </table>
        <div class="table-note">130 nm 实测来自本报告的 STA/功耗签核。源数据中的 28/7 nm 列以 180 nm 为锚，本设计为 130 nm，不能直接挪用；本报告没有为 130 nm→28/7 nm 重新标定的定量外推。</div>
      </div>
      <div class="note">
        <span class="label">可验证的迁移判断</span>
        1. 若线延迟占比显著上升，逻辑努力必须并入 Elmore/ECM，否则逐级总误差会扩大；可用同一条 35 级路径在新节点复测。<br>
        2. 若漏电占比显著上升，αCV²f 必须加入 leakage 与内部功耗，否则不能做整芯片功耗预算。<br>
        3. 以上是定性的、可复测判断；本报告不提供缺少标定的跨节点数值。<br>
        4. 尺寸迁移的定量预测见下：hidden dimension 从 16 到 256 的扫描已完成。
      </div>
    </div>
    <div class="note rust-line" style="margin-top:3mm">
      <span class="label">尺寸（hidden dimension）迁移的验证与可证伪预测</span>
      4 KiB D-cache 对应工作集 <code>d² + d</code> B 的理论拐点在 <code>d = 63.5</code>，与实测 <code>d=48</code>（2,352 B，命中）→ <code>d=64</code>（4,160 B，溢出）吻合；溢出后 CPI 由 2.32 升至 2.48–2.71，但 dot16 对纯 SW 的边际收益仍由 3.06× 升至 4.32×。<strong>可证伪的新设计预测：</strong>在保持同一算法与 <code>VexRiscv</code> 架构下，若将 D-Cache 扩容至 <strong>8 KiB</strong> 或 <strong>16 KiB</strong>，工作集拐点将分别后移至 <code>d ≈ 90</code>（8,190 B）与 <code>d ≈ 127</code>（16,256 B），<code>d=64</code> 处的 CPI 应回落至 ~2.30–2.40，有效吞吐上限相应突破 0.37 MAC/拍；若未回落，则瓶颈已转移至 Wishbone 总线而非缓存容量。
    </div>
    <table class="tbl-verycompact" style="margin-top:2.5mm">
      <thead><tr><th class="r">d</th><th class="r">工作集 (B)</th><th class="c">4 KiB</th><th class="r">FP32 (cyc)</th><th class="r">纯 SW (cyc)</th><th class="r">SW+dot16 (cyc)</th><th class="r">dot16 vs FP32</th><th class="r">dot16 vs SW</th><th class="r">CPI</th><th class="r">MAC/拍</th></tr></thead>
      <tbody>
        <tr><td class="r">16</td><td class="r">272</td><td class="c">命中</td><td class="r">10,526</td><td class="r">3,389</td><td class="r">1,107</td><td class="r">9.51×</td><td class="r">3.06×</td><td class="r">1.90</td><td class="r">0.231</td></tr>
        <tr><td class="r">32</td><td class="r">1,056</td><td class="c">命中</td><td class="r">25,210</td><td class="r">13,139</td><td class="r">3,711</td><td class="r">6.79×</td><td class="r">3.54×</td><td class="r">2.32</td><td class="r">0.276</td></tr>
        <tr><td class="r">48</td><td class="r">2,352</td><td class="c">命中</td><td class="r">47,663</td><td class="r">28,914</td><td class="r">7,753</td><td class="r">6.15×</td><td class="r">3.73×</td><td class="r">2.51</td><td class="r">0.297</td></tr>
        <tr><td class="r">64</td><td class="r">4,160</td><td class="c"><strong>溢出</strong></td><td class="r">75,385</td><td class="r">50,190</td><td class="r">12,582</td><td class="r">5.99×</td><td class="r">3.99×</td><td class="r">2.48</td><td class="r">0.326</td></tr>
        <tr><td class="r">96</td><td class="r">9,312</td><td class="c">溢出</td><td class="r">148,376</td><td class="r">111,120</td><td class="r">26,963</td><td class="r">5.50×</td><td class="r">4.12×</td><td class="r">2.58</td><td class="r">0.342</td></tr>
        <tr><td class="r">128</td><td class="r">16,512</td><td class="c">溢出</td><td class="r">248,771</td><td class="r">196,073</td><td class="r">46,585</td><td class="r">5.34×</td><td class="r">4.21×</td><td class="r">2.62</td><td class="r">0.352</td></tr>
        <tr><td class="r">192</td><td class="r">37,056</td><td class="c">溢出</td><td class="r">520,397</td><td class="r">437,770</td><td class="r">102,095</td><td class="r">5.10×</td><td class="r">4.29×</td><td class="r">2.68</td><td class="r">0.361</td></tr>
        <tr><td class="r">256</td><td class="r">65,792</td><td class="c">溢出</td><td class="r">883,922</td><td class="r">772,895</td><td class="r">179,074</td><td class="r">4.94×</td><td class="r">4.32×</td><td class="r">2.71</td><td class="r">0.366</td></tr>
      </tbody>
    </table>
    <div class="table-note">数据来源：<code>visualizations/experiments/exp14_inst_dna_and_scaling.json</code>（8 个维度全部与纯 SW 逐位校验一致）。8 KiB / 16 KiB 拐点为基于 <code>d²+d B</code> 模型的待验预测，非本次实测。</div>
        `
  },
  {
    part: "4 · 架构理解与迁移",
    title: "四句话",
    toc: "4.9 可迁移的结论",
    tocGroup: "4 · 架构理解与迁移",
    html: `
    <div class="kicker">4.9 / WHAT SURVIVES</div>
    <h1>可迁移的结论</h1>
    <p class="lead" style="margin-top:4mm">综合上述分析，以下四点结论值得保留。它们不限于当前设计中的“知识点”，也可作为面对新的芯片设计时优先检查的问题。</p>
    <div class="stack" style="margin-top:6mm">
      <div class="card accent" style="padding:5mm 5.5mm">
        <div style="display:flex;gap:5mm;align-items:flex-start"><div class="bignumber" style="font-size:34pt;min-width:16mm">01</div><div><div class="large-label">瓶颈常位于数据格式的往返环节</div><p class="small" style="margin-top:1.5mm">CPU 的 55% 时间花在“把整数变成浮点、再变回来”，而非 768 次 MAC。因此，优化算子之前应先确认目标是哪一次转换。</p></div></div>
      </div>
      <div class="card tealbar" style="padding:5mm 5.5mm">
        <div style="display:flex;gap:5mm;align-items:flex-start"><div class="bignumber" style="font-size:34pt;min-width:16mm;color:var(--teal)">02</div><div><div class="large-label">模型的价值在于误差预算</div><p class="small" style="margin-top:1.5mm">逻辑努力总和差 14.6%，逐级差 43.7%；Elmore 平均 +9.5%，单网误差可达 53%；αCV²f 手算只解释 32.5% 的总功耗。明确误差来源，比给出一个总均值更有意义。</p></div></div>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--gold);padding:5mm 5.5mm">
        <div style="display:flex;gap:5mm;align-items:flex-start"><div class="bignumber" style="font-size:34pt;min-width:16mm;color:var(--gold)">03</div><div><div class="large-label">缺少对照的加速无法归因</div><p class="small" style="margin-top:1.5mm">在相同输入、时钟、seed 与 golden 下，A0–A4 与 2³ 因子实验分离了“硬件”与“软件”的贡献。缺少这些对照时，1.85× 只是一个无法归因的数值。</p></div></div>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--blue);padding:5mm 5.5mm">
        <div style="display:flex;gap:5mm;align-items:flex-start"><div class="bignumber" style="font-size:34pt;min-width:16mm;color:var(--blue)">04</div><div><div class="large-label">更换工艺或尺寸前需重新检验模型</div><p class="small" style="margin-top:1.5mm">130nm 上 8.9% 的线延迟占比；向更先进节点迁移时，线延迟与漏电占比会上升，逻辑努力与 αCV²f 的适用范围需要重新检验。模型的有效性随工艺条件变化。</p></div></div>
      </div>
    </div>
    <div class="note rust-line" style="margin-top:5mm">
      <span class="label">若只保留一个数字</span>
      若只保留一个数字，应为 <strong>72.5%</strong>——SKY130HD 上 CPU 总功耗中 Cell Internal 所占比例，而非 1.85× 或 6.97×。一个仅计算外部充放电的公式，会漏掉近四分之三的功耗构成。无论芯片量化还是结果报告，都需要确认计算口径是否完整。
    </div>
    <div class="sidenote">上述结论不引入新数据，是对前述内容的归纳。引用的数值分别对应：CPU 软浮点比例、逻辑努力/Elmore/αCV²f 的误差、CPU A0–A4 与 2³ 因子、跨节点外推的锚点边界。</div>
    `
  }
];
export default pages;
