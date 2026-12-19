
const pages = [
  {
    part: "6 · 限制、结论与附录",
    title: "未完成工作与结果边界",
    toc: "6.0 未完成工作与结果边界",
    tocGroup: "6 · 限制、结论与附录",
    html: `
    <div class="kicker">6.0 / LIMITS &amp; DISCLOSURES</div>
    <h1>未完成工作与结果边界</h1>
    <p class="lead" style="margin-top:3.4mm">本节列出会影响结论适用范围的主要未完成项、测量边界与条件限制。它们不表示现有结果失效，但决定了各项结果可以支持到哪一层：哪些可以用于同一仿真条件下的相对比较，哪些仍需要额外的工具或硅片验证。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>限制项</th><th>当前状态</th><th>对结论的影响</th><th>证据</th></tr></thead>
      <tbody>
        <tr><td><strong>晶体管级 LVS</strong></td><td>仅结构 LVS：DEF↔Verilog 实例/宏逐一同名（CPU 67,302/67,302；GPU 426,928/426,928）</td><td>不能声称 GDS 已与原理图晶体管级等价；Netgen/Calibre 未跑</td><td><code>structural_lvs_audit.log</code></td></tr>
        <tr><td><strong>全芯片 SDF 后仿</strong></td><td>已生成 67,301 单元 SDF；只对 p3_dot4 做了 200 向量 <code>$sdf_annotate</code></td><td>100 MHz 全芯片时序结论来自 STA，不是 GLS；时序后仿只覆盖一个子块</td><td><code>exp9</code> / <code>exp26</code></td></tr>
        <tr><td><strong>GPU 工具差异</strong></td><td>OpenSTA +0.0459/+0.0623 ns；PrimeTime TT −0.102/−0.177 ns</td><td>45.9 ps 余量在第二种工具下为负；报告不以单一工具的正数替代</td><td><code>pt_gpu</code> / 图 25</td></tr>
        <tr><td><strong>GPU LEC / Innovus</strong></td><td>Conformal/Formality GPU 受 <code>sv2v</code> 层次引用与缺 IP 原源码所限，未达成有效比对；Innovus/Tempus 缺 genus 阻塞</td><td>没有 GPU 的形式等价与商业 P&amp;R 复核；CPU 的双商业 LEC 是完整的</td><td><code>commercial-crossval</code></td></tr>
        <tr><td><strong>多角签核</strong></td><td>CPU 6 角、GPU 3 角；CPU ss_100C_1v60 下 Fmax≈51.6 MHz；宏库固定 TT</td><td>100 MHz 是 TT 声明，不是全 PVT；SS 角需要降频</td><td><code>exp5</code>、表 7/12</td></tr>
        <tr><td><strong>PT PX SAIF</strong></td><td>PT PX SAIF 因 0% 注解被剔除；PT PX Vectorless 1.645 W 仅作对照</td><td>GPU 的 30-SAIF 结论来自 OpenROAD；跨工具功耗差 +19.1% 未被解释完</td><td><code>pt_gpu_power</code></td></tr>
        <tr><td><strong>基线口径</strong></td><td>CPU 自建 baseline Gate 44.66M 周期；<code>source/</code> 冻结 baseline 约 47.5M（预构建 BIOS）</td><td>所有加速比用同一自建编译流；与 source/ 冻结记录的绝对周期不可直接相减</td><td><code>CPU_FINAL_REPORT §17</code></td></tr>
        <tr><td><strong>代码布局对照</strong></td><td>GPU 750 题微慢、CPU RTL 574 题微慢；未做“等长空操作 ELF”对照</td><td>最多 +2.00% / +3.46%；不能把布局影响完全剥离；0 题 &gt;5%</td><td><code>gpu.json</code> / <code>cpu.json</code></td></tr>
        <tr><td><strong>CPU 顶层 GDS</strong></td><td>有 DEF、SPEF、网表、37 个宏与 KLayout 渲染；未合并单一顶层 GDS</td><td>“全芯片 GDS 已合并”只对 GPU 成立；CPU 是 DEF+宏/GDS 级渲染</td><td><code>CPU_FINAL_REPORT §17</code></td></tr>
        <tr><td><strong>输入变体</strong></td><td>“根号五等于几”（9 token）与“根号5等于几？”（10 token）都跑过，周期不同</td><td>不能把两者的周期直接当同一输入比较；报告中每次注明</td><td>第 13、26 页</td></tr>
        <tr><td><strong>硅片</strong></td><td>全部为 RTL/门级/物理数据库；没有流片、封装、板级</td><td>所有“时间/功耗”均来自模型与仿真，不是实测硅片</td><td>README</td></tr>
      </tbody>
    </table>
    <div class="note" style="margin-top:3mm">
      <span class="label">这些缺口里，哪一条最可能改变结论？</span>
      对 CPU，最可能改变“100 MHz 可用”判断的是 <strong>全芯片 SDF 后仿</strong>与 <strong>SS 角降频</strong>；对 GPU，最可能改变“100 MHz 稳健”判断的是 <strong>PrimeTime 给出的负裕量</strong>。对速度结论而言，这些缺口主要影响绝对可移植性，而不影响同一仿真条件下的相对比较。
    </div>
    <h3 style="margin-top:4mm">来源边界：工作包自带（冻结基线）与本次新改 / 新增清单</h3>
    <table class="tbl-compact" style="margin-top:1.5mm">
      <thead><tr><th>类别</th><th>代表路径</th><th>变更状态与说明</th></tr></thead>
      <tbody>
        <tr><td><strong>工作包自带<br>（只读冻结）</strong></td><td><code>source/student-mini-v1-cpu-gpu/</code>（含 <code>SPEC.json</code>、<code>data/golden/vectors.jsonl</code>、<code>data/nano/sessions.json</code>、算子参考源码、基线 RTL、NanoChat 11,344 参数冻结权重与 <code>verify_release.py</code>）</td><td><strong>未修改</strong>（提交 <code>daac7e2</code> 导入，2026-11-19）；全程作为 golden 与合规基准，目录保持只读权限</td></tr>
        <tr><td><strong>CPU 新改 / 新增<br>（软硬协同）</strong></td><td><code>deliverables/p3-optimize/</code>：<code>synth/p3_dot4.v</code>（16-MAC dot16）、<code>m2sPipe</code> 旁路 RTL、<code>firmware/expert_{algo,circuit,optimized}.c</code>（S1–S7）、<code>signoff_v5_1r1w</code> 签核与 <code>cpu_evidence/</code>、<code>reproduce.sh</code></td><td><strong>本次新增/修改</strong>；保留基线 <code>source/</code> 不变，所有加速比均由同一自建编译流对比得出</td></tr>
        <tr><td><strong>GPU 新改 / 新增<br>（纯软件 + 签核）</strong></td><td><code>deliverables/gpu-p3-optimize/</code>（<code>G_A4_p3_sw_opt</code> 内核、9 组消融、30-SAIF 与 1,000 题回放）；<code>deliverables/gpu-signoff/</code>（OpenRAM 硬宏、<code>signoff_v3+inc4</code>）</td><td><strong>GPU RTL 0 处修改</strong>（2,062/2,062 寄存器阵列全同，复用原签核网表）；仅软件与物理签核流程新增</td></tr>
        <tr><td><strong>商业复核与实验<br>（新跑验证）</strong></td><td><code>deliverables/commercial-crossval/</code>（PT STA、PT PX、Formality、Conformal）；<code>visualizations/experiments/exp1–exp19*.json</code>；<code>reproduce_all.sh</code></td><td><strong>本次新增</strong>；仅用已有脚本与仿真数据汇总，<code>report/</code> 内 24 张原生图由代码从 JSON 重绘</td></tr>
        <tr><td><strong>外部引用 / 未完成</strong></td><td>外部规格书、标准、论文与 PDK 文档共 23 条（见附录 B <code>[1]–[23]</code>）；未完成项见本页上表（晶体管级 LVS、全芯片 SDF 后仿、GPU 商业 LEC、CPU 顶层 GDS 合并、流片实测等）</td><td>外部资料仅作方法与产业边界对照，不替代本设计实测；未完成项逐条标注对结论的影响</td></tr>
      </tbody>
    </table>
    <div class="sidenote">版本锚点：仓库原始快照提交 <code>daac7e2</code>（2026-11-19 23:33 +0800）；<code>source/</code> 全程只读未改动。各交付包内含独立 <code>MANIFEST.sha256</code>，可用根目录 <code>reproduce_all.sh --verify-only</code> 复核。</div>
        
`
  },
  {
    part: "附录",
    title: "五分钟技术摘要",
    toc: "附录 A 五分钟技术摘要",
    tocGroup: "6 · 限制、结论与附录",
    skip: true,
    html: `
    <div class="kicker">APPENDIX A / FIVE-MINUTE SUMMARY</div>
    <h1>五分钟技术摘要</h1>
    <p class="lead" style="margin-top:3.4mm">本附录给出一个约五分钟的报告摘要，按七个讲述环节组织。时间标记用于控制节奏；每个环节中的数字、图表和限制都可在正文对应位置查到。</p>
    <div class="timeline" style="margin-top:4mm">
      <div class="tl-row"><div class="tl-key">0:00–0:35</div><div class="tl-val"><strong>环节 1 · 研究对象。</strong>本工作比较同一套测试数据在两套硬件实现上的结果：SKY130HD、100 MHz、VexRiscv RV32IM CPU 与 Vortex GPU。两条优化路径的代价不同，但在同一 golden 上输出一致。</div></div>
      <div class="tl-row"><div class="tl-key">0:35–1:25</div><div class="tl-val"><strong>环节 2 · 验证。</strong>CPU 与 GPU 各 1000 道题、四个执行点，全部 0 失配；另有各 90 题协议测试。每个用例使用 10 个随机种子，四个执行点都需逐位一致。</div></div>
      <div class="tl-row"><div class="tl-key">1:25–2:20</div><div class="tl-val"><strong>环节 3 · 瓶颈与优化。</strong>CPU 的 P3 占约四分之三周期，软浮点、64 位除法与缩放占主要部分；GPU 的 P1/P2 中 <code>__udivdi3</code> 占近六成。只加硬件约 1.07×，只改软件约 3.21×，软硬协同约 5.54×。</div></div>
      <div class="tl-row"><div class="tl-key">2:20–3:10</div><div class="tl-val"><strong>环节 4 · GPU 纯软件路径。</strong>GPU 不改一行 RTL。Q22 改为 32 位、带溢出保护的实现，Q5.11 缩放外提，P3 正常用例约 2.39×；手动展开 dot16 反而带来 0.48% 的性能损失，这一负结果也保留。</div></div>
      <div class="tl-row"><div class="tl-key">3:10–4:00</div><div class="tl-val"><strong>环节 5 · 模型与实测。</strong>35 级逻辑努力 9.408 ns，STA 门级 8.206 ns，总差 14.64%，逐级 MAPE 43.74%；Elmore 五网平均 +9.46%；αCV²f 只覆盖开关功耗的 32.5%。差异来自模型假设，而非“模型没有意义”。</div></div>
      <div class="tl-row"><div class="tl-key">4:00–4:35</div><div class="tl-val"><strong>环节 6 · 代价。</strong>CPU 以 +1.17% 实例面积和 +7.8% 同口径功耗换取 1.85× 与 −12.5% 会话能量；GPU 零面积增量，功耗 +0.04%，换取 1.24× 与 −23.8% 会话能量。</div></div>
      <div class="tl-row"><div class="tl-key">4:35–5:00</div><div class="tl-val"><strong>环节 7 · 边界。</strong>GPU 的 OpenSTA Setup 余量为 +45.9 ps，PrimeTime 给出 −102 ps；目前只做了结构 LVS，没有全芯片 SDF 后仿。未完成项与下一步见第 60 页。</div></div>
    </div>
    <div class="grid2" style="margin-top:4mm">
      <div class="note">
        <span class="label">一分钟摘要</span>
        同样 1000 道题，CPU 快 1.85×、GPU 快 1.24×；两边 RTL/门级全部 1000/1000，NanoChat 52/52 逐 token 相同。要点是：先确认输入与口径，再定位瓶颈，再比较代价。
      </div>
      <div class="note teal-line">
        <span class="label">表述边界</span>
        不将 GPU 与 CPU 的加速比直接比较；不将“通过”简化为“没有失败”（需列出各项测试）；不把宿主墙钟当作芯片时间；不将零面积增量表述为零代价。
      </div>
    </div>
    <div class="sidenote">数字与出处：第 51、53、54、56、57、60 页；完整数据索引见附录 C。若时间不足，可保留环节 2、3、6、7，省略部分模型细节。</div>
    
`
  },
  {
    part: "附录",
    title: "应用场景：智能家居、工业与汽车电子",
    toc: "附录 A 应用场景：智能家居、工业与汽车电子",
    tocGroup: "6 · 限制、结论与附录",
    html: `
    <div class="kicker">APPENDIX A / APPLICATION SCENARIOS</div>
    <h1>附录 A 应用场景：智能家居、工业与汽车电子</h1>
    <p class="lead" style="margin-top:3.4mm">第 59 页以可穿戴与边缘终端为例，把周期和能量换算为响应时间与电池续航。本附录沿用同一套证据，讨论智能家居、工业控制与汽车电子：先说明当前证据能支持什么，再列出尚未完成的认证与环境试验，最后给出适用性判断。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>场景</th><th>当前证据能够支持</th><th>尚缺的验证</th><th>判断</th></tr></thead>
      <tbody>
        <tr><td><strong>消费电子<br>智能家居</strong></td><td>离线小模型的响应时延、会话能量、固定权重下的逐位一致；500 mAh 电池的模型估算</td><td>睡眠/保持功耗、PMIC、外部存储与 IO、声学前端、整机热设计、软件与安全启动</td><td><strong>有条件</strong><br>可作为辅助计算单元；不宜表述为手机级主 SoC</td></tr>
        <tr><td><strong>工业控制</strong></td><td>100 MHz 确定性仿真、逐位一致、协议恢复；30-SAIF 功耗估算</td><td>工业温度范围、EMC/ESD、看门狗/锁步（若涉及安全）、现场总线、长期可靠性</td><td><strong>有条件</strong><br>适用于非安全监测与本地推理原型</td></tr>
        <tr><td><strong>汽车</strong></td><td>同上功能与能耗数据；bit-exact 对确定性的价值</td><td>ISO 26262 / ASIL 流程、AEC-Q100、锁步与安全岛、热/EMC/振动、传感器栈</td><td><strong>目前不适用</strong><br>仅可作为非安全教学演示</td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">NASA / ECSS 的方法启发</div>
        <p class="small" style="margin-top:1.5mm">NASA SEH 把验证放进需求与生命周期：方法包括 test、analysis、inspection、demonstration，并由评审与验证控制保留证据 [8]。ECSS-E-ST-10-02C 按置信度区分 test、analysis、inspection、review of design，要求验证计划、执行、关闭与独立验证 [9]。对本项目的直接含义是：本报告的“通过”主要属于功能 verification；应用是否适配属于 validation，需要另行定义任务、环境与验收条件。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">汽车基准带来的提醒</div>
        <p class="small" style="margin-top:1.5mm">MLPerf Automotive 把传感器套件、实时约束与安全要求纳入任务定义，其评测范围已超出单一 TOPS 或单一算子延迟 [11]。本设计没有这些系统级输入，也没有环境与功能安全数据；因此不能用 1.85× / 1.24× 推导“可上车”。</p>
      </div>
    </div>
    <div class="grid3" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">01 · 系统集成</div>
        <p class="small" style="margin-top:1.5mm">补齐外部存储与 IO、PMIC、时钟、封装、驱动与软件栈，并在目标板卡上重测时延与能量；目前芯片本身不含这些系统级组件。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">02 · 环境与可靠性</div>
        <p class="small" style="margin-top:1.5mm">工业温度、EMC/ESD、热循环、振动与寿命试验；需要用实测损耗与热模型替代当前的 TT / 25 °C 假设。</p>
      </div>
      <div class="card" style="border-top-color:var(--gold)">
        <div class="large-label">03 · 安全与资格</div>
        <p class="small" style="margin-top:1.5mm">工业功能安全、ISO 26262 / AEC-Q100、ECSS 验证与辐射试验，以及独立评审与问题关闭流程。</p>
      </div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">共同结论</span>
      三个场景的现有证据都停留在功能正确性与确定性执行；它们的差异在于还需要哪类系统、环境与资格证据。智能家居和工业控制可以通过补充系统集成与工业级验证进入下一阶段；汽车电子在缺少功能安全、系统集成与环境试验数据的情况下，不能以本报告的加速比例作为应用承诺。
    </div>
    <div class="sidenote">消费终端的公开页面通常以 AI 功能、电池与充电为主要叙述 [5]–[7]；其峰值规格与本设计的 100 MHz 结果不属于同一比较层级（见第 39 页）。本页所有“不适用”均指没有相应验证证据，不是对硅片潜在能力的断言。</div>
    
`
  },
  {
    part: "附录",
    title: "参考文献与数据索引",
    toc: "附录 B 参考文献与数据索引",
    tocGroup: "6 · 限制、结论与附录",
    html: `
    <div class="kicker">APPENDIX B / REFERENCES &amp; DATA</div>
    <h1>附录 B 参考文献与数据索引</h1>
    <p class="lead" style="margin-top:3.4mm">本附录列出正文引用的外部资料，以及支撑图表与数值的主要数据文件。文献按产业与标准、模型与工具、工艺与天线三组排列；数据表给出工作目录相对路径。</p>
    <h3 style="margin-top:3.5mm">主要数据文件</h3>
    <table class="tbl-verycompact">
      <thead><tr><th>内容</th><th>路径</th></tr></thead>
      <tbody>
        <tr><td>设计 / 数值合同</td><td><code>source/student-mini-v1-cpu-gpu/SPEC.json</code></td></tr>
        <tr><td>测试向量 / 冻结会话</td><td><code>source/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl</code>；<code>source/student-mini-v1-cpu-gpu/data/nano/sessions.json</code></td></tr>
        <tr><td>CPU / GPU 结果汇总</td><td><code>deliverables/p3-optimize/cpu_evidence/results/summary.json</code>；<code>deliverables/gpu-p3-optimize/results/optimized/{rtl,gate}/gpu.json</code></td></tr>
        <tr><td>手算模型与格式迁移</td><td><code>visualizations/experiments/exp17_hand_model_vs_sim.json</code>；<code>exp18_gpu_sw_opt.json</code>；<code>exp19_format_and_migration.json</code></td></tr>
        <tr><td>CPU 报告</td><td><code>deliverables/p3-optimize/cpu_evidence/CPU_FINAL_REPORT.md</code></td></tr>
        <tr><td>GPU 优化 / 签核报告</td><td><code>deliverables/gpu-p3-optimize/OPTIMIZATION_REPORT.md</code>；<code>deliverables/gpu-signoff/SIGNOFF_REPORT.md</code></td></tr>
      </tbody>
    </table>
    <div class="twocol bib threecol" style="margin-top:4mm">
      <div class="refgroup">产业、基准与标准</div>
      <p><span class="rn">[1]</span> Intel, “Intel® Core™ Ultra 7 Processor 258V (12M Cache, up to 4.80 GHz) — Product Specifications,” Intel ARK, accessed Dec. 16, 2026. <span class="url">intel.com/…/specifications.html</span></p>
      <p><span class="rn">[2]</span> NVIDIA, “NVIDIA H100 Tensor Core GPU Datasheet,” 2022, accessed Dec. 16, 2026. <span class="url">resources.nvidia.com/en-us-gpu-resources/h100-datasheet-24306</span></p>
      <p><span class="rn">[3]</span> AMD, “AMD Instinct MI300X Accelerators,” launched Dec. 6, 2023, accessed Dec. 16, 2026. <span class="url">amd.com/en/products/accelerators/instinct/mi300/mi300x.html</span></p>
      <p><span class="rn">[4]</span> TSMC, “TSMC Holds 3nm Volume Production and Capacity Expansion Ceremony,” Dec. 29, 2022; “3nm Technology,” accessed Dec. 16, 2026. <span class="url">tsmc.com/english/dedicatedFoundry/technology/logic/l_3nm</span></p>
      <p><span class="rn">[5]</span> Xiaomi, “Xiaomi Unveils Xiaomi XRING Chips, Xiaomi 15S Pro, Xiaomi Pad 7 Ultra and Multiple AIoT Products in Beijing Launch Event,” May 22, 2025, accessed Dec. 16, 2026. <span class="url">mi.com/global/discover/article?id=4926</span></p>
      <p><span class="rn">[6]</span> Huawei, “HUAWEI Mate 70 Pro” product and specifications pages, 2024, accessed Dec. 16, 2026. <span class="url">consumer.huawei.com/cn/phones/mate70-pro/</span></p>
      <p><span class="rn">[7]</span> Samsung Semiconductor, “Exynos 2500 | Mobile Processor,” accessed Dec. 16, 2026. <span class="url">semiconductor.samsung.com/processor/mobile-processor/exynos-2500/</span></p>
      <p><span class="rn">[8]</span> NASA, “NASA Systems Engineering Handbook,” NASA/SP-2016-6105 Rev 2, 2016. <span class="url">nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf</span></p>
      <p><span class="rn">[9]</span> ECSS, “ECSS-E-ST-10-02C Rev.1 — Space Engineering — Verification,” Feb. 1, 2018. <span class="url">ecss.nl/wp-content/uploads/2018/02/ECSS-E-ST-10-02C-Rev.1(1February2018).pdf</span></p>
      <p><span class="rn">[10]</span> V. J. Reddi et al., “MLPerf Inference Benchmark,” in Proc. ISCA, 2020. <span class="url">doi:10.1109/ISCA45697.2020.00045</span></p>
      <p><span class="rn">[11]</span> R. Shojaei et al., “MLPerf Automotive,” arXiv:2510.27065, 2025. <span class="url">arxiv.org/abs/2510.27065</span></p>
      <div class="refgroup">模型、工具与体系</div>
      <p><span class="rn">[12]</span> S. Williams, A. Waterman, and D. Patterson, “Roofline: An Insightful Visual Performance Model for Multicore Architectures,” Communications of the ACM, vol. 52, no. 4, 2009. <span class="url">doi:10.1145/1498765.1498785</span></p>
      <p><span class="rn">[13]</span> G. M. Amdahl, “Validity of the Single Processor Approach to Achieving Large Scale Computing Capabilities,” in Proc. AFIPS, 1967. <span class="url">doi:10.1145/1465482.1465560</span></p>
      <p><span class="rn">[14]</span> I. Sutherland, B. Sproull, and D. Harris, Logical Effort: Designing Fast CMOS Circuits. Morgan Kaufmann, 1999.</p>
      <p><span class="rn">[15]</span> W. C. Elmore, “The Transient Response of Damped Linear Networks with Particular Regard to Wideband Amplifiers,” Journal of Applied Physics, vol. 19, no. 1, pp. 55–63, 1948. <span class="url">doi:10.1063/1.1697872</span></p>
      <p><span class="rn">[16]</span> A. Ajayi et al., “Toward an Open-Source Digital Flow: First Learnings from the OpenROAD Project,” in Proc. DAC, 2019. <span class="url">doi:10.1145/3316781.3326334</span></p>
      <p><span class="rn">[17]</span> B. Tine, K. P. Yalamarthy, F. Elsabbagh, and H. Kim, “Vortex: Extending the RISC-V ISA for GPGPU and 3D-Graphics,” in Proc. MICRO, 2021. <span class="url">doi:10.1145/3466752.3480128</span></p>
      <p><span class="rn">[18]</span> SpinalHDL, “VexRiscv — README,” accessed Dec. 16, 2026. <span class="url">github.com/SpinalHDL/VexRiscv</span></p>
      <p><span class="rn">[19]</span> D. Kalamkar et al., “A Study of BFLOAT16 for Deep Learning Training,” arXiv:1905.12322, 2019. <span class="url">arxiv.org/abs/1905.12322</span></p>
      <p><span class="rn">[20]</span> B. Jacob et al., “Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference,” in Proc. CVPR, 2018. <span class="url">arxiv.org/abs/1712.05877</span></p>
      <div class="refgroup">工艺与天线</div>
      <p><span class="rn">[21]</span> SkyWater Technology, “SkyWater PDK Documentation — SKY130 Layers Reference, Criteria &amp; Assumptions, Antenna Rules; sky130_fd_sc_hd,” accessed Dec. 16, 2026. <span class="url">skywater-pdk.readthedocs.io/en/main/</span></p>
      <p><span class="rn">[22]</span> T. Watanabe and Y. Yoshida, “Dielectric Breakdown of Gate Insulator Due to Reactive Ion Etching,” Solid State Technology, vol. 27, no. 4, pp. 263–266, Apr. 1984.</p>
      <p><span class="rn">[23]</span> H. Shin, C. C. King, and C. Hu, “Thin Oxide Damage by Plasma Etching and Ashing Processes,” in Proc. 30th Annual Reliability Physics Symposium, 1992, pp. 37–41. <span class="url">doi:10.1109/RELPHY.1992.187618</span></p>
    </div>
    
    
    
`
  },
  {
    part: "结语",
    title: "结语",
    toc: "结语",
    tocGroup: "6 · 限制、结论与附录",
    bare: true,
    closing: true,
    html: `
    <div class="closing-wrap">
      <div class="closing-top">
        <div class="kicker">CONCLUSION / 结语</div>
        <h1>结语</h1>
        <p class="closing-lead">本文以同一份 golden、同一个 100 MHz 时钟和同一套 SKY130HD 流程，比较了 VexRiscv CPU 与 Vortex GPU 两条优化路径。两者都把测试输出与原始版本逐位对齐，并给出了加速、面积、功率和能量的完整代价。</p>
        <p class="closing-lead">CPU 以 1.17% 的实例面积增量和 7.8% 的同口径功耗增加，取得 1000 题 1.85× 与 13 段会话 1.24×；GPU 在 0 RTL 改动、0 面积增量的条件下取得 1.24×。这些数字只在已声明的条件内成立：TT 25 °C、1.80 V、SKY130HD、100 MHz，以及本报告列出的执行点与输入变体。</p>
        <p class="closing-lead">更重要的是一组可复核的方法：固定输入与种子，说明测量口径，用模型提出可被否定的预测，再把误差、代价与未完成项放在同一份报告中。图 28 给出这些结果背后的单元级物理结构；它提醒读者，1.85× 与 1.24× 最终要落在金属、通孔和栅氧化层上。</p>
      </div>
      <figure class="fig closing-figure">
        <img src="assets/figures-new/std-cell-routing-clean.png" alt="标准单元行与多层金属布线" style="width:150mm;margin:0 auto">
        <div class="cap"><span class="n">图 28</span><strong>标准单元行、本地互连与上层金属：共享的 met1 电源轨、met2 垂直分支和 met3 水平干线；空白区的 dummy fill 用于密度均匀化。</strong></div>
        <div class="src">通用机制示意，非 VexRiscv / Vortex 版图提取。GPU 终版签核信号线长：met1 21.3 m、met2 19.3 m、met3 6.5 m、met4 2.7 m、met5 0 m，via 4,225,563 个（SIGNOFF_REPORT.md）。</div>
      </figure>
      <div class="closing-quote">“两颗芯片，一种答案。”</div>
      <div class="closing-meta">
        <div><span>报告</span>2026-12-16</div>
        <div><span>数据</span>source/ · deliverables/ · visualizations/</div>
        <div><span>口径</span>SKY130HD · 100 MHz · TT 25 °C · 1.80 V</div>
        <div><span>文献</span>第 63 页</div>
      </div>
      <div class="closing-foot">— 完 — &nbsp;·&nbsp; 64 / 64</div>
    </div>
    
`
  }
];
export default pages;
