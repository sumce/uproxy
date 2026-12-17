# 契约基线 v0.1（草案）

- [OpenAPI 3.1](openapi.json) 描述 UProxy 管理面（不是 Mihomo 的 API）；按 /api/v1 下的同源 REST 实现。异步任务返回 202+Operation，轮询状态；不得在入队时展示运行成功。
- [数据 JSON Schema](schemas/domain.schema.json) 使用 2020-12 定义，对象拒绝未知字段；语义约束见 [数据模型](../docs/DATA-MODEL.md) 与 [路由](../docs/ROUTING.md)。[事件](EVENTS.md) 与 [事件 Schema](schemas/event.schema.json) 定义 WS envelope。所有 examples 都是虚构测试资料，不可直接部署。
- GET /config/draft 返回 ETag（双引号包裹 revision）；PUT body revision 必须等于 If-Match，对应当前草稿，成功后 revision 加一；新增资源采用客户端或服务端生成的稳定唯一 ID，经服务端校验后原样持久化。更新订阅与手工编辑若有冲突重试或重新预览，不覆盖较新的编辑。
- POST /config/preview 携带 If-Match，返回绑定不可变 revision 的短期 previewId。即使 deployable=false 也返回结构化 issues；POST /deployments 仅允许未过期、可部署、当前 revision 的计划。部署期间单写操作锁；回滚仅允许历史已成功 revision 和相符 expectedActiveRevision。
- 首次 setup 仅可在本地受控环境进行一次；setup/login 检查 Origin、限速，成功后 HttpOnly/SameSite cookie（HTTPS 环境 Secure）与 CSRF token；认证写操作要求 X-CSRF-Token，WebSocket 检查 Origin 和 session。注销使会话失效。不暴露核心 controller。
- /secrets 写入秘密并只回 receipt，不支持 GET；引用中的秘密不可删。节点秘密 payload 由选定协议适配器定义并验证，待 B1 锁定，绝不进入 DraftConfig。认证和 secret 相关请求体禁止记录。删除/重建前必须显式迁移引用。
- /telemetry/history 需 from/to UTC，最大范围和点数由服务端限额，超限 422；/probes 需管理员启用相应探测；未知用 null，质量和时间必填。
- 错误返回安全 Error DTO；400 输入不合法，401 未登录，403 禁止，404 不存在，409 资源/操作冲突，412 ETag 不匹配，422 语义/能力不支持，429 限流，500 安全摘要。用户侧按 code 国际化，operationId 用于排错。不要把原始核心异常或秘密转入 message。
- OpenAPI 与 Schema 共用 DTO，示例清单需覆盖所有公开端点所引用类型；运行 `python3 scripts/validate_contracts.py`。版本是草案，修改时同步文档、类型、示例和反例。B1 需要核心适配原型后确认协议字段与限制，再冻结 v1；任何未实测行为不作兼容承诺。
