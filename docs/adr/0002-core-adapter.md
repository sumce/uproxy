# ADR-0002 Mihomo 能力与固定出口
状态：提案，待验证。
候选：固定出口节点配置副本引用入口代理组；manual/select、auto/url-test、failover/fallback、parallel/load-balance round-robin。官方已有 dialer-proxy 和 load-balance，但不得仅凭字段存在宣布链式组合可运行。备选为受控调度服务（复杂度更高，需独立 ADR）。
验证：锁定具体核心版本及许可证，真实 TCP/UDP 多入口/固定出口抓取受控观测证据、空组/故障/恢复、不直连、健康探针路径、API 归属和 reload/预检。核心不支持的组合应拒绝编译。若候选无法保障固定出口，不发布相应能力。
