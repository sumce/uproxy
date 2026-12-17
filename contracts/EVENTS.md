# 事件接口 v1（草案）

GET /api/v1/events 升级 WebSocket，同源认证 cookie，检查 Origin；不使用 query 传 token。客户端可提供上次 streamId 和 after 序列号（两者同时传递）。服务器仅推送、客户端操作仍通过 REST；不把敏感配置或秘密放事件。

Envelope 见 schemas/event.schema.json。version=1，streamId 是单个事件会话/epoch，sequence 为该 stream 内严格递增整数，occurredAt 为 UTC。type 决定 data schema；事件不保证端到端恰好一次。重复或更旧序号丢弃；不同 streamId、序号间隙或超出有限 replay 缓冲时重新 GET 领域快照及操作状态（不要猜缺失指标）。服务端发送 stream.resync 提示，客户端完成 REST 全量同步后重连；断线指数退避和 jitter，后台任务不因 UI 断开而重放或取消。
 
| type | data |
| --- | --- |
| operation.changed | Operation |
| configuration.changed | ConfigStatus |
| subscription.changed | SubscriptionStatus |
| telemetry.sample | Sample |
| probe.completed | ProbeResult |
| stream.resync | reason（cursor_expired/server_restart/gap） |

资源最新状态由 REST 为准。大批量更新只发送摘要与最新 revision，不传真实订阅原文；高频采样设限，慢客户端主动取消并要求重同步。不承诺永久 event log。示例每类各一条。
