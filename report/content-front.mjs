
const pages = [
  {
    cover: true,
    title: "封面",
    html: `
    <div class="left">
      <div class="course"><strong>数字集成电路设计与分析</strong>2026 秋季 · 期末大报告</div>
      <div class="kicker">student-mini-v1 / CPU + GPU</div>
      <h1>两颗芯片，<br><span class="second">一种答案</span></h1>
      <div class="sub">VexRiscv RV32IM 与 Vortex GPU 在 SKY130HD、100 MHz、1.80 V 下的设计、验证、优化与代价</div>
      <div class="ruleline"></div>
      <div class="meta"><b>张宸铭</b> &nbsp;·&nbsp; 20242051 &nbsp;·&nbsp; 人工智能学部<br>项目：student-mini-v1-cpu-gpu<br>GitHub：<a href="https://github.com/ZCM8848/student-mini-v1-cpu-gpu">https://github.com/ZCM8848/student-mini-v1-cpu-gpu</a><br>工艺 / 目标：SKY130HD · 100 MHz · 1.80 V · TT 25 °C<br>报告日期：2026 年 12 月 16 日</div>
      <div class="footerline">
        <div class="tiny-label">设计 · 验证 · 建模 · 优化</div>
      </div>
    </div>
    
`
  },
  {
    part: "前置 · 摘要",
    title: "先把结论放在桌上",
    kicker: "ABSTRACT / 摘要",
    toc: "摘要",
    tocGroup: "前置",
    html: `
    <div class="kicker">ABSTRACT / 摘要</div>
    <h1>摘要</h1>
    <p class="lead" style="margin-top:4mm">本文报告 student-mini-v1 在 SKY130HD 130 nm 工艺、100 MHz 时钟条件下的 CPU 与 GPU 实现、验证和优化结果。两套实现采用不同的指令集、流水线与存储结构，但在同一冻结测试集上分别与 golden 逐位一致，并在 13 段 NanoChat 会话上给出相同的 token 序列。报告同时给出优化前后的周期、面积、功耗、能量和物理签核数据，并说明模型、实验条件与尚未完成的验证。</p>
    <div class="statrow" style="display:grid;grid-template-columns:repeat(4,1fr);gap:3mm;margin:6mm 0 5mm">
      <div class="stat"><div class="tag">CORRECTNESS</div><div class="num">8,000<small> / 8,000</small></div><div class="lab">两个平台、四个执行点、1000 道题，逐位通过；另有 CPU/GPU 各 90 题协议恢复</div></div>
      <div class="stat tealstat"><div class="tag">CPU · 1000 题</div><div class="num">1.8515<small>×</small></div><div class="lab">门级几何平均；P3 正常用例 6.9737×，13 段 NanoChat 端到端 1.2398×</div></div>
      <div class="stat goldstat"><div class="tag">GPU · 1000 题</div><div class="num">1.2358<small>×</small></div><div class="lab">纯软件、零面积增加；P3 正常用例 2.3900×，NanoChat 1.3228×</div></div>
      <div class="stat"><div class="tag">NANOCHAT</div><div class="num">0</div><div class="lab">13 段会话 × 4 个执行点：CPU 52/52、GPU 52/52 逐 token 一致；12 道冻结题全部通过</div></div>
    </div>
    <div class="grid3" style="margin-top:2mm">
      <div class="card accent">
        <div class="eyebrow">01 / 验证范围</div>
        <p style="margin:0">两套平台各完成 1000 道算子题和 13 段 NanoChat 会话的 RTL 与门级执行；原始记录、随机种子与输入校验值均保留，可回查。</p>
      </div>
      <div class="card tealbar">
        <div class="eyebrow" style="color:var(--teal)">02 / 模型与实测</div>
        <p style="margin:0">逻辑努力、Elmore、αCV²f 与周期回归模型和 STA、SPEF、SAIF、门级计数逐项对照；差异及物理来源见第 28–39 页。</p>
      </div>
      <div class="card accent" style="border-top-color:var(--gold)">
        <div class="eyebrow" style="color:var(--gold)">03 / 代价</div>
        <p style="margin:0">CPU 以 +1.17% 实例面积与 +7.8% 同口径功耗换取 1.85×；GPU 面积 +0、功耗 +0.04%，取得 1.24×。收益与代价同在。</p>
      </div>
    </div>
    <hr class="hr">
    <div class="split" style="align-items:start">
      <div>
        <p class="small"><strong>阅读路径。</strong>希望先看结论的读者可从第 5 页概览与第 27 页汇总开始；模型与预测见第 28–39 页，优化、代价与物理实现见第 50–59 页，复现步骤见第 16 页。</p>
        <p class="small">本报告的数据来自 <code>source/</code>、<code>deliverables/</code> 与 <code>visualizations/</code> 中已有的记录和工具链输出，不新增实验；图表与数值均可回写到原始文件。</p>
      </div>
      <div class="note">
        <span class="label">核心结论</span>
        在固定的 100 MHz 频率与相同测试集下，本次性能收益主要来自消除冗余指令、数据转换和存储访问，而不是提高频率或增加流水级数。CPU 与 GPU 的优化路径、代价与适用边界不同，但都受同一套数值合同与 golden 约束。
      </div>
    </div>
    <table class="partmap">
      <tr>
        <td><span>1</span><b>设计与验证</b><em>结构、数值与复现 · 6–16</em></td>
        <td><span>2</span><b>性能分析与优化</b><em>瓶颈、优化与结果 · 17–27</em></td>
        <td><span>3</span><b>模型、预测与证据</b><em>逻辑努力、Elmore、功耗与预测 · 28–39</em></td>
        <td><span>4</span><b>架构理解与迁移</b><em>数值语义、瓶颈与迁移 · 40–49</em></td>
        <td><span>5</span><b>代价、物理实现与应用</b><em>面积、能量、签核与场景 · 50–59</em></td>
        <td><span>6</span><b>限制、结论与附录</b><em>边界、文献与图版 · 60–64</em></td>
      </tr>
    </table>
    <div class="sidenote">文献与数据索引见第 63 页；图版出处见第 50 页与封底图版。除另有说明，时间均为 100 MHz 下的芯片周期换算，功率与能量均注明计算口径。</div>
    
`
  },
  {
    part: "前置 · 目录",
    title: "目录",
    kicker: "CONTENTS / 目录",
    html: `
    <div class="kicker">CONTENTS / 目录</div>
    <h1>目录</h1>
    <p class="deck" style="margin-bottom:1mm">64 页：设计、验证、性能、代价与边界。</p>
    <div class="toc two-col">{{TOC}}</div>
    `
  },
  {
    part: "前置 · 读法",
    title: "别把秒和周期混在一起",
    kicker: "HOW TO READ / 读前约定",
    toc: "单位、口径与术语",
    tocGroup: "前置",
    html: `
    <div class="kicker">HOW TO READ / UNITS &amp; CONVENTIONS</div>
    <h1>单位、口径与术语</h1>
    <p class="lead" style="margin-top:4mm">本报告区分芯片时间与宿主仿真时间、RTL 与门级、Vectorless 与 30-SAIF 等口径。为避免混用不同来源的数字，先给出全文使用的单位、符号和配置编号。</p>
    <div class="grid2" style="margin-top:5mm">
      <div class="card accent">
        <div class="large-label">硬件时间 / Hardware time</div>
        <p class="small" style="margin-top:2mm">在 <strong>100 MHz</strong> 下，1 个周期 = <strong>10 ns</strong>。13 段 NanoChat 的 87,682,353 个周期对应 <strong>876.82 ms</strong>。该数值来自 RTL/门级仿真中的周期计数，表示设计在 100 MHz 下的执行时间。</p>
        <div class="term" style="margin-top:2mm;font-size:6.7pt"><span class="prompt">cycles × 10 ns</span> = hardware time<br>87,682,353 × 10 ns = 876.82 ms</div>
      </div>
      <div class="card tealbar">
        <div class="large-label">仿真墙钟 / Wall clock</div>
        <p class="small" style="margin-top:2mm">同一段 CPU 门级仿真在宿主机的 Verilator 上约需 <strong>390 s</strong>。墙钟衡量的是软件模型在计算机上的运行时间，不是芯片的执行时间；它只用于复现成本与工具性能的讨论。</p>
        <div class="term" style="margin-top:2mm;font-size:6.7pt"><span class="prompt">wall clock</span> = host time<br>chip time ≠ simulator time</div>
      </div>
    </div>
    <div class="grid3" style="margin-top:4mm">
      <div class="card">
        <div class="large-label">功耗 / Power</div>
        <p class="small" style="margin:1.5mm 0 0">单位为 mW。区分 <strong>Vectorless</strong>（无向量、默认翻转率）与 <strong>30-SAIF</strong>（30 段真实门级活动）；两种口径分别报告，不跨口径比较。</p>
      </div>
      <div class="card">
        <div class="large-label">能量 / Energy</div>
        <p class="small" style="margin:1.5mm 0 0">单位为 mJ。1 mJ = 1 mW × 1 s；例如 195.93 mW × 100.54 ms = 19.70 mJ。功率下降并不必然意味着能量下降，仍需结合执行时间。</p>
      </div>
      <div class="card">
        <div class="large-label">面积 / Area</div>
        <p class="small" style="margin:1.5mm 0 0">裸片面积为 23.92 mm²（CPU）与 54.76 mm²（GPU），利用率 38% / 30%。报告区分“裸片面积变化”与“同一裸片内实例面积变化”。</p>
      </div>
    </div>
    <hr class="hr">
    <div class="split">
      <div>
        <h3 style="margin-top:0">术语与配置</h3>
        <div class="rowline"><div class="k">A0–A4</div><div class="v">CPU 的五个优化配置：A0 为基线，A1 只补 m2sPipe 气泡，A2 在 A1 基础上加 dot16 硬件，A3 只改软件，A4 软硬协同。这里的编号只用于标识实验配置。</div></div>
        <div class="rowline"><div class="k">RTL / Gate</div><div class="v">RTL 是可综合的行为级代码；Gate 是布线后的门级网表。两者都可以仿真，Gate 更接近物理实现，但仍不是实测硅片。</div></div>
        <div class="rowline"><div class="k">30-SAIF</div><div class="v">把 30 个真实负载窗口的门级翻转写入 SAIF，再按最终 SPEF 计算功耗。CPU 标定 98.34%，GPU 100.00%。</div></div>
        <div class="rowline"><div class="k">0-mismatch</div><div class="v">门级回放中，每个输出数值/token 都与 RTL 逐位相同；不是仅最终结果或平均值一致。周期数可因网表与布局略有差异，不以周期相等作为 0-mismatch 的判据。</div></div>
      </div>
      <div>
        <p class="takeaway"><strong>硬件时间由周期定义；仿真墙钟只用于衡量复现成本。</strong></p>
        <div class="note rust-line">
          <span class="label">两项约定</span>
          1. 不以功能模拟器、主机墙钟或本机显卡替代芯片性能；<br>
          2. 不在 Vectorless 与 30-SAIF、RTL 与门级基线之间混用数字，除非明确标注为同一口径下的比较。
        </div>
      </div>
    </div>
    
`
  },
  {
    part: "前置 · 总览",
    title: "一页看懂",
    kicker: "THE WHOLE THING / 一页看懂",
    html: `
    <div class="poster">
      <div class="top">
        <div>
          <div class="kicker" style="margin-bottom:2mm">SUMMARY AT A GLANCE</div>
          <div class="big">主要结果</div>
        </div>
        <div style="text-align:right">
          <div class="smallcaps">student-mini-v1 · CPU + GPU</div>
          <div style="font-size:6.5pt;color:#8c8170;margin-top:1.2mm">SKY130HD · 100 MHz · TT 25 °C · 1.80 V</div>
        </div>
      </div>
      <table class="poster-main">
        <tr>
          <td class="pstats">
            <div class="pstack">
              <div class="stat tealstat"><div class="tag">CPU · 1000 题</div><div class="num">1.8515<small>×</small></div><div class="lab">门级几何平均 · 总周期 3.2024×</div></div>
              <div class="stat tealstat"><div class="tag">CPU · NANO 13</div><div class="num">1.2398<small>×</small></div><div class="lab">端到端几何平均 · 1080.2 → 876.8 ms</div></div>
              <div class="stat goldstat"><div class="tag">GPU · 1000 题</div><div class="num">1.2358<small>×</small></div><div class="lab">纯软件 · 总周期 1.4468× · 0 面积增量</div></div>
              <div class="stat goldstat"><div class="tag">GPU · NANO 13</div><div class="num">1.3228<small>×</small></div><div class="lab">端到端几何平均 · 1582.1 → 1204.6 ms</div></div>
              <div class="stat" style="border-top-color:var(--ink)"><div class="tag">BIT-EXACT</div><div class="num">0<small> mismatches</small></div><div class="lab">8,000 道算子题 + 104 次 Nano 会话执行；各版本在 RTL 与门级上逐位一致</div></div>
            </div>
          </td>
          <td class="pclaims">
            <div class="claim"><span class="n">1</span><span class="t"><b>验证。</b>两个平台各 1000 题、四个执行点全部 1000/1000；另有 CPU/GPU 各 90 题协议测试，在 RTL 和门级均通过。</span></div>
            <div class="claim"><span class="n">2</span><span class="t"><b>性能。</b>提升主要集中在 P3：CPU 正常用例 6.9737×，GPU 2.3900×；全 1000 题几何平均分别为 1.8515× 和 1.2358×。逐题分布与微慢用例见第 21–22 页。</span></div>
            <div class="claim"><span class="n">3</span><span class="t"><b>模型。</b>手算关键路径 9.408 ns，STA 门延迟 8.206 ns，相差 14.64%；Elmore 五网平均 +9.46%；αCV²f 只覆盖开关功耗的 32.5%。</span></div>
            <div class="claim"><span class="n">4</span><span class="t"><b>代价。</b>CPU 以 +1.17% 实例面积、同口径 +7.8% 功耗换取 −12.5% 会话能量；GPU 面积 +0、功耗 +0.04%，√5 能量 −22.49%。</span></div>
          </td>
        </tr>
      </table>
      <table class="speedbars">
        <tr><td class="lab">CPU · 1000 题</td><td class="barcell"><div class="bar cpu"><i style="width:100%"></i></div></td><td class="val">1.8515×</td></tr>
        <tr><td class="lab">GPU · 1000 题</td><td class="barcell"><div class="bar"><i style="width:66.75%"></i></div></td><td class="val">1.2358×</td></tr>
        <tr><td class="lab">CPU · Nano 13</td><td class="barcell"><div class="bar cpu"><i style="width:66.97%"></i></div></td><td class="val">1.2398×</td></tr>
        <tr><td class="lab">GPU · Nano 13</td><td class="barcell"><div class="bar"><i style="width:71.46%"></i></div></td><td class="val">1.3228×</td></tr>
      </table>
      <table class="poster-chain">
        <tr>
          <td><b>原始数据</b><span>1000 向量 × 10 seeds；SHA-256 绑定<br>vectors.jsonl / sessions.json</span></td>
          <td><b>四个执行点</b><span>base RTL / Gate / cand RTL / Gate<br>8,000 题，0 mismatch</span></td>
          <td><b>性能口径</b><span>逐题 base ÷ cand，三算子几何平均<br>单题结果同时保留</span></td>
          <td><b>模型对照</b><span>手算 vs STA / Elmore / αCV²f<br>误差、来源与边界</span></td>
          <td><b>代价</b><span>面积、功率、能量、流量、微慢题<br>全部在同一口径下报告</span></td>
        </tr>
      </table>
      <div class="bottom">
        <p><strong>两颗芯片，一种答案。</strong>CPU 在 +1.17% 的实例面积与 +7.8% 同口径功耗下取得 1.85×；其中 dot16 占裸片 0.332%，硬件单改（A2，m2sPipe+dot16）的 RTL P3 正常用例为 1.07×，门级 P3 全 330 题的 5.56×（正常 250 题 6.97×）还需 S1–S7 软件。GPU 在 0 处 RTL 修改下取得 1.24×。两者实现路径不同，但在同一份 golden 上回到同一串 token。</p>
        <p><strong>证据链。</strong>固定输入、四个执行点、逐题保留的结果、同口径的模型对照，以及对代价和限制的明确记录。每个数字后面都有文件路径或校验值可查。</p>
      </div>
    </div>
    
`
  }
];
export default pages;
