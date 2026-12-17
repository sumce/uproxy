# B1 关键技术验证（2026-12-17）

状态：进行中。用户明确选择 React，前端候选改为 React/TypeScript/Vite（ADR-0006）；此前 Vue 实验仅为历史证据，不能替代 React 验证。此分支是技术实验，不包含可用产品，不冻结 ADR 或宣称 P1 已解锁。所有操作在本地临时目录/CI 中执行，不访问真实用户节点、不改变路由器网络。

## 候选版本与依据

| 组件 | 测试候选 | 理由/依据 |
| --- | --- | --- |
| Go | 1.27.5 | 2026-12-08 维护版本：https://go.dev/doc/devel/release |
| Node.js | 24.24.0 LTS | 安全版本：https://nodejs.org/en/blog/release/v24.24.0 |
| React / React DOM | 19.3.1 | 稳定版：https://github.com/react/react/releases/tag/v19.3.1 和 https://www.npmjs.com/package/react-dom |
| Vite | 8.4.2 | https://github.com/vitejs/vite/releases/tag/v8.4.2 |
| @vitejs/plugin-react | 6.3.1 | https://github.com/vitejs/vite-plugin-react/releases/tag/plugin-react%406.3.1 |
| TypeScript | 6.0.3、@types/react 19.3.4、@types/react-dom 19.3.0 | 保留已验证的 TS 6 候选，类型包锁定版本：https://github.com/microsoft/TypeScript/releases/tag/v6.0.3 ，https://www.npmjs.com/package/@types/react ，https://www.npmjs.com/package/@types/react-dom |
| Mihomo | v1.19.35 | 2026-12-12 https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.35；下载 API 本次执行需验证官方 asset digest；未固化实际 SHA 前不发布核心 |
| OpenWrt | 25.12.6 APK / 24.10.8 IPK（仅遗留兼容） | 官方 https://downloads.openwrt.org/；[安全公告](https://lists.openwrt.org/pipermail/openwrt-announce/2026-December/000091.html) 明确 24.10 已 EOL。不能把旧版称安全支持，维持用户要求的 IPK 格式构建候选；当前稳定首选 APK |

