# ADR-0002 Mihomo 能力与固定出口
状态：提案，待验证。
候选：固定出口节点配置副本引用入口代理组；manual/select、auto/url-test、failover/fallback、parallel/load-balance round-robin。官方已有 dialer-proxy 和 load-balance，但不得仅凭字段存在宣布链式组合可运行。备选为受控调度服务（复杂度更高，需独立 ADR）。
验证：锁定具体核心版本及许可证，真实 TCP/UDP 多入口/固定出口抓取受控观测证据、空组/故障/恢复、不直连、健康探针路径、API 归属和 reload/预检。核心不支持的组合应拒绝编译。若候选无法保障固定出口，不发布相应能力。

## B1 TCP 证据（2026-12-17，候选修正）
已实际验证 Mihomo v1.19.35 固定版本（官方 linux/amd64-v1 release SHA256 见 B1 文档）。入口映射的原始四种模式路径均成立，但非空组即使全部健康检查失败，auto/failover/parallel 仍可能选首个入口；empty-fallback: REJECT 独自不足。固定版本源码及负对照已证实。候选修正：自动组第一项使用编译器内部 REJECT，随后为正常入口节点；固定出口副本使用 dialer-proxy 指向该组，禁止隐式直连。以 exact URL 健康状态与真实 CONNECT 计数实测，修正后并行 12 条连接均经 E（A/B 各 6）；A 断开 B 4/4；全不健康 0/3 且 E 新连接 0；B 恢复 3/3。auto/failover 同样通过。手动模式保持显式选择与物理全断拒绝。详见 [B1 实测](../B1-VALIDATION.md)。

不将该机制无条件认定安全：在核心升级、启动前健康未知、探测过期或网络竞态下需要实测；UDP/不同协议组合/WAN 吞吐/端到端探测证据尚未补齐，核心版本仅为测试候选。保留提案状态，待 B1 设备与安全门禁关闭再确认。
