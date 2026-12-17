# ADR-0001 独立项目与技术方向
状态：已确认方向（用户已同意独立 UProxy、MIT、独立 WebUI/Mihomo；具体版本待确认）。

选择：Go 控制面，Vue 3 + TypeScript 静态 WebUI，REST 与 WebSocket，独立 Mihomo 进程、OpenWrt IPK/APK 为目标。订阅/规则归一化与配置真相不依赖核心专有结构。首发表单，画布 NEXT。原因：在不重写代理内核的情况下聚焦管理与编排，适合路由器离线管理。拒绝修改 OpenClash、绑定其 UCI/LuCI 生命周期；不直接链接核心。版本和许可、资源成本、设备测试由其他 ADR 验证。
