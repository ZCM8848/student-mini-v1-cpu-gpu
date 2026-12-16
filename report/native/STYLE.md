# 原生配图风格约定

所有图从数据读起，用代码重画；不得把 `visualizations/figures/` 中的旧 PNG/SVG 当素材、裁片、贴图或直接放大使用。旧图只可用于核对数据。

## 运行环境

- Python: `C:\Users\Casey\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe`
- Matplotlib 在 `report/.figdeps`，运行时用 `sys.path.insert(0, ".../report/.figdeps")`。
- 公共样式：`report/native/plot_style.py`。必须使用 `apply_style()`、`C` 调色板、`style_axes()`、`save()`。
- 中文字体：Microsoft YaHei（样式模块已配置）。不要用 `Noto Sans SC` variable，它在 Matplotlib 里会退化成 Thin。

## 版式

- 最终以 165 mm 宽度放进 A4 报告。字号按这个物理尺寸设计：基础 9 pt，最小 8 pt，面板标签 9 pt。
- 不要把图“整体缩得很小”来塞信息。单图 6.5×3.1–3.8 in；两联 6.5×4.2–5.0 in；四联 6.5×6.0–6.8 in（2×2）或竖向，必要时做成一整页图。
- 不要在图内加总标题 / 图号 / 图注 / 来源 / 大段解释。图注和来源由报告正文承担。
- 面板标题尽量短，只保留必要的轴标签和图例；文字统一到最小 8 pt，不为塞字缩小到 7 pt。
- 单色系：CPU 基线灰、CPU 优化锈红、GPU 基线浅青、GPU 优化深青、强调琥珀。只使用样式模块里的颜色。
- 坐标轴细、网格淡、去上右框；有数值标签时不要打架。
- 必须有真实数据来源；不得编造。若旧图面板过多，可删掉冗余注释、合并重复面板，但主要定量结论要保留，并在 manifest 中说明。

## 输出

- 300 dpi PNG，白底，`bbox_inches="tight"`，文件名 `fig05.png`（报告图号）等。
- 每组的输出目录：`report/assets/figures-native/group-X/`。
- 每组提供 `manifest.json`：
  ```json
  {"figures":[{"report_figure":"5","files":["group-b/fig05.png"],"old_files":["..."],"panels":["..."],"caption":"建议图注定稿","source":"来源说明","data_sources":["..."],"notes":"简化/保留的说明"}]}
  ```
- 可再写 `NOTES.md` 记录数据如何核对。
- 不要修改 `report/` 下的其他文件，尤其不要改 `content-*.mjs`、`styles.css`、`build.mjs`。
