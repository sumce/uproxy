# UProxy

UProxy 是面向 OpenWrt 的独立、开源、可自定义代理管理与网络编排平台。它独立于 OpenClash，不依赖其 LuCI 页面、UCI 配置或生命周期。项目采用 MIT 许可证；第三方组件遵循各自的许可证。

> 当前阶段：B1 技术验证（设计与契约基线 v0.1），尚无可安装或运行的 UProxy 产品。文档中的功能、接口和构建目标不是已实现功能。

## 目标

- 多来源订阅：聚合不同订阅格式的节点与规则，保留来源和独立更新能力；同时支持手动节点与规则。
- 自由配置：节点组、规则集、内网设备（IP/MAC）、域名/IP 集与路由策略均可独立编辑。
- 链式代理：手动、自动、故障切换及并行多入口固定出口；并行针对多个独立连接，不承诺合并单条 TCP 流。
- 观测：节点流量、即时速率与历史趋势，主动测试延迟、出口公网 IP、国家/地区，展示采样时间与未知状态。
- 独立 WebUI：遵循 [DESIGN.md](DESIGN.md)，Mihomo 作为独立进程运行，目标支持 IPK 和 APK。
- 下一阶段：可视化画布编排；首发先使用表格/表单完成相同的业务模型。

## 文档

| 文档 | 用途 |
| --- | --- |
| [产品定义](docs/PRODUCT.md) | 范围与验收 |
| [白皮书](docs/WHITEPAPER.md) | 技术策略和设计约束 |
| [架构](docs/ARCHITECTURE.md) | 分层、状态、运行职责 |
| [路线图](docs/ROADMAP.md) | 阶段、依赖和交付门槛 |
| [数据模型](docs/DATA-MODEL.md) | ID、引用、版本与秘密 |
| [订阅](docs/SUBSCRIPTION.md) / [路由](docs/ROUTING.md) | 订阅归一化与代理编排 |
| [遥测](docs/TELEMETRY.md) / [安全](docs/SECURITY.md) | 观测、威胁与防护 |
| [打包](docs/PACKAGING.md) / [测试](docs/TESTING.md) | OpenWrt 构建和验收 |
| [画布编排](docs/ORCHESTRATION.md) | 下一阶段及可复用契约 |
| [架构决策](docs/adr/README.md) | 已选方向与待验证事项 |
| [契约](contracts/README.md) | OpenAPI、事件、JSON Schema、示例 |
| [B1 验证报告](docs/B1-VALIDATION.md) | 版本候选、实际实验和未验证门禁 |

## 开发

本阶段验证 Go 控制面、React + TypeScript + Vite 静态 WebUI、Mihomo 适配与 OpenWrt 构建候选；尚无正式产品业务服务。

```sh
python3 -m pip install -r scripts/requirements.txt
python3 scripts/validate_contracts.py
```

贡献者请先读 [AGENTS.md](AGENTS.md) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

[MIT](LICENSE)（仅 UProxy 原创部分）；第三方组件单独记录于 [THIRD_PARTY.md](THIRD_PARTY.md)。
