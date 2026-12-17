# 数据与生命周期

契约以 [schemas/domain.schema.json](../contracts/schemas/domain.schema.json) 为机器可读定义；领域语义以本文件和路由文档为准。

- ID：稳定、不透明字符串，由客户端或服务端新建时生成并由服务端校验唯一性；显示名称可重复、可更改；不同资源类型各自命名空间。节点来源为 manual 或 subscription；订阅节点保留 sourceId/sourceKey，避免刷新时 ID 漂移。
- 配置只保存 secretRef（随机标识），明文凭据由独立受限存储提供；不出现在 GET、审计、事件或导出默认路径。输入秘密通过专用写接口；不得允许回读。
- 资源的引用使用 ID；内部核心名称由适配器生成且唯一，从不依赖用户显示名。删除被引用对象要求显式修正规则/链；禁止静默换出站。
- 资源集合在一个 DraftConfig 中；全量替换需 If-Match。正整数 revision 单调递增，activeRevision 可为 null（尚未启用），只指成功发布的不可变快照。
- Subscription 保存 format/sourceRef/intervalSec/enabled，以及独立更新状态。订阅原文不属于可编辑已发布模型，更新结果归一化后合并草稿并产生新 revision。
- Node 用 protocol、host、port、secretRef、protocolOptions（非秘密、适配器白名单）描述，来源和稳定 key；未知字段拒绝/隔离。最终协议细节 B1 验证。
- RuleSet 包含匹配项及来源；Device 描述 IP/MAC 匹配。Policy 采用有序优先级、条件交集和目标引用；Group/Chain 出站，DIRECT/REJECT 显式。
- 操作 Operation 是异步协调与状态记录，不是配置；Sampling/ProbeResult 是观测结果，含时间、数据来源、质量。所有时间 ISO 8601 UTC；JSON 使用整数毫秒、字节、字节/秒，不混用 bit/byte。
- 由服务端检查跨资源 ID 唯一性、引用、环路、重复优先级和 IP/CIDR/MAC 语义；JSON Schema 仅验证结构。公开 API DTO 不能带未知凭据字段。
- 存储迁移版本化：升级前备份、失败可恢复，回退是否支持由迁移说明给出。
