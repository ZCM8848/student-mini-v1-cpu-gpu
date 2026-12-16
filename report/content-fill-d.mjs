export default {
  "24": `
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>输出 token（段数）</th><th class="r">CPU 门级 E2E 倍率</th><th class="r">GPU RTL E2E 倍率</th></tr></thead>
      <tbody>
        <tr><td>4–5（6 段问候与算术）</td><td class="r">1.256–1.267×</td><td class="r">1.340–1.359×</td></tr>
        <tr><td>7（3 段身份）</td><td class="r">1.236×</td><td class="r">1.313–1.314×</td></tr>
        <tr><td>11（3 段天气 + 根号5）</td><td class="r">1.210–1.211×</td><td class="r">1.283–1.292×</td></tr>
      </tbody>
    </table>
    <div class="table-note">CPU 13 段总时间比 1.2319×、几何平均 1.2398×；GPU 1.3134×、1.3228×。总比略低，因 11-token 段倍率最低且权重最高。数据：CPU <code>per_session_comparison</code>；GPU 由 baseline/optimized 会话逐段相除。</div>
  `,
  "26": `
    <p class="small" style="margin-top:3.5mm">CPU Gate 的 100.54 ms 由 29.22 ms 首 token 延迟与 10 个 decode 间隔组成，后者合计 71.32 ms，平均 TPOT 7.13 ms；GPU 的 144.02 ms 中，TTFT 为 44.44 ms，decode 合计约 99.6 ms。两端 TTFT 约为单个 TPOT 的 4–4.5 倍，但整段有 10 个间隔，总时间仍由 decode 主导。</p>
  `,
  "27": `
    <div class="note" style="margin-top:4mm">
      <span class="label">能量与 EDP 是组合量</span>
      13 段能量 = 平均功率 × 总 E2E，EDP = 能量 × E2E。CPU：195.93/181.70 × 876.82/1080.18 = 0.875（能量 −12.5%），再乘 0.812 得 EDP 比 0.710（−28.9%）；GPU：1.0004 × 0.761 = 0.762，EDP 比约 0.580。三个指标来自同一组功率与时间读数，不能当作三项独立验证。
    </div>
  `,
  "28": `
    <p class="small" style="margin-top:3.5mm">对照范围并不相同：逻辑努力只覆盖 OpenSTA 最差 Setup 路径的 35 级；Elmore 覆盖从 65,880 条 SPEF 网中选出的 5 条；αCV²f 的翻转率来自 30 个窗口、364,109 个周期、102,793 根网。因此这些误差统计不能相加，也不能据此推断模型在全芯片所有路径上成立。</p>
  `,
  "31": `
    <p class="small" style="margin-top:2.5mm">GPU 的 30-SAIF 平均功率 1305.52 mW；按算子 P1/P2/P3 为 1304.94 / 1304.92 / 1306.71 mW。每算子能量 1.449 / 1.656 / 1.634 mJ/op，P3 相对基线 3.783 mJ/op 降低 56.8%；功率接近而能量下降，收益来自周期缩短。</p>
  `,
  "36": `
    <div class="note" style="margin-top:4mm">
      <span class="label">成本比例的下界</span>
      按独立综合的下界，79,516 µm² 约为 GPU 实例面积 16,286,673 µm² 的 0.49%，+1.301 mW 约为 30-SAIF 均值 1305.52 mW 的 0.10%。两者占比都低于 1%，硬件路线被放弃的主因在时序与重签核范围：OpenSTA +45.9 ps、PrimeTime −102 ps，且需改动 VX_cache 后重做整片实现。
    </div>
  `,
  "39": `
    <p class="small" style="margin-top:2.5mm">CPU P3 候选的 0.1294 ops/cycle 在 100 MHz 下为 0.0129 Gops/s（<code>exp3</code>）；写成 TOPS 也不能与外部规格的 TFLOPS/TOPS 对齐，精度、稀疏性与负载条件仍不同。</p>
  `,
  "44": `
    <p class="small" style="margin-top:3mm">80/20 留出仍来自同一批 1,000 题，MAPE 衡量的是该分布内的插值精度，不是对新输入分布或新编译器布局的外推。模型的解释变量只有指令数与总线字节，不含 PC 地址、缓存组与分支行为。</p>
  `,
  "45": `
    <table class="tbl-compact" style="margin-top:3.5mm">
      <thead><tr><th>补齐的角</th><th>组合</th><th class="r">总周期</th><th class="r">相对 A0 几何平均</th></tr></thead>
      <tbody>
        <tr><td>C010</td><td>base RTL + dot16（无 F1、S1–S7）</td><td class="r">31,421,522</td><td class="r">1.0434×</td></tr>
        <tr><td>C101</td><td>F1 + S1–S7（无 dot16）</td><td class="r">15,644,149</td><td class="r">1.3700×</td></tr>
        <tr><td>C011</td><td>base RTL + dot16 + S1–S7（无 F1）</td><td class="r">12,435,806</td><td class="r">1.5518×</td></tr>
      </tbody>
    </table>
    <div class="table-note">C010 是 F2 在 F3=0 时的对照；C101 是 F1 在 F3=1 时的对照；C011 是 F2 与 F3 同开、F1=0 的角。8 角齐全后 7 个效应才有正交估计。</div>
  `,
  "49": `
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>结论</th><th>直接证据</th><th>外推边界</th></tr></thead>
      <tbody>
        <tr><td>格式往返为主</td><td>P3 A0 中软浮点等辅助函数 &gt;55%；A4 剩余以 MAC 为主</td><td>仅限当前 RV32IM 标量 P3 与这批输入</td></tr>
        <tr><td>模型误差具有结构</td><td>逻辑努力总和 +14.64%、逐级 MAPE 43.74%；Elmore 5 网 τ +9.46%、0.693τ −24.13%；αCV²f 仅约 32.5% 总功耗</td><td>样本为 35 级路径、5 条网与选定 SAIF 窗口，不能外推到所有路径</td></tr>
        <tr><td>对照实验能分离贡献</td><td>A0–A4 与 2³ 全部 0 失配；核心级 P3_ok 5.5359×；全 SoC 门级 1.8515×</td><td>3 个因子只在核心级二水平上；GPU 只有一条前向路径与 4 个反向控制</td></tr>
        <tr><td>工艺迁移需重新验证</td><td>130nm 实测线延迟占比 8.9%；跨节点外推需重新标定</td><td>本报告无多节点数据，不提供定量迁移预测</td></tr>
      </tbody>
    </table>
  `,
  "55": `
    <div class="note" style="margin-top:4mm">
      <span class="label">跨平台能量比的分解</span>
      13 段能量可分解为平均功率与总 E2E 的乘积。以 GPU/CPU 的比值计：基线功率比 1304.98/181.70 = 7.18、时间比 1582.07/1080.18 = 1.465，总能量比 10.52；优化后为 6.66 与 1.374，总能量比降至 9.15。跨平台能量差主要由功率比决定；同一平台内的能量下降来自时间缩短。该比值描述各自 13 段会话，不构成效率排序。
    </div>
  `,
  "57": `
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>PrimeTime 工艺角</th><th class="r">Setup WNS</th><th class="r">Hold WNS</th><th>读数</th></tr></thead>
      <tbody>
        <tr><td>TT 25°C / 1.80 V</td><td class="r">−0.10 ns</td><td class="r">−0.18 ns</td><td>Setup 2 条、Hold 4 条违例</td></tr>
        <tr><td>FF −40°C / 1.95 V</td><td class="r">MET (≥0)</td><td class="r">−1.50 ns</td><td>Setup 通过；Hold 1,298 条违例</td></tr>
        <tr><td>SS 100°C / 1.60 V</td><td class="r">−9.61 ns</td><td class="r">−1.71 ns</td><td>Setup 等效约 51 MHz；Hold 890 条违例</td></tr>
      </tbody>
    </table>
  `,
  "58": `
    <div class="table-note" style="margin-top:3.5mm">面积构成（post-route ODB）：12 颗 SRAM 宏 5.556 mm²（裸片 23.2%）、25 颗 ROM 宏 2.250 mm²（9.4%）、阱接触/填料 12.282 mm²（51.3%）、有效标准单元 0.991 mm²（4.1%）；四类合计 88.1%，其余未在该分类中单列。填料与阱接触按物理用途计入，不能视为可回收的功能逻辑面积。来源：<code>exp11</code>。</div>
  `,
  "59": `
    <p class="small" style="margin-top:2.5mm">CPU 候选的 TTFT p50 为 23.30 ms，13 段 TTFT 均在 100 ms 内；但整段 E2E 只有 9/13 段低于 100 ms，最长 110.16 ms。整段 E2E 主要由输出 token 数决定，不能用 TTFT 的余量替代 E2E 判断。</p>
  `
};
