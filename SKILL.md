---
name: usage-monitor-themes
description: 任务栏 AI 额度进度条 2.0（usage-monitor-themes）：1 句话发给 AI，不到 1 秒自动扫出本机已登录的 Gemini / Claude / Codex，按最近使用频次智能选出最常用的 1–2 家，生成品牌色 10 格淡入 + 节奏线任务栏进度条并自动配好底座与开机自启。用户要求安装/配置任务栏 AI 额度进度条、切换显示的 AI 组合、修改条数或颜色、查看状态或卸载还原时触发。
---

命令入口：`python <本文件所在目录>/scripts/setup.py`（若环境用 `python3` 或 `py -3` 请按需替换）。

- **首次安装 / 自动配置**：不要中途抛选择题打断用户，直接运行 `install` 完成全盘扫描、底座检查、主题生成、`settings.json` 合并写入与开机自启配置。拿到返回的 JSON 后，用平时聊天的自然口吻极简汇报 3 件事：
  1. 扫描耗时与检出的 AI（结合 `elapsed_ms` / `elapsed_sec`、`detected_providers` 与 `selected_providers`，例如“刚用 0.0X 秒扫出你本机登录了 Gemini、Codex、Claude，自动帮你挂了最近最常用的 Gemini + Codex 两条”）；
  2. 进度条默认嵌在任务栏右侧，支持鼠标直接按住自由拖动并自动吸附（已自动开启可拖动状态；若底座刚装好还没启动，提醒用户运行或代为启动 `Claude Code Usage Monitor`）；
  3. 后续想换显示哪两家、改成单行/三行，或者调整颜色，直接一句话说一声就行。
- **换组合 / 改条数 / 改颜色**：
  - 换显示哪几家：运行 `install --providers gemini,claude`（支持 `gemini`、`claude`、`codex` 任意组合）；
  - 改为显示 3 条或只显 1 条：运行 `install --max-rows 3` 或 `install --max-rows 1`；
  - 想跳过 WinGet 检测加速切换：加 `--skip-winget`。
- **查状态 / 卸载**：查状态跑 `status`；卸载还原跑 `uninstall`（移除自启快捷方式与自动生成的主题并还原原始 `settings.json`，绝不删除用户备份）。
