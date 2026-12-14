# Dify Claude Code 插件：安装与测试说明

状态：v0.6.6 beta。

## 一、插件能做什么

用户在 Claude Code 里描述需求，插件就在他的 Dify 工作区里把应用建好、测好、发布好，**全程不用打开 Dify 控制台**。Cloud 和自部署都支持，插件会自己判断走哪条路，用户不用选。

| 命令 | 作用 |
| --- | --- |
| `/dify:setup` | 连接 Dify：探测服务器，自动选路，登录，选工作区 |
| `/dify:new-app <需求>` | 需求 → spec → 生成应用 → 导入 → 草稿测试 → 经你同意后发布、给出 Web App 链接。API Key 在路径 B 自动建；路径 A 上如果 difyctl 没有建 Key 的命令，插件会告诉你在网页哪里建，并让你在终端里保存 |
| `/dify:test-app` | 用 Service API 对已发布应用跑验收用例、看日志 |
| `/dify:knowledge` | 把本地文件建成知识库，测试召回 |
| `/dify:connect-app` | 把已发布应用接成 Claude Code 可调用的工具（应用自带的 MCP 服务） |
| `/dify:doctor` | 自检：difyctl 版本、走哪条路、是否登录、当前工作区、可用模型、已存的 Key（打码），并列出要修的问题 |
| `difyctl` skill | Dify 官方 difyctl skill，原样打包 |

> **只能在本机用。** 云端会话（网页版 Claude Code、从桌面或手机 App 开的云端会话）里插件不能用：它跑在远程沙盒里，看不到你电脑上的 difyctl、登录状态和 Dify。`/dify:setup` 和 `/dify:doctor` 检测到会直接提示：把会话环境切到 Local，或者在自己电脑上的 Claude Code 里用。

## 二、两条路是怎么自动选的

`/dify:setup` 会先访问服务器上两个不需要登录的地址：

- `/openapi/v1/_version` 返回 200：服务器开了官方接口 → **路径 A：difyctl**（默认）。**Dify Cloud 已经开了**；自部署和企业版从 **1.20 起默认也开着**（`OPENAPI_ENABLED` 默认 `true`），所以社区版 1.20 默认就走这条；1.19 要手动设 `OPENAPI_ENABLED=true`。插件给你一个链接和一个设备码，你在平时用的浏览器里（已经登录 Dify 的那个）点一次“授权”，之后全部由 difyctl 完成。企业版还支持 SSO 授权。在 CI 或没有浏览器的机器上，可以在自己的终端里设好 `DIFY_SERVER` 和 `DIFY_TOKEN`，插件会跳过登录。difyctl 安装的是最新版，命令由服务器的目录（catalog）下发，不需要和服务器版本对齐。
- 否则 → **路径 B：控制台接口**（备用，只给 1.19 及更早、或者手动关了官方接口的自部署）。插件打开一个临时浏览器窗口，进入 Dify 登录页，用户正常登录。

路径 B 的细节：

- **浏览器登录（默认）**：插件用你电脑上的 Chrome / Edge / Brave / Chromium 打开一个临时窗口，进入 Dify 登录页。你用任何方式登录都可以，验证码、Google、GitHub、SSO 都行，人机验证也是你本人在浏览器里过的。登录成功后，插件只取走会话 cookie 并关闭窗口。窗口用的是一次性配置，不会碰你平时用的浏览器和里面的登录状态。会话存在 `~/.config/dify-claude-plugin/`，只有你自己能读，过期了会自动续期。
- 备用方式：自部署服务器如果开着密码或验证码登录，又没有桌面环境（比如远程服务器），可以在自己的终端里用 `--method password` 或 `--method email-code` 登录。
- 风险：控制台接口是 Dify 网页自用的内部接口，没有兼容性承诺，Dify 升级后可能需要跟着改。服务器一旦打开 `/openapi/v1`，插件会自动切到路径 A。

工作区里没有可用的大模型时（新装的自部署一定会遇到，Cloud 试用额度用完也会），`/dify:setup` 和 `/dify:new-app` 会先停下来告诉用户，问他有哪家的 Key（OpenAI、Anthropic、Gemini、DeepSeek、通义、智谱、Moonshot、Azure，或者自建的兼容接口）。路径 A 上，插件找到对应的模型插件，**先问用户再安装**，然后给用户一条命令在他自己的终端里运行：输入 Key 时不显示，直接交给 difyctl 保存，不经过聊天、不写文件。路径 B 上，插件给出这台服务器的模型供应商页面地址（`<服务器>/integrations/model-provider`），用户在页面里填。

## 三、本地安装测试

