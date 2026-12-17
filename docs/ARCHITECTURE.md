# 系统架构

## 逻辑边界

```mermaid
flowchart TB
  UI[独立 WebUI] --> API[Go 控制 API / 认证]
  API --> Domain[领域资源与草稿]
  Domain --> Store[状态与秘密存储]
  Sub[订阅任务] --> Domain
  Domain --> Compiler[配置编译和校验]
  Compiler --> Deploy[部署事务与回滚]
  Deploy --> Core[Mihomo 独立进程]
  Deploy --> Network[网络接管适配器]
  Core --> Observe[采样 / 探测]
  Network --> Observe
  Observe --> API
  Deploy --> API
```

| 模块 | 责任 |
| --- | --- |
| WebUI | 编辑、列表、详情、预览、状态，不拼接核心 YAML |
| HTTP/API | 同源会话、输入验证、ETag、操作授权、REST 与 WebSocket |
| Domain | 资源、引用、生命周期、修订、领域不变量 |
| Subscription | 独立调度、抓取、格式解析、隔离、差异预览 |
| Compiler | 纯输入到核心配置的确定性转换；拒绝未知/不可支持的能力 |
| CoreAdapter | 能力探测、预检、启动/停止/重载、查询核心 |
| NetAdapter | 发现 nftables/防火墙、DNS/网卡能力；仅管理自己创建的规则，事务恢复 |
| Deploy | 单写操作锁、阶段日志、健康检查、恢复 |
| Observe | 有限采样、计数器增量、出口测试、保留策略 |
| Storage | 资源状态、版本快照、秘密引用、有限时序数据；具体引擎待 ADR-003 |

## 配置生命周期

草稿使用单调递增 revision；编辑请求携带预期 revision (If-Match)。条件失败返回 412，无隐式合并。预检针对不可变草稿快照，返回可部署方案、错误与警告；显式应用前必须仍是同一草稿 revision。应用保存恢复日志，确认管理面可访问、核心健康以及网络状态后才提交 activeRevision。失败恢复旧核心配置和自有网络规则，并返回操作状态；如果恢复失败进入 recovery_required，禁止新应用并告警。重启后读取持久恢复日志，先自检再恢复，不擅自重放请求。

## 目录约定（后续实现）
`backend/`（Go 应用、领域、适配器、存储）、`frontend/`（React/TypeScript/Vite 静态 SPA）、`packaging/openwrt/`（procd、服务与包）、`tests/`（集成与平台测试）。当前 docs、contracts、scripts、CI 与独立 poc/b1 实验，不建立空业务骨架。部署进程权限拆分、实际通信方案由 ADR-004 验证。
