# B1 PoC

此目录为独立技术实验，不是 UProxy 产品实现。详见 [B1 验证计划](../../docs/B1-VALIDATION.md)。

```sh
python3 poc/b1/core/probe.py --fixture-only
python3 poc/b1/storage_probe.py
python3 poc/b1/core/download.py /tmp/uproxy-b1-mihomo
python3 poc/b1/core/probe.py --binary /tmp/uproxy-b1-mihomo --output /tmp/core-result.json
```

后两条需要 GitHub 上游下载权限；脚本核对版本、官方发布 asset digest，只使用本地 TCP 测试夹具。Go 模块和 React smoke 独立，不添加生产依赖；CI 另构建两种 SDK marker package。测试产物不包含核心二进制，不推入发布。所有报告都必须区分平台、协议、样本和未验证范围。
