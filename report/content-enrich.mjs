// Extra report content for pages with room. Appended by build.mjs.
export default {

  12: `
    <div class="note teal-line" style="margin-top:4.5mm">
      <span class="label">为什么没有为它打补丁</span>
      我们没有把“根号”加入 106 个字符的词表，也没有在运行时查询答案表（<code>runtime_answer_lookup = false</code>）。若为这道题补上词表或查表，它就能“答对”，但也就无法再证明回答来自同一套参数与推理路径。报告保留这个回退输出，用来说明输入、训练域和参数预算共同构成的能力边界。
    </div>
  `,
  13: `
    <div class="grid2" style="margin-top:6mm">
      <div class="card accent">
        <div class="large-label">四个执行点的作用</div>
        <p class="small" style="margin-top:1.5mm">只测试 candidate Gate，会把“数值等价”与“某次布局或时序偏差恰好被掩盖”混在一起。同一串输入在 baseline/candidate × RTL/Gate 四个执行点各运行一次，比较的才是两条轴都被固定之后的 token 序列。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">52 次比较 = 13 会话 × 4 个执行点</div>
        <p class="small" style="margin-top:1.5mm">CPU 与 GPU 各有 13 段会话、每段四个执行点，合计 52 次逐 token 比较；CPU 比较 token，GPU 还比较每一步的 BF16 hidden 与 256 维 logits。两个平台都是 52/52、0 失配。CPU candidate Gate 的 13 段会话合计 87,682,353 cycles（876.82 ms）；GPU optimized Gate 回放 120,530,008 cycles，0 mismatch。</p>
      </div>
    </div>
  `,
  14: `
    <div class="grid2" style="margin-top:5mm">
      <div class="card accent">
        <div class="large-label">同一个数，两种舍入，两个未来</div>
        <p class="small" style="margin-top:1.5mm">取 <strong>1 + 1/256</strong>：它正好落在 BF16 的 1.0 与 1.0078125 正中间。RNE 看保留位的末位，1.0 的尾数是偶数，所以选 1.0；若改成“总往大取”，它会变成 1.0078125，后续运算都会带着这 1/256。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">先舍入，再饱和</div>
        <p class="small" style="margin-top:1.5mm">Q22→INT8 的边界上，顺序会改变结果：先 RNE 再按符号钳到 [−128, 127]，与先把 Q22 夹住再舍入。</p>
      </div>
    </div>
  `,
  17: `
    <div class="note" style="margin-top:5mm">
      <span class="label">分母不同，就不要相加</span>
      CPU 的 27.26%、18.83%、13.44%、8.59%、7.36% 都以 A0 的 1000 题总周期为分母，前五项合计 75.48%；GPU 的 59.4% / 59.8% 是各算子内部的分母，94.9% 又只是 P3 内部的函数占比，而 P3 只占 GPU 总周期的 54.6%。把这些数不能相加，也不能直接横向比较。因此本页在图注和旁注中都标注了分母。
    </div>
  `,
  27: `
    <div class="note rust-line" style="margin-top:5mm">
      <span class="label">两个百分比不可直接比较</span>
      不要把 +7.8% 与 +0.04% 当作 CPU 与 GPU 的功耗对比：它们分别是两个平台从 baseline 到 candidate 的变化，计量对象、功耗基线和工作负载都不同。也不要把 GPU 的 +0.04% 读成零代价：750 道微慢题、DMA +3.47% 都在第 55 页。两个平台的基线、结构与负载不同，这两项变化不能互相替代。
    </div>
  `,
  31: `
    <div style="margin-top:5mm">
      <div class="large-label">CPU · 30-SAIF 的窗口均值与能量</div>
      <table class="tbl-compact">
        <thead><tr><th>算子</th><th class="r">窗口数</th><th class="r">平均功率</th><th class="r">平均能量</th><th>读数</th></tr></thead>
        <tbody>
          <tr><td>P1</td><td class="r">10</td><td class="r">192.9 mW</td><td class="r">23.244 µJ</td><td>Prefill 窗口</td></tr>
          <tr><td>P2</td><td class="r">10</td><td class="r">193.5 mW</td><td class="r">22.945 µJ</td><td>Decode / KV 窗口</td></tr>
          <tr><td>P3（P3-MINI-01，10 seed 窗）</td><td class="r">10</td><td class="r">201.4 mW</td><td class="r">25.179 µJ</td><td>MoE FFN；10 窗均值</td></tr>
        </tbody>
      </table>
      <div class="table-note">每算子 10 个 SAIF 窗口；三行均值与汇总 195.93 mW 一致。P3 行的 25.179 µJ 是 P3-MINI-01 的 10 窗均值；§5.5 的 30.9 µJ 是全 330 题均值，两者不是同一统计总体。平均功率高不等于总能量高；还要看窗口长度与窗口次数。来源：<code>cpu_summary.json</code> power.by_operator。</div>
    </div>
  `,
  34: `
    <div class="grid2" style="margin-top:5mm">
      <div class="card accent">
        <div class="large-label">为什么 5.6× 的偏差值得保留</div>
        <p class="small" style="margin-top:1.5mm">保留原始预测值，是判断预测方法本身是否可信的前提。若事后把 6,300 改成 35,557，表格会显得“准确”，但预测与验证的界限也会消失。这份记录保留的是当时遗漏的成本：libgcc 的 shift-subtract 循环、调用 prologue、寄存器溢出和循环控制。这 29,257 个周期的差正对应这些函数级开销；下一轮预测需要把它们显式建模。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">GPU 侧预测的缺口</div>
        <p class="small" style="margin-top:1.5mm">Q22/Q5 的两项贡献来自事后 9 变体消融（L1/L2），不是动手前写下的预测。它们可以被因果解释，但不能被当作事前预测。这一缺口保留在第 33 页；报告不将事后消融作为事前预测。</p>
      </div>
    </div>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">下一轮的预测方法</span>
      面对“把 64 位除法换成 32 位”这类改动时，下一轮预测将先做三项工作：在函数级统计 <code>__udivdi3</code> 的调用次数、取一条真实样本拆开 prologue/loop/spill、按每个函数实际指令数写预测。这样预测与实测的差可以定位到具体函数。
    </div>
  `,
  35: `
    <div style="margin-top:5mm">
      <div class="large-label">取舍之后：这些方案最后去了哪里</div>
      <table class="tbl-compact">
        <thead><tr><th>方案</th><th>当时卡住的地方</th><th>后来去了哪里</th></tr></thead>
        <tbody>
          <tr><td><strong>A2 · m2sPipe+dot16</strong></td><td>软件仍占约 55% 周期；10 题回退 &gt;5%</td><td>纳入 A4；单独未达标，在软硬协同中作为硬件部分</td></tr>
          <tr><td><strong>A3 · S1–S7</strong></td><td>P3_ok 3.2149×，但有 1 题慢 5.41%</td><td>成为 A4 的前置；暂缓并未被否定</td></tr>
          <tr><td><strong>Phase-1 dot4</strong></td><td>4-MAC 规模偏小；MMIO 与调度开销占 7.6%</td><td>由 16-MAC dot16 取代；该负结果保留在报告中</td></tr>
          <tr><td><strong>signoff_v4（1RW）</strong></td><td>1RW 端口冲突；缺少 <code>dma_bytes</code></td><td>升至 v5 1R1W + bridge；面积 +2.1 mm²，恢复语义与 100 MHz 收敛</td></tr>
          <tr><td><strong>A0 基线</strong></td><td>作为全部加速比的分母</td><td>保留；source/ 冻结基线的 47.5M 周期不能与自建 Gate 直接相减</td></tr>
        </tbody>
      </table>
      <div class="table-note">本表汇总前几轮取舍的后续去向。被淘汰的方案中，有些成为最终配置的一部分，有些则促成了后续实验的设计。</div>
    </div>
  `,
  36: `
    <div style="margin-top:5mm">
      <div class="large-label">GPU · 9 个变体的 P3 完整记录</div>
      <table class="tbl-compact">
        <thead><tr><th>变体</th><th>说明</th><th class="r">P3 330 题</th><th class="r">P3 OK 250 题</th><th class="r">P3_ok geomean</th></tr></thead>
        <tbody>
          <tr><td>A0</td><td>baseline</td><td class="r">95.66M</td><td class="r">93.50M</td><td class="r">1.0000×</td></tr>
          <tr><td>A1</td><td>+S1 Q22</td><td class="r">69.56M</td><td class="r">67.40M</td><td class="r">1.3866×</td></tr>
          <tr><td>A2</td><td>+S2 Q5.11</td><td class="r">41.07M</td><td class="r">38.87M</td><td class="r">2.4020×</td></tr>
          <tr><td>A3</td><td>+S3 SiLU</td><td class="r">41.07M</td><td class="r">38.87M</td><td class="r">2.4020×</td></tr>
          <tr><td>A4</td><td>+S4 dot16</td><td class="r">41.27M</td><td class="r">39.07M</td><td class="r">2.3900×</td></tr>
          <tr><td>L1</td><td>drop Q22</td><td class="r">64.83M</td><td class="r">62.62M</td><td class="r">1.4922×</td></tr>
          <tr><td>L2</td><td>drop Q5.11</td><td class="r">69.77M</td><td class="r">67.61M</td><td class="r">1.3823×</td></tr>
          <tr><td>L3</td><td>drop SiLU</td><td class="r">41.27M</td><td class="r">39.07M</td><td class="r">2.3900×</td></tr>
          <tr><td>L4</td><td>drop dot16</td><td class="r">41.07M</td><td class="r">38.87M</td><td class="r">2.4020×</td></tr>
        </tbody>
      </table>
      <div class="table-note">L1/L2 是 leave-one-out：拿掉一项优化后，相对 A4 的 P3 330 题分别慢 57.09% / 69.06%。S4（dot16）相对 A4 是 −0.48%，即拿掉反而略快；这份负贡献也保留。来源：<code>exp18_gpu_sw_opt.json</code> ablation_p3_330。</div>
    </div>
  `,
  47: `
    <div class="note" style="margin-top:5mm">
      <span class="label">误差数据（可复算）</span>
      逻辑努力：9.4077 vs 8.206 ns，逐级 MAPE 43.74%；Elmore：5 网 +9.46% / −24.13% / +1.99% 均值；功耗：63.77 vs 53.39 mW（+19.44%），若只看总功耗则 −67.45%；GPU PT 1.645 W vs OpenROAD 1.381 W（+19.1%）。<strong>这些差异来自模型假设的边界，不应表述为实验误差。</strong>
    </div>
  `,
  60: `
    <div style="margin-top:5mm">
      <div class="large-label">下一步工作：优先级与验收标准</div>
      <table class="tbl-compact">
        <thead><tr><th>下一步</th><th>它解锁哪个结论</th><th>完成标准</th></tr></thead>
        <tbody>
          <tr><td>① CPU 全芯片 SDF 后仿</td><td>100MHz 时序结论来自 STA 还是 GLS</td><td>全芯片 100MHz SDF 回放无 X、无时序违例；与 STA 的差异可解释</td></tr>
          <tr><td>② CPU SS 角与宏库多角</td><td>“100MHz TT 声明”能否外推到 PVT</td><td>ss_100C_1v60 下得到可用 Fmax；宏库不再只有 TT 100MHz</td></tr>
          <tr><td>③ GPU 商业签核 / 商业 P&amp;R</td><td>OpenSTA +45.9ps 与 PT −102ps 的符号差</td><td>同一约束、同一 SPEF 下工具差异被解释，或给出统一结论</td></tr>
          <tr><td>④ GPU LEC（Conformal / Formality）</td><td>优化前后是否形式等价</td><td>0 unverified compare points；<code>sv2v</code> 层次引用与缺 IP 原源码，未达成有效比对</td></tr>
          <tr><td>⑤ CPU 顶层 GDS 合并</td><td>“全芯片 GDS 已合并”是否成立</td><td>DEF、宏、网表、SPEF 进入单一顶层；DRC/ANT 与结构 LVS 可复核</td></tr>
        </tbody>
      </table>
      <div class="table-note">本表按对 100 MHz 结论的影响排序，把本页的缺口转成可验收的工作。尚未完成的项目仍列在第 60 页。</div>
    </div>
  `,
  61: `
    <h3 style="margin-top:4mm">常见追问</h3>
    <table class="tbl-compact">
      <thead><tr><th>追问</th><th>简短回答</th></tr></thead>
      <tbody>
        <tr><td>为什么主结果是 1.85×，而 P3 子集是 5.56×（正常 250 题 6.97×）？</td><td>5.56×（5.5578×）是门级 P3 全 330 题几何平均，6.97×（6.9737×）是其中 250 道正常题，1.85×（1.8515×）是全部 1000 题几何平均。报告主结果使用全集，不以子集替代全集。</td></tr>
        <tr><td>GPU 不改 RTL，为什么仍有签核争议？</td><td>物理对象未变，沿用 signoff_v3 + inc4；但 OpenSTA 的 +45.9 ps 与 PrimeTime 的 −102 ps 未统一，因此不能声称跨工具签核。两组结果并列报告。</td></tr>
        <tr><td>0.332% 面积的 dot16 是门级 P3（330 题）5.56× 的全部原因吗？</td><td>不是。硬件单改（A2，m2sPipe+dot16）的 P3 正常用例为 1.07×；门级 P3（330 题）5.56×（RTL P3_ok 5.536× / 门级 P3_ok 6.97×）来自 A4 的软硬协同，其中 S1–S7 清除了软浮点与除法。dot16 只覆盖 P3 的 768 次 INT8 MAC，面积份额不等于完整收益。</td></tr>
        <tr><td>11,344 参数的 NanoChat 能说明语言能力吗？</td><td>它用于在固定变量下检验执行路径与数值一致性。13 段会话受 106 字符词表与训练域限制，不能外推开放域语言能力。</td></tr>
      </tbody>
    </table>
    <div class="note teal-line" style="margin-top:4.5mm">
      <span class="label">讲述提示 / DELIVERY</span>
      本稿各环节合计约 300 秒。若超时，可省略环节 5 的逐级 MAPE，把模型细节留到问答；四个执行点的 8,000/8,000 与 GPU 9 变体的 0.00% 面积两处停顿建议保留。
    </div>
  `
};;
