# ADR-0006 前端框架切换至 React
状态：已确认方向（用户明确“用 React”），React 编译 PoC 已通过，设备级门禁仍未关闭。

## 决策
采用 React + React DOM + TypeScript + Vite 构建独立静态 SPA，由 Go 服务同源提供前端资源和 REST/WebSocket API。首发保留既有的表单/列表/详情业务模型、DESIGN.md 设计语言、深浅色和国际化。可视化画布为 NEXT，React Flow 是后续待验证候选；不引入其依赖或另建配置真相。

## 原因与影响
用户选定 React；项目目前只有隔离框架编译 smoke，没有正式 Vue 业务组件，因此切换成本小。移除当前分支中 Vue smoke 源码与依赖锁；先前 CI 和 commit 仍保留历史证据，但不再作为前端验收。Go、Mihomo、OpenWrt、领域模型与 OpenAPI/Schema/事件契约不变。不得由框架变化推导包大小、运行性能或设备支持结论。

## B1 测试候选与验收
React/React DOM 19.3.1、Node 24.24.0 LTS、TypeScript 6.0.3、Vite 8.4.2、plugin-react 6.3.1、@types/react 19.3.4、@types/react-dom 19.3.0。验证 React JSX 类型检查、生产静态构建、同源相对资源路径、依赖锁与 npm ci；记录实际产物体积和 license metadata。尚未验证正式 UI、目标浏览器、资源占用及第三方完整许可。前端试验不解锁 P1；其他 B1 门禁见 [验证报告](../B1-VALIDATION.md)。

## 已验证证据
[React CI #5](https://github.com/sumce/uproxy/actions/runs/49987190773/job/154081947975) 使用上述候选版本完成 npm ci、JSX/TS 类型检查、Vite 静态构建和相对资源路径校验；实验锁文件已保存。详见 B1 报告。
