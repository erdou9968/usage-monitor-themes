# Usage Monitor 任务栏主题 2.0｜Gemini / Claude / Codex 额度，1 句话自动装好

把 **Gemini、Claude、Codex** 的 5 小时剩余额度、节奏线和周额度直接放进 Windows 任务栏：透明贴合、不挡桌面、免抓 Cookie，支持鼠标自由拖动自动吸附。

![任务栏双行全景与特写（2.0 真机实拍）](previews/v2-taskbar-overview.png)

### 全部 6 种形态实拍（三家单行 + 两两双行）

![三家单行与两两双行全景总览（2.0 真机实拍）](previews/v2-all-combinations.png)

| 单行形态（垂直居中） | 双行形态（上下堆叠） |
|---|---|
| ![Gemini 单行（蓝紫）](previews/v2-single-gemini.png)<br>**Gemini 单行**（蓝紫） | ![Gemini + Codex 双行（蓝紫 + 天蓝）](previews/v2-pair-gemini-codex.png)<br>**Gemini + Codex**（蓝紫 + 天蓝） |
| ![Codex 单行（天蓝）](previews/v2-single-codex.png)<br>**Codex 单行**（天蓝） | ![Claude + Gemini 双行（暖橘 + 蓝紫）](previews/v2-pair-claude-gemini.png)<br>**Claude + Gemini**（暖橘 + 蓝紫） |
| ![Claude 单行（暖橘）](previews/v2-single-claude.png)<br>**Claude 单行**（暖橘） | ![Claude + Codex 双行（暖橘 + 天蓝）](previews/v2-pair-claude-codex.png)<br>**Claude + Codex**（暖橘 + 天蓝） |

![0.3 秒自动扫描回执](previews/v2-auto-scan.png)

## 2.0 新特性：1 句话自动安装（推荐）

不再需要手动挑文件、改 JSON、配开关。把下面这句话直接发给你正在用的 AI（Claude Code / Codex / Antigravity 等）：

**单装任务栏 AI 额度进度条 2.0：**
```text
帮我安装 https://github.com/erdou9968/usage-monitor-themes 里的任务栏 AI 额度进度条 2.0，按仓库里的 SKILL.md 自动扫本机已登录的 AI 并配好。
```

**合体一键装（统一 AI 收件箱 `ai-inbox` + 任务栏进度条 2.0）：**
```text
帮我依次安装这两个 Skill 并按各自的 SKILL.md 自动配好：
1. https://github.com/erdou9968/ai-inbox
2. https://github.com/erdou9968/usage-monitor-themes
```

AI 会自动执行 `scripts/setup.py install`：
- **自动扫描本机已登录的 Gemini / Claude / Codex**（只检测凭据存在与最近活跃度，不读取密钥内容）；
- **智能决定行数**：1 家单行居中，2 家双行堆叠，3 家全装自动选最近最常用的 2 家防塞爆任务栏（随时可一句话切换组合或改成 3 行）；
- **专属品牌色 + 10 格淡入 + 工字节奏线**：Gemini 蓝紫 `#8B7CFF`、Claude 暖橘 `#FF986F`、Codex 天蓝 `#6AB9FF`（浅色任务栏 `#338FF2`），自动适配深浅任务栏；
- **自由拖动 + 开机自启**：默认贴在任务栏右侧且解锁可拖动，同时配好开机自启。

### 常用一句话微调

- 「帮我把任务栏进度条换成 Claude + Gemini」→ `python scripts/setup.py install --providers claude,gemini`
- 「帮我把三家全挂上去」→ `python scripts/setup.py install --max-rows 3`
- 「看看进度条当前状态」→ `python scripts/setup.py status`
- 「卸载还原任务栏进度条」→ `python scripts/setup.py uninstall`

---

## 手动安装（1.0 兼容）

