# ADR-0004 管理面与网络接管
状态：提案，待验证。
候选同源管理会话+CSRF、单独最小权限网络 helper、独立 core controller，利用目标 OpenWrt 防火墙能力管理自有规则。比较 procd/本地 socket 和权限拆分。实验验证 NAT/TPROXY/TUN 选择、IPv6/DNS、防火墙重载、其他服务共存、保留管理通道、断电后恢复、失败禁直连。只有经过验证的接管模式可以发布，不在安装时擅自启用。

## B1 实验环境约束
已验证的核心回环实验不触及真实防火墙；没有验证 OpenWrt 网络接管。下一步使用隔离 OpenWrt x86/64 VM，独立管理接口与快照恢复，先检验 APK/IPK marker 安装、重启及卸载，再进行自有 nft table/chain 无侵入创建与删除、其他表保留、firewall reload、IPv4/IPv6/DNS、异常恢复。不可用生产路由器或把局部 TCP 结果当作透明代理和网络接管验证。验收前保留提案状态。
