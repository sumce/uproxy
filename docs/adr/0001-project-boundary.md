# ADR-0001 独立项目与技术方向
状态：已确认方向（用户已同意独立 UProxy、MIT、独立 WebUI/Mihomo；具体版本待确认）。

选择：Go 控制面，React + TypeScript + Vite 静态 WebUI（依据 ADR-0006 调整），REST 与 WebSocket，独立 Mihomo 进程、OpenWrt IPK/APK 为目标。订阅/规则归一化与配置真相不依赖核心专有结构。首发表单，画布 NEXT。原因：在不重写代理内核的情况下聚焦管理与编排，适合路由器离线管理。拒绝修改 OpenClash、绑定其 UCI/LuCI 生命周期；不直接链接核心。版本和许可、资源成本、设备测试由其他 ADR 验证。

## B1 编译证据（候选版本）
Go 1.27.5 在 CI 中运行原生程序并跨编译 amd64/arm64/mipsle。原 Vue 编译实验仅为历史证据，不再作为前端选型和发布依据；依据用户已确认的 ADR-0006 重新执行 React/TypeScript/Vite smoke 并锁定 PoC 依赖。生产依赖不在本阶段引入；平台安装、核心与网络安全门禁未关闭。见 [B1-VALIDATION.md](../B1-VALIDATION.md)。
