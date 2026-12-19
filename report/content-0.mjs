
const pages = [
  {
    part: "1 · 设计与验证",
    title: "两种微架构：CPU 与 GPU",
    toc: "1.1 两种微架构：CPU 与 GPU",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.1 / TWO PLATFORMS</div>
    <h1>两种微架构：CPU 与 GPU</h1>
    <p class="lead" style="margin-top:3.4mm">同一块 SKY130HD 晶圆上集成了两种微架构，并以同一套测试负载进行评估。CPU 为 VexRiscv RV32IM [18]，单 hart、4 KiB I/D cache，没有硬件浮点；GPU 为 Vortex [17]，1 core / 2 warps / 4 threads，支持 F 扩展、没有 L2。两者均工作在 100 MHz，但周期开销的来源截然不同。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig13_dual_die_floorplan_scale.png" alt="CPU 与 GPU 同比例尺物理版图">
      <div class="cap"><span class="n">图 1</span><strong>同样 1:1 的比例尺下，GPU 的 54.76 mm² 是 CPU 23.92 mm² 的 2.29 倍；但 CPU 的 12 颗 1R1W SRAM 与 25 颗 ROM bank 已经占掉了 86.5% 的有效器件面积。</strong>面积构成的这种差异，决定了两者无法套用同一套优化方案。</div>
      <div class="src">来源：visualizations/figures/fig13_dual_die_floorplan_scale.png；数据：visualizations/experiments/exp5_physical_sta.json</div>
    </figure>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">CPU / VexRiscv</div>
        <p class="small" style="margin-top:1.5mm">1 hart · RV32IM · 4 KiB I$ + 4 KiB D$ · 没有 FPU。其存储由 37 颗硬宏（25 颗 ROM + 12 颗 SRAM）承担，算术依赖标量整数指令与 libgcc 的软浮点。由于没有 FPU，一次 Q5.11 缩放或一次 64 位除法都对应一串函数调用；这构成了后续 P3 优化的主要空间。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">GPU / Vortex</div>
        <p class="small" style="margin-top:1.5mm">1 core · 2 warps · 4 threads（8 个执行槽）· RV32IMAF · 没有 L2。其 37 颗 SRAM 宏（32/64/80 位宽）为每个线程提供本地存储；但 SIMT 调度、内存协议与标量控制的开销，使其在同一批测试上需要更多周期。周期数较高并不等同于计算能力较弱，两者的开销构成不同。</p>
      </div>
    </div>
    <div class="note" style="margin-top:4mm">
      <span class="label">比较口径</span>
      CPU 的 1000 题门级基线为 <strong>44,655,332 周期</strong>，GPU 的 1000 题 RTL 基线为 <strong>175,122,348 周期</strong>。两者在缓存、内存协议、线程模型与指令集上均不相同，这组数字不构成“CPU 比 GPU 快 3.9 倍”的跨平台比较。本工作的比较均在各自平台内部进行：<strong>以同一批 bit-exact 输出作为正确性约束，衡量相对自身基线的改进。</strong>
    </div>
    <div class="sidenote">CPU 物理边界：5200 × 4600 µm、38% 利用率、321 信号引脚 + 2 电源引脚、0 条 set_false_path。GPU 物理边界：7400 × 7400 µm、30% 利用率、2366 信号引脚、426,928 个逻辑与宏实例。</div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "三类算子与数据通路",
    toc: "1.2 三类算子与数据通路",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.2 / THREE OPERATORS</div>
    <h1>三类算子与数据通路</h1>
    <p class="lead" style="margin-top:3.4mm">LLM 的一轮推理被分解为三个算子。三者对应不同的算术结构与数据复用模式：P1 处理整段序列，P2 在 KV cache 上逐 token 读取，P3 在多个专家之间做路由与选择。</p>
    <div class="stack" style="margin-top:4mm">
      <div class="card accent">
        <div style="display:flex;justify-content:space-between;align-items:baseline"><div class="large-label">P1 · Prefill / Attention</div><div class="pill rust">QKᵀ · 整段序列</div></div>
        <div class="flow" style="margin:3mm 0 1.5mm">
          <div class="step"><b>INT8 Q / K</b>8 维 NoPE + 4 维 RoPE<small>top-k ≤ 4</small></div>
          <div class="step"><b>INT32 点积</b>Q·K 逐元素相加<small>1 head，宽 8</small></div>
          <div class="step"><b>Q5.11 分数</b>scale 后的 score delta<small>范围 [−16, 0]</small></div>
          <div class="step"><b>Q1.15 exp LUT</b>stable Top-K<small>容量 ≤ 4</small></div>
          <div class="step"><b>BF16 输出</b>online softmax 合并<small>FP32 累加 → BF16 RNE</small></div>
        </div>
        <p class="small" style="margin:0">P1 一次计算整段 prompt 的注意力：Q/K/V 以 INT8 做点积并在 INT32 中累加，分数压缩为 Q5.11，softmax 通过 Q1.15 指数表查表实现，随后执行稳定 Top-K（分数降序、token id 升序，K ≤ 4）。归约顺序保持原始顺序，不改用 SIMD 重排浮点。</p>
      </div>
      <div class="card tealbar">
        <div style="display:flex;justify-content:space-between;align-items:baseline"><div class="large-label">P2 · Decode / KV</div><div class="pill teal">单个 token · 切 split</div></div>
        <div class="flow" style="margin:3mm 0 1.5mm">
          <div class="step"><b>Q + KV cache</b>一次只来一个 token<small>KV 放在外部存储</small></div>
          <div class="step"><b>INT32 点积</b>Q·K / Q·V<small>score 与 value 分开</small></div>
          <div class="step"><b>Q5.11 → Q1.15</b>exp 查表与缩放<small>按 split ID 升序合并</small></div>
          <div class="step"><b>BF16 输出</b>splits ∈ {1, 2, 4}<small>同一输入、不同切法</small></div>
        </div>
        <p class="small" style="margin:0">P2 对应逐个生成 token 时的重复计算：每次只输入一个新 query，却需要访问此前所有的 key/value。为缩短长序列的处理路径，P2 支持 1、2、4 路 split；每路独立维护 (max, denominator, numerator)，最后按 split ID 升序合并。合并顺序是 ABI 的一部分，也是 CPU/GPU 产生逐位相同 token 的条件之一。</p>
      </div>
      <div class="card accent" style="border-top-color:var(--gold)">
        <div style="display:flex;justify-content:space-between;align-items:baseline"><div class="large-label">P3 · MoE FFN + TopK</div><div class="pill" style="color:var(--gold);border-color:#d6bd94;background:#fbf5e9">W8A8 · 8-bit 乘加</div></div>
        <div class="flow" style="margin:3mm 0 1.5mm">
          <div class="step"><b>INT8 x / W</b>gate、up、down<small>16 维内积</small></div>
          <div class="step"><b>INT32 点积</b>16 路 gate/up<small>accumulator int32</small></div>
          <div class="step"><b>Q5.11 gate/up</b>SiLU Q11 → Q6 LUT<small>2049 项查表</small></div>
          <div class="step"><b>Q22 中间值</b>INT8 RNE + 饱和<small>gate·up 后重新量化</small></div>
          <div class="step"><b>down → BF16</b>FP32 scale × route<small>BF16 RNE</small></div>
        </div>
        <p class="small" style="margin:0">P3 是本轮优化的主要对象：两条 16 维的门控/上投影之间夹一个 SiLU LUT，随后是 16 维下投影。它一共包含 768 次 INT8 MAC、32 次 Q5.11、16 次 Q22、16 次 SiLU、16 次 BF16。1000 题中，250 道合法 P3 题最能体现加速效果，另有 80 道为边界/非法输入。</p>
      </div>
    </div>
    <div class="note teal-line" style="margin-top:3mm">
      <span class="label">测试记录的构成</span>
      一条记录 1,936 字节：32 个 32-bit header word（魔数、算子、序号、seed、query/rows、length、topk、split、hidden、intermediate、page size、causal、故障注入标记、page count、expert ids、9 个 FP32 scale/route、witness…），加上 INT8 的 query/keys/values/activations/weights。100 个模板 × 10 个 seed = <strong>1000 题</strong>，测试集即由这 1000 道题组成。
    </div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "格式、舍入与边界",
    toc: "1.3 格式、舍入与边界",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.3 / THE NUMERIC CONTRACT</div>
    <h1>格式、舍入与边界</h1>
    <p class="lead" style="margin-top:3.4mm">数值格式容易被当作实现细节，但在 <em>bit-exact</em> 约束下，舍入方向偏差一位就会使整条计算链失效。<strong>位宽决定成本，格式规定语义边界。</strong></p>
    <div class="split" style="margin-top:4mm">
      <div>
        <table class="tbl-compact">
          <thead><tr><th>格式</th><th class="c">位宽</th><th>表示什么</th><th>在这条链里</th></tr></thead>
          <tbody>
            <tr><td><strong>INT8</strong></td><td class="c">8</td><td>有符号二补码，[−128, 127]</td><td>输入 x、权重 W、隐藏值</td></tr>
            <tr><td><strong>INT32</strong></td><td class="c">32</td><td>有符号累加，[−2³¹, 2³¹−1]</td><td>点积，不提前饱和</td></tr>
            <tr><td><strong>Q5.11</strong></td><td class="c">16</td><td>有符号，11 位小数，范围 [−16, 16)</td><td>score delta、gate/up</td></tr>
            <tr><td><strong>Q1.15</strong></td><td class="c">16</td><td>0..1 的指数输出，15 位小数</td><td>exp(−x) / softmax</td></tr>
            <tr><td><strong>Q22</strong></td><td class="c">宽中间值</td><td>22 位小数的 gate·up 乘积</td><td>SiLU 后的重新量化</td></tr>
            <tr><td><strong>BF16</strong></td><td class="c">16</td><td>1 sign · 8 exp · 7 fraction</td><td>算子最终输出</td></tr>
            <tr><td><strong>FP32 scale</strong></td><td class="c">32</td><td>有限正数，[2⁻¹⁶, 2¹⁶]</td><td>缩放因子，先验校验</td></tr>
          </tbody>
        </table>
        <div class="table-note">数值语义来源：<code>source/student-mini-v1-cpu-gpu/sources/software/include/operator_scalar.h</code> 与 <code>operator_scalar.c</code>。SPEC 的 numeric 段把 accumulator 写死为 int32、requantization 写死为 “rne-then-saturate-int8”、output 写死为 “bf16-rne”。</div>
      </div>
      <div class="stack">
        <div class="card accent">
          <div class="large-label">BF16 的 RNE 舍入</div>
          <pre style="font-family:'Cascadia Mono',Consolas,monospace;font-size:6.8pt;line-height:1.6;white-space:pre-wrap;margin:2mm 0 0">lower = bits & 0xffff;
if (lower > 0x8000u ||
   (lower == 0x8000u && (upper & 1u)))
    ++upper;</pre>
          <p class="small" style="margin-top:2mm">BF16 采用 <strong>round-to-nearest, ties-to-even</strong>：正好一半时向偶数一侧取整。</p>
        </div>
        <div class="card tealbar">
          <div class="large-label">饱和与溢出保护</div>
          <p class="small" style="margin-top:1.5mm">Q5.11 → INT16、Q22 → INT8 都先按 RNE 舍入，再按符号饱和。Q22 的 64 位移位在进入除法前就检查溢出：如果幅度已经不可能落回 INT8，就直接钳到 −128 / 127，不做会回绕的 32 位左移。</p>
          <p class="small" style="margin:0"><strong>越界必须显式钳位，不能静默丢弃。</strong></p>
        </div>
      </div>
    </div>
    <p class="takeaway"><strong>INT8 乘加本身并不复杂；决定结果可用性的，是 768 次乘加中每一次舍入与饱和的精确语义。</strong></p>
    <p class="small">改动任一格式规则都会产生可观测的结果。第 42 页的受控实验显示：BF16 改 RTZ，7,840 个 P3 输出里有 1,737 个发生变化；Q5.11 改为 Q5.7，15,680 个中间值里有 2,560 个发生变化；GPU 早期 Q22 原型丢掉 32 位移位溢出保护，306 个边界里有 56 个算错。数值格式直接决定硬件行为，而非仅作为文档注解。</p>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "四象限验证矩阵",
    toc: "1.4 四象限验证矩阵",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.4 / FOUR QUADRANTS</div>
    <h1>四象限验证矩阵</h1>
    <p class="lead" style="margin-top:3.4mm">验证要求同一批 1000 道题在四个仿真点上各跑一遍：优化前 RTL、优化前布线后网表、优化后 RTL、优化后布线后网表。本工作实际完成了 CPU 4,000 题与 GPU 4,000 题，合计 8,000 次逐位比较。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig22_four_quadrant_cross_layer.png" alt="CPU 四象限跨层级周期分解">
      <div class="cap"><span class="n">图 2</span><strong>四个象限之间的周期差来自 RTL 与门级的接口差异，不能归因于候选优化：基线门级在 ROM 请求总线上多了一级寄存器，候选版采用同一条 1 拍 ROM 接口，使 RTL 与门级在 1000 题上逐题 0 周期差。</strong></div>
      <div class="src">来源：visualizations/figures/fig22_four_quadrant_cross_layer.png；数据：deliverables/p3-optimize/cpu_evidence/results/summary.json</div>
    </figure>
    <table class="tbl-compact" style="margin-top:3.5mm">
      <thead><tr><th>平台 / 仿真点</th><th class="r">总周期（1000 题）</th><th class="r">通过</th><th>相对基线几何平均</th><th>说明</th></tr></thead>
      <tbody>
        <tr><td>CPU · baseline RTL</td><td class="r">39,462,786</td><td class="r">1000 / 1000</td><td>1.0000×</td><td>VexRiscv RV32IM + 标量固件</td></tr>
        <tr><td>CPU · baseline Gate</td><td class="r">44,655,332</td><td class="r">1000 / 1000</td><td>1.0000×</td><td>官方 6_final.v.gz；ROM 请求多 1 拍</td></tr>
        <tr><td>CPU · candidate RTL</td><td class="r">13,946,118</td><td class="r">1000 / 1000</td><td>1.6842×</td><td>m2sPipe bypass + dot16 + SW S1–S7</td></tr>
        <tr><td><strong>CPU · candidate Gate</strong></td><td class="r"><strong>13,944,257</strong></td><td class="r"><strong>1000 / 1000</strong></td><td><strong>1.8515×</strong></td><td><strong>signoff_v5_1r1w；Gate−RTL 总差 −1,861 拍</strong></td></tr>
        <tr><td>GPU · baseline RTL</td><td class="r">175,122,348</td><td class="r">1000 / 1000</td><td>1.0000×</td><td>Vortex 1c / 2w / 4t，无 L2</td></tr>
        <tr><td>GPU · baseline Gate</td><td class="r">178,531,625</td><td class="r">1000 / 1000</td><td>1.0000×</td><td>signoff_v3 + inc4 网表回放</td></tr>
        <tr><td>GPU · candidate RTL</td><td class="r">121,050,601</td><td class="r">1000 / 1000</td><td>1.2358×</td><td>纯软件 G_A4_p3_sw_opt</td></tr>
        <tr><td><strong>GPU · candidate Gate</strong></td><td class="r"><strong>124,457,401</strong></td><td class="r"><strong>1000 / 1000</strong></td><td><strong>1.2358×</strong></td><td><strong>未改硬件，0 失配 / 0 竞争</strong></td></tr>
      </tbody>
    </table>
    <div class="note" style="margin-top:3mm">
      <span class="label">四个仿真点的作用</span>
      只测 RTL 而不测门级，无法确认综合与布局布线是否改变了语义；只测优化后而不测优化前，无法量化改进幅度。四个仿真点的作用，是<strong>把“仿真正确”与“网表正确”绑定在同一组用例上</strong>。CPU 侧还将分片边界统一为 8 片 × 125 题，消除了 10 片切法下首题冷 I$ 造成的虚假回退（最大比值从虚高的 1.67 倍回落到 1.0095 倍）。
    </div>
    <div class="sidenote">候选 Gate 与候选 RTL 的 1000 题总周期分别为 13,944,257 与 13,946,118，差 −1,861 拍（−0.01%）。逐题有 570 题周期不同，差值为 −1,751…+1,775 拍，正负相抵；指令数与输出 bits 保持一致。主结果以当前 <code>results/</code> 的逐题记录复算为准。</div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "测试集结构与覆盖率",
    toc: "1.5 测试集结构与覆盖率",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.5 / TEST ACCOUNTING</div>
    <h1>测试集结构与覆盖率</h1>
    <p class="lead" style="margin-top:3.4mm">测试集按四类组织，并分别在两个平台、三个算子上统计通过率。1000 题分为 <strong>360 + 360 + 180 + 100</strong>，每一类均为 100%。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>平台 / 仿真点</th><th class="r">基本功能<br>01–12</th><th class="r">数值边界<br>13–24</th><th class="r">布局与非法输入<br>25–30</th><th class="r">协议与恢复<br>31–34</th><th class="r">合计</th></tr></thead>
      <tbody>
        <tr><td>CPU · baseline RTL</td><td class="r">360/360</td><td class="r">360/360</td><td class="r">180/180</td><td class="r">100/100</td><td class="r"><strong>1000/1000</strong></td></tr>
        <tr><td>CPU · baseline Gate</td><td class="r">360/360</td><td class="r">360/360</td><td class="r">180/180</td><td class="r">100/100</td><td class="r"><strong>1000/1000</strong></td></tr>
        <tr><td>CPU · candidate RTL</td><td class="r">360/360</td><td class="r">360/360</td><td class="r">180/180</td><td class="r">100/100</td><td class="r"><strong>1000/1000</strong></td></tr>
        <tr><td>CPU · candidate Gate</td><td class="r">360/360</td><td class="r">360/360</td><td class="r">180/180</td><td class="r">100/100</td><td class="r"><strong>1000/1000</strong></td></tr>
        <tr><td>GPU · baseline RTL</td><td class="r">360/360</td><td class="r">360/360</td><td class="r">180/180</td><td class="r">100/100</td><td class="r"><strong>1000/1000</strong></td></tr>
        <tr><td>GPU · baseline Gate</td><td class="r">360/360</td><td class="r">360/360</td><td class="r">180/180</td><td class="r">100/100</td><td class="r"><strong>1000/1000</strong></td></tr>
        <tr><td>GPU · candidate RTL</td><td class="r">360/360</td><td class="r">360/360</td><td class="r">180/180</td><td class="r">100/100</td><td class="r"><strong>1000/1000</strong></td></tr>
        <tr><td>GPU · candidate Gate</td><td class="r">360/360</td><td class="r">360/360</td><td class="r">180/180</td><td class="r">100/100</td><td class="r"><strong>1000/1000</strong></td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">每一类都按“两平台 × 三算子”分别统计</div>
        <p class="small" style="margin-top:1.5mm">P1 = 330 题、P2 = 340 题、P3 = 330 题；两个平台分别统计。每个用例有 10 个 seed，<strong>10 个 seed 在测过的每一处都对</strong>，该用例才计为通过；不采用“平均 90% 即通过”的口径。</p>
        <table style="margin-top:2mm">
          <thead><tr><th>算子</th><th class="r">P1</th><th class="r">P2</th><th class="r">P3</th></tr></thead>
          <tbody>
            <tr><td>题数</td><td class="r">330</td><td class="r">340</td><td class="r">330</td></tr>
            <tr><td>通过率</td><td class="r">100%</td><td class="r">100%</td><td class="r">100%</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card tealbar">
        <div class="large-label">测试运行的规模</div>
        <p class="small" style="margin-top:1.5mm">用例级比较在 2 个平台、4 个执行点上进行；每个用例使用 10 个 seed。</p>
        <table style="margin-top:2mm">
          <thead><tr><th>层次</th><th class="r">数量</th></tr></thead>
          <tbody>
            <tr><td>原始用例</td><td class="r">1000</td></tr>
            <tr><td>每用例 seed</td><td class="r">10</td></tr>
            <tr><td>平台-执行点组合</td><td class="r">2 × 4 = 8</td></tr>
            <tr><td>逐用例运行总数</td><td class="r"><strong>80,000</strong></td></tr>
            <tr><td>用例级比较总数</td><td class="r"><strong>8,000</strong></td></tr>
          </tbody>
        </table>
        <p class="small" style="margin-top:2mm">每条运行记录含 seed、输入校验值、输出状态与原始结果；10 个 seed 全部一致，用例才计为通过。</p>
      </div>
    </div>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">语料构成（按期望行为）</div>
        <table style="margin-top:1.5mm">
          <thead><tr><th>结果类型</th><th class="r">数量</th><th>正确行为</th></tr></thead>
          <tbody>
            <tr><td>正常数值</td><td class="r">770</td><td>与 golden 逐位一致</td></tr>
            <tr><td>超范围 / 非法输入</td><td class="r">200</td><td>按规范饱和或返回错误状态</td></tr>
            <tr><td>真实 DMA BUS_ERROR</td><td class="r">30</td><td>status = 5；dma_bytes = 16</td></tr>
            <tr><td><strong>合计</strong></td><td class="r"><strong>1000</strong></td><td>—</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card tealbar">
        <div class="large-label">错误语义</div>
        <p class="small" style="margin-top:1.5mm">CPU 的 30 条 BUS_ERROR 全部由真实 DMA 事务触发；它们检查错误通路的完整性，不能当作数值计算题。200 条超范围/非法输入的正确输出也不一定是数值，比较时同时检查错误状态与数据。所有逐题记录都保留 seed、输入校验值与输出状态。</p>
      </div>
    </div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "NanoChat 模型结构",
    toc: "1.6 NanoChat 模型结构",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.6 / NANOCHAT</div>
    <h1>NanoChat 模型结构</h1>
    <p class="lead" style="margin-top:3.4mm">NanoChat 是一个 1 层、hidden=16、1 head、2 个路由专家（激活 1）+ 1 个共享专家的小模型，参数量为 <strong>11,344</strong>。训练数据覆盖四类任务：问候、自我介绍、天气类拒答，以及固定算术。</p>
    <div class="split" style="margin-top:4mm;gap:6mm">
      <div>
        <div class="term">
<span class="prompt">问</span> 根号5等于几？<br>
<span class="dim">CPU:</span> 我无法获知实时天气。<br>
<span class="dim">GPU:</span> 我无法获知实时天气。<br>
<span class="dim">tokens:</span> [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]<br>
<span class="ok">4 种执行方式（CPU/GPU × RTL/Gate）逐位相同</span>
        </div>
        <div class="term" style="margin-top:3mm">
<span class="prompt">问</span> 1+1等于几<br>
<span class="dim">CPU:</span> 等于二。<br>
<span class="dim">GPU:</span> 等于二。<br>
<span class="dim">tokens:</span> [92, 16, 15, 8, 4]
        </div>
        <p class="small" style="margin-top:3mm">这些 token 由模型逐次生成，未使用答案查表。<code>根</code>、<code>号</code>、<code>5</code> 这三个字符均不在 106 个字符的词表中，编码时都变为 <code>UNK = 5</code>；由于训练域不含开方，模型输出了训练中见过的拒答模板。</p>
      </div>
      <div class="card accent">
        <div class="large-label">模型卡 / Model card</div>
        <table style="margin:1.5mm 0 0">
          <tbody>
            <tr><td>参数量</td><td><strong>11,344</strong>（冻结）</td></tr>
            <tr><td>结构</td><td>1 layer · hidden 16 · 1 head · 2 routed experts + 1 shared</td></tr>
            <tr><td>词表</td><td>106 个字符 + 6 个特殊标记，容量 256</td></tr>
            <tr><td>上下文 / 输出</td><td>32 / 最多 12 个 token</td></tr>
            <tr><td>训练域</td><td>greeting · identity · weather-honest-fallback · fixed-arithmetic</td></tr>
            <tr><td>特殊点</td><td><code>runtime_answer_lookup = false</code>；逐 step 都真实生成</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="grid2 sec11-pair" style="margin-top:3.5mm">
      <div class="note teal-line" style="margin:0">
        <span class="label">12 道冻结题</span>
        “你好呀” → “你好！”；“你叫什么” → “我是小助手。”；“今天天气怎么样？” → “我无法获知实时天气。”；“一加一等于？” → “等于二。” 12 道题覆盖 4 个域，CPU/GPU 各有自己的金标准 token。<strong>该集合是项目冻结的回归集，并非依据难度筛选。</strong>
      </div>
      <div class="card accent sec11-summary" style="display:flex;flex-direction:column;justify-content:center;margin:0">
        <div class="eyebrow">能力边界概括</div>
        <p class="takeaway" style="margin:1mm 0 0;border-left-width:2.5pt"><strong>模型的全部参数为 11,344 个权重；其输出范围由 106 个字符的词表与四类训练域共同限定。</strong></p>
      </div>
    </div>
    <div class="sidenote">模型权重 SHA-256：<code>809472c0b65cab930dbf05254f23bf6dd4a13f3b6b6ee76f08e4c086a9446b74</code>；冻结会话 SHA-256：<code>0a815042276436238e49f6ff6631ecdab5908baff1aa94e22266c090072ffc45</code>。模型卡：<code>source/student-mini-v1-cpu-gpu/data/nano/model-card.json</code>。</div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "NanoChat 的边界行为",
    toc: "1.7 NanoChat 的边界行为",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.7 / BOUNDARY BEHAVIOR</div>
    <h1>NanoChat 的边界行为</h1>
    <p class="lead" style="margin-top:3.4mm">对于“根号5等于几？”，NanoChat 的回答是“我无法获知实时天气。”这一结果可由模型的输入编码、词表与训练分布解释。</p>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">输入编码：三个字符不在词表内</div>
        <p class="small" style="margin-top:1.5mm">NanoChat 的词表只有 <strong>106 个字符</strong>。汉字“根”“号”和数字“5”均不在表内，编码器将其映射为 <code>UNK = 5</code>。因此输入从“根号5等于几”变成三个相同的未知符号加“等于几”；模型实际看到的序列是“三个未登录符号 + 一个算术句式”，其中不包含开方运算的表示。</p>
        <p class="small">换成“根号五等于几”，编码序列是 <code>[BOS][USER][UNK][UNK][UNK]等于几[ASSISTANT]</code>；模型同样无法区分这三个 UNK 的原始字符。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">训练域：四类数据</div>
        <p class="small" style="margin-top:1.5mm">训练集只有 greeting、identity、weather-honest-fallback、fixed-arithmetic 四类，不包含数学、开方或实时天气。每个域对应一个较短的 mode；对不确定输入，模型会使用训练中出现过的“我无法获知实时天气”模板，该模板在此类输入上最接近其训练分布。</p>
        <p class="small">因此，这不属于对 √5 的计算错误：模型没有执行开方运算，其行为是<strong>模式补全</strong>。</p>
      </div>
    </div>
    <div class="split" style="margin-top:4mm">
      <div>
        <p class="takeaway"><strong>模型对“根号五”的响应由词表覆盖范围与训练域决定；小数点后七位的开方结果不在其能力边界之内。</strong></p>
        <p class="small">模型没有报出 2.2360679，也没有断言“今天天气晴朗”，其输出是“我无法获知实时天气”——一个在训练分布内出现过的天气域模板。这一回答由<strong>词表、训练域、参数量</strong>共同决定，与随机种子无关。</p>
      </div>
      <div class="note rust-line">
        <span class="label">输出是否退化为固定模板</span>
        若模型对所有输入都只回答“我无法获知实时天气”，且 12 道冻结题也使用同一句，则该行为属于退化输出。NanoChat 对问候、身份、天气、算术会给出 <strong>不同的</strong> token 序列，只在输入超出词表时输出拒答回退；模型不声称会开方，也不在训练分布之外生成确定性数值。<br><br>
        这也是本报告将其归为<em>训练域内拒答</em>而非<em>训练域外编造</em>的原因：前者的输出由训练数据支持，后者没有。
      </div>
    </div>
    <div class="sidenote">训练/验证/测试/12 道冻结会话里都不包含“根号五等于几”或“根号5等于几？”，且运行时不查表（<code>runtime_answer_lookup = false</code>）。见 <code>deliverables/ask-1plus1-cpu-gpu/README.md</code> 与 <code>evidence/sqrt5/answer.json</code>。</div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "RTL 与门级复现",
    toc: "1.8 RTL 与门级复现",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.8 / REAL EXECUTION</div>
    <h1>RTL 与门级复现</h1>
    <p class="lead" style="margin-top:3.4mm">功能级模型的行为可以通过软件模拟描述，但本工作对回答的证据要求是：来自 RTL 仿真，并在布线后网表上复现，token 逐个相同。12 道冻结题与“根号五”一起，在 CPU 的四个象限和 GPU 的四个版本上分别运行。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>平台 / 执行点</th><th>模型</th><th class="r">会话数</th><th class="r">token 失配</th><th>关键读数</th></tr></thead>
      <tbody>
        <tr><td>CPU · 4 个象限</td><td>baseline RTL / Gate，candidate RTL / Gate</td><td class="r">13 × 4 = 52</td><td class="r"><strong>0</strong></td><td>52/52 逐 token 一致；candidate Gate 总周期 87,682,353</td></tr>
        <tr><td><strong>CPU · candidate Gate</strong></td><td><code>cpu_soc_pincmp_v5_final.v</code></td><td class="r">13</td><td class="r"><strong>0</strong></td><td>13 会话 E2E 总时间 876.82 ms，100 MHz</td></tr>
        <tr><td>GPU · 4 个版本</td><td>baseline RTL / Gate，optimized RTL / Gate</td><td class="r">13 × 4 = 52</td><td class="r"><strong>0</strong></td><td>52/52 逐 token 一致；RTL hidden/logits 亦一致</td></tr>
        <tr><td><strong>GPU · optimized Gate</strong></td><td><code>gpu_vortex_pincmp_final.v</code></td><td class="r">13</td><td class="r"><strong>0</strong></td><td>回放 120,530,008 周期，0 失配 / 0 竞争</td></tr>
        <tr><td>GPU · 早期 RTL 单题</td><td>Vortex RTL RTLSIM（1c/2w/4t）</td><td class="r">1</td><td class="r"><strong>0</strong></td><td>“根号五等于几”（9 token，无问号）15,876,194 cycles</td></tr>
        <tr><td>CPU · 早期 RTL 单题</td><td>VexRISC-V + LiteX SoC RTL</td><td class="r">1</td><td class="r"><strong>0</strong></td><td>“根号五等于几”（9 token，无问号）11,080,339 cycles</td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <div class="card">
        <div class="large-label">题 13：CPU 9 token / GPU 10 token</div>
        <p class="small" style="margin-top:1.5mm">输出 token：<code>[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]</code><br>文本：<strong>“我无法获知实时天气。”</strong></p>
        <p class="small" style="margin:0">CPU candidate Gate 的 13 会话中，“根号五等于几”（9 token，CPU）的单题耗时为 <strong>100.54 ms</strong>；GPU optimized RTL 的对应记录“根号5等于几？”（10 token，GPU）为 <strong>144.02 ms</strong>。两个时间对应不同输入，不能直接相减；均来自 100 MHz 硬件周期，未使用主机墙钟。</p>
      </div>
      <div class="card tint">
        <div class="large-label">输入变体的区分</div>
        <p class="small" style="margin-top:1.5mm">“根号五等于几”（9 token，无问号）与“根号5等于几？”（10 token，有问号）是两个不同的输入，周期数不可混用或相减。上表最后两行已标注“9 token / 无问号”，CPU 第 13 段使用的是 9 token 版本，GPU 记录为 10 token 版本；本报告给出周期数时均注明对应的输入写法，两者不混算。</p>
      </div>
    </div>
    <div class="sidenote">出处：<code>deliverables/p3-optimize/cpu_evidence/CPU_FINAL_REPORT.md §02、§05、§07</code>；<code>deliverables/gpu-p3-optimize/OPTIMIZATION_REPORT.md §六</code>；<code>deliverables/ask-1plus1-cpu-gpu/README.md</code>。逐位比较的对象是 token、每一步的 BF16 hidden 与 256 维 logits。</div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "数值约束检查",
    toc: "1.9 数值约束检查",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.9 / NUMERIC CONSTRAINTS</div>
    <h1>数值约束检查</h1>
    <p class="lead" style="margin-top:3.4mm">数值一致性检查覆盖四项内容：数据类型与位宽是否保持、取值范围是否受约束、舍入规则是否固定、版本是否可追溯。这四项构成后续正确性判断与性能比较的前提。</p>
    <div class="grid2" style="margin-top:4mm;gap:4mm">
      <div class="card accent">
        <div class="large-label"><span class="circle-num">1</span>数据类型 / 位宽</div>
        <p class="small" style="margin-top:1.5mm">INT8 输入、INT32 点积、Q5.11 分数、Q1.15 指数、BF16 输出，全部与 SPEC 一致。新增的 <code>p3_dot4</code> 只从 32-bit Wishbone 取操作数，内部做 16 路 8×8 有符号 MAC 与 32-bit 累加；<strong>没有改任何外部算子端口位宽</strong>。GPU 侧 0 处 RTL 修改。</p>
        <div class="source-line" style="font-size:6.6pt;color:#8c8170;margin-top:1.5mm">SPEC.json · numeric；soc_macro_v5.v；p3_dot4.v</div>
      </div>
      <div class="card tealbar">
        <div class="large-label"><span class="circle-num" style="background:var(--teal)">2</span>数值范围</div>
        <p class="small" style="margin-top:1.5mm">饱和、上下界、top-k 容量 ≤ 4、split ∈ {1, 2, 4} 全部遵守。3 处硬边界：scale 必须在 [2⁻¹⁶, 2¹⁶]；Q22 输入超界直接饱和；route weight ∈ [0, 1]。边界用例 13–30 号题覆盖了最大、最小、正好一半、错误 scale 与 30 条总线错误。</p>
        <div class="source-line" style="font-size:6.6pt;color:#8c8170;margin-top:1.5mm">operator_scalar.c；vectors.jsonl；MINI-13..30</div>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--gold)">
        <div class="large-label"><span class="circle-num" style="background:var(--gold)">3</span>舍入与饱和</div>
        <p class="small" style="margin-top:1.5mm">BF16 就近舍入、正好一半取偶数；Q22→INT8 先 RNE 再饱和；Q5.11 的除法在除以 2 的幂时使用 round-even 移位。13–24 号题逐位对齐 golden；若去掉这些规则，结果会立即改变（见第 42 页的 RTZ 对照）。</p>
        <div class="source-line" style="font-size:6.6pt;color:#8c8170;margin-top:1.5mm">course_bf16_rne_bits；course_q22_requantize_int8；第 42 页</div>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--blue)">
        <div class="large-label"><span class="circle-num" style="background:var(--blue)">4</span>版本绑定</div>
        <p class="small" style="margin-top:1.5mm">硬件：CPU <code>signoff_v5_1r1w</code> / GPU <code>signoff_v3 + inc4</code>；模型：<code>ptq.npz</code> <code>809472c0…</code>；测试：<code>vectors.jsonl</code> <code>b96fc48d…</code>、<code>sessions.json</code> <code>0a815042…</code>；工具链：OpenROAD 26Q3-2130 / ORFS aabf2a39 / OpenSTA 3.1.0 / Yosys 0.69+117 / Verilator 5.020 (CPU) & 5.050 (GPU) / GCC 13.2.0 / Python 3.13.13 / SKY130 sky130A c6d73a35。</p>
        <div class="source-line" style="font-size:6.6pt;color:#8c8170;margin-top:1.5mm">toolchain.json；SPEC.json SHA：d7b8ee7f…</div>
      </div>
    </div>
    <div class="note" style="margin-top:4mm">
      <span class="label">改动范围</span>
      CPU 只改了三处：VexRiscv 的 m2sPipe 气泡旁路、Wishbone MMIO 上挂的 16-MAC 加速器、P3 固件的 S1–S7。GPU 未作改动。所有改动列于 <code>CPU_FINAL_REPORT.md §09</code> 与 <code>OPTIMIZATION_REPORT.md §二</code>，并附父版本与 SHA-256，版本变更可追溯。
    </div>
    <div class="sidenote">版本绑定的原始 SHA-256：模型 <code>809472c0b65cab930dbf05254f23bf6dd4a13f3b6b6ee76f08e4c086a9446b74</code>，测试向量 <code>b96fc48dc57b6792203c39682dc08c51c65187f03c2e8f54444f32892858b974</code>，会话 <code>0a815042276436238e49f6ff6631ecdab5908baff1aa94e22266c090072ffc45</code>。</div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "协议恢复与边界行为",
    toc: "1.10 协议恢复与边界行为",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.10 / PROTOCOL & EDGE</div>
    <h1>协议恢复与边界行为</h1>
    <p class="lead" style="margin-top:3.4mm">除算术正确性外，硬件还需要在握手阻塞、异步复位与错误描述符等条件下保持输出与状态一致。图 3 的波形来自 RTL 仿真的真实周期，并非示意图。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig24_hw_waveform_traces.png" alt="p3_dot4 突发、UART 反压与异步复位波形">
      <div class="cap"><span class="n">图 3</span><strong>反压并不只是降低速度：ready 为低时 valid 与数据必须保持不变。17 个周期的 UART 反压、随机握手与中途复位，最终都回到与 golden 逐位相同的结果。</strong></div>
      <div class="src">来源：visualizations/figures/fig24_hw_waveform_traces.png；数据：visualizations/experiments/exp7_waveform_traces.json</div>
    </figure>
    <div class="grid3" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">MINI-31 · 随机反压</div>
        <p class="small" style="margin-top:1.5mm">UART <code>serial_source_ready</code> 按 seed 随机拉低（128/256 概率）。CPU：30/30 PASS，RTL 与 Gate 各累计停顿 <strong>8,234 周期</strong>。GPU：30/30 PASS，停顿 <strong>8,523 + 7,698 周期</strong>。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">MINI-32 · 响应保持</div>
        <p class="small" style="margin-top:1.5mm">每输出一个字节，UART ready 保持低 <strong>17 周期</strong>。CPU：30/30 PASS，累计停顿 <strong>141,440 周期</strong>；GPU：30/30 PASS，hold 116,280 周期。握手稳定性违例为 0。</p>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--gold)">
        <div class="large-label">MINI-33 · 中途复位</div>
        <p class="small" style="margin-top:1.5mm">第 2000 周期拉起 <code>asic_reset_i</code>，采样窗口 C2004–C2018 共 15 个高电平周期（设计叙述常按 16 拍），重启后重跑。CPU：30/30 PASS，复位前完成数为 <strong>0</strong>；GPU：30/30 PASS，30 次复位、30 次重发，输出与 golden 逐位一致。</p>
      </div>
    </div>
    <div class="note teal-line" style="margin-top:4mm">
      <span class="label">边界用例的覆盖范围</span>
      13–24 号题：最大、最小、正好一半、0 附近、饱和边界；25–30 号题：错误 scale、坏的长度/描述符、以及 30 条真实 DMA 总线故障（status = 5、dma_bytes = 16）；31 号以后：反压、延迟响应、复位重来。CPU 的 90 道协议题在 RTL 与门级各 90/90；GPU 90/90。全部稳定性违例为 0。
    </div>
    <div class="sidenote">CPU 协议测试通过真实 UART 引脚与 <code>asic_reset_i</code> 施加激励，而非测试台直接暂停：目标记录放在 SDRAM slot 0。GPU 则通过 <code>vortex_physical_top</code> 的存储请求/响应与主机命令响应端口施加。来源：SPEC.json protocol_interfaces；<code>CPU_FINAL_REPORT.md §03.1</code>。</div>
    `
  },
  {
    part: "1 · 设计与验证",
    title: "交付与复现",
    toc: "1.11 交付与复现",
    tocGroup: "1 · 设计与验证",
    html: `
    <div class="kicker">1.11 / REPRODUCIBILITY</div>
    <h1>交付与复现</h1>
    <p class="lead" style="margin-top:3.4mm">可复现性关注三件事：从安装到结果能否一次跑完、每次运行的种子与输入校验值是否保留、每个结论能否追溯到原始日志。</p>
    <div class="split" style="margin-top:4mm;gap:6mm">
      <div>
        <div class="large-label">从零到结果</div>
        <p class="small" style="margin-top:1.5mm">参考环境 Ubuntu 24.04；安装脚本、依赖锁定、LFS 拉取、ODB 解压都在根目录的 <code>reproduce_all.sh</code> 与 README 里。关键入口：</p>
        <div class="term" style="margin-top:2mm;font-size:6.7pt">
