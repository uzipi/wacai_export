# 如何获取 x-access-token

本工具只需要一个参数：**已登录会话的 `x-access-token`**。
不需要账号密码，也不建议提供密码（登录接口带图形验证码，且凭据会留在会话记录里）。

---

## 步骤（Chrome / Edge / Firefox 通用）

1. 用浏览器打开并登录：<https://jz.wacaijizhang.com/jz-pc/flow>
2. 按 `F12`（macOS：`Cmd + Option + I`）打开开发者工具。
3. 切到 **Network（网络）** 标签，勾选 **Preserve log（保留日志）**。
4. 按 `F5` 刷新页面，或在页面上点一次「查询」。
5. 在请求列表中找到 URL 含 **`flow/list/web`** 的请求（类型通常是 `fetch`/`xhr`），点击它。
6. 切到 **Headers（标头）** 面板，在 **Request Headers（请求标头）** 中找到：
   ```
   x-access-token: AbCdEf0123456789abcdefGHIJKLMNOP
   ```
7. 复制冒号后面的字符串（**不含** `x-access-token:` 前缀和空格）。

> 提示：也可以切到 **Payload / 请求体** 面板确认这是流水列表请求，
> 其 body 里会有 `bkId`、`startTime`、`endTime`、`pageSize` 等字段。

---

## 使用方式

推荐用环境变量，避免 token 出现在命令历史里：

```bash
# macOS / Linux
export WACAI_TOKEN='粘贴你的token'
python -m wacai_export --out output

# Windows PowerShell
$env:WACAI_TOKEN='粘贴你的token'
python -m wacai_export --out output

# Windows CMD
set WACAI_TOKEN=粘贴你的token
python -m wacai_export --out output
```

也可以直接传参（会进入 shell 历史，谨慎使用）：

```bash
python -m wacai_export --token '粘贴你的token'
```

---

## token 的有效期与失效

- 实测：获取后 **至少 24 小时内有效**（上限未做测试）。
- 失效表现：程序报 `[鉴权失败]` 或 `HTTP 401/403`，并提示更换 token。
- 主动失效：在网页端**退出登录**即可让当前 token 作废。
- 重新获取：重复上面的步骤即可。

---

## 安全须知

- token 在有效期内**等同于登录态**，拿到它的人可以读取你的账目数据。
- 不要提交到 Git 仓库、贴到公开 Issue、聊天群或截图里。
- 本工具不会把 token 写入任何输出文件：
  - `index.json` 中固定脱敏为 `***（已脱敏，未写入文件）`；
  - 异常与日志信息中的 token 会被替换为 `***`。
- 导出完成后，建议退出网页端登录以作废 token。

---

## 常见问题

**Q：Network 面板里找不到 `flow/list/web`？**
A：先确认已登录且停留在流水页面；然后刷新页面（`F5`），或点一次页面上的「查询」按钮。
也可能在筛选框中输入 `flow` 快速过滤。

**Q：请求头里没有 `x-access-token`？**
A：说明该请求不是登录态接口。找一条 URL 含 `flow/list/web` 的请求即可。

**Q：能用 Cookie 代替 token 吗？**
A：本工具不需要 Cookie。实测只要带 `x-access-token` 就能调用全部所需接口。

**Q：token 会不会被上传？**
A：不会。程序只向你指定的 `--base-url`（默认挖财官网域名）发起请求，无任何第三方上报。
