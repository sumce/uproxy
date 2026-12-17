# B1 关键技术验证（2026-12-17）

状态：进行中。此分支是技术实验，不包含可用产品，不冻结 ADR 或宣称 P1 已解锁。所有操作在本地临时目录/CI 中执行，不访问真实用户节点、不改变路由器网络。

## 候选版本与依据

| 组件 | 测试候选 | 理由/依据 |
| --- | --- | --- |
| Go | 1.27.5 | 2026-12-08 维护版本：https://go.dev/doc/devel/release |
| Node.js | 24.24.0 LTS | 安全版本：https://nodejs.org/en/blog/release/v24.24.0 |
| Vue | 3.5.47 | 稳定线而非 3.6 RC：https://github.com/vuejs/core/releases/tag/v3.5.47 |
| Vite | 8.4.2 | https://github.com/vitejs/vite/releases/tag/v8.4.2 |
| @vitejs/plugin-vue | 6.1.1 | https://github.com/vitejs/vite-plugin-vue/blob/main/packages/plugin-vue/CHANGELOG.md |
| TypeScript | 6.0.3 + vue-tsc 3.4.1 | 保留传统 JS 编译工具链适配性，避免未经验证的 TS 7 原生迁移：https://github.com/microsoft/TypeScript/releases/tag/v6.0.3 ，https://www.npmjs.com/package/vue-tsc |
| Mihomo | v1.19.35 | 2026-12-12 https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.35；下载 API 本次执行需验证官方 asset digest；未固化实际 SHA 前不发布核心 |
| OpenWrt | 25.12.6 APK / 24.10.8 IPK（仅遗留兼容） | 官方 https://downloads.openwrt.org/；[安全公告](https://lists.openwrt.org/pipermail/openwrt-announce/2026-December/000091.html) 明确 24.10 已 EOL。不能把旧版称安全支持，维持用户要求的 IPK 格式构建候选；当前稳定首选 APK |

