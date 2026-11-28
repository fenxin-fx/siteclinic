# SiteClinic（网站体检所）

**一条命令，把网站问题变成可以直接发给客户的报告和报价单。**

做建站、改站、运维外包的人，缺的通常不是检测工具，而是一份客户看得懂、能据此付钱的文档。SiteClinic 输入一个网址，输出单文件 HTML 报告：分类评分、按 P0/P1/P2 排序的问题清单、证据、修复建议、预估工时，以及按你的时薪计算的报价。

[English README](README.md) · [在线示例](https://fenxin-fx.github.io/siteclinic/sample-report.html) · [PDF 版](docs/sample-report.pdf)

![SiteClinic 示例报告](docs/preview.png)

```bash
$ siteclinic client-site.cn --brand "山间设计工作室" --rate 500

SiteClinic 正在体检 https://client-site.cn …
┌──────────────────────────────────────────────┬──────────┬───────┐
│ 首页无法正常访问                              │    P0    │  1 小时 │
│ 网站未启用 HTTPS                              │    P0    │  4 小时 │
│ 缺少移动端视口设置                            │    P1    │ 0.5 小时│
└──────────────────────────────────────────────┴──────────┴───────┘

综合评分 46.7 / 100
预计工时 12.5 小时 · 修复报价 ¥6,250
报告已生成：/work/siteclinic-report.html
```

报告是自包含的：CSS 内联、logo 内嵌，不请求字体和脚本。断网也能打开，浏览器直接打印即可得到 PDF。

## 为什么值得做

Lighthouse 和各类 SEO 爬虫是给工程师用的。自由职业者和小工作室需要的是另一件东西：一份能解释“哪里坏了、修要多少钱、为什么值得修”的客户文档。SiteClinic 只做最后一公里：

- **不只列问题，还给报价。** 每个未通过项都带修复工时，按 P0/P1/P2 汇总，乘以你的时薪。
- **白标交付。** `--brand` 和 `--logo` 把报告变成你自己的。
- **中国站点适配。** ICP 备案号、百度移动适配、微信分享卡片、中文标点——国际工具通常不查。
- **中英双语。** `--locale zh` 或 `--locale en`。
- **无账号、无服务端、无 API key。** 本地运行，报告离线可用。

## 安装

需要 Python 3.10+。

```bash
git clone https://github.com/fenxin-fx/siteclinic.git
cd siteclinic
uv sync
uv run siteclinic https://example.com
```

或使用 pip：

```bash
pip install .
siteclinic https://example.com
```

## 用法

```bash
siteclinic <url> [选项]

  -o, --out PATH        HTML 报告路径（默认 siteclinic-report.html）
      --brand TEXT      白标品牌名（默认 SiteClinic）
      --logo PATH       嵌入报告的 logo（PNG/JPG/SVG）
      --rate FLOAT      报价时薪（默认 300）
      --locale [zh|en]  报告语言（默认 zh）
      --max-pages INT   检测的同源页面数（默认 20）
      --timeout FLOAT   单请求超时秒数（默认 10）
      --json PATH       额外输出机器可读的 JSON
      --fast            跳过资源体积探测
```

示例：

```bash
# 给客户的体检报告，白标，按 ¥500/小时报价
siteclinic example.cn --brand "山间设计工作室" --logo logo.png --rate 500

# 英文报告，并输出 JSON 供 CI 或后续处理
siteclinic example.com --locale en --json audit.json
```

## 检测项

| 分类 | 示例 |
|---|---|
| 可用性与性能 | HTTP 状态、首字节时间、跳转、gzip/brotli、HTTP/2、viewport、阻塞脚本、懒加载、页面体积、失效内链 |
| 安全与 HTTPS | HTTPS、证书有效期、混合内容、HSTS、CSP、X-Frame-Options、nosniff、Referrer-Policy、Permissions-Policy |
| 搜索优化 | 标题与描述长度（按中文宽度）、H1、canonical、noindex、Open Graph、lang、sitemap、robots.txt、JSON-LD、重复标题 |
| 内容与可访问性 | 图片 alt、表单标签、按钮文本、空链接、标题层级 |
| 中国站点适配 | ICP 备案号、百度移动适配、中文标点一致性 |

不适用的检查会从评分中排除，而不是算作失败；中国站点相关检查只在识别为中文页面时运行。

## 评分与报价方法

每个分类按“适用检查的加权通过率”计算 0–100 分，总分按分类权重加权：

| 分类 | 权重 |
|---|---|
| 可用性与性能 | 25% |
| 安全与 HTTPS | 25% |
| 搜索优化 | 20% |
| 内容与可访问性 | 15% |
| 中国站点适配 | 15% |

报价 = 未通过项的预估工时之和 × `--rate`。工时偏保守，只是你自行估算的起点。

## 局限

- 不执行 JavaScript：SPA 和客户端渲染内容按初始 HTML 评估。
- 性能数据是近似值（TTFB、压缩、通过 `HEAD` 获取的资源体积），不是实验室测量。
- 默认最多检测 20 个同源页面，属于初筛而非整站爬取。
- 报告用于沟通与销售，不是安全评估或合规证明。
- 资源体积依赖服务器返回 `Content-Length`，否则该项能力受限。

## 隐私

SiteClinic 只访问目标站点及其引用的资源，没有遥测、账号或托管服务，报告只写入本地磁盘。

## 开发

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
```

测试完全离线：合成页面加本地 HTTP 服务 fixture。

## 许可证

MIT