1. 安装底层程序 [Claude Code Usage Monitor](https://github.com/CodeZeno/Claude-Code-Usage-Monitor)（MIT 协议，Windows 10/11）：

   ```
   winget install CodeZeno.ClaudeCodeUsageMonitor
   ```

2. 在程序设置里启用需要显示的 AI。
3. 下载本仓库里的 [`themes/F-逐段预警渐变/31-逐段淡入-十格-软件色.json`](themes/F-逐段预警渐变/31-逐段淡入-十格-软件色.json)。
4. 打开 Usage Monitor → 主题工作室 → 点主题栏右侧的"导入…" → 选择这个 JSON → 在预览里看效果 → 点"实时应用"。

## 位置偏了怎么办

2.0 默认解锁 `lock_taskbar`，直接在任务栏上按住进度条左右拖动即可自动吸附。

如需微调垂直像素：主题把组件高度固定为 48 像素（Win11 任务栏标准高度），内容在里面上下居中。在主题工作室里选中 `Provider stack`，改它的 Y：数字加大，组件下移；减小，上移。

`我的电脑_125缩放微调/` 里是在 125% 缩放的屏幕上多下移 2 像素的历史主题文件，125% 缩放可以直接参考。

## 想自己改

把 [`AI提示词_定制主题.md`](AI提示词_定制主题.md) 里的提示词和你的 JSON 一起发给任何 AI，再写上想要的改动。

## 节奏线（工字细竖线）

进度条上多了一根工字形的细竖线，叫节奏线。它回答一个问题：**我用额度的速度，比时间过得快还是慢？**

- 进度条显示 5 小时额度还剩多少。
- 节奏线标出这 5 小时的窗口里**时间还剩多少**：刚重置时在最右端，随时间向左走，快重置时走到最左端。
- 进度条的右端**超出**节奏线：额度剩得比时间多，节奏稳，放心用。
- 进度条的右端**落在节奏线左边**：额度花得比时间走得快，照这个速度撑不到重置，该慢一点了。
- 两者对齐：刚好匀速。

## 更多历史样式（1.0 归档）

![推荐样式](previews/主推-真实截图.png)

| 预览（示意图） | 文件 | 特点 |
|---|---|---|
| **A-基础** | | |
| ![01-点条-双-剩余](previews/01-点条-双-剩余.png) | [`01-点条-双-剩余.json`](themes/A-基础/01-点条-双-剩余.json) | 圆点区分软件；左：5 小时剩余 / 距重置，中：连续进度条（带 50% 中线），右：周剩余 / 距重置 |
| ![02-点条-双-已用](previews/02-点条-双-已用.png) | [`02-点条-双-已用.json`](themes/A-基础/02-点条-双-已用.json) | 同上，数字改显示"已用" |
| ![03-点条-仅Claude-剩余](previews/03-点条-仅Claude-剩余.png) | [`03-点条-仅Claude-剩余.json`](themes/A-基础/03-点条-仅Claude-剩余.json) | 只显示 Claude 一行 |
| ![04-点条-仅Claude-已用](previews/04-点条-仅Claude-已用.png) | [`04-点条-仅Claude-已用.json`](themes/A-基础/04-点条-仅Claude-已用.json) | 只显示 Claude 一行，已用 |
| ![05-点条-仅Codex-剩余](previews/05-点条-仅Codex-剩余.png) | [`05-点条-仅Codex-剩余.json`](themes/A-基础/05-点条-仅Codex-剩余.json) | 只显示 Codex 一行 |
| ![06-点条-仅Codex-已用](previews/06-点条-仅Codex-已用.png) | [`06-点条-仅Codex-已用.json`](themes/A-基础/06-点条-仅Codex-已用.json) | 只显示 Codex 一行，已用 |
| **B-进度条形式** | | |
| ![07-细线](previews/07-细线.png) | [`07-细线.json`](themes/B-进度条形式/07-细线.json) | 2 像素细线，最低调 |
| ![08-粗条](previews/08-粗条.png) | [`08-粗条.json`](themes/B-进度条形式/08-粗条.json) | 圆角粗条，更醒目 |
| ![09-十格](previews/09-十格.png) | [`09-十格.json`](themes/B-进度条形式/09-十格.json) | 10 格分段，像电量 |
| ![10-圆点串](previews/10-圆点串.png) | [`10-圆点串.json`](themes/B-进度条形式/10-圆点串.json) | 12 个小点串成一条 |
| ![11-五段胶囊](previews/11-五段胶囊.png) | [`11-五段胶囊.json`](themes/B-进度条形式/11-五段胶囊.json) | 5 个胶囊 |
| ![12-双层条-5h加周](previews/12-双层条-5h加周.png) | [`12-双层条-5h加周.json`](themes/B-进度条形式/12-双层条-5h加周.json) | 上粗条 5 小时，下细条周额度，一条里看两个额度 |
| ![13-预警变色](previews/13-预警变色.png) | [`13-预警变色.json`](themes/B-进度条形式/13-预警变色.json) | 整条在剩余低于 30% 变黄、低于 10% 变红 |
| ![14-纯文字无条](previews/14-纯文字无条.png) | [`14-纯文字无条.json`](themes/B-进度条形式/14-纯文字无条.json) | 没有进度条，最窄；周额度字更淡 |
| ![15-单行并排](previews/15-单行并排.png) | [`15-单行并排.json`](themes/B-进度条形式/15-单行并排.json) | 两个软件并排成一行，高度只占一行 |
| **C-带标识** | | |
| ![16-文字标注](previews/16-文字标注.png) | [`16-文字标注.json`](themes/C-带标识/16-文字标注.json) | 圆点换成 Claude / Codex 文字 |
| ![17-字母徽标](previews/17-字母徽标.png) | [`17-字母徽标.json`](themes/C-带标识/17-字母徽标.json) | 圆角方块里放字母 C / X |
| ![18-符号标识](previews/18-符号标识.png) | [`18-符号标识.json`](themes/C-带标识/18-符号标识.json) | 用符号 ✻ 和 >_ 标识 |
| **D-进度条显示周额度** | | |
| ![19-点条-周条-剩余](previews/19-点条-周条-剩余.png) | [`19-点条-周条-剩余.json`](themes/D-进度条显示周额度/19-点条-周条-剩余.json) | 进度条改显示周额度 |
| ![20-点条-周条-已用](previews/20-点条-周条-已用.png) | [`20-点条-周条-已用.json`](themes/D-进度条显示周额度/20-点条-周条-已用.json) | 进度条显示周额度，已用 |
| ![21-粗条-周条-剩余](previews/21-粗条-周条-剩余.png) | [`21-粗条-周条-剩余.json`](themes/D-进度条显示周额度/21-粗条-周条-剩余.json) | 粗条，进度条显示周额度 |
| ![22-十格-周条-剩余](previews/22-十格-周条-剩余.png) | [`22-十格-周条-剩余.json`](themes/D-进度条显示周额度/22-十格-周条-剩余.json) | 十格，进度条显示周额度 |
| ![23-预警变色-周条-剩余](previews/23-预警变色-周条-剩余.png) | [`23-预警变色-周条-剩余.json`](themes/D-进度条显示周额度/23-预警变色-周条-剩余.json) | 整条预警变色，按周额度 |
| **F-逐段预警渐变** | | |
| ![26-逐段预警-十格](previews/26-逐段预警-十格.png) | [`26-逐段预警-十格.json`](themes/F-逐段预警渐变/26-逐段预警-十格.json) | 10 格，每格固定一个颜色：最后 1 格红，接下来 2 格黄，其余绿。剩余越少，只剩红黄格 |
| ![27-逐段渐变-十格](previews/27-逐段渐变-十格.png) | [`27-逐段渐变-十格.json`](themes/F-逐段预警渐变/27-逐段渐变-十格.json) | 10 格，每格颜色从红渐变到橙黄再到绿 |
| ![28-连续渐变条-二十段](previews/28-连续渐变条-二十段.png) | [`28-连续渐变条-二十段.json`](themes/F-逐段预警渐变/28-连续渐变条-二十段.json) | 20 个紧挨的小段，看起来是一条红到绿的连续渐变条 |
| ![29-逐段预警-五胶囊](previews/29-逐段预警-五胶囊.png) | [`29-逐段预警-五胶囊.json`](themes/F-逐段预警渐变/29-逐段预警-五胶囊.json) | 5 个胶囊，红、橙、黄、黄绿、绿 |
| ![30-逐段渐变-圆点串](previews/30-逐段渐变-圆点串.png) | [`30-逐段渐变-圆点串.json`](themes/F-逐段预警渐变/30-逐段渐变-圆点串.json) | 12 个圆点，红到绿渐变 |
| ![31-逐段淡入-十格-软件色](previews/31-逐段淡入-十格-软件色.png) | [`31-逐段淡入-十格-软件色.json`](themes/F-逐段预警渐变/31-逐段淡入-十格-软件色.json) | 10 格，用各自软件的颜色由浅到深（推荐） |
| ![32-逐段渐变-十格-周条](previews/32-逐段渐变-十格-周条.png) | [`32-逐段渐变-十格-周条.json`](themes/F-逐段预警渐变/32-逐段渐变-十格-周条.json) | 同 27，进度条显示周额度 |
| **G-节奏线** | | |
| ![33-节奏线-连续条](previews/33-节奏线-连续条.png) | [`33-节奏线-连续条.json`](themes/G-节奏线/33-节奏线-连续条.json) | 连续进度条 + 节奏线（工字形竖线），看"额度剩得快还是时间走得快" |
| ![34-节奏线-逐段淡入十格](previews/34-节奏线-逐段淡入十格.png) | [`34-节奏线-逐段淡入十格.json`](themes/G-节奏线/34-节奏线-逐段淡入十格.json) | 31 推荐样式 + 节奏线 |
| ![35-节奏线-十格](previews/35-节奏线-十格.png) | [`35-节奏线-十格.json`](themes/G-节奏线/35-节奏线-十格.json) | 09 十格 + 节奏线 |
| ![36-节奏线-预警变色](previews/36-节奏线-预警变色.png) | [`36-节奏线-预警变色.json`](themes/G-节奏线/36-节奏线-预警变色.json) | 13 预警变色 + 节奏线（去掉了 50% 中线） |
| ![37-节奏线-逐段预警十格](previews/37-节奏线-逐段预警十格.png) | [`37-节奏线-逐段预警十格.json`](themes/G-节奏线/37-节奏线-逐段预警十格.json) | 26 逐段预警十格 + 节奏线 |

## 说明

- 本仓库含 2.0 自动配置脚本与主题文件，不含底层程序本体，底层程序归 CodeZeno/Claude-Code-Usage-Monitor。
- 许可证：[MIT](LICENSE)。
