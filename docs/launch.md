# 发布与传播清单

> 代码只是入场券，能不能被看到取决于第一条帖子。以下文案可直接改用。

## 一句话定位

给接单的人用的网站体检 CLI：一条命令生成白标 HTML 报告，问题按 P0/P1/P2 排序，自动折算工时与报价。

## 三个可传播的点

1. 产物天然可晒：报告截图本身就是素材，不需要解释工具多难做。
2. 报价单是刚需：客户问「修一下多少钱」时，直接发 PDF。
3. 中国站点适配：ICP、百度移动适配、微信分享卡片、中文标点。

## 首发前检查

- [x] PyPI 名称 `siteclinic` 未被占用（2026-11-28 查询返回 404）
- [x] GitHub `fenxin-fx/siteclinic` 未被占用（同日查询返回 404；只代表仓库不存在，不保证组织名可用）
- [ ] 建仓库后开启 Pages（Settings → Pages → Source: GitHub Actions），确认 `docs/sample-report.html` 可访问
- [ ] 录一段 20 秒 GIF：命令执行 → 报告打开 → 打印成 PDF
- [ ] 用自己客户站跑一遍，挑一份真实报告（脱敏后）作为示例
- [ ] `pytest`、`ruff`、CI 全绿后再发帖

## V2EX（分享创造）

标题：**SiteClinic：一条命令把网站问题变成客户看得懂的报价单**

正文：

> 接建站/改站的活，最费时间的不是修，而是跟客户解释「为什么要修、修要多少钱」。
>
> 做了个小工具，输入网址，输出一份单文件 HTML 报告：分类评分、P0/P1/P2 问题清单、证据、修复建议、预估工时，最后按你的时薪汇总报价。报告是白标的，可以换成自己的品牌和 logo，断网也能打开，浏览器直接打印就是 PDF。
>
> 因为主要接国内客户，额外加了 ICP 备案号、百度移动适配、微信分享卡片、中英文标点这些检查；当然也可以 `--locale en` 出英文报告。
>
> `pip install siteclinic` 或 `uvx siteclinic https://你的站.com`，无账号无 API key。
>
> 示例报告（可直接打开）：<Pages 地址>/sample-report.html
>
> 欢迎拍砖，尤其是检查项的权重和工时估算是否合理。

## 小红书

标题：**接单党别再手写体检报告了**

正文：

> 以前给客户做网站诊断，截图 + 打字要一两个小时，还容易漏项。
>
> 现在一条命令：`siteclinic 客户网址 --brand 我的工作室 --rate 400`
>
> 自动生成一份可以直接发微信的报告：评分、问题清单、修复建议、工时和报价都有。重点是中国站点会查 ICP 备案和百度移动适配，不是照搬国外工具。
>
> 报告可以打印成 PDF，白标换成自己的名字，客户看不出用了工具。
>
> 开源免费，评论区放地址。

配图：`docs/preview.png` + 一张打印出来的 PDF 实拍。

## Show HN

Title: **Show HN: SiteClinic – Client-ready website audits with repair quotes**

Body:

> I do freelance web work and kept losing time turning audit results into something a client would actually read and pay for.
>
> SiteClinic is a Python CLI: give it a URL, get a single-file HTML report with scores, prioritized issues, evidence, suggested fixes, estimated hours, and a quote at your hourly rate. It can be white-labeled with `--brand`/`--logo`, printed to PDF from the browser, and includes China-specific checks (ICP filing, Baidu mobile meta, social preview tags, Chinese punctuation).
>
> No account, no server, no API key. `uvx siteclinic https://example.com`.
>
> It does not execute JavaScript, and performance numbers are approximations from headers and HEAD requests — the report says so. I would especially like feedback on the check weights and the hour estimates.

## 预期管理

- 首月 100–300 stars 属于正常发挥；3 个真实用户反馈比 star 数更有价值。
- 真正决定传播的是报告截图和「报价」这个钩子，不是检查项数量。
- 如果一周内无人反馈，优先改 README 首屏（图 + 一句话 + 一条命令），而不是继续加检查。