Mihomo v1.19.35 的 [固定 tag LICENSE](https://github.com/MetaCubeX/mihomo/blob/v1.19.35/LICENSE) 为 GNU GPL v3 文本（已通过 GitHub 读取）。UProxy MIT 原创不变，核心独立进程、不嵌入、不随本 PoC artifact 分发；发布的对应源码、许可证和依赖 SBOM 义务仍必须逐项验证。工具链/依赖的传递许可证、锁文件与可复现构建需最终记录。

## 验证矩阵（首轮提交时）

| 门槛 | 实验 | 当前状态 |
| --- | --- | --- |
| B1-01 | Go 1.27.5 原生运行、CGO=0 amd64/arm64/mipsle cross build；Vue SFC typecheck/build | CI 待运行；原生宿主未装 Go 编译器 |
| B1-02 | Mihomo 固定出口：真实 core 的 select/url-test/fallback/load-balance；通过独立入口 CONNECT 计数与固定出口计数证明路径；全入口失效无静默直连 | 本地仅通过 TCP fixture；核心 CI 待运行 |
| B1-03 | 512 节点 x40 次本地文件及 SQLite 持久写；Go 原子替换中断一致性 | Python 宿主实验已完成；Go CI 待运行；真实闪存功耗/断电/容量待测 |
| B1-04 | OpenWrt 防火墙/DNS/TUN/IPv6、管理旁路和恢复，包括服务共存 | 尚无隔离 OpenWrt VM/实机；不允许网络接管功能进入生产 |
| B1-05 | 25.12.6/24.10.8 x86/64 官方 SDK SHA256 校验并构建各自 marker package | CI 待获实际结果；真正软件包安装/更新/卸载未测；arm64/mipsel SDK/设备待测 |
| B1-06 | 真实链路吞吐与 UDP、健康探针的端到端固定出口 | 仍待测；TCP loopback 分流不等于 WAN 吞吐、UDP 与探针出口保证 |
| B1-07 | 资源预算及第三方许可、依赖锁 | 版本/核心 LICENSE 已核对；CPU/RSS/闪存预算与完整 SBOM/锁文件未冻结 |

## 局部实验方法

- 核心：所有监听只在 127.0.0.1；真实 Mihomo 生成四种组，目标和出口独立监听；不允许请求访问非夹具地址。用 HTTP CONNECT 实现入口/出口 TCP 隧道，模拟不同延迟。记录按目标地址计数，区分入口健康检查与实际抵达出口的连接。核心控制口仅 loopback 并用随机 secret；日志不打印该值。禁止依赖公网 IP 检测服务。测试失败即输出具体结果，不能把失败当支持。
- Go：独立无外部依赖的 smoke module，不是业务存储。以 fsync 临时文件、rename、目录 fsync 原子替换，验证故意子进程退出前后读到完整快照。过程退出不等于真实断电。记录跨编译产物和本机资源。
- Vue：固定直依赖 SFC 编译与类型检查，待 CI 生成 lockfile 后审查传递依赖；只是编译实验，无产品 UI。
- SDK：官方 x86/64 SDK 下载表中链接 [25.12.6](https://downloads.openwrt.org/releases/25.12.6/targets/x86/64/) / [24.10.8](https://downloads.openwrt.org/releases/24.10.8/targets/x86/64/)，校验固定 SHA256。仅构建 marker，不声称实际软件包可安装。
- 存储：Python 宿主 sqlite3/WAL+FULL 与 JSON 原子替换，40 个 512 节点快照，比较延迟/体积。结果仅针对宿主 FS，不能外推到路由器 flash。现代纯 Go SQLite 候选 modernc.org/sqlite 官方平台表未列 linux/mipsle（https://pkg.go.dev/modernc.org/sqlite），不能无验证锁为所有架构必选。候选原子文件策略以单写锁、旧版本快照、部署日志与遥测独立分段为前提；SQLite 仍保留为比较对象。ADR-003 尚未确认。

## 安全的实验环境需求

下一阶段需要隔离 OpenWrt 25.12.x VM（x86/64）或专用测试路由器，至少双网口/独立管理恢复渠道，不使用主办公/家庭生产路由器。优先 VM snapshot 可恢复，明确测试网络无关键业务。依次测试防火墙规则所有权、DHCP/DNS/IPv6、管理旁路、代理进程异常、重启/断电、IPK/APK 安装升级卸载、CPU/RSS、流量压测。ARM64/MIPSel 另列。门禁需保留系统版本、命令、结果、资源与恢复证据，不接受仅凭文档确认。

## 第一轮 CI 实测（2026-12-17）

证据：[运行 #1](https://github.com/sumce/uproxy/actions/runs/49984392840)，测试 commit `248426cfc92b178e49bdb00e342a56af6c71fe79`。以下只评价此次实验，不代表设备支持。

- Go/存储作业成功：Go 1.27.5，amd64 实际运行，arm64、mipsle 仅静态交叉编译。产物大小分别 2,646,176 / 2,556,064 / 2,949,311 字节。子进程在 rename 前/后退出时的快照一致性用例均通过。512 节点 x40 写，49 ms、72,217 字节快照、峰值 RSS 8,008 KiB（smoke 程序，非产品预算）。不代表突然断电可恢复。
- Vue 作业成功：Node 24.24.0、npm 11.21.3、Vue 3.5.47、Vite 8.4.2、plugin-vue 6.1.1、TypeScript 6.0.3、vue-tsc 3.4.1。实际 SFC 类型检查与构建通过；64,259 字节输出（仅 smoke，无产品功能）。取回原 CI 的 lockfile artifact，核对 ZIP SHA256 `792c1aa1b5246e683f2b107ec9cefe6c60024b75f38e16c68a767dc16626db09`，保存 lockfile，下一轮采用 npm ci。依赖完整许可证与安全审查未关闭。
- Mihomo：首次下载被 GitHub API HTTP 403 rate limit 拦截，二进制缺失；四种模式均未实际运行，不能视为核心失败或通过。修复为仅在 GitHub API metadata 请求使用 CI 的只读 token、资产下载不带 token，开启 pipefail；重试。
- SDK：第一轮未结束时不提前报告结果。安装、网络接管、吞吐量、UDP 仍未验证。

本地 Python 观测记录见 [local-storage-result.json](../poc/b1/local-storage-result.json)；仅普通宿主 FS，原子 JSON 40 写中位数 0.444 ms、72,731 bytes；SQLite WAL+FULL 40 写中位数 0.316 ms、147,456 bytes（checkpoint 后）。样本不足以决定路由器闪存性能。

锁文件中 77 个依赖条目均声明 license（MIT 60、MPL-2.0 12、Apache-2.0 2、BSD-2-Clause/BSD-3-Clause/ISC 各 1）；这是 npm metadata 盘点，不是最终 NOTICE、再分发许可或漏洞审查。