```bash
cd dify-claude-plugin
claude --plugin-dir .            # 不安装，直接加载
# 或者按真实用户的方式安装：
claude plugin marketplace add .
claude plugin install dify@dify-plugins
```

从 GitHub 安装（真实用户的方式）：`/plugin marketplace add yaxuanm/dify-claude-plugin`，再 `/plugin install dify@dify-plugins`。Codex 里是 `codex plugin marketplace add yaxuanm/dify-claude-plugin`，再 `codex plugin add dify@dify-plugins`。

也可以让 Agent 自己装：对它说「按 https://raw.githubusercontent.com/yaxuanm/dify-claude-plugin/main/docs/install-for-agents.md 安装 Dify 插件」。它会装插件和 difyctl（下载前先问你），然后让你运行 `/dify:setup`。

### 分版本测试

社区版、Cloud、企业版各测一遍。每个版本都先运行下面这条命令，看插件选了哪条路，再按表格逐项测。

```bash
python3 scripts/dify_console.py detect <服务器地址>
```

输出里的 `path` 是 `difyctl` 就是路径 A（官方接口），是 `console` 就是路径 B（临时浏览器窗口登录）。

#### 1. 社区版（本地 Docker）

从 1.20 起社区版默认就开了官方接口（`OPENAPI_ENABLED` 默认 `true`），1.19 默认是关的。要测两轮：

- **第一轮，官方接口开着**（1.20 默认，或 1.19 手动打开）：`detect` 应该返回 `path: difyctl`。
- **第二轮，官方接口关掉**：在 `docker/.env` 里设 `OPENAPI_ENABLED=false`（1.19 不设就是关的），用 `docker compose up -d` 重建容器（普通 restart 不会重新读环境文件），再 `detect`，应该返回 `path: console`。
- **可选，个人访问令牌**（1.20+）：在 Dify 的“账号”页建一个令牌，在你自己的终端里设 `DIFY_SERVER` 和 `DIFY_TOKEN` 再启动 Claude Code，`/dify:setup` 应该不用登录直接认出账号。

服务器地址一般是 `http://localhost`（看你 Docker 映射的端口）。第一次打开要先在浏览器里建管理员账号，并在“设置 → 模型供应商”里配一个模型，这两步插件替代不了。

#### 2. Dify Cloud

服务器选 `https://cloud.dify.ai`。`detect` 应该返回 `path: difyctl`。登录是设备码：Claude 给链接和码，你在平时登录 Dify 的浏览器里点“授权”。

#### 3. 企业版

服务器填企业版的控制台地址。

- 如果服务器开了官方接口，`detect` 返回 `path: difyctl`。登录时设备码授权页会跳到公司的 SSO，用公司账号登录后点“授权”（企业版 PR #584 加的 SSO 设备授权）。
- 如果返回 `path: console`，说明这台没开 `OPENAPI_ENABLED`。临时浏览器窗口里同样可以走 SSO 登录，但更建议请管理员打开官方接口再测。
- 额外检查：只能看到自己有权限的工作区；没有编辑权限的账号导入应用时，应该收到清楚的权限报错，而不是莫名失败。

#### 每个版本都要测的项目

| 命令 | 怎么测 | 通过标准 |
| --- | --- | --- |
| `/dify:setup` | 按提示登录 | Claude 说明走哪条路且和 `detect` 一致；最后显示你的邮箱和工作区；全程没让你在聊天里输入密码或 token |
| `/dify:new-app` | `一个工作流：输入客户反馈，输出情绪（正面/负面/中性）和一句话摘要` | 先给 spec 等你确认；用的是工作区里真实存在的模型；导入成功并给出应用 ID；草稿测试逐条给结果；发布前一定先问你；同意后给 Web App 链接；路径 B 建好 API Key 只显示别名，路径 A 告诉你去网页哪里建 Key |
| `/dify:test-app` | 对上一步发布的应用跑用例 | 每条用例都有通过 / 不通过和理由；有失败时能读到失败的节点并给出改法 |
| `/dify:knowledge` | 选 2 到 3 个本地 Markdown 或 PDF | 上传前列出文件和大小并等你确认；索引状态最后是 `completed`；3 个测试问题能召回对应文档 |
| `/dify:connect-app` | 把发布的应用接成工具 | `claude mcp list` 里能看到 `dify-<应用名>`；在 Claude Code 里调用它能拿到应用的回答 |

每一项都请记下三件事：是否需要打开 Dify 控制台（以及在哪一步）、报错原文、大概耗时。目前已知两处可能还要进控制台：`/dify:knowledge` 的知识库 API Key 和 `/dify:connect-app` 的 MCP 地址在路径 A 上还没有 difyctl 命令可以拿到，这正是这轮要确认的。

### 校验命令

```bash
claude plugin validate . --profile directory --strict
```
