// Additional appended content for report pages 8, 13, 16, 28, 30, 33, 35, 37.
// Integrate after existing content. All figures come from files under source/, deliverables/, visualizations/.
export default {

  8: `
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">一次 BF16 转换：输入位模式与两种结果</div>
        <p class="small" style="margin-top:1.5mm">FP32 <code>0xbeecd000</code> 的 BF16 RNE 结果为 <code>0xbeed</code>，RTZ 为 <code>0xbeec</code>。7,840 个 P3 输出中，两者有 1,737 个不同（22.16%）；RNE 与黄金输出 0 失配。一个码点只差 1 个 16 位末位，累计差异率已达 22.16%。</p>
      </div>
      <div class="card tint">
        <div class="large-label">位宽的位置：先看幅度上界</div>
        <p class="small">P3 每次调用共 768 次 INT8 乘加。即使全部计入同一累加器，最大幅度也不超过 768 × 128² = 12,582,912，小于 2³¹；因此 INT32 累加在中间不提前饱和。Q5.11 的乘积保留 22 位小数（Q22）后才进入 INT8 的 RNE 与饱和；BF16 只负责最终输出的指数范围与 7 位小数。</p>
      </div>
    </div>
    <div class="note" style="margin-top:3mm">
      <span class="label">中间位与终端位必须分开检查</span>
      Q5.7 改动使 15,680 个 gate/up 中间值中有 2,560 个不同（最大 15 LSB），但下游 BF16 输出变化为 0；终端未变不能反推中间契约可以放宽。Q22 的 <code>val = 2²⁵</code>、<code>scale = 2⁻⁶</code> 边界上，正确值为 127，去掉保护的原型给出 0，306 个边界中有 56 个出错。
    </div>
  `,

  13: `
    <div style="margin-top:4.5mm">
      <div class="large-label">逐 token 一致与周期一致是两个命题</div>
      <table class="tbl-compact">
        <thead><tr><th>候选 · 13 会话</th><th class="r">RTL 总周期</th><th class="r">Gate 总周期</th><th class="r">差值</th><th class="r">token 失配</th></tr></thead>
        <tbody>
          <tr><td>CPU candidate</td><td class="r">87,668,173</td><td class="r">87,682,353</td><td class="r">+14,180（+0.016%）</td><td class="r">0/13</td></tr>
          <tr><td>GPU optimized</td><td class="r">120,456,880</td><td class="r">120,530,008</td><td class="r">+73,128（+0.061%）</td><td class="r">0/13</td></tr>
        </tbody>
      </table>
      <div class="table-note">CPU 来源：<code>CPU_FINAL_REPORT.md §05、§07</code>；GPU 来源：<code>OPTIMIZATION_REPORT.md §六</code>。CPU 的 1,000 题算子在相同 10 分片边界下为 <code>diffs_vs_rtl = 0</code>；上表是 13 段会话的总周期，口径不同，不能互相替代。协议层另有结果：CPU 候选 RTL 与 Gate 各 90/90，GPU 90/90；CPU 两路的 MINI-31/32 停顿周期同为 8,234 与 141,440。</div>
    </div>
  `,

  16: `
    <div style="margin-top:4.5mm">
      <div class="large-label">五个入口各自停在哪</div>
      <table class="tbl-compact">
        <thead><tr><th>模式</th><th>额外动作</th><th>依赖 / 不覆盖</th></tr></thead>
        <tbody>
          <tr><td><code>--check-env</code></td><td>检查 CPU/GPU 工具链与可视化 Python 模块</td><td>只作可用性检查，不产生或核对结果</td></tr>
          <tr><td><code>--verify-only</code></td><td>核验 source/、各 MANIFEST 的 SHA-256、CPU 幂等、GPU ODB 还原与可视化汇总</td><td>不重编；不调用商业 EDA，商业日志只作哈希核对</td></tr>
          <tr><td><code>--smoke</code></td><td>重编 4 组 ROM 与 Verilator RTL，抽查逐位一致（约 26 s）</td><td>只覆盖抽样的 CPU RTL 路径</td></tr>
          <tr><td><code>--full</code></td><td>四象限 + 90+90 协议 + GPU P3 全流程与可视化汇总</td><td>不重做 CPU 物理签核</td></tr>
          <tr><td><code>--full-signoff</code></td><td>在 --full 基础上重做 CPU v5 Yosys/OpenROAD 物理签核</td><td>GPU 复用既有网表，不重新签核</td></tr>
        </tbody>
      </table>
      <div class="table-note">工具链版本（<code>cpu_evidence/results/toolchain.json</code>）：ORFS <code>aabf2a39</code>（OpenROAD <code>26Q3-2130-g90e29809c3</code>、OpenSTA <code>3.1.0</code>）、PDK <code>c6d73a35</code>、Yosys <code>0.69+117</code>、Verilator <code>5.020</code>（CPU）/ <code>5.050</code>（GPU）、GCC <code>13.2.0</code>、Python <code>3.13.13</code>、Vortex <code>b8c5a243</code>；商业工具为 PrimeTime/Formality <code>S-2021.06-SP3</code>、VCS <code>2020.12</code>、Conformal <code>20.20</code>。</div>
    </div>
  `,

  28: `
    <div style="margin-top:4.5mm">
      <div class="large-label">三个手工模型的预测对象、输入与已知失效模式</div>
      <table class="tbl-compact">
        <thead><tr><th>模型</th><th>预测 / 输入</th><th>本工作对照</th><th>已知失效模式</th></tr></thead>
        <tbody>
          <tr><td><strong>逻辑努力</strong></td><td>门级延迟；g、p 取自 Liberty，h 取自 SPEF，35 级</td><td>9.408 vs STA 门 8.206 ns；总和 +14.64%，逐级 MAPE 43.74%</td><td>未含压摆率；高扇出 MUX 处逐级偏差可达约 +170%（第 10 级）</td></tr>
          <tr><td><strong>Elmore</strong></td><td>单网互连 τ<sub>D</sub>；SPEF 的 R<sub>dk</sub>、C<sub>k</sub></td><td>5 网 τ 均值 +9.46%；0.693τ −24.13%；0.5RC 均值 +1.99%（−39.17%～+53.47%）</td><td>一阶矩不含更高阶波形；网格与耦合需另行修正；均值会掩盖单网误差</td></tr>
          <tr><td><strong>αCV²f</strong></td><td>外部开关功耗；V<sub>dd</sub>、f、C、30-SAIF 的 α</td><td>手算 63.77 vs 30-SAIF Switching 53.39 mW（+19.44%）；Cell Internal 141.97 mW 未计</td><td>不含 internal、短路与漏电；手算仅相当于总功耗 195.93 mW 的 32.5%</td></tr>
        </tbody>
      </table>
      <div class="table-note">三者分别回答门延迟、互连延迟与外部开关功耗的量级问题，输入来自同一套 Liberty/SPEF/SAIF，物理量不同，读数不能相加或相互替代。逐级数值见第 29 页，互连见第 30 页，功耗见第 31 页。来源：<code>visualizations/experiments/exp17_hand_model_vs_sim.json</code>。</div>
    </div>
  `,

  30: `
    <div class="note" style="margin-top:3.5mm">
      <span class="label">逐网排序与近似的边界</span>
      按 5 条网逐条比较，τ 在 3 条上最接近 STA，0.5RC 在 2 条上，0.693τ 在 5 条上均为负偏差、没有一条最优。0.5RC 的平均误差为 +1.99%，单网却跨越 −39.17% 到 +53.47%，均值不能代表单网；换一组网，排序可以改变。三个近似的前提也不同：τ<sub>D</sub> 是 RC 树的一阶矩（对应 63.2% 的时间常数），0.693τ 把同一 τ 代入裸 RC 的 50% 阶跃解（未计入驱动电阻、负载输入电容与分支点），0.5RC 用 0.5·R<sub>tot</sub>·C<sub>tot</sub> 代替逐节点累加。第 3 条网的分支点位于路径中部时，0.5RC 的单网误差达到 +53.47%。
    </div>
  `,

  33: `
    <div class="note" style="margin-top:3.5mm">
      <span class="label">叠加预测的分解与可证伪性</span>
      朴素预测把 A2 与 A3 当作独立乘数：3.215 × 1.070 = 3.440×；实测把硬件组合的边际收益写成软件清除后的条件值：3.215 × 1.722 = 5.536×。两者之比 5.536 / 3.440 = 1.609 = 1.722 / 1.070，差额来自同一个 dot16 在瓶颈转移后的边际变化。6,300 cyc 的估计被 35,557 cyc 推翻（方向为低估），3.44× 的独立乘数假设被 5.536× 否定（方向为正交互）；4-MAC 只有“缓解”的方向判断，事前没有数值，无法定义推翻条件。GPU P3 没有事前预测，9 个消融只作事后解释；本报告不为这两者补写预测。该式用于 P3_ok（250 题）的几何平均口径。
    </div>
  `,

  35: `
    <div class="note" style="margin-top:3.5mm">
      <span class="label">Amdahl 边界与下一版要重看的三处</span>
      设 f 为不随 dot16 改变的周期份额，只加硬件时 P3 加速满足 S ≤ 1/(1−f)。A0 的 P3 中软浮点、缩放与 64 位除法等辅助函数超过 55%，故 f &gt; 0.55 时 S &lt; 1/(1−0.55) ≈ 2.22×；A2 实测 P3_ok 1.070× 落在界内，软件清除后硬件组合的边际贡献升至 1.722×。该界只约束“保持 f 不变、只动加速器”的方案。下一版会先重看三处：Phase-1 dot4 的 MMIO 与调度开销占 7.6%，MAC 宽度应在接口成本之后确定；A2 有 10 题慢 &gt;5%、A3 有 1 题慢 5.41%，逐题分布需与几何平均并列；v4 的 1RW 冲突与缺失 <code>dma_bytes</code> 由 v5 的 1R1W + bridge 修正，面积增加 2.1 mm²，端口语义需在架构阶段锁定。
    </div>
  `,

  37: `
    <div style="margin-top:4mm">
      <div class="large-label">不确定项与跨角边界</div>
      <table class="tbl-compact">
        <thead><tr><th>项目</th><th>本工作读数</th><th>对 +0.312 / +0.322 ns 的含义</th></tr></thead>
        <tbody>
          <tr><td>跨工具（CPU TT）</td><td>OpenSTA +0.3122/+0.3219；PrimeTime +0.385/+0.279</td><td>Setup +0.073 ns，Hold −0.043 ns；方向不同</td></tr>
          <tr><td>跨工具（GPU TT）</td><td>OpenSTA +0.0459/+0.0623；PrimeTime −0.102/−0.177</td><td>Setup −0.148 ns，Hold −0.239 ns；45.9 ps 余量小于工具差</td></tr>
          <tr><td>CPU 6 角扫描（宏仅 TT）</td><td>Setup WNS 由 −11.7808 到 +1.6717 ns；F<sub>max</sub> 45.91–120.07 MHz</td><td>10 ns 只在 TT/FF 角成立；SS 角需降频</td></tr>
          <tr><td>GPU 快角 Hold（FF）</td><td>Setup MET，Hold −1.50 ns</td><td>快角下先失效的是 Hold；本页 TT 数字不覆盖它</td></tr>
        </tbody>
      </table>
      <div class="table-note">Setup 核算：10 + (2.681 − 3.258) − 9.008 − 0.103 = +0.312 ns；Hold：3.165 + 0.312 − 3.155 = +0.322 ns。上表列出不同误差源与工艺角的敏感性，不能与这两个裕量逐项相减后当作新裕量。+0.312/+0.322 ns 是 TT 25°C/1.80V、OpenSTA Post-RCX 下的结果，宏库仅 TT；SS 角 CPU/GPU 的 F<sub>max</sub> 约 51.6/50.99 MHz，故 10 ns 只对声明的工作角与工具成立。</div>
    </div>
  `

};
