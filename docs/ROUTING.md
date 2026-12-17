# 路由与链式代理

## 策略语义
设备通过 LAN IP（IPv4/IPv6）或可验证的 MAC 匹配；MAC 需要在实际入口能够可靠识别的条件下转译为 IP/设备状态，不能假设核心可直接匹配任意 MAC。IP/MAC 组内 OR，设备与目标条件间 AND；空条件表示任意。规则集匹配 domain、domainSuffix、ipCidr；域名仅在能获取对应域名时匹配，不能伪造 DNS 推断。优先级数字越小越先匹配；同优先级拒绝。最终显式默认目标（reject/direct/group/chain/node），禁止隐式直连。
 
## 多入口到固定出口
```
请求 1 -> 入口 A ┐
请求 2 -> 入口 B ├-> 固定出口 E -> 目标
请求 3 -> 入口 C ┘
```

| mode | 入口选择 | 行为 |
| --- | --- | --- |
| manual | 用户指定 entryNodeId | 不可用则报告/拒绝，不自行换出站 |
| auto | 可用入口延迟与健康排序 | 候选映射 url-test，抖动/切换实测 |
| failover | 有序入口、优先可用 | 候选映射 fallback，检测/恢复阈值需验证 |
| parallel | 健康入口 round-robin | 对新独立连接分流，不迁移已建立连接 |

固定出口使用唯一节点 ID；入口组不能包含出口或形成递归。UProxy 生成唯一的出口配置副本绑定 dialer-proxy 入口组；不修改原始节点，防止其他策略被污染。基于官方 Mihomo 文档，dialer-proxy 作用于节点而非代理组；relay 已弃用，不能作为首发默认。并行候选映射 load-balance/round-robin。必须用选定版本实测链路组合、TCP/UDP、健康探测是否真实经过相应入口，及空组行为。若无法证明全入口失败时不会直连或改出口，此能力不允许发布。

## 语义与变更
编译图由节点/组/链/规则目标组成，必须引用存在，检测所有环路、空组、重复优先级与 unsupported 组合。单纯延迟不等于吞吐；出口探测应通过实际链路而非本机直接发请求。全部入口失效时拒绝该链（或仅按用户明确选择的独立默认策略，不静默降级）。固定出口 IP 可能受服务端影响，显示观测事实而非保证静态 IP。

参考：https://wiki.metacubex.one/en/config/proxies/dialer-proxy/ 及 https://wiki.metacubex.one/en/config/proxy-groups/load-balance/ 。版本兼容性见 ADR-002。

## B1 实验更新（尚非发布配置）
真实回环 TCP 实验确认 v1.19.35 原生四模式有固定出口、多连接分流能力，但 `empty-fallback: REJECT` 不等于非空组全部成员不健康时一定拒绝。首位加入 REJECT 的候选（仅编译器内部成员，不改变公开链式 ID）已通过同版本健康/故障/恢复实测。实际部署仍需核验 UDP、启动健康未知、竞态、端到端探针和路由器接管；详情见 [B1 验证记录](B1-VALIDATION.md)，ADR-002 仍为提案。
