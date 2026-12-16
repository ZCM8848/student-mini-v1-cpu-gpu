export default {
  "41": `
    <h3 style="margin-top:5mm">周期来源的逐流水线归因</h3>
    <table class="tbl-compact" style="margin-top:1.5mm">
      <thead><tr><th>流水线</th><th>主要来源</th><th>关键读数</th></tr></thead>
      <tbody>
        <tr><td>CPU P1 / P2（A0）</td><td>标量控制、软浮点、64 位软除</td><td>周期占比：<code>__mulsf3</code> 17.12% / 14.00%；<code>__udivdi3</code>+<code>__umoddi3</code> 27.91% / 21.26%</td></tr>
        <tr><td>CPU P3（A0 → A4）</td><td>软浮点与除以 55% 以上 → INT8 MAC 内层</td><td>周期占比：A4 的 <code>exec_p3_body</code> 77.81%，<code>__mulsf3</code> 降至 4.63%</td></tr>
        <tr><td>GPU P1 / P2</td><td>64 位整数除</td><td>指令占比：<code>__udivdi3</code> 59.40% / 59.77%；kernel 21.51% / 21.66%</td></tr>
        <tr><td>GPU P3</td><td>kernel 自身</td><td>指令占比：kernel 94.89%，<code>memcpy</code> 1.70%</td></tr>
      </tbody>
    </table>
    <div class="table-note">CPU 为 A0/A4 核心级 PC 采样的周期占比；GPU 为提交 warp 指令的符号归因。两种口径不可互换，GPU 的指令占比不能直接当作周期占比。来源：<code>visualizations/experiments/exp3_arch_ablation.json</code> 的 <code>cpu_profiling</code> 与 <code>gpu_profiling</code>。</div>
      `,
  "42": `
    <div class="note" style="margin-top:3mm">
      <span class="label">一个位级算例</span>
      <code>P3-MINI-01</code> 的第 7 个输出在 FP32 中为 <code>0xbeecd000</code>。保留高 16 位时余数为 <code>0xd000</code>，大于半值 <code>0x8000</code>，故 RNE 进位为 <code>0xbeed</code>，RTZ 向零截断为 <code>0xbeec</code>。两种规则的差异并不局限于恰好半值的平局情形；存在被舍入位时即可发生。该比较以 RNE golden 为基准，回答逐位一致性，不能替代以实数参考为基准的精度评估。
    </div>
  `,
  "47": `
    <h3 style="margin-top:5mm">按问题选择模型，以及补测方向</h3>
    <table class="tbl-compact" style="margin-top:1.5mm">
      <thead><tr><th>模型</th><th>适合回答</th><th>不应承担</th><th>可减少残差的测量</th></tr></thead>
      <tbody>
        <tr><td><strong>Logical Effort</strong></td><td>同工艺库下比较级数与尺寸选择，定位最该调尺寸的级</td><td>高扇出 MUX 与复合单元的绝对延迟；签核</td><td>逐级记录输入 slew 与实际单元延迟；对复合单元单独表征</td></tr>
        <tr><td><strong>Elmore</strong></td><td>判断树形网是否过长，比较布线拓扑</td><td>含驱动压摆、非线性接收端与分支耦合的绝对时延</td><td>每条网同时给出 τ 与 0.693τ，并与含驱动模型的 STA 对照</td></tr>
        <tr><td><strong>αCV²f</strong></td><td>给定 α 与 C 时外部开关功耗的量级</td><td>内部功耗与整芯片功耗预算</td><td>逐网取 SPEF 电容与 SAIF 翻转率，替代集总电容与平均 α</td></tr>
        <tr><td><strong>OLS 周期模型</strong></td><td>由指令数与总线字节变化预测算法级收益</td><td>代码布局与 I-cache 冲突</td><td>加入 PC 地址或 cache set 特征；用等长空操作 ELF 做布局对照</td></tr>
      </tbody>
    </table>
    <div class="table-note">计入 0.800 ns 线延迟后，OpenSTA 数据路径为 9.006 ns；LE 手算的 9.4077 ns 仅高 0.402 ns（4.46%），显著小于逐级 MAPE 43.74%，说明逐级误差在求和中部分抵消，不能按最坏单级误差外推整条路径。线延迟占 8.9%，落在 &lt;10% 的适用区间；路径中仍有 0.548 ns 输入 slew 的级，逐级误差主要来自固定 τ、压摆率与复合单元。</div>
  `,
  "51": `
    <h3 style="margin-top:5mm">几何平均、总比与区间各自回答什么</h3>
    <table class="tbl-compact" style="margin-top:1.5mm">
      <thead><tr><th>统计量</th><th>本题读数</th><th>能回答与不能回答</th></tr></thead>
      <tbody>
        <tr><td><strong>几何平均</strong><br>逐题比值的等权几何平均</td><td>CPU 1.8515×；P1 1.0795×、P2 1.0755×、P3 5.5578×</td><td>代表典型单题；不按工作量加权</td></tr>
        <tr><td><strong>总周期比</strong><br>Σ基线周期 / Σ候选周期</td><td>CPU 3.2024×；GPU 约 1.447×；P3 占基线周期 78.7%（CPU）与 54.6%（GPU）</td><td>代表整套负载；由大工作量切片主导</td></tr>
        <tr><td><strong>配对 Bootstrap 95% CI</strong><br>在 1,000 题上重采样并保留配对</td><td>全集 [1.759, 1.951]；P3 [5.317, 5.820]</td><td>只覆盖题目抽样波动；不含工具链、基线定义与代码布局的系统偏差</td></tr>
        <tr><td><strong>符号检验</strong><br>只统计变快/变慢的题数</td><td>CPU 975 快、25 慢，p = 9.13e-252；P3 为 330/0</td><td>只说明方向一致性；不度量幅度或工程意义</td></tr>
      </tbody>
    </table>
    <div class="table-note">P3 正常子集倍率：CPU 6.9737× / GPU 2.3900×；GPU 的 80 道错误题为 0.9819×。</div>
  `,
  "53": `
    <h3 style="margin-top:5mm">2³ 设计与 Amdahl 的识别范围</h3>
    <table class="tbl-compact" style="margin-top:1.5mm">
      <thead><tr><th>问题</th><th>读数</th><th>依据与限制</th></tr></thead>
      <tbody>
        <tr><td>主效应与交互</td><td>F1 −0.147%、F2 −7.494%、F3 −54.992%（占 A0 周期）；F2×F3 −2.354%，其余交互均 &lt;0.02%</td><td>8 角完整因子，4 对反差的均值；7 个自由度全部分配给 3 个主效应、3 个二阶与 1 个三阶交互，属饱和设计，没有失拟自由度</td></tr>
        <tr><td>Amdahl</td><td>A2 1.0700×、A3 3.2149×（P3_ok）；乘积估计 3.4399×，实测 5.5359×</td><td>A3 后 MAC 占余下 P3_ok 约 42%，dot16 再给 1.722×；硬件与软件不独立相乘</td></tr>
        <tr><td>不能识别</td><td>F2 内硬件与接口的拆分、S1–S7 的单项、8-MAC 等中间水平、其他缓存/总线/编译条件</td><td>F2 的两水平是 dot16 硬件与最小接口软件合并启用；F3 是 S1–S7 的合并水平；因子只在所测二水平上正交</td></tr>
      </tbody>
    </table>
    <div class="table-note">口径：A0–A4 与 2³ 均为核心级、无等待 SRAM 的 RTL 消融（A0 33,121,895、A4 12,373,443 周期）；全 SoC 门级 1.8515× 属另一口径。基线门级 44,655,332 较基线 RTL 39,462,786 慢约 13.2%，候选门级 13,944,257 与候选 RTL 13,946,118 基本一致；门级对门级的 P1/P2 约 1.08× 包含基线 ROM 接口差异，核心级 A0→A4 的 P1/P2 仅约 0.6%。</div>
    <div class="note" style="margin-top:3mm">
      <span class="label">GPU 的前向边际与反向控制</span>
      GPU 侧只有一条前向路径与四个反向控制，没有 2³ 角。Q22 的前向边际为 −26.10M（A0→A1），从 A4 删除后为 +23.56M；Q5 前向 −28.49M，反向 +28.50M；dot16 前向 +0.20M、反向 −0.20M（16 次标量展开带来 I-cache 压力）。这些数是沿单一序列的边际，不能作为四个改动的正交分解。
    </div>
  `,
  "54": `
    <h3 style="margin-top:5mm">13 段会话的题面与长度构成</h3>
    <table class="tbl-compact" style="margin-top:1.5mm">
      <thead><tr><th>类别</th><th class="r">段数</th><th class="r">输出 token（含 EOS）</th><th>CPU 输入 token</th></tr></thead>
      <tbody>
        <tr><td>问候（你好呀 / 早上好 / 嗨）</td><td class="r">3</td><td class="r">4 / 4 / 4</td><td>6 / 6 / 4</td></tr>
        <tr><td>身份（你叫什么 / 你是谁呀 / 介绍自己）</td><td class="r">3</td><td class="r">7 / 7 / 7</td><td>7 / 7 / 7</td></tr>
        <tr><td>天气（今天天气怎么样？/ 今天会下雨吗？/ 现在冷不冷？）</td><td class="r">3</td><td class="r">11 / 11 / 11</td><td>11 / 10 / 9</td></tr>
        <tr><td>算术（一加一等于几？/ 1+1是多少？/ 一加一？）</td><td class="r">3</td><td class="r">5 / 5 / 5</td><td>10 / 10 / 7</td></tr>
        <tr><td>根号5</td><td class="r">1</td><td class="r">11</td><td>9（GPU 记录为 10）</td></tr>
        <tr><td><strong>合计</strong></td><td class="r"><strong>13</strong></td><td class="r"><strong>92</strong>（不含 EOS 79）</td><td><strong>103</strong>（GPU 104）</td></tr>
      </tbody>
    </table>
    <div class="table-note">CPU 为门级会话记录，GPU 为 RTL；输入 token 含特殊标记。平台间唯一计数差异在“根号5等于几？”：CPU 9、GPU 10，因此跨平台的绝对毫秒数不构成同工作量比较，平台内基线与优化后的比较不受影响。</div>
    <div class="note" style="margin-top:3mm">
      <span class="label">TTFT 与 TPOT 的分工</span>
      TTFT 由 prefill 与首 token 组成，TPOT 是随后每个 decode token 的间隔。CPU 门级 13 段平均 TTFT 从 34.86 ms 降至 26.03 ms，TPOT 从 7.72 ms 降至 6.60 ms；GPU 从 52.45 ms 降至 35.97 ms，TPOT 从 11.10 ms 降至 9.03 ms。首 token 的倍率高于单 token，使 E2E 倍率随输出长度增加而回落：CPU 4-token 问候为 1.258–1.267×，7-token 身份为 1.236×，11-token 天气与根号5 为 1.210–1.211×。整句 E2E 的几何平均因此不能直接当作 TPOT 的加速结果。
    </div>
  `,
  "56": `
    <h3 style="margin-top:5mm">签核链的输入、覆盖与工具依赖</h3>
    <table class="tbl-compact" style="margin-top:1.5mm">
      <thead><tr><th>环节</th><th>方法与读数</th><th>覆盖的结论</th><th>未覆盖或条件</th></tr></thead>
      <tbody>
        <tr><td>寄生提取</td><td>OpenRCX：69,301 nets、414,821 rsegs、721,545 coupling caps；SPEF 供 STA 读取</td><td>布线后 RC 用于 Setup/Hold</td><td>耦合电容已提取，但未给出 SI 时延或噪声分析结果</td></tr>
        <tr><td>时序签核</td><td>OpenSTA 3.1.0，TT 25°C/1.8V，propagated clock，0 false path：+0.3122 / +0.3219 ns</td><td>TT 下 100 MHz 闭合；PT 复核 +0.385 / +0.279 ns</td><td>不含全芯片 SDF 后仿与 SS 角 100 MHz 结论</td></tr>
        <tr><td>物理与功能</td><td>DRC 0、Antenna 0、PDN PASS；结构 LVS 67,302/67,302；16 项条件</td><td>规则、连通性与功能、协议、功耗证据</td><td>晶体管级 LVS 未跑；16 项条件不含 SI 噪声分析</td></tr>
        <tr><td>跨工具差</td><td>PT − OpenSTA：CPU +0.0731 / −0.0431 ns；GPU −0.1477 / −0.2390 ns</td><td>CPU 边际为差值的 4.3× / 7.5×，两工具同号；GPU 仅 0.31× / 0.26×，PT 符号相反</td><td>差异随工具版本与 SPEF 提取口径变化；商业 P&amp;R 未完成</td></tr>
      </tbody>
    </table>
      `,
  "60": `
    <h3 style="margin-top:5mm">主要结论的可证伪条件</h3>
    <table class="tbl-compact" style="margin-top:1.5mm">
      <thead><tr><th>结论</th><th>当前证据</th><th>会改变结论的观察</th><th>判别实验</th></tr></thead>
      <tbody>
        <tr><td>CPU 100 MHz 在 TT 闭合</td><td>OpenSTA +0.3122/+0.3219 ns；PT +0.385/+0.279 ns，同号</td><td>全芯片 SDF 回放在 100 MHz 出现 X 或时序违例；SS 角 Fmax 不足以满足系统时钟</td><td>全芯片 SDF 后仿；ss_100C_1v60 扫频</td></tr>
        <tr><td>GPU 在 OpenSTA 下闭合</td><td>OpenSTA +0.0459/+0.0623 ns；PT −0.1018/−0.1767 ns</td><td>同一 SPEF 与 SDC 下 PT 仍为负；商业 P&amp;R 的 RC 使其更差</td><td>固定 SPEF/SDC 的工具对齐；商业 P&amp;R 与 STA</td></tr>
        <tr><td>CPU 门级 1.8515×，P3 5.5578×</td><td>1,000 题门级配对；核心级 1.5591×</td><td>基线门级改用同一 1 拍 ROM 接口后，P1/P2 的 1.08× 消失</td><td>接口对齐后重跑基线；并列报告两套口径</td></tr>
        <tr><td>GPU 算子 1.2358×，P3_ok 2.3900×</td><td>1,000 题 RTL/门级，0 失配</td><td>新 P3 输入改变 Q5/Q22 的占比；布局使 750 题微慢扩大</td><td>留出 P3 输入集；等长空操作与布局对照</td></tr>
        <tr><td>4,000/4,000 与 13×4 逐位一致</td><td>固定 1,000 题×4 象限、13 会话×4 模式</td><td>新 seed、新输入或新编译器出现首个失配</td><td>未参与调参的 seed 与输入；编译器变体</td></tr>
              </tbody>
    </table>
      `
};
