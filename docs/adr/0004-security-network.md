# ADR-0004 管理面与网络接管
状态：提案，待验证。
候选同源管理会话+CSRF、单独最小权限网络 helper、独立 core controller，利用目标 OpenWrt 防火墙能力管理自有规则。比较 procd/本地 socket 和权限拆分。实验验证 NAT/TPROXY/TUN 选择、IPv6/DNS、防火墙重载、其他服务共存、保留管理通道、断电后恢复、失败禁直连。只有经过验证的接管模式可以发布，不在安装时擅自启用。