Mihomo v1.19.35 的 [固定 tag LICENSE](https://github.com/MetaCubeX/mihomo/blob/v1.19.35/LICENSE) 为 GNU GPL v3 文本（已通过 GitHub 读取）。UProxy MIT 原创不变，核心独立进程、不嵌入、不随本 PoC artifact 分发；发布的对应源码、许可证和依赖 SBOM 义务仍必须逐项验证。工具链/依赖的传递许可证、锁文件与可复现构建需最终记录。

## 验证矩阵（React 选型更新后）

| 门槛 | 实验 | 当前状态 |
| --- | --- | --- |
| B1-01 | Go 1.27.5 原生运行、CGO=0 amd64/arm64/mipsle cross build；React JSX/TS typecheck/build | CI 待运行；原生宿主未装 Go 编译器 |
| B1-02 | Mihomo 固定出口：真实 core 的 select/url-test/fallback/load-balance；通过独立入口 CONNECT 计数与固定出口计数证明路径；全入口失效无静默直连 | 本地仅通过 TCP fixture；核心 CI 待运行 |
| B1-03 | 512 节点 x40 次本地文件及 SQLite 持久写；Go 原子替换中断一致性 | Python 宿主实验已完成；Go CI 待运行；真实闪存功耗/断电/容量待测 |
| B1-04 | OpenWrt 防火墙/DNS/TUN/IPv6、管理旁路和恢复，包括服务共存 | 尚无隔离 OpenWrt VM/实机；不允许网络接管功能进入生产 |
| B1-05 | 25.12.6/24.10.8 x86/64 官方 SDK SHA256 校验并构建各自 marker package | CI 待获实际结果；真正软件包安装/更新/卸载未测；arm64/mipsel SDK/设备待测 |
| B1-06 | 真实链路吞吐与 UDP、健康探针的端到端固定出口 | 仍待测；TCP loopback 分流不等于 WAN 吞吐、UDP 与探针出口保证 |
| B1-07 | 资源预算及第三方许可、依赖锁 | 版本/核心 LICENSE 已核对；CPU/RSS/闪存预算与完整 SBOM/锁文件未冻结 |

## 局部实验方法

- 核心：所有监听只在 127.0.0.1；真实 Mihomo 生成四种组，目标和出口独立监听；不允许请求访问非夹具地址。用 HTTP CONNECT 实现入口/出口 TCP 隧道，模拟不同延迟。记录按目标地址计数，区分入口健康检查与实际抵达出口的连接。核心控制口仅 loopback 并用随机 secret；日志不打印该值。禁止依赖公网 IP 检测服务。测试失败即输出具体结果，不能把失败当支持。
- Go：独立无外部依赖的 smoke module，不是业务存储。以 fsync 临时文件、rename、目录 fsync 原子替换，验证故意子进程退出前后读到完整快照。过程退出不等于真实断电。记录跨编译产物和本机资源。
- React：固定直接依赖，JSX 类型检查、静态 Vite 构建、产物路径检查；生成 lockfile 后审查传递依赖并重跑 npm ci。独立 smoke，不是产品 UI；React Flow 为 NEXT 候选，不引入首发依赖。
- SDK：官方 x86/64 SDK 下载表中链接 [25.12.6](https://downloads.openwrt.org/releases/25.12.6/targets/x86/64/) / [24.10.8](https://downloads.openwrt.org/releases/24.10.8/targets/x86/64/)，校验固定 SHA256。仅构建 marker，不声称实际软件包可安装。
- 存储：Python 宿主 sqlite3/WAL+FULL 与 JSON 原子替换，40 个 512 节点快照，比较延迟/体积。结果仅针对宿主 FS，不能外推到路由器 flash。现代纯 Go SQLite 候选 modernc.org/sqlite 官方平台表未列 linux/mipsle（https://pkg.go.dev/modernc.org/sqlite），不能无验证锁为所有架构必选。候选原子文件策略以单写锁、旧版本快照、部署日志与遥测独立分段为前提；SQLite 仍保留为比较对象。ADR-003 尚未确认。

## 安全的实验环境需求

下一阶段需要隔离 OpenWrt 25.12.x VM（x86/64）或专用测试路由器，至少双网口/独立管理恢复渠道，不使用主办公/家庭生产路由器。优先 VM snapshot 可恢复，明确测试网络无关键业务。依次测试防火墙规则所有权、DHCP/DNS/IPv6、管理旁路、代理进程异常、重启/断电、IPK/APK 安装升级卸载、CPU/RSS、流量压测。ARM64/MIPSel 另列。门禁需保留系统版本、命令、结果、资源与恢复证据，不接受仅凭文档确认。

## 第一轮 CI 实测（2026-12-17）

证据：[运行 #1](https://github.com/sumce/uproxy/actions/runs/49984392840)，测试 commit `248426cfc92b178e49bdb00e342a56af6c71fe79`。以下只评价此次实验，不代表设备支持。

- Go/存储作业成功：Go 1.27.5，amd64 实际运行，arm64、mipsle 仅静态交叉编译。产物大小分别 2,646,176 / 2,556,064 / 2,949,311 字节。子进程在 rename 前/后退出时的快照一致性用例均通过。512 节点 x40 写，49 ms、72,217 字节快照、峰值 RSS 8,008 KiB（smoke 程序，非产品预算）。不代表突然断电可恢复。
- 历史 Vue 作业成功（已被 React 选型替代）：Node 24.24.0、npm 11.21.3、Vue 3.5.47、Vite 8.4.2、plugin-vue 6.1.1、TypeScript 6.0.3、vue-tsc 3.4.1。实际 SFC 类型检查与构建通过；64,259 字节输出（仅 smoke，无产品功能）。取回原 CI 的 lockfile artifact，核对 ZIP SHA256 `792c1aa1b5246e683f2b107ec9cefe6c60024b75f38e16c68a767dc16626db09`，保存 lockfile，下一轮采用 npm ci。依赖完整许可证与安全审查未关闭。
- Mihomo：首次下载被 GitHub API HTTP 403 rate limit 拦截，二进制缺失；四种模式均未实际运行，不能视为核心失败或通过。修复为仅在 GitHub API metadata 请求使用 CI 的只读 token、资产下载不带 token，开启 pipefail；重试。
- SDK：第一轮未结束时不提前报告结果。安装、网络接管、吞吐量、UDP 仍未验证。

本地 Python 观测记录见 [local-storage-result.json](../poc/b1/local-storage-result.json)；仅普通宿主 FS，原子 JSON 40 写中位数 0.444 ms、72,731 bytes；SQLite WAL+FULL 40 写中位数 0.316 ms、147,456 bytes（checkpoint 后）。样本不足以决定路由器闪存性能。

历史 Vue 锁文件中 77 个依赖条目均声明 license（MIT 60、MPL-2.0 12、Apache-2.0 2、BSD-2-Clause/BSD-3-Clause/ISC 各 1）；这是 npm metadata 盘点，不是最终 NOTICE、再分发许可或漏洞审查。

## SDK 实际结果（第一轮运行）

- 25.12.6 x86/64：官方 SDK SHA 校验通过，成功构建 `uproxy-b1-probe-0.0.1-r1.apk`，产物 SHA256 `2a0e68f0240f7da9700fbb326df5192bd5c23842dea33f5a9ae640597c646ce3`。
- 24.10.8 x86/64：官方 SDK SHA 校验通过，成功构建 `uproxy-b1-probe_0.0.1-r1_x86_64.ipk`，产物 SHA256 `7cb97b43199457ce54e20387ed32f2871af96d5bf3e87cb335a57f7a5831bcfc`。
- 证据：运行 #1 [SDK APK job](https://github.com/sumce/uproxy/actions/runs/49984392840/job/154072883300)，[SDK IPK job](https://github.com/sumce/uproxy/actions/runs/49984392840/job/154072883521)。均仅 marker 构建，非真实产品包安装与设备兼容。25.12 是当前安全维护主线。

## 第二轮核心结果及测试修正

[运行 #2](https://github.com/sumce/uproxy/actions/runs/49984696888/job/154073859617)：正版固定资产 `mihomo-linux-amd64-v1-v1.19.35.gz`，官方 API asset ID 869492416，SHA256 `9380a643f794c115f4ac25ee6a78267e88992290222dea2b3e3523ae5e622ccb`；下载并预检运行了核心。select/url-test 遇到控制器 404；fallback 健康时 2/2 经过 A 与 E，A 下线时 0/2；load-balance 12/12 经过 A 与 E，A 下线时 0/4。全入口物理不可用时无成功连接。

**不能据此认定核心不支持分流。** 回查 v1.19.35 [adapter/adapter.go](https://github.com/MetaCubeX/mihomo/blob/v1.19.35/adapter/adapter.go#L166-L276) 发现 URLTest 实际发送 HEAD，且返回的延迟可能不同于按 HTTP expected-status 得出的 per-URL Alive；初版 origin 只实现 GET（HEAD 返回 501），因此该轮的健康判定存在夹具缺陷。下一轮修正 HEAD 204、等候实际 group readiness，并检查每个节点的 exact health URL `extra.alive`，健康与实际请求使用不同监听端口。固定 SHA256 后不需重复 API lookup。第二轮历史 Vue 锁文件 npm ci 成功；不作为 React 的通过证据。

另外，固定 tag 的 [loadbalance.go](https://github.com/MetaCubeX/mihomo/blob/v1.19.35/adapter/outboundgroup/loadbalance.go#L167-L193) 和 [fallback.go](https://github.com/MetaCubeX/mihomo/blob/v1.19.35/adapter/outboundgroup/fallback.go#L105-L124) 在没有健康成员时仍可能选第一个代理；`empty-fallback` 处理空列表，不保证非空列表但全不健康即 REJECT。新增独立实验：阻断测试地址但保持出口路径可连接，验证实际是否拒绝。若不能满足 UProxy 安全语义，必须在管理/数据面增加不泄漏的明确健康 gate 或更改映射方式，未通过之前不得发布。

## 第三轮真实核心证据（修正 HEAD 后）

[运行 #3/core](https://github.com/sumce/uproxy/actions/runs/49985212260/job/154075544420)，commit `5885d13e4b547c59fe1d092b73f4392977ca403a`，官方 Mihomo v1.19.35（SHA 已核对）。Linux 回环 HTTP CONNECT，独立固定出口代理，记录入口→出口及出口→目标连接数；所有健康状态均通过 exact URL 的 alive 验证。

| 模式 | 健康分流 | A 失效后 | 物理全失效 | 健康全失效、实际路径仍通 |
| --- | --- | --- | --- | --- |
| manual | A 1/1、手动切 B 1/1；E 共 2 | 手动切换已验证 | 0/3 | 不自动切换 |
| auto | A 2/2、E 2/2 | B 2/2 | 0/3 | 3/3 经 A 和 E（严格策略不通过） |
| failover | A 2/2、E 2/2 | B 2/2 | 0/3 | 3/3 经 A 和 E（严格策略不通过） |
| parallel | A 6、B 6，共 12/12 经 E | B 4/4 | 0/3 | 3/3 经 A 和 E（严格策略不通过） |

结论：四模式的基础 TCP 路径成立，分流确实不是单连接合速；固定出口通过观测确认。CI 红色是严格安全负例，不再是下载或 HEAD 缺陷。**仍不能直接冻结原生配置映射**，因为非空组全不健康仍尝试第一个成员。候选修正：给非手动入口组首位加入内建 REJECT 哨兵；依据固定版本源码，正常轮询跳过不健康成员、全部不健康回退首项。必须实测 REJECT 的健康状态、正常分流、A 故障、全部不健康、B 恢复和物理全断。仅在该版本、协议组合及测试条件成立时使用；跨核心升级、启动未完成探测、探测过期、UDP、端到端出口探针与故障竞态仍须独立验证。必要时加默认关闭的外层 gate/恢复逻辑或受控调度服务。

## 第四轮：REJECT 首位保护实验通过

[运行 #4/core](https://github.com/sumce/uproxy/actions/runs/49985496496/job/154076479625)，commit `90e19a7d5a8d5bab878bec30dda8b0a7c1884694`。先重现原生负对照（全不健康仍尝试 A），随后为自动/故障切换/并行组添加 REJECT 首项，实际健康检查确认其 alive=false。以下是修正候选的实际报告（TCP 回环，不涉及生产网络）：

| 模式 | 正常 | A 物理断开 | 全不健康但物理可达 | B 恢复 | 物理全断 |
| --- | --- | --- | --- | --- | --- |
| 手动 | A/B 分别 1/1 | 手动切 B 已验证 | 不自动选 | 不自动选 | 0/3 |
| 自动 | A 2/2 | B 2/2 | 0/3，出口连接 0 | B 3/3 | 0/3 |
| 故障切换 | A 2/2 | B 2/2 | 0/3，出口连接 0 | B 3/3 | 0/3 |
| 并行 | A 6 + B 6，E 12/12 | B 4/4 | 0/3，出口连接 0 | B 3/3 | 0/3 |

该实验支持固定出口绑定入口组，且首位 REJECT 候选解决此版本下已知全不健康时尝试首项的问题。入口实际路径/固定出口由 CONNECT 计数验证，未测公网出口 IP 真实性、端到端健康探针、UDP、真实吞吐、启动与过期健康状态、故障竞态及长连接。REJECT 是编译器内部保护成员，不允许作为用户入口 ID、也不作为出口；手动模式不自动降级。升级核心必须重跑负对照/保护实验；若未来算法或健康语义改变，退回显式 gate 或其他安全方案。

## B1 当前门禁（不等于 B1 结束）

| 项目 | 结果 |
| --- | --- |
| 编译工具链 | 版本候选获实际证据：Go 三架构静态编译、amd64 运行；React JSX 类型检查、Vite 静态构建、相对资源路径和首次 npm ci 通过；历史 Vue 结果已废止为门禁依据 |
| 核心链路 | v1.19.35 固定出口四模式 TCP 通过；原生安全缺口复现，REJECT 首位候选通过；UDP/WAN/探针竞态未验证 |
| 存储 | 宿主文件、SQLite 对照，Go 原子替换中断一致性通过；真实 OpenWrt flash/断电和生产数据量未验证 |
| 双包格式 | x86/64 官方 SDK marker APK/IPK 构建通过；实际安装运行和升级/卸载未测 |
| 网络接管与发布 | 未验证，必须进入隔离 OpenWrt 实验：防火墙、DNS、IPv6、管理旁路、回滚、资源及多架构设备证据 |
| 许可与安全 | 固定核心 GPL v3 文本、实验 npm metadata 清点；完整第三方再分发审核和 SBOM 未关闭 |

B1 保持进行中。B0 契约未修改；当前 Draft PR 不进入主分支、不开启 P1。建议先隔离 OpenWrt VM 实验，无需占用或更改真实用户网络；再依据测试确认 ADR-002~005。

 
## React 前端编译实测（用户明确选定）

[React CI #5](https://github.com/sumce/uproxy/actions/runs/49987190773/job/154081947975)，commit `e29b7548822775a961167aaa32c2a4db06b96056`：

- Node 24.24.0 LTS / npm 11.21.3；React、React DOM 19.3.1；TypeScript 6.0.3；Vite 8.4.2、plugin-react 6.3.1；@types/react 19.3.4、@types/react-dom 19.3.0。
- 实际 `tsc --noEmit`、`vite build`、静态产物本地相对路径检查均通过；编译产物 HTML 328 bytes、JS 219,234 bytes（gzip JS 68.58 kB）。仅单个 smoke 组件，不作为产品性能或路由器内存预算。
- 从 CI artifact 17085521685 取回 package-lock.json，ZIP SHA256 `7fc6c431fe664b67ee14fafba1cf16ab922dcb9b01b458e0948f27c288d4ee8e` 核对一致；锁文件 50 个依赖条目（MIT 34、Apache-2.0 2、MPL-2.0 12、ISC 1、BSD-3-Clause 1）均声明 metadata license，未发现 Vue 依赖。不是完整 SBOM 或再分发授权审查。
- 当前分支删除 Vue 实验及其 lockfile，Go、Mihomo、OpenWrt 的已验证结果不受影响；React Flow 为 NEXT 候选而非当前依赖。正式业务 UI 尚未开始，目标浏览器运行、真实设备资源以及剩余 B1 门禁仍须验证。

## OpenWrt 虚拟设备实验（准备执行）

无需实体路由器：新增独立 GitHub Actions 矩阵 `B1 OpenWrt virtual device`，以 QEMU TCG 启动经 SHA256 校验的 x86/64 官方 OpenWrt 25.12.6 和 24.10.8（旧版兼容性实验，不建议新部署）。使用一次性 ext4 系统盘、只读实验盘、隔离的两块用户态网卡，不桥接宿主、不映射端口、不接管真实网络。

计划验收：
- SDK 生成真实 marker APK/IPK 0.0.1、0.0.2，验证安装、升级、保留独立用户数据、重启后持久化和卸载。
- 实际 fw4/nftables：无效批处理原子性、IPv4/IPv6 回环匹配、fw4 reload、删除自有表不影响其他表。
- Go 静态程序和进程中断测试在 OpenWrt 虚拟 ext4 执行；Mihomo 固定版本配置预检、真实进程启动和有认证的本地 API 检查，并记录内存。
- 上传串口日志，按版本记录失败或通过；无 CI 结果之前不计入已通过门禁。

实验包并非产品软件包；测试包信任豁免仅在一次性 VM 生效，生产签名仍须验证。此实验不替代透明代理转发、DNS 泄漏、实际 WAN、无线驱动、ARM/MIPS 性能、低内存及物理闪存断电测试。

首轮 [VM CI](https://github.com/sumce/uproxy/actions/runs/49988843876) 观察：
- 25.12.6：SDK 准备成功，QEMU 实际启动官方固件、挂载 ext4 根文件系统、出现 BusyBox root 串口及 br-lan；自动化握手在 shell prompt 出现前输入命令而超时，**尚未执行 guest 生命周期**。已调整为等待实际 shell prompt 后发送标记。
- 24.10.8：官方固件 hash 校验通过，GNU gzip 报尾随元数据（非 CRC 错误）并以 2 退出，未启动 guest；已限定为 SHA256 验证后仅接受该具体警告并重试，其他解压错误仍失败。
