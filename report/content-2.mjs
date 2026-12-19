
const pages = [
  {
    part: "3 · 模型、预测与证据",
    title: "模型不是装饰",
    toc: "3.0 手工模型：作用与边界",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.0 / HAND MODELS</div>
    <h1>手工模型：作用与边界</h1>
    <p class="lead" style="margin-top:3.4mm">在给出加速比之后，本文进一步追问这些数字从何而来。仅以“增加了 dot16”作为回答并不充分；更有价值的做法，是建立一组可以手算、并能用工具核对的结果。本文首先使用的工具是逻辑努力（Logical Effort）。</p>
    <div class="card accent" style="margin-top:5mm;padding:5mm 5.5mm">
      <div class="eyebrow">THE EQUATION</div>
      <div style="font-family:'STSong',serif;font-size:19pt;line-height:1.7;color:#26343a">d<sub>i</sub> = τ · (g<sub>i</sub> · h<sub>i</sub> + p<sub>i</sub>)，&nbsp;&nbsp;h<sub>i</sub> = C<sub>out,i</sub> / C<sub>in,i</sub>，&nbsp;&nbsp;D = Σ d<sub>i</sub></div>
      <p class="small" style="margin:2mm 0 0">τ = 0.01089 ns（SKY130HD TT），反相器本征努力 p<sub>inv</sub> ≈ 2.94。h 是扇出（负载电容 / 输入电容），g 是该逻辑门的逻辑努力，p 是寄生努力。35 级路径逐级相加。</p>
    </div>
    <div class="grid2" style="margin-top:4mm">
      <div class="card">
        <div class="large-label">所选路径</div>
        <p class="small" style="margin-top:1.5mm">起点：<code>_73544_/CLK</code>（<code>dfxtp_4</code> 的时钟到 Q）。终点：<code>data_mem_quad3/wmask0[0]</code>。该路径是 OpenSTA 在 <code>sta_signoff.rpt</code> 中报告的 100 MHz 最差 Setup 路径，未经人为挑选。</p>
      </div>
      <div class="card tint">
        <div class="large-label">关键数值</div>
        <table style="margin:1.5mm 0 0">
          <tbody>
            <tr><td>手算门级总和</td><td class="r"><strong>9.408 ns</strong></td></tr>
            <tr><td>OpenSTA 门延迟</td><td class="r"><strong>8.206 ns</strong></td></tr>
            <tr><td>OpenSTA 线延迟</td><td class="r"><strong>0.800 ns</strong></td></tr>
            <tr><td>数据路径合计（STA）</td><td class="r"><strong>9.006 ns</strong></td></tr>
            <tr><td>手算 vs 门级偏差</td><td class="r"><strong>+14.64%</strong></td></tr>
            <tr><td>逐级误差 MAPE</td><td class="r"><strong>43.74%</strong></td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="note" style="margin-top:4mm">
      <span class="label">总和偏差与逐级偏差</span>
      逻辑努力假设每一级的驱动强度与负载匹配，而真实网表中还存在压摆率、慢输入、扇出较大的 MUX 以及耦合到相邻网络的电容。逐级观察，部分级被高估、部分级被低估，正负抵消后总和才显得接近。因此，总和接近不足以<strong>证明模型准确</strong>，逐级偏差同样需要检查。
    </div>
    <div class="sidenote">公式与参数来源：Sutherland, Sproul &amp; Harris, <em>Logical Effort</em> (1999)；SKY130HD <code>sky130_fd_sc_hd__tt_025C_1v80.lib</code>；路径与数值：<code>deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/sta_signoff.rpt</code> 与 <code>visualizations/experiments/exp17_hand_model_vs_sim.json</code>。手算与 STA 的“门延迟”均不含 wire，导线延迟单独列出；9.408 与 9.006 的口径不同，不能直接比较。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "35 级逻辑努力",
    toc: "3.1 35 级路径的逻辑努力计算",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.1 / 35 STAGES, ONE PATH</div>
    <h1>35 级路径的逻辑努力计算</h1>
    <p class="small" style="margin:1.5mm 0 3mm">下表给出该路径 35 级的完整逐级计算。每一行均取自 SPEF/Liberty 的电容、扇出与 STA 延迟，并非示意数据。合计行的总和与逐级均值可在 <code>exp17_hand_model_vs_sim.json</code> 中复算。</p>
    <table class="tbl-verycompact le-table" style="table-layout:fixed">
      <colgroup><col style="width:4%"><col style="width:17%"><col style="width:12%"><col style="width:16%"><col style="width:6%"><col style="width:6%"><col style="width:6%"><col style="width:8%"><col style="width:8%"><col style="width:7%"><col style="width:10%"></colgroup>
      <thead><tr><th>级</th><th>实例</th><th>单元</th><th class="r">C_in / C_L (pF)</th><th class="r">g</th><th class="r">h</th><th class="r">p</th><th class="r">LE (ns)</th><th class="r">STA 门 (ns)</th><th class="r">STA 线 (ns)</th><th class="r">误差</th></tr></thead>
      <tbody>
<tr><td>1</td><td>_73544_</td><td>dfxtp_4</td><td class="r">0.00155 / 0.014</td><td class="r">1.50</td><td class="r">9.01</td><td class="r">7.35</td><td class="r">0.227</td><td class="r">0.353</td><td class="r">0.000</td><td class="r">-35.65%</td></tr>
<tr><td>2</td><td>place26878</td><td>buf_12</td><td class="r">0.00919 / 0.131</td><td class="r">1.35</td><td class="r">14.26</td><td class="r">5.29</td><td class="r">0.267</td><td class="r">0.162</td><td class="r">0.053</td><td class="r">+64.89%</td></tr>
<tr><td>3</td><td>rebuffer28489</td><td>buf_8</td><td class="r">0.00701 / 0.020</td><td class="r">1.35</td><td class="r">2.85</td><td class="r">5.29</td><td class="r">0.100</td><td class="r">0.137</td><td class="r">0.001</td><td class="r">-27.35%</td></tr>
<tr><td>4</td><td>place26877</td><td>buf_16</td><td class="r">0.01364 / 0.138</td><td class="r">1.35</td><td class="r">10.12</td><td class="r">5.29</td><td class="r">0.206</td><td class="r">0.161</td><td class="r">0.047</td><td class="r">+28.12%</td></tr>
<tr><td>5</td><td>place26864</td><td>buf_16</td><td class="r">0.01364 / 0.125</td><td class="r">1.35</td><td class="r">9.16</td><td class="r">5.29</td><td class="r">0.192</td><td class="r">0.192</td><td class="r">0.038</td><td class="r">+0.14%</td></tr>
<tr><td>6</td><td>place26858</td><td>buf_16</td><td class="r">0.01364 / 0.043</td><td class="r">1.35</td><td class="r">3.15</td><td class="r">5.29</td><td class="r">0.104</td><td class="r">0.147</td><td class="r">0.005</td><td class="r">-29.31%</td></tr>
<tr><td>7</td><td>place26857</td><td>buf_4</td><td class="r">0.00240 / 0.023</td><td class="r">1.35</td><td class="r">9.58</td><td class="r">5.29</td><td class="r">0.198</td><td class="r">0.141</td><td class="r">0.001</td><td class="r">+40.72%</td></tr>
<tr><td>8</td><td>_39374_</td><td>mux4_2</td><td class="r">0.00545 / 0.006</td><td class="r">3.20</td><td class="r">1.10</td><td class="r">17.64</td><td class="r">0.230</td><td class="r">0.507</td><td class="r">0.000</td><td class="r">-54.58%</td></tr>
<tr><td>9</td><td>_39377_</td><td>mux4_2</td><td class="r">0.00179 / 0.019</td><td class="r">3.20</td><td class="r">10.62</td><td class="r">17.64</td><td class="r">0.562</td><td class="r">0.535</td><td class="r">0.002</td><td class="r">+5.03%</td></tr>
<tr><td>10</td><td>_39390_</td><td>mux4_2</td><td class="r">0.00179 / 0.089</td><td class="r">3.20</td><td class="r">49.75</td><td class="r">17.64</td><td class="r">1.925</td><td class="r">0.713</td><td class="r">0.028</td><td class="r">+169.96%</td></tr>
<tr><td>11</td><td>place23075</td><td>buf_12</td><td class="r">0.00919 / 0.044</td><td class="r">1.35</td><td class="r">4.79</td><td class="r">5.29</td><td class="r">0.128</td><td class="r">0.246</td><td class="r">0.008</td><td class="r">-47.98%</td></tr>
<tr><td>12</td><td>_39440_</td><td>mux4_2</td><td class="r">0.00179 / 0.034</td><td class="r">3.20</td><td class="r">19.01</td><td class="r">17.64</td><td class="r">0.854</td><td class="r">0.571</td><td class="r">0.006</td><td class="r">+49.55%</td></tr>
<tr><td>13</td><td>place22882</td><td>buf_12</td><td class="r">0.00919 / 0.043</td><td class="r">1.35</td><td class="r">4.68</td><td class="r">5.29</td><td class="r">0.126</td><td class="r">0.193</td><td class="r">0.009</td><td class="r">-34.53%</td></tr>
<tr><td>14</td><td>_39538_</td><td>mux2_4</td><td class="r">0.00227 / 0.025</td><td class="r">2.20</td><td class="r">11.02</td><td class="r">11.76</td><td class="r">0.392</td><td class="r">0.313</td><td class="r">0.002</td><td class="r">+25.18%</td></tr>
<tr><td>15</td><td>_39539_</td><td>xnor2_4</td><td class="r">0.01593 / 0.007</td><td class="r">3.00</td><td class="r">0.44</td><td class="r">11.76</td><td class="r">0.142</td><td class="r">0.146</td><td class="r">0.000</td><td class="r">-2.52%</td></tr>
<tr><td>16</td><td>_39540_</td><td>nand4_1</td><td class="r">0.00231 / 0.020</td><td class="r">2.00</td><td class="r">8.65</td><td class="r">11.76</td><td class="r">0.316</td><td class="r">0.242</td><td class="r">0.002</td><td class="r">+30.70%</td></tr>
<tr><td>17</td><td>_39541_</td><td>nor4_4</td><td class="r">0.00836 / 0.008</td><td class="r">3.00</td><td class="r">0.96</td><td class="r">11.76</td><td class="r">0.159</td><td class="r">0.314</td><td class="r">0.000</td><td class="r">-49.30%</td></tr>
<tr><td>18</td><td>place22150</td><td>buf_4</td><td class="r">0.00240 / 0.017</td><td class="r">1.35</td><td class="r">7.08</td><td class="r">5.29</td><td class="r">0.162</td><td class="r">0.183</td><td class="r">0.001</td><td class="r">-11.65%</td></tr>
<tr><td>19</td><td>_40723_</td><td>nand3_4</td><td class="r">0.00878 / 0.084</td><td class="r">1.67</td><td class="r">9.57</td><td class="r">8.82</td><td class="r">0.270</td><td class="r">0.223</td><td class="r">0.037</td><td class="r">+21.06%</td></tr>
<tr><td>20</td><td>place22060</td><td>buf_12</td><td class="r">0.00919 / 0.057</td><td class="r">1.35</td><td class="r">6.20</td><td class="r">5.29</td><td class="r">0.149</td><td class="r">0.250</td><td class="r">0.016</td><td class="r">-40.50%</td></tr>
<tr><td>21</td><td>_40949_</td><td>clkinvlp_4</td><td class="r">0.00869 / 0.022</td><td class="r">1.05</td><td class="r">2.53</td><td class="r">3.23</td><td class="r">0.064</td><td class="r">0.112</td><td class="r">0.002</td><td class="r">-42.73%</td></tr>
<tr><td>22</td><td>rebuffer28526</td><td>buf_4</td><td class="r">0.00240 / 0.006</td><td class="r">1.35</td><td class="r">2.50</td><td class="r">5.29</td><td class="r">0.094</td><td class="r">0.117</td><td class="r">0.000</td><td class="r">-19.38%</td></tr>
<tr><td>23</td><td>_41852_</td><td>nand3_1</td><td class="r">0.00235 / 0.021</td><td class="r">1.67</td><td class="r">8.92</td><td class="r">8.82</td><td class="r">0.258</td><td class="r">0.195</td><td class="r">0.003</td><td class="r">+32.35%</td></tr>
<tr><td>24</td><td>place21975</td><td>buf_4</td><td class="r">0.00240 / 0.015</td><td class="r">1.35</td><td class="r">6.25</td><td class="r">5.29</td><td class="r">0.149</td><td class="r">0.250</td><td class="r">0.001</td><td class="r">-40.23%</td></tr>
<tr><td>25</td><td>place21974</td><td>buf_4</td><td class="r">0.00240 / 0.007</td><td class="r">1.35</td><td class="r">2.92</td><td class="r">5.29</td><td class="r">0.100</td><td class="r">0.131</td><td class="r">0.000</td><td class="r">-23.32%</td></tr>
<tr><td>26</td><td>_41853_</td><td>inv_2</td><td class="r">0.00446 / 0.012</td><td class="r">1.00</td><td class="r">2.69</td><td class="r">2.94</td><td class="r">0.061</td><td class="r">0.063</td><td class="r">0.000</td><td class="r">-2.72%</td></tr>
<tr><td>27</td><td>place21935</td><td>buf_12</td><td class="r">0.00919 / 0.271</td><td class="r">1.35</td><td class="r">29.50</td><td class="r">5.29</td><td class="r">0.491</td><td class="r">0.181</td><td class="r">0.246</td><td class="r">+171.30%</td></tr>
<tr><td>28</td><td>_41854_</td><td>nand3_1</td><td class="r">0.00235 / 0.010</td><td class="r">1.67</td><td class="r">4.25</td><td class="r">8.82</td><td class="r">0.173</td><td class="r">0.215</td><td class="r">0.000</td><td class="r">-19.46%</td></tr>
<tr><td>29</td><td>place21865</td><td>buf_12</td><td class="r">0.00919 / 0.177</td><td class="r">1.35</td><td class="r">19.27</td><td class="r">5.29</td><td class="r">0.341</td><td class="r">0.239</td><td class="r">0.064</td><td class="r">+42.55%</td></tr>
<tr><td>30</td><td>_43333_</td><td>o21ai_4</td><td class="r">0.00914 / 0.030</td><td class="r">2.00</td><td class="r">3.28</td><td class="r">8.82</td><td class="r">0.167</td><td class="r">0.291</td><td class="r">0.002</td><td class="r">-42.47%</td></tr>
<tr><td>31</td><td>wire625</td><td>buf_12</td><td class="r">0.00919 / 0.004</td><td class="r">1.35</td><td class="r">0.44</td><td class="r">5.29</td><td class="r">0.064</td><td class="r">0.141</td><td class="r">0.000</td><td class="r">-54.62%</td></tr>
<tr><td>32</td><td>wire624</td><td>clkbuf_2</td><td class="r">0.00218 / 0.010</td><td class="r">1.30</td><td class="r">4.59</td><td class="r">5.29</td><td class="r">0.122</td><td class="r">0.114</td><td class="r">0.000</td><td class="r">+7.45%</td></tr>
<tr><td>33</td><td>wire17608</td><td>buf_12</td><td class="r">0.00919 / 0.215</td><td class="r">1.35</td><td class="r">23.40</td><td class="r">5.29</td><td class="r">0.402</td><td class="r">0.132</td><td class="r">0.226</td><td class="r">+204.15%</td></tr>
<tr><td>34</td><td>wire17607</td><td>clkbuf_1</td><td class="r">0.00210 / 0.003</td><td class="r">1.30</td><td class="r">1.43</td><td class="r">5.29</td><td class="r">0.078</td><td class="r">0.143</td><td class="r">0.000</td><td class="r">-45.58%</td></tr>
<tr><td>35</td><td>wire27517</td><td>clkbuf_1</td><td class="r">0.00210 / 0.011</td><td class="r">1.30</td><td class="r">5.24</td><td class="r">5.29</td><td class="r">0.132</td><td class="r">0.153</td><td class="r">0.000</td><td class="r">-13.87%</td></tr>
        <tr><td>合计</td><td>35 级</td><td>—</td><td class="r">—</td><td class="r">—</td><td class="r">—</td><td class="r">—</td><td class="r"><strong>9.408</strong></td><td class="r"><strong>8.206</strong></td><td class="r"><strong>0.800</strong></td><td class="r"><strong>+14.64%</strong></td></tr>
      </tbody>
    </table>
    <div class="table-note">路径：<code>_73544_/CLK → data_mem_quad3/wmask0[0]</code>。逐级门+线和 9.006 ns（STA arrival 12.266 − launch 3.258 = 9.008 ns；0.002 ns 为三位小数增量舍入）。逐级 MAPE = 43.74%。误差列 = (LE − STA 门) / STA 门。</div>
    <div class="note" style="margin-top:3mm">
      <span class="label">高扇出与慢压摆率处的偏差</span>
      第 10 级 <code>mux4_2</code> 的 h = 49.75，手算 1.925 ns，STA 为 0.713 ns（+170%）；第 27、33 级 <code>buf_12</code> 也有类似偏差：手算将导线负载计入电容，而 STA 将“线延迟”另列一栏。相对地，第 8 级 <code>mux4_2</code> 被高估 55%，原因是模型把 MUX 内部晶体管延迟视为固定的 p，而真实值受输入 slew 影响。逐级 MAPE 43.7% 说明模型未纳入压摆率，问题超出单纯的误差大小。
    </div>
    <div class="sidenote">方法：Logical Effort [14]。来源：<code>deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/sta_signoff.rpt</code>；<code>visualizations/experiments/exp17_hand_model_vs_sim.json → b1_1_logical_effort.stages</code>。g / h / p 由 Liberty 与 SPEF 逐级算出。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "Elmore",
    toc: "3.2 互连延迟的 Elmore 模型",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.2 / ELMORE</div>
    <h1>互连延迟的 Elmore 模型</h1>
    <p class="lead" style="margin-top:3.4mm">逻辑努力将导线近似为电容，但实际导线是带有电阻的分布式网络。Elmore 模型按“每个节点的电容需要经过多少路径电阻才能被驱动”逐段累加，未将整条线等效为 0.5·RC。其公式只比 RC 多一个下标，却能把 5 条关键网的平均误差压到 10% 以内；最大单网误差为 +15.14%，模型也有明确的适用边界。</p>
    <div class="split" style="margin-top:4mm">
      <div>
        <div class="card accent">
          <div class="eyebrow">THE EQUATION</div>
          <div style="font-family:'STSong',serif;font-size:18pt;line-height:1.7;color:#26343a">τ<sub>D</sub> = Σ<sub>k</sub> R<sub>dk</sub> · C<sub>k</sub></div>
          <p class="small" style="margin:2mm 0 0">从驱动端到每个节点 k 的共享路径电阻，乘以该节点电容，再对所有节点求和。树形分支的 τ<sub>D</sub>、50% 阶跃对应的 0.693·τ<sub>D</sub> 与集总 0.5·RC 属于不同精度的近似。5 条网全部来自 CPU v5 的关键网，并非人为挑选。</p>
        </div>
        <div class="note" style="margin-top:4mm">
          <span class="label">0.693τ 系统性偏低约 24% 的原因</span>
          0.693τ 是裸 RC 在 50% 阶跃下的解析解，未计入驱动电阻（driver resistance）、负载输入电容与分支点。Elmore 一阶矩同样不包含更高阶的波形信息；在快压摆率、短路径条件下，STA 的 delay 比 0.693τ 更接近真实到达时间。两者对应不同的建模假设，不能简单判为一方正确、另一方错误。
        </div>
      </div>
      <div class="card tint">
        <div class="large-label">5 条关键网：误差与对照</div>
        <table class="tbl-verycompact" style="margin-top:1.5mm">
          <thead><tr><th>网</th><th class="r">节点/R</th><th class="r">R_tot (Ω)</th><th class="r">C_tot (pF)</th><th class="r">STA (ns)</th><th class="r">τ (ns)</th><th class="r">0.693τ</th><th class="r">0.5RC</th><th class="r">误差 τ / 0.693τ / 0.5RC (%)</th></tr></thead>
          <tbody>
<tr><td>place21935/X -> _41854_/C</td><td class="r">48/47</td><td class="r">1890.0</td><td class="r">0.26951</td><td class="r">0.246</td><td class="r">0.269</td><td class="r">0.187</td><td class="r">0.255</td><td class="r">+9.48 / -24.11 / +3.5</td></tr>
<tr><td>wire17608/X -> wire17607/A</td><td class="r">5/4</td><td class="r">1276.9</td><td class="r">0.21533</td><td class="r">0.226</td><td class="r">0.245</td><td class="r">0.170</td><td class="r">0.137</td><td class="r">+8.35 / -24.90 / -39.2</td></tr>
<tr><td>place21865/X -> _43333_/A1</td><td class="r">18/17</td><td class="r">1104.8</td><td class="r">0.17781</td><td class="r">0.064</td><td class="r">0.074</td><td class="r">0.051</td><td class="r">0.098</td><td class="r">+15.14 / -20.19 / +53.5</td></tr>
<tr><td>place26878/X -> rebuffer28489/A</td><td class="r">28/27</td><td class="r">855.6</td><td class="r">0.12934</td><td class="r">0.053</td><td class="r">0.057</td><td class="r">0.039</td><td class="r">0.055</td><td class="r">+6.64 / -26.08 / +4.4</td></tr>
<tr><td>place22060/X -> _40949_/A</td><td class="r">10/9</td><td class="r">485.7</td><td class="r">0.05778</td><td class="r">0.016</td><td class="r">0.017</td><td class="r">0.012</td><td class="r">0.014</td><td class="r">+7.69 / -25.38 / -12.3</td></tr>
          </tbody>
        </table>
        <div class="table-note">5 网平均误差：τ <strong>+9.46%</strong>；0.693τ <strong>−24.13%</strong>；0.5RC 的波幅从 −39.17% 到 +53.47%（均值 +1.99%），均值看似可用，单网误差却不可接受。SPEF 来源：<code>cpu_soc_pincmp_v5.spef</code>（65,880 nets）。</div>
      </div>
    </div>
    <div class="note teal-line" style="margin-top:4mm">
      <span class="label">Elmore 模型的三点结论</span>
      1. 长线不宜仅用单个 <code>R×C</code> 表示；分支结构不同，延迟也不同；<br>
      2. 均值会掩盖分布：0.5RC 的平均误差仅 +1.99%，最大单网误差却达 +53.47%，原因是分支点位于路径中部；<br>
      3. 与 STA 对照时应选择同一条网，而非同一条路径的总延迟。总延迟中逻辑门偏差会相互抵消，单网则不会。
    </div>
    <div class="sidenote">路径来源：<code>visualizations/experiments/exp17_hand_model_vs_sim.json → b1_2_elmore_wire.nets</code>；SPEF：<code>deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.spef</code>。节点数/R 段为 SPEF 中该网实际数量；方法：Elmore [15]。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "αCV²f",
    toc: "3.3 开关功耗与内部功耗",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.3 / POWER: α C V² f</div>
    <h1>开关功耗与内部功耗</h1>
    <p class="lead" style="margin-top:3.4mm">P = α C V² f 是常用的功耗公式，但它只涵盖外部节点充放电部分。SKY130HD 的 130 nm 标准单元还存在 internal power（短路电流与内部节点电容），这部分不在 αCV²f 中。因此，手算会系统性地低估总功耗。</p>
    <div class="split" style="margin-top:4mm">
      <div>
        <div class="card accent">
          <div class="eyebrow">THE INPUTS</div>
          <p class="small" style="margin:0">V<sub>dd</sub> = 1.8 V，f = 100 MHz。C 除导线电容外，还包括负载引脚电容与时钟树。α 来自 30 个窗口的 SAIF：CPU 数据网 α<sub>data</sub> ≈ 0.02157（全数据网），时钟 α = 1.0；GPU 数据网 α<sub>data</sub> ≈ 0.00207，原因是大部分引脚活动率极低。</p>
          <table style="margin-top:2mm">
            <tbody>
              <tr><td>CPU C<sub>clock,total</sub></td><td class="r">168.73 pF</td></tr>
              <tr><td>CPU C<sub>data,total</sub></td><td class="r">1302.29 pF</td></tr>
              <tr><td>CPU α<sub>data</sub></td><td class="r">0.02157</td></tr>
              <tr><td>CPU 手算 P<sub>clock</sub> + P<sub>data</sub></td><td class="r">54.67 + 9.10 = <strong>63.77 mW</strong></td></tr>
              <tr><td>CPU 30-SAIF 实测 Switching / Total</td><td class="r">53.39 / <strong>195.93 mW</strong></td></tr>
              <tr><td>GPU 手算 P<sub>sw</sub> / OR Switching</td><td class="r">430.23 / 356.65 mW</td></tr>
            </tbody>
          </table>
        </div>
        <div class="note rust-line" style="margin-top:3mm">
          <span class="label">翻转率必须写出来源</span>
          若 α 仅凭经验取 0.1，相关结论便缺乏依据。本文的 α 来自 <strong>30 个真实负载窗口的门级 SAIF</strong>：CPU 覆盖 98.34%，102,793 根网、364,109 个周期、3,979,258,993 次翻转；GPU 覆盖 100%，1,552,112 根引脚中 195,546 根时钟类（2.0/cycle）、1,356,566 根数据类（均值 0.00415/cycle）。<code>30-SAIF</code> 的结果未使用“0.1 默认”。
        </div>
      </div>
      <div>
        <figure class="fig">
          <img src="assets/figures-report/fig10_power_30saif_breakdown.png" alt="CPU 与 GPU 同口径功耗拆解">
          <div class="cap"><span class="n">图 13</span><strong>在 30-SAIF 口径下，CPU 候选的 195.93 mW 中仅 53.39 mW 为 Switching，141.97 mW 为 Cell Internal。αCV²f 只对应这 53.4 mW 的一部分（手算 63.8 mW，偏差 +19.4%），完全未覆盖占 72.5% 的单元内部功耗。</strong></div>
          <div class="src">来源：visualizations/figures/fig10_power_30saif_breakdown.png；数据：<code>gatesim_v5.json</code>；<code>gpu_workload.json</code>；exp17_hand_model_vs_sim.json</div>
        </figure>
        <div class="note" style="margin-top:3mm">
          <span class="label">同一芯片的四种“功耗”口径</span>
          CPU：Vectorless 163.0（baseline）与 188.92（candidate）；30-SAIF 181.70 vs 195.93。GPU：Vectorless 1381.48；30-SAIF 1304.98 vs 1305.52。跨口径比较会得到相反的结论：Vectorless 口径下“GPU 比 CPU 耗电 7 倍”，30-SAIF 口径下“GPU 是 CPU 的 6.7 倍”；两组数字接近，但结论只能在<strong>同口径内</strong>成立。PT PX 的 Vectorless 为 1.645 W，比 OpenROAD Vectorless 高 19.1%，差异源于工具默认的翻转与传播设置。
        </div>
      </div>
    </div>
    <div class="sidenote">OpenROAD 的默认输入活动度是 0.1 tog/cyc（α_pair=0.05, duty=0.5）；30-SAIF 的 CPU 全网实测为 0.10632 tog/cyc，数据网 α≈0.02157。因此，Vectorless 得到的数值并不等同于该 workload 下的数值。来源：<code>gatesim_v5.json</code>、<code>exp17</code>。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "偏差",
    toc: "3.4 模型偏差与误差来源",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.4 / MODEL RESIDUALS</div>
    <h1>模型偏差与误差来源</h1>
    <p class="lead" style="margin-top:3.4mm">仅给出一个误差百分比不足以说明模型的适用范围；还需要交代偏差的大小、来源与数据依据。本文归纳的四类偏差均可对应到具体物理原因；若无法对应，则说明模型尚未被充分理解。</p>
    <figure class="fig" style="margin-top:4mm">
      <img src="assets/figures-report/fig36_hand_models_vs_eda.png" alt="第一性原理手算与 EDA 仿真对照">
      <div class="cap"><span class="n">图 14</span><strong>逻辑努力总和差 +14.64%，但逐级 MAPE 43.7%；Elmore τ 平均 +9.46%，0.693τ 低 24.13%；αCV²f 手算 63.8mW，对比 30-SAIF Switching 53.4mW，却漏掉 72.5% 的 Cell Internal。</strong></div>
      <div class="src">来源：visualizations/figures/fig36_hand_models_vs_eda.png；数据：visualizations/experiments/exp17_hand_model_vs_sim.json</div>
    </figure>
    <div class="grid2" style="margin-top:3.5mm">
      <div class="card accent">
        <div class="large-label">1 · 逻辑努力：固定 τ 与新压摆率</div>
        <p class="small" style="margin-top:1.5mm">总误差 +14.64% 看似可接受，逐级 MAPE 43.74% 更值得关注。第 10 级 MUX 的 h=49.75，手算 1.925 ns，STA 为 0.713 ns（+170%）；模型将导线电容纳入负载，却未描述慢输入压摆率对晶体管延迟的拉长。模型缺少“波形”信息，这是该偏差的主要来源。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">2 · Elmore：分支与耦合</div>
        <p class="small" style="margin-top:1.5mm">Elmore 属于一阶矩模型，对树形分支精确，对网格结构与耦合仅作近似。5 条网平均 +9.46%，但集总 0.5RC 的单网误差从 −39% 到 +53%；分支点距离驱动端越近，0.5RC 偏差越大。高阶层板模型（ECM）与 OpenRCX 的 coupling cap 构成下一层修正。</p>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--gold)">
        <div class="large-label">3 · 功耗：漏算 internal</div>
        <p class="small" style="margin-top:1.5mm">αCV²f 得到的 63.8 mW 仅为 switching 的手算值；在 SKY130HD 130nm 中，internal 占 72.5%（CPU）/ 74.2%（GPU）。因此它预测的只是总功耗的 32.5%，并不覆盖总功耗。</p>
      </div>
      <div class="card" style="border-top:2.2pt solid var(--blue)">
        <div class="large-label">4 · 跨工具：45.9 ps 的边界</div>
        <p class="small" style="margin-top:1.5mm">GPU 的 OpenSTA Setup WNS 为 +0.0459 ns，PrimeTime TT 对同一网表给出 −0.102 ns；Hold 从 +0.0623 ns 变为 −0.177 ns。CPU 的 OpenSTA +0.312 ns 与 PrimeTime +0.385 ns 的差异方向则相反。时序裕量受工具、约束与 RC 注解共同影响，并非单一真值；两种工具的结果均予报告。</p>
      </div>
    </div>
    
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "预测",
    toc: "3.5 设计期预测",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.5 / DESIGN-TIME PREDICTION</div>
    <h1>设计期预测</h1>
    <p class="lead" style="margin-top:3.4mm">设计期预测关注的是动手之前是否写下了算式与预计数值，而非事后能否解释。本文材料中，CPU 侧保留了这样的记录，GPU 侧没有；两部分据实分开陈述，不将事后分析表述为事前预测。</p>
    <div class="split" style="margin-top:4mm">
      <div>
        <div class="card accent">
          <div class="large-label">CPU · 设计期的静态估算</div>
          <p class="small" style="margin-top:1.5mm">来源：<code>deliverables/p3-optimize/analysis/analysis.md</code>（设计期的“可优化点”记录；仓库未保留独立改前 Git 时间戳，这一点由 <code>report_tables.md</code> 表 15 明确披露）。当时的算式是：</p>
          <table style="margin-top:2mm">
            <tbody>
              <tr><td>contract_scale 外提</td><td class="r">48 次 × 3 次浮点比较</td><td class="r">≈ 4,320 cyc</td></tr>
              <tr><td>q5.11 除以 2 的幂改成移位</td><td class="r">32 次 × ~62 cyc</td><td class="r">≈ 1,980 cyc</td></tr>
              <tr><td><strong>预计每次节省</strong></td><td class="r">—</td><td class="r"><strong>≈ 6,300 cyc</strong></td></tr>
              <tr><td>基线 standalone P3</td><td class="r">—</td><td class="r">48,745 cyc</td></tr>
              <tr><td><strong>预计优化后</strong></td><td class="r">—</td><td class="r"><strong>≈ 42,445 cyc</strong></td></tr>
            </tbody>
          </table>
          <p class="small" style="margin-top:2mm">另一个设计期判断：4-MAC 的 <code>dot4</code> 会“缓解剩余 MAC 的开销”，但当时未给出比“缓解”更具体的数值。后来它变成 13,188 → 12,193 cyc 的 −7.54%，再后来才有 16-MAC。</p>
        </div>
        <div class="note" style="margin-top:3mm">
          <span class="label">叠加预测（当时写下的）</span>
          若只加硬件组合（m2sPipe+dot16，A2），P3_ok 按 1.070×；只改软件，按 A3 的 3.215×；两者朴素相乘得到 1.070 × 3.215 = <strong>3.44×</strong>。该预测隐含“两项改动互不影响”的假设。实际 A4 的 P3 正常用例为 5.536×，高于朴素预测。
        </div>
      </div>
      <div>
        <div class="card tint">
          <div class="large-label">GPU · 未留下事前预测</div>
          <p class="small" style="margin-top:1.5mm">GPU 侧只有<strong>基线剖面</strong>（<code>gpu_profiling.json</code>，显示 P1/P2 的 __udivdi3 占 59.4%/59.8%，P3 kernel 占 94.9%），没有动手前记录“预计 P3 周期”的文档。9 个消融变体均为<strong>事后</strong>结果，可说明哪些因素在起作用，但不能作为事前预测。</p>
          <p class="small" style="margin:0">本文不为 GPU 补写事后的事前预测；这一空白如实保留。</p>
        </div>
        <div class="note teal-line" style="margin-top:3mm">
          <span class="label">预测与消融的适用边界</span>
          “先预测、再验证”的方法在本工作中确实存在，只是发生在 CPU 的 P3 上。GPU 一侧由<strong>事后消融</strong>补充，不构成事前预测。两类证据分开呈现，才能区分时间顺序与因果拆解。
        </div>
        <p class="takeaway"><strong>叠加预测的 3.44× 与实测的 5.536× 之间，差额来自硬件与软件之间的交互项。</strong></p>
      </div>
    </div>
    <div class="sidenote">版本时间核实：原始工作包快照于 <code>daac7e2</code>（2026-11-19 23:33 +0800）导入；<code>deliverables/p3-optimize/analysis/analysis.md</code> 在 <code>af87a9e</code>（2026-11-20 14:23 +0800）中与优化实现同批提交，全文标为“可优化点（已实现）”，确无独立改前 Git 提交时间戳。<code>report_tables.md</code> 表 15 亦作相同披露；GPU 侧无设计期预测提交。本报告如实保留该时间边界，不补写事后预测。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "预测 vs 实测",
    toc: "3.6 预测与实测的偏差",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.6 / PREDICTION VS. MEASUREMENT</div>
    <h1>预测与实测的偏差</h1>
    <p class="lead" style="margin-top:3.4mm">设计期预测节省 6,300 个周期，实测节省 35,557 个周期，相差 5.6 倍。这一差距来自对 __udivdi3 实现成本的低估。将预测、实测、差异与原因并列，才能解释偏差的来源。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>项目</th><th class="r">设计期预测</th><th class="r">实测</th><th>差在哪 / 为什么</th></tr></thead>
      <tbody>
        <tr><td>contract_scale + q5.11</td><td class="r">节省 ≈ 6,300 cyc<br>48,745 → ≈ 42,445</td><td class="r">48,745 → 13,188<br>节省 35,557 cyc（−73.0%）</td><td>低估了 libgcc 的 <code>__udivdi3</code> 的 shift-subtract 循环、函数调用 prologue、寄存器溢出与循环展开后的指令体。静态估计只计入“每条约 62 拍”，未计入调用前后的开销。</td></tr>
        <tr><td>4-MAC dot4</td><td class="r">“缓解剩余 MAC”，未给数</td><td class="r">13,188 → 12,193 cyc（−7.54%）</td><td>软件先消除了 55% 的浮点/除法，MAC 才成为可见瓶颈；但 4-MAC 过窄，MMIO 与调度开销将边际收益压至约 7.5%。这也是后来转向 16-MAC 的原因。</td></tr>
        <tr><td>软硬协同（P3 OK 250 题）</td><td class="r">1.070 × 3.215 = 3.44×</td><td class="r">5.536×（A4 vs A0）</td><td>两项改动并不构成独立乘数：A3 清除标量浮点后，MAC 占比从约 8% 上升到 42%，硬件组合的边际收益从 1.070× 放大到 1.722×。这体现了 Amdahl 定律下先释放瓶颈、再加速的次序。</td></tr>
        <tr><td>门级 OLS 周期模型</td><td class="r">80/20 留出：P1 1.96%、P2 3.11%、P3 1.88% MAPE</td><td class="r">R² ≥ 0.9992</td><td>周期 ≈ b₀ + b₁·指令数 + b₂·总线字节数；残差主因是 D-cache 局部缺失与流水线气泡。模型能预测“改多少指令/字节”，无法预测“改哪一行会改变 I-cache 布局”。</td></tr>
        <tr><td>GPU Q22 / Q5</td><td class="r"><strong>没有事前预测</strong></td><td class="r">A1 1.3866×；A2 2.4020× p3_ok</td><td>反向控制显示，从 A4 中拿掉 Q22 或 Q5，P3 330 题周期分别增加 57.09% / 69.06%；这是相对 A4 的留一影响，不是可相加的贡献份额。此处按事后因果解释，不作为事前预计。</td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <div class="note">
        <span class="label">最大偏差项的信息量</span>
        6,300 与 35,557 之间的 5.6 倍差距，对应的是被低估的<strong>实现成本</strong>：GCC 的 64 位除法由一段软件库循环实现，并非单条指令；缩放前的有限性检查也包含 3 次浮点比较、分支与现场保存。原先预计的是替换一条指令，实际替换的是一组函数调用。
      </div>
      <div class="note teal-line">
        <span class="label">未达预期结果的处理</span>
        实验也检验了<strong>未达预期的情形</strong>：4-MAC 仅带来约 7.5% 的改善，未达到硬件可解决全部问题的预期。本文保留这一结果，并将其作为后续 16-MAC 与 2³ 因子实验的动机。
      </div>
    </div>
    <div class="sidenote">CPU P3 standalone 48,745→13,188 来源：<code>analysis.md</code> 与 <code>evidence/</code>；A0–A4 与 2³ 因子见 <code>cpu_ablation.json</code> 与 <code>exp6_factorial_2x3.json</code>。GPU 消融见 <code>gpu_ablation.json</code>。所有 A0–A4 均为逐位一致（0/1000 失配）。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "CPU 的六条路",
    toc: "3.7 CPU 设计空间与取舍",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.7 / CPU TRADEOFFS</div>
    <h1>CPU 设计空间与取舍</h1>
    <p class="lead" style="margin-top:3.4mm">方案比较需要同时给出速度、面积与功耗三方面的结果。CPU 侧共经历六个方案：有的提升有限，有的只增加硬件，有的出现端口冲突，有的通过物理签核但语义存在缺失。下表汇总这些方案的结果。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>方案</th><th>速度（1000 题 / P3）</th><th>面积</th><th>功耗（100 MHz）</th><th>时序 / 结局</th></tr></thead>
      <tbody>
        <tr><td><strong>A0 基线</strong></td><td>Gate 44.66M cyc（1.00×）；Nano 1080.2 ms</td><td>23.92 mm² / 8.915M µm² 实例；37 宏，37.9%</td><td>Vec 163.0 / SAIF 181.7 mW</td><td>Setup +0.065 / Hold +0.325 ns；对照基线</td></tr>
        <tr><td>A2 仅硬件（m2sPipe+dot16）</td><td>全集 1.0459×；P3_ok 1.070×；<strong>10 题慢 &gt;5%</strong></td><td>+79,516 µm²（13,892 门）</td><td>独立 dot16 +1.301 mW（pre-CTS Vec）</td><td><strong>淘汰</strong>：软浮点仍占主导，MMIO 开销抵消短用例收益</td></tr>
        <tr><td>A3 只改软件</td><td>全集 1.3661×；P3_ok 3.2149×；1 题慢 5.41%</td><td>+0 µm² 硬件；仅 ROM 段扩展</td><td>未重综合（估算 ≈ 基线）</td><td><strong>暂缓</strong>：未释放 dot16 收益，且有 1 题越过 5% 线</td></tr>
        <tr><td>Phase-1 dot4（4-MAC）</td><td>64 向量 48,745→12,193 cyc（4.00×）</td><td>12,251 µm²（1,063 单元；含填充 4,982）</td><td>局部布线后 0.575 mW</td><td><strong>被替换</strong>：post-route +0.26 ns，但 4-MAC 规模过窄</td></tr>
        <tr><td>signoff_v4（1RW SRAM）</td><td>同架构；缺少 <code>dma_bytes</code></td><td>6.884M µm²（61,662 单元，29%）</td><td>Vec 152.32 mW（无 1R1W 宏功耗）</td><td><strong>归档</strong>：1RW 端口冲突 + 缺 DMA 计数；v5 取代</td></tr>
        <tr><td><strong>signoff_v5_1r1w（终版）</strong></td><td><strong>Gate 1.8515×；P3 5.558× / P3_ok 6.974×；Nano 1.2398×</strong></td><td><strong>23.92 mm² / 9.019M µm²（38%）；dot16 0.332% 裸片</strong></td><td><strong>Vec 188.92 / 30-SAIF 195.93 mW</strong></td><td><strong>Setup +0.3122 / Hold +0.3219 ns；DRC/ANT 0；16/16 项签核门控通过</strong></td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">A2 的收益受软件限制</div>
        <p class="small" style="margin-top:1.5mm">A2 只启用硬件组合（m2sPipe+dot16）时，P3 正常用例仅 1.070×，且有 10 个短用例变慢超过 5%。<strong>硬件的收益需要软件先行释放</strong>：当软浮点仍占用 55% 周期时，硬件组合的边际贡献受 Amdahl 定律限制，仅为 1.070×；软件清除这部分开销后，硬件组合的边际贡献才达到 1.722×。这一结果说明方案选择需要权衡，单纯叠加硬件并不足够。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">A3 的充分性与局限</div>
        <p class="small" style="margin-top:1.5mm">A3 的 P3_ok 已达 3.21×，但距 A4 的 5.54× 仍有差距，且有 1 题因代码布局越过 5% 线。A3 表明软件优化是必要的，同时硬件仍有增益。该方案保留为 HOLD，并未因偏好纯软件路线而否定硬件。</p>
      </div>
    </div>
    <div class="sidenote">“模型 / 物理”的取舍也体现在表中：v4 到 v5 的面积上升（6.884M → 9.019M µm²）对应 1RW 映射向原生 1R1W + DMA bridge 的替换，面积与语义随之修正。面积增加 2.1 mm²，对应 100MHz 下 0 违例与正确的 <code>dma_bytes</code>。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "GPU 的五条路",
    toc: "3.8 GPU 设计空间与取舍",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.8 / GPU TRADEOFFS</div>
    <h1>GPU 设计空间与取舍</h1>
    <p class="lead" style="margin-top:3.4mm">GPU 的取舍更接近一项工程经济学判断：增加一个 16-MAC 硬件单元，理论上可以继续提升 P3，但会把 54.76 mm²、426,928 单元、仅剩 +45.9 ps 余量的整颗芯片重新带入综合、布局、RC 提取与签核流程。为一个已经处于同一水平的速度承担全芯片重签核风险，需要结合代价判断。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>方案</th><th>速度</th><th>面积</th><th>功耗</th><th>时序 / 代价</th></tr></thead>
      <tbody>
        <tr><td><strong>G_A0 基线</strong></td><td>RTL 175.12M / Gate 178.53M 拍；Nano 1582.07 ms</td><td>54.76 mm²；426,928 单元；30%</td><td>30-SAIF 1305.0 mW；Vec 1381.5 mW</td><td>OpenSTA +0.0459/+0.0623 ns；PT TT −0.102/−0.177 ns</td></tr>
        <tr><td>G_A1（+Q22）</td><td>P3 330 题 69.56M 拍，p3_ok 1.3866×</td><td>+0 µm²（0.00%）</td><td>复用原签核（≈1305 mW）</td><td>零重签核，但 Q5 与循环税还在</td></tr>
        <tr><td>G_A2（+Q22+Q5）</td><td>P3 330 题 41.07M 拍，p3_ok 2.4020×</td><td>+0 µm²（0.00%）</td><td>复用原签核（≈1305 mW）</td><td>零重签核，未含 S4 展开</td></tr>
        <tr><td><strong>G_HW_dot16（落选）</strong></td><td>上限受 <code>WRITEBACK=0</code> 的写分配阻塞；G_A3 后剩余 P3 约 41.07M 拍</td><td><strong>至少</strong> +79,516 µm²（13,892 门）+ VX_cache 改动</td><td><strong>至少</strong> +1.301 mW standalone + 重布线时钟树</td><td>全芯片重签核 54.76 mm²，100MHz 只剩 45.9ps Setup</td></tr>
        <tr><td><strong>G_A4_p3_sw_opt（终版）</strong></td><td><strong>1.2358× 1000 题；p3_ok 2.3900×；Nano 1.3228×；sqrt5 144.02 ms</strong></td><td><strong>+0.00%；0 重签核；复用 54.76 mm²</strong></td><td><strong>30-SAIF 1305.52 mW；Nano 1572.59 mJ（−23.83%）</strong></td><td><strong>沿用 OpenSTA +0.0459/+0.0623 ns 与 DRC/ANT=0；风险最小</strong></td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">硬件方案落选的原因</div>
        <p class="small" style="margin-top:1.5mm">用 16-MAC MMIO 替换 P3 剩余的 MAC 计算，思路本身自然。但 Vortex 的 DCache 采用 write-back=0，仍会对 MMIO 地址执行 write-allocate，需要修改 <code>VX_cache.sv</code>；一旦改动 RTL，所有 SPEF/SDF 都需要重做。原设计 Setup WNS 仅 45.9 ps，PrimeTime 已报 −102 ps，该路线收益不确定，风险却可以确定。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">纯软件路线的完整性</div>
        <p class="small" style="margin-top:1.5mm">软件改动首先修复了一个真实的数值缺陷（Q22 的 32 位移位溢出），随后在反向控制中，拿掉 Q5.11 外提会使 P3 相对 A4 慢 69.06%（留一影响，不与 Q22 相加）。9 个变体全部达到 330/330 位精确，最终 1000 题与 13 段 Nano 的 RTL/Gate 也保持 0 失配。该路线完整且有效，并非降级方案。</p>
      </div>
    </div>
    <div class="sidenote">G_HW_dot16 的面积/功耗是 standalone <code>p3_dot4</code> 的下界，未包括 <code>VX_cache</code> 改动、MMIO 译码与时钟树重布；这些数值用于说明代价下限只会更高，不能作为精确预算。GPU 未对硬件方案进行全芯片实测，因为该方案在评估阶段即被淘汰；这一情况如实保留。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "时序方程",
    toc: "3.9 时序预算方程",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.9 / TIMING EQUATIONS</div>
    <h1>时序预算方程</h1>
    <p class="lead" style="margin-top:3.4mm">10 ns 的时钟周期是否足够，需要由时序方程给出答案：建立时间应满足 arrival ≤ required，保持时间应满足 arrival ≥ required。将 launch/capture 时钟树、数据路径与 library constraint 一并代入后，剩余部分即为裕量。以下数值均来自 <code>sta_signoff.rpt</code>。</p>
    <div class="split" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">Setup：data must arrive before capture</div>
        <div class="receipt" style="border-style:solid;font-size:7pt">
          <div class="rrow"><span>时钟周期 T_clk</span><span>10.000 ns</span></div>
          <div class="rrow"><span>Launch clock（FF 时钟到 Q）</span><span>3.258 ns</span></div>
          <div class="rrow"><span>数据路径（门 + 线）</span><span>9.008 ns</span></div>
          <div class="rrow"><span>Arrival</span><span><strong>3.258 + 9.008 = 12.266 ns</strong></span></div>
          <div class="rrow"><span>Capture clock（T + 2.681）</span><span>12.681 ns</span></div>
          <div class="rrow"><span>Library constraint（setup）</span><span>−0.103 ns</span></div>
          <div class="rrow"><span>Required</span><span><strong>12.681 − 0.103 = 12.578 ns</strong></span></div>
          <div class="rrow total"><span>Slack = Required − Arrival</span><span>+0.312 ns（MET）</span></div>
        </div>
        <p class="small" style="margin-top:2mm">arrival 12.266 ns 大于 10 ns，并不代表违例：launch 时钟本身在 3.258 ns 才到达 FF。约束比较的对象是 arrival 与 required，而非 T_clk 本身。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">Hold：data must not arrive too early</div>
        <div class="receipt" style="border-style:solid;font-size:7pt">
          <div class="rrow"><span>Launch clock</span><span>3.165 ns</span></div>
          <div class="rrow"><span>数据路径</span><span>0.312 ns</span></div>
          <div class="rrow"><span>Arrival</span><span><strong>3.165 + 0.312 = 3.477 ns</strong></span></div>
          <div class="rrow"><span>Capture clock（3.165 + 0.096）</span><span>3.261 ns</span></div>
          <div class="rrow"><span>Library constraint（hold）</span><span>−0.105 ns</span></div>
          <div class="rrow"><span>Required</span><span><strong>3.261 − 0.105 = 3.155 ns</strong></span></div>
          <div class="rrow total"><span>Slack = Arrival − Required</span><span>+0.322 ns（MET）</span></div>
        </div>
        <p class="small" style="margin-top:2mm">Hold 路径较短，launch 与 capture 几乎同时到达，因此任何时钟偏斜或 short-path 都会消耗裕量。+0.322 ns 为线载后的结果，并非估计值。</p>
      </div>
    </div>
    <div class="note" style="margin-top:4mm">
      <span class="label">GPU 的两套时序，必须并列</span>
      同一张 <code>vortex_physical_top</code> 网表，OpenSTA 给出的 Setup/Hold WNS 为 <strong>+0.0459 / +0.0623 ns</strong>（TNS 0），PrimeTime TT 给出 <strong>−0.102 / −0.177 ns</strong>（TNS −0.12 / −0.26）。两组结果并列保留；两种工具对同一网表的 RC 注解与投影不同，这 148 ps 的 Setup 差异即“45.9 ps 余量”的实际风险。GPU 设计未重新签核，本报告不主张其满足“可用 100MHz”之外的更强结论。
    </div>
    <div class="sidenote">CPU 的 Setup/Hold 是 OpenSTA Post-RCX 结果；同步由 Synopsys PrimeTime 复核为 +0.385/+0.279 ns（TNS 0）。CPU 的 PVT 扫描显示 TT/FF 角可达 100MHz，ss_100C_1v60 下 Fmax ≈ 51.6 MHz（宏库仍为 TT）；这属于签核角边界，需要明确说明。来源：<code>sta_signoff.rpt</code>、<code>PT_STA_REPORT.md</code>、<code>report_tables.md</code>。</div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "条件与正确性",
    toc: "3.10 测量条件与正确性",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.10 / CONDITIONS &amp; CORRECTNESS</div>
    <h1>测量条件与正确性</h1>
    <p class="lead" style="margin-top:3.4mm">“+0.312 ns”若缺少电压、温度、工艺角、时钟与翻转率等条件，其含义便不完整；“1000/1000 通过”若不说明标准答案来源与逐位比对方式，同样不足以作为结论。本节补充这两方面的信息。</p>
    <div class="split" style="margin-top:4mm">
      <div>
        <h3 style="margin-top:0">测试条件</h3>
        <table class="tbl-compact">
          <thead><tr><th>项目</th><th>条件</th></tr></thead>
          <tbody>
            <tr><td>电压 V<sub>dd</sub></td><td><strong>1.80 V</strong>（TT 签核）；PVT 扫描覆盖 1.60–1.95 V</td></tr>
            <tr><td>温度</td><td><strong>25 °C</strong>（TT）；PVT 覆盖 −40–100 °C</td></tr>
            <tr><td>工艺角</td><td>SKY130HD <code>tt_025C_1v80</code>；CPU 6 角扫描、GPU 3 角扫描</td></tr>
            <tr><td>时钟</td><td><strong>100 MHz / 10.0 ns</strong>；0 条 <code>set_false_path</code></td></tr>
            <tr><td>翻转率</td><td>CPU 30-SAIF 数据网 α≈0.02157；GPU ≈0.00207；Vectorless 默认 0.1 tog/cyc</td></tr>
            <tr><td>功耗口径</td><td>30-SAIF 覆盖：CPU 98.34%、GPU 100.00%；SPEF 为 Post-RCX</td></tr>
            <tr><td>说明</td><td>CPU 与 GPU 条件相同，只写一次；不同口径的数字不交叉比较</td></tr>
          </tbody>
        </table>
        <div class="note" style="margin-top:3mm">
          <span class="label">多工艺角检查</span>
          CPU 在 TT/FF 下通过 100 MHz；在 ss_100C_1v60 标准单元慢角下 Fmax 降至约 51.6 MHz，但宏库仅有 TT，因此该值是“部分角”的悲观结果。GPU 在 PrimeTime SS（100°C/1.60V）下的 Setup 为 −9.61 ns，约 51 MHz。签核声明限定为 <strong>TT 25°C/1.8V/100MHz</strong>，不覆盖所有工艺角。
        </div>
      </div>
      <div>
        <h3 style="margin-top:0">正确性论证</h3>
        <div class="card accent">
          <div class="large-label">标准答案的来源</div>
          <p class="small" style="margin-top:1.5mm"><strong>算子</strong>：<code>source/.../data/golden/vectors.jsonl</code>（SHA <code>b96fc48d…</code>），100 个模板 × 10 个 seed。每个用例的期望输出与状态均记录在该文件中，由外部给定，并非由本项目的模型生成。<br><strong>会话</strong>：<code>data/nano/sessions.json</code>（SHA <code>0a815042…</code>）的 12 道冻结题；外加“根号5等于几？”的<strong>同一串输入</strong>在 CPU/GPU 上的输出必须一致。</p>
        </div>
        <div class="card tealbar" style="margin-top:3mm">
          <div class="large-label">逐位比对方式</div>
          <p class="small" style="margin-top:1.5mm">对每个 seed，比较：<br>1. 输出数据的 <strong>BF16 位模式</strong>，而非数值近似；<br>2. 返回 <strong>status</strong>（OK / 校验异常 / BUS_ERROR）；<br>3. 每个用例的 10 个 seed 在测过的每一处都通过，这个用例才算通过；<br>4. 对 Nano 会话，比较每个 token 的 id、每一步的 BF16 hidden 与 256 维 logits。</p>
          <p class="small" style="margin:0">任何一项不同即记一次失配；比对不设容差，也不接受近似相等。</p>
        </div>
        <div class="note" style="margin-top:3mm">
          <span class="label">“通过”的构成</span>
          770 条 OK、200 条预期校验异常、30 条 BUS_ERROR；CPU 与 GPU 在四个象限上各 1000/1000。CPU 的 30 条 BUS_ERROR 由真实 DMA 触发 status=5、dma_bytes=16；GPU 的 30 条由总线故障注入的 sticky fault 推导。未将“不支持”计入“通过”。
        </div>
      </div>
    </div>
    `
  },
  {
    part: "3 · 模型、预测与证据",
    title: "产业参照",
    toc: "3.11 产业参照：性能主张如何被验证",
    tocGroup: "3 · 模型、预测与证据",
    html: `
    <div class="kicker">3.11 / INDUSTRY &amp; STANDARDS</div>
    <h1>产业参照：性能主张如何被验证</h1>
    <p class="lead" style="margin-top:3.4mm">本节比较四类公开材料如何陈述性能与证据：芯片规格书、消费终端页面、体系工程标准，以及学术模型与基准。这些材料面向不同产品类别，不能用本报告的 1.85× / 1.24× 与之排序；其中可借鉴的是对条件、基线、方法与限制的交代方式。</p>
    <table class="tbl-compact" style="margin-top:4mm">
      <thead><tr><th>来源类型</th><th>代表材料</th><th>常见的报告内容</th><th>需要额外限定的部分</th></tr></thead>
      <tbody>
        <tr><td><strong>芯片规格书</strong></td><td>Intel Core Ultra 7 258V [1]；NVIDIA H100 [2]；AMD MI300X [3]；TSMC N3 [4]</td><td>峰值算力、带宽、TDP、工艺节点与代际比较；通常标注 “up to”、稀疏/稠密与配置。</td><td>具体负载、批大小、持续功耗、测量流程；不同产品类别不能直接排序。</td></tr>
        <tr><td><strong>消费终端页面</strong></td><td>Xiaomi XRING O1 [5]；Huawei Mate 70 Pro [6]；Samsung Exynos 2500 [7]</td><td>工艺、NPU 峰值 TOPS（部分）、AI 功能、电池与充电。</td><td>AI 负载、持续功耗与测试口径较少公开；峰值 TOPS 不能当作某一任务的时延。</td></tr>
        <tr><td><strong>体系工程标准</strong></td><td>NASA Systems Engineering Handbook [8]；ECSS-E-ST-10-02C [9]</td><td>需求到验证方法的映射、独立验证、验证控制与未符合项；区分 verification 与 validation。</td><td>不提供芯片 PPA；面向任务保证，不构成本设计的认证。</td></tr>
        <tr><td><strong>学术模型与基准</strong></td><td>Roofline [12]；Amdahl [13]；MLPerf Inference [10]</td><td>显式假设、性能上界、规则、基线、不确定性与失败模式。</td><td>模型不是实测；基准分数随规则、版本与停机条件变化。</td></tr>
      </tbody>
    </table>
    <div class="note" style="margin-top:3.5mm">
      <span class="label">具体例子</span>
      Intel 页面给出 47 NPU TOPS 与 17 W base [1]；NVIDIA H100 SXM 给出 3,958 TFLOPS FP8（稀疏）与最高 700 W [2]；AMD MI300X 给出 5.3 TB/s 与 750 W [3]；TSMC N3 宣称最高 1.6× 逻辑密度与同速 30–35% 功耗下降 [4]。消费侧的 XRING O1 给出 44 NPU TOPS [5]，Exynos 2500 给出 59 TOPS [7]；Huawei Mate 70 Pro 页面以 AI 功能、5500 mAh 与 100 W 有线 / 80 W 无线为主，在所检索的官方内容中未给出 NPU TOPS 或工艺 [6]。这些都是峰值或条件化数据，不能直接转换成某一负载下的持续性能。
    </div>
    <div class="grid2" style="margin-top:4mm">
      <div class="card accent">
        <div class="large-label">体系工程标准的约束</div>
        <p class="small" style="margin-top:1.5mm">NASA SEH 将验证置于需求与生命周期之下，方法包括 test、analysis、inspection、demonstration，并以评审和验证控制保留证据 [8]。ECSS-E-ST-10-02C 按置信度区分 test、analysis、inspection、review of design，要求验证计划、执行、关闭与独立验证 [9]。这些标准并非本芯片的认证，但提供了组织证据的框架：每项主张都要说明方法、条件、证据与未完成项。</p>
      </div>
      <div class="card tealbar">
        <div class="large-label">本报告采用的规则</div>
        <p class="small" style="margin-top:1.5mm">1. 性能数字须带基线、频率、工艺、电压、温度与执行点；2. RTL/门级结果与后布线分析分开描述，不称为硅片实测；3. 应用场景属于 validation 讨论，与功能 verification 分开；4. 未完成的晶体管级 LVS、全芯片 SDF 与商业工具差异列在第 60 页。</p>
      </div>
    </div>
    <div class="note teal-line" style="margin-top:4mm">
      <span class="label">本报告的证据层级</span>
      已达：模型与手工预测、RTL/门级仿真、后布线 STA/SPEF/SAIF、DRC/ANT 与结构 LVS。未达：晶体管级 LVS、全芯片 SDF 后仿、GPU 形式等价、跨商业工具的一致性与硅片测量。因此，本报告的比较限定在同一仿真条件下，不能据此声称全 PVT、车规或其他任务级资格。
    </div>
    <div class="sidenote">文献条目见第 63 页。表中外部数字只用于说明“主张如何被限定”，不构成与 100 MHz SoC 的同类比较；NASA/ECSS 是方法参照，不是本工作的认证依据。</div>
    
`
  }
];
export default pages;