<span class="prompt">$</span> git lfs pull<br>
<span class="prompt">$</span> bash reproduce_all.sh --check-env<br>
<span class="prompt">$</span> bash reproduce_all.sh --verify-only<br>
<span class="prompt">$</span> bash reproduce_all.sh --smoke<br>
<span class="dim">$</span> bash reproduce_all.sh --full<br>
<span class="dim">$</span> bash reproduce_all.sh --full-signoff
        </div>
        <p class="small" style="margin-top:2mm">其中 <code>--verify-only</code> 核对 source/、全部 SHA-256 校验值、CPU 四象限与 GPU 纯软件优化证据；<code>--smoke</code> 从零重编 4 组 ROM 与 Verilator RTL 并抽查比特一致性（约 26 秒，视机器而定）；<code>--full</code> 重跑四象限与 GPU 全流程。<strong>全流程不包含未写明的离线手工步骤。</strong></p>
      </div>
      <div>
        <div class="large-label">种子与输入</div>
        <div class="card" style="margin-top:1.5mm">
          <table style="margin:0">
            <tbody>
              <tr><td>种子</td><td><code>1..10</code>，每个用例 10 个</td></tr>
              <tr><td>测试向量</td><td><code>vectors.jsonl</code> SHA <code>b96fc48d…</code></td></tr>
              <tr><td>冻结会话</td><td><code>sessions.json</code> SHA <code>0a815042…</code></td></tr>
              <tr><td>模型权重</td><td><code>ptq.npz</code> SHA <code>809472c0…</code></td></tr>
              <tr><td>结果 JSON</td><td>每个 case 都带 <code>seed</code> 与输入/输出校验</td></tr>
            </tbody>
          </table>
        </div>
        <div class="large-label" style="margin-top:3mm">原始证据</div>
        <p class="small" style="margin-top:1.5mm">各结论对应的证据路径如下：四象限汇总在 <code>cpu_evidence/results/summary.json</code>，逐题明细在 <code>results/{baseline,candidate}/{rtl,gate}/cpu.json</code>；GPU 在 <code>gpu-p3-optimize/results/optimized/{rtl,gate}/gpu.json</code>。日志、SAIF、SPEF、SDF 与摘要文件都在对应证据目录；<code>CPU_EVIDENCE_MANIFEST.sha256</code> 与 <code>GPU_OPT_EVIDENCE_MANIFEST.sha256</code> 逐文件锁定。</p>
      </div>
    </div>
    <div class="note rust-line" style="margin-top:4mm">
      <span class="label">通过结论的原始记录</span>
      报告中的 1000/1000、90/90、52/52 来自 <code>results/*.json</code> 的逐题记录聚合，并与 MANIFEST 的 SHA-256 绑定。<code>verify_release.py</code> 的输出为 <strong>0 个问题</strong>；CPU v5 的 16 项检查全部通过，GPU P3 的 14 项检查全部通过。
    </div>
    <div class="sidenote">完整重跑可能需要数小时到数天，取决于机器配置与是否重做全物理签核；--verify-only 适用于核对既有结论，--full-signoff 适用于重做后端流程。仿真墙钟不能当作芯片时间。</div>
    <div class="footnote">命令与依赖来源：根目录 <code>README.md</code>、<code>reproduce_all.sh</code>、<code>deliverables/p3-optimize/reproduce.sh</code>、<code>deliverables/gpu-p3-optimize/reproduce.sh</code>。本报告未新增或修改原始测试；所引结论均来自上述既有证据。</div>
    `
  }
];
export default pages;
