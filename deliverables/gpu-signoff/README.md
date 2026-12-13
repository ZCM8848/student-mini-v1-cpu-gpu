# GPU 基线全芯片物理签核与门级验收（`deliverables/gpu-signoff/`）

本目录保存 **未修改原版架构 `vortex_physical_top`**（与 `source/` 相比 `2,062 / 2,062` 寄存器阵列完全一致，0 处 RTL 功能修改）的 OpenRAM 宏重生成、100 MHz 全芯片物理签核（`signoff_v3 + inc4`）以及门级闭环仿真与功耗证据。

---

## 目录结构

```text
gpu-signoff/
├── README.md                                  # 本文件：目录索引与校验方法
├── SIGNOFF_REPORT.md                          # 100 MHz 全芯片物理签核详细报告
├── build/                                     # 终版物理签核产物（DEF/GDS/SPEF/SDC/Final V/报告）
│   ├── README.md                              # post_signoff_final.odb.gz 解压还原说明
│   ├── SIGNOFF_MANIFEST.sha256                # 20 项 GPU 签核产物 SHA-256 校验清单
│   └── post_signoff_final.odb.gz              # OpenROAD 终版数据库（LFS 压缩归档，470 MB -> 2.54 GiB）
├── openram/staged/                            # 4 种全尺寸 OpenRAM 硬宏（.v/.lef/.lib/.gds，共 37 实例）
├── orfs/                                      # GPU Pin-Compatible ORFS 配置与约束
├── rtl/                                       # v2p 接口对齐顶层封装（0 处前端逻辑修改）
├── rtl_verify/                                # 13 会话 Golden RTL、1,000 题 RTL 与物理顶层联合仿真日志
└── gpu_evidence/                              # GPU 门级 1,000 题、13 会话 Nano 与 30-SAIF 功耗证据
    ├── GPU_EVIDENCE_REPORT.md                 # GPU 门级功能、性能与功耗总报告
    ├── NANO_13_GATE_REPORT.md                 # 13 会话 NanoChat 门级 0 失配验证报告
    ├── EVIDENCE_MANIFEST.sha256               # 32 项门级/功耗证据 SHA-256 清单
    ├── harness/                               # 门级仿真、OpenRAM Read-First 检查与 OpenROAD 功耗脚本
    └── results/summary.json                   # GPU 全量量化指标汇总
```

---

## 核心指标摘要

| 验证维度 | 关键结果 | 证据入口 |
|---|---|---|
| **OpenRAM 硬宏重生成** | `vortex_sp_64x128_w8` (16)、`vortex_sp_32x256_w1` (16)、`vortex_sp_32x1024_w4` (4)、`vortex_dp_80x64_w4` (1)，共 **37 实例**；其中 `vortex_sp_32x1024_w4` 同时被 CPU 物理流程共用 | [`openram/openram_summary.json`](openram/openram_summary.json) |
| **100 MHz 物理签核** | Setup WNS **+0.0459 ns** / Hold WNS **+0.0623 ns** / TNS **0.0** / DRC **0** / Antenna **0** / 0 条 `set_false_path` | [`SIGNOFF_REPORT.md`](SIGNOFF_REPORT.md) |
| **1,000 题算子回归（RTL + 门级）** | RTL **1,000 / 1,000 PASS**（175,122,348 cycles）；门级 **1,000 / 1,000 PASS**（178,531,625 checked cycles，0 失配，0 竞争） | [`gpu_evidence/results/summary.json`](gpu_evidence/results/summary.json) |
| **13 会话 Nano 端到端** | RTL 与门级 **13 / 13 PASS**（比特一致）；`sqrt5` RTL **185.89 ms**，门级 **18,434,861** checked cycles 0 失配 | [`gpu_evidence/NANO_13_GATE_REPORT.md`](gpu_evidence/NANO_13_GATE_REPORT.md) |
| **30-SAIF 实测功耗** | 30 窗平均功耗 **1,304.98 mW**（100.0% 覆盖率）；`sqrt5` 单次会话能耗 **242.59 mJ**；无向量功耗 **1,381.48 mW** | [`gpu_evidence/GPU_EVIDENCE_REPORT.md`](gpu_evidence/GPU_EVIDENCE_REPORT.md) |

---

## 还原与校验步骤

```bash
# 1. 解压被 LFS 压缩归档的 OpenROAD 签核数据库（首次 clone 后执行一次）
gzip -dk deliverables/gpu-signoff/build/post_signoff_final.odb.gz

# 2. 校验 GPU 物理签核 20 项文件
(cd deliverables/gpu-signoff && sha256sum -c build/SIGNOFF_MANIFEST.sha256)

# 3. 校验 GPU 32 项门级与功耗证据
(cd deliverables/gpu-signoff/gpu_evidence && sha256sum -c EVIDENCE_MANIFEST.sha256)
```
