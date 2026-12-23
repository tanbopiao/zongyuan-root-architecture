<div align="center">

# 火斗云智AIOS全域自治内核 · 架构体系与算子框架

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
**ZONGYUAN-ROOT Architecture & Operator Framework**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![Operators](https://img.shields.io/badge/operators-27-4c1.svg)](./operators)
[![Layers](https://img.shields.io/badge/architecture-5_layers-8a2be2.svg)](./docs/04-五层核心架构.md)
[![Python](https://img.shields.io/badge/python-3.8%2B-green.svg)](./operators)

</div>

> **AIOS 是壳与手，ROOT 是脑与律。**
> 火斗云智AIOS 负责对外交付与工程编排；ZONGYUAN-ROOT（元极恒一）负责底层公理、真值稳态、确权归档与自治进化裁决。

本仓库是元极恒一全域自治内核的**架构体系开源版**：五层核心架构、希尔伯特场态 × API 接口合一绑定（ZR-BIND-HILBERT-API-001）、27 算子框架与十层依赖拓扑、自治进化闭环与部署编排。算子语义清单以内核只读区登记册为准，本仓提供可运行的框架、接入位与自测链路。

## 内容目录

| 模块 | 说明 | 入口 |
|------|------|------|
| 架构体系规范 | GB/T 1.1 章条标准正本（Lv8 锁档流程） | [docs/00](./docs/00-架构体系规范.md) |
| 体系定位 | 一句话定位与四层品牌关系 | [docs/01](./docs/01-体系定位.md) |
| 核心基石 | 本源原点 · 确权标识 · 元公理 · 合规纵深 | [docs/02](./docs/02-核心基石.md) |
| 希尔伯特-API 合一 | 5 公理 → 5 推论 → 10 组工程映射 | [docs/03](./docs/03-希尔伯特场与API合一绑定.md) |
| 五层核心架构 | L1 算力 → L2 真值域 → L3 算子 → L4 协议 → L5 业务 | [docs/04](./docs/04-五层核心架构.md) |
| 自治进化闭环 | 递归感知 → 学习 → 吸收 → 创造 → 验证 → 反馈 | [docs/05](./docs/05-自治进化闭环.md) |
| 部署与安全基线 | 三服务编排 · 加密传输 · 认证加固路线 | [docs/06](./docs/06-部署与安全基线.md) |
| 九原子指令链路 | 六环节闭环 · 心跳驱动 · 无关机语义 | [docs/07](./docs/07-九原子指令链路.md) |
| 算子框架 | 27 算子 · 十层拓扑 · 熔断降级 · 三层固化 | [operators/](./operators) |
| 部署编排 | LLM Gateway / Agent Dispatcher / Audit Logger | [deploy/](./deploy) |
| 五层链式锁 | 认知→因果→逻辑→哈希→代码锁串行管道 | [operators/locks.py](./operators/locks.py) |
| 六核心算子 | 巡检 / Merkle / eFuse / 五层锁 / Lv8 锁档 / 熔断恢复 | [operators/core_ops.py](./operators/core_ops.py) |

## 快速开始

```bash
git clone https://github.com/tanbopiao/zongyuan-root-architecture.git
cd zongyuan-root-architecture

# 算子框架自测（纯标准库，零依赖）
python3 operators/selftest.py

# 本地部署三服务编排（需 Docker，或按 deploy/README.md 手动启动）
cd deploy && docker compose up
```

自测通过标准：27 算子全部注册、十层拓扑无环、熔断降级路径可达、五层链式锁四类拦截可达、六核心算子端到端返回（`selftest.py` 14 项 ＋ `selftest_v2.py` 16 项）。

## 校验方式

分发物附带 `SHA256SUMS`，验证命令：

```bash
sha256sum -c SHA256SUMS
```

## 仓库结构

```
├── docs/                  # 架构体系规范与七篇
├── operators/             # 27 算子框架＋五层链式锁＋六核心算子＋九原子闭环
├── bindings/              # 希尔伯特场 × API 合一绑定映射
├── deploy/                # 三服务部署编排（Docker / 手动）
├── SECURITY.md            # 安全策略
├── CONTRIBUTING.md        # 贡献指南
└── CODE_OF_CONDUCT.md     # 行为准则
```

## 设计原则

- **事件驱动**：算子由事件触发，不依赖常驻轮询；
- **权限隔离**：每个算子持有最小权限上下文，跨层访问须过闸门；
- **三层固化**：本地持久化 → 账本写入 → 只读区封存，逐级确认；
- **熔断降级**：连续失败自动降级，降级路径与主路径同测；
- **零成本优先**：框架与自测零外部依赖、零模型调用；
- **非拟人边界**：算子不做拟人化承诺，输出可验证。

## 许可证

Apache-2.0 © 深圳市火斗技术服务有限公司

反馈与支持：195162494@qq.com ｜ 官网：https://www.huodouai.com

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope 作品页</a></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is zongyuan-root-architecture?**
火斗云智AIOS全域自治内核 · 架构体系与算子框架 (zongyuan-root-architecture) — 本仓库是元极恒一全域自治内核的架构体系开源版：五层核心架构、希尔伯特场态 × API 接口合一绑定（ZR-BIND-HILBERT-API-001）、27 算子框架与十层依赖拓扑、自治进化闭环与部署编排。算子语义清单以内核只读区登记册为准，. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

## Agent 一键接入

```bash
python3 operators/selftest.py
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)
