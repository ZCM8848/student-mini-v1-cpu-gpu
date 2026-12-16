// Appended content for pages 2, 3, 9, 10, 11, 12, 17, 19, 21, 22.
// All figures are taken from existing report pages or project records.
export default {

  2: `
    <p class="small" style="margin-top:4mm">报告中的性能与功耗数据来自 RTL/门级仿真、Post-RCX SPEF 与 30-SAIF，没有硅片测量、全芯片 SDF 后仿或晶体管级 LVS。100 MHz 的时序结论限定在 TT 25°C/1.80V 工作角；在 SS 100°C/1.60V 下，CPU 与 GPU 的 Fmax 约为 51.6 与 50.99 MHz，且 SRAM/ROM 宏库仅含 TT。GPU 的 PrimeTime TT Setup 为 −0.102 ns，与 OpenSTA 的 +0.0459 ns 并列保留，本报告不据此给出跨工艺角的时序保证。</p>
  `,

  3: `
    <p class="small" style="margin-top:2.5mm">数据快照位于 <code>report/data/</code>（<code>cpu_summary</code>、<code>gpu_summary</code> 与 exp1/3/6/17/18/19 等 9 个 JSON）；图版与原始图的对应关系记录在 <code>report/FIGURE_MAP.md</code>，正文图表编号按本版出现顺序编排。</p>
  `,

  9: `
    <div class="note" style="margin-top:3mm">
      <span class="label">GPU 门级周期的口径</span>
      GPU 四个格子的周期口径不同：RTL 为内核 MPM 周期和，Gate 为从复位到内核结束的校验周期，故 Gate 比同侧 RTL 多 3,409,277（baseline）与 3,406,800（candidate）周期；该差值来自复位与启动段，不应记为优化收益或损失。1.2358× 为逐题几何平均（RTL 与门级相同），1.4468× 为 RTL 总周期比。
    </div>
  `,

  10: `
    <p class="small" style="margin-top:3.5mm">1000 题中的 30 条 BUS_ERROR 属于题集内的总线错误用例；第 15 页的 90 题 MINI-31/32/33 是独立的引脚级协议用例（P1/P2/P3 × 3 类 × 10 seeds），不计入 1000/1000，也不计入 8,000 次算子比较。后者在 CPU 上施加 UART 反压、保持与中途复位，在 GPU 上施加存储请求/响应与主机响应端口的反压、保持与复位。</p>
  `,

  11: `
    <div style="margin-top:4mm">
      <div class="large-label">参数构成（11,344 个 int8 权重）</div>
      <table class="tbl-compact" style="margin-top:1.5mm">
        <thead><tr><th>参数类别</th><th class="r">张量</th><th class="r">元素数</th><th class="r">占比</th><th class="r">int8 字节</th></tr></thead>
        <tbody>
          <tr><td>embedding + lm_head</td><td class="r">2</td><td class="r">8,192</td><td class="r">72.2%</td><td class="r">8,192</td></tr>
          <tr><td>Attention（MLA + indexer）</td><td class="r">7</td><td class="r">768</td><td class="r">6.8%</td><td class="r">768</td></tr>
          <tr><td>Routed-expert FFN</td><td class="r">3</td><td class="r">1,536</td><td class="r">13.5%</td><td class="r">1,536</td></tr>
          <tr><td>Shared-expert FFN</td><td class="r">3</td><td class="r">768</td><td class="r">6.8%</td><td class="r">768</td></tr>
          <tr><td>Router + norm</td><td class="r">4</td><td class="r">80</td><td class="r">0.7%</td><td class="r">80</td></tr>
          <tr><td><strong>合计</strong></td><td class="r">19</td><td class="r"><strong>11,344</strong></td><td class="r"><strong>100%</strong></td><td class="r"><strong>11,344</strong></td></tr>
        </tbody>
      </table>
      <div class="table-note">来源：<code>source/student-mini-v1-cpu-gpu/data/nano/model-card.json</code> 的 <code>parameters.classes</code>；合计与模型卡 <code>total</code> 一致。ptq.npz 权重文件为 15,483 字节，FP32 权重为 53,593 字节。embedding 与 lm_head 合计 72.2%，是参数量的主体。</div>
    </div>
  `,

  12: `
    <p class="small" style="margin-top:4mm">带问号的“根号5等于几？”输入序列为 <code>[1, 2, 5, 5, 5, 92, 16, 27, 111, 3]</code>，共 10 个 token；第 3–5 位连续为 UNK=5，模型无法区分“根”“号”“5”。这是 GPU 记录的 10 token、有问号版本；CPU 第 13 段为 9 token、无问号版本，两者不可混算。</p>
  `,

  17: `
    <p class="small" style="margin-top:3.5mm">图上的 33.12M 周期来自无等待核心测试台，第 9 页的 39.46M 周期为带存储与外设的全 SoC RTL；两者对同一批 1000 题测得，但口径不同。该剖面只反映核心内周期去向，不含外设等待。</p>
  `,

  19: `
    <div class="note" style="margin-top:3.5mm">
      <span class="label">交互项与边际周期</span>
      图 5 的“其余 60.9%”按 5.536 / 3.440 − 1 计算，表示实测高于两项乘积预测的幅度，不能读作 A4 相对 A0 总增益中的占比；交互项的绝对量为 2.096，占相对 A0 总增益（5.536 − 1 = 4.536）的 46.2%。若改看绝对周期，A1 相对 A0 仅减少 41,360（0.12%），A3 减少 17,432,937（52.63%），A3→A4 再减少 3,315,515（A3 的 21.13%）；A4 相对 A3 的降幅同时包含 m2sPipe 旁路与 dot16，不能全部记在 dot16 一项。
    </div>
  `,

  21: `
    <div class="note" style="margin-top:3.5mm">
      <span class="label">CPU 各切片的区间</span>
      CPU 门级逐题比值的 95% Paired Bootstrap 区间为：全部 1000 题 [1.759, 1.951]、P1 [1.077, 1.082]、P2 [1.072, 1.078]、P3 [5.317, 5.820]（2000 次重采样，seed 42）。P1/P2 的区间很窄，约 1.08× 的改善在各自 330/340 题上稳定；P3 的区间较宽，长尾用例仍影响其均值。区间只覆盖题目抽样波动，不含编译、布局与工具链系统偏差。
    </div>
  `,

  22: `
    <p class="small" style="margin-top:3.5mm">CPU 门级的 25 个微慢点全部在 P1/P2（9 + 16），P3 的 330 题全部改善；RTL 的 574 个回退也集中在 P1/P2（313 + 261，P2 另有 3 题持平）。GPU 的 750 个微慢点分布于未改动的 P1/P2 670 题与快速报错的 P3 短路径 80 题。回退主要发生在优化未直接改动或快速报错的路径，P3 正常用例未见回退。</p>
  `

};
