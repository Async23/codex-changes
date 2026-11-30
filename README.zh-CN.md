# Codex Changes

[![CI](https://github.com/Async23/codex-changes/actions/workflows/ci.yml/badge.svg?style=flat-square)](https://github.com/Async23/codex-changes/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Async23/codex-changes?style=flat-square)](https://github.com/Async23/codex-changes/releases/latest)
[![Go](https://img.shields.io/badge/Go-1.25%2B-00ADD8?style=flat-square&logo=go&logoColor=white)](go.mod)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

[English](README.md) · **简体中文**

在终端里按文件浏览 OpenAI Codex 会话的修改历史，**无需 Git**。

在非 Git 目录、主目录或多子会话中使用 Codex 后，想要核对到底改过哪些文件，通常只能一轮轮翻聊天记录。`codex-changes` 通过 Codex 官方只读 `app-server` 协议读取会话及子会话修改记录，整理成类似 Yazi 的分层米勒列文件浏览器，并提供语法着色与词级高亮 diff。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/diff-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/diff-light.svg" />
  <img alt="Codex Changes 终端界面与词级语法高亮 diff（合成演示数据）" src="docs/media/diff-light.svg" width="100%" />
</picture>

## 交互演示

![Codex Changes 交互操作演示（合成数据）](docs/media/demo.gif)

## 快速开始

### 一键安装预编译二进制（macOS / Linux，无需安装 Go）

自动匹配系统与架构（`darwin`/`linux`、`arm64`/`amd64`），核验 `checksums.txt` 的 SHA-256 摘要后安装到 `~/.local/bin/codex-changes`：

```bash
curl -fsSL https://raw.githubusercontent.com/Async23/codex-changes/main/install.sh | sh
```

指定版本或安装目录：

```bash
VERSION=v0.3.0 INSTALL_DIR=/usr/local/bin \
  curl -fsSL https://raw.githubusercontent.com/Async23/codex-changes/main/install.sh | sh
```

### 或通过 Go 1.25+ 安装

```bash
go install github.com/Async23/codex-changes/cmd/codex-changes@latest
```

也可以直接从 [GitHub Releases](https://github.com/Async23/codex-changes/releases/latest) 下载各平台预编译压缩包。

### 零依赖立即试用（无需安装 Codex）

```bash
codex-changes --demo
# 查看包含 SVG / TypeScript / JSON 的语法与词级 diff 演示：
codex-changes --demo --thread demo-diff --file overview.svg
```

### 查看本机 Codex 历史

需要本机已安装支持 `app-server` 的 [Codex CLI](https://github.com/openai/codex)：

```bash
codex-changes
```

在已有历史的项目或其子目录中启动时，直接进入该项目的会话列表；其他目录显示全部项目。显式传入的 `--thread` 与 `--file` 始终优先。

## 核心特点

- **不依赖 Git，自动汇总子会话**：按历史记录还原新建、更新、移动和删除的文件改动，支持非 Git 目录、已删除文件及从 `$HOME` 启动的会话，并校验父子归属关系合并子会话改动。
- **Yazi 风格六层米勒列导航**：按「项目 → 会话 → 目录 → 文件 → 修改记录 → 差异块」逐层展开（同屏最多三栏），自适应父栏与当前栏宽度，支持各层级独立排序（`,`）、行信息切换（`m`）与当前栏筛选（`/`）。
- **清晰易读的终端 diff**：整行红绿浅底色、变化词语深色高亮、新增与上下文语法着色、中文与组合字符安全换行，随时切换单栏 / 并排（`v`）与单块 / 完整连续时间线（`c`）。
- **严格只读协议**：仅通过白名单调用 `codex app-server` 的只读接口（`initialize`、`thread/list`、`thread/read`、`thread/turns/list`），不读取私有 SQLite/JSONL、不调用模型、不执行历史命令，并拒绝未预期服务端请求。
- **支持无界面检查**：提供 `codex-changes check --thread <id> [--file <path>]` 输出 JSON 统计与告警，便于脚本校验。

## 界面预览

以下截图均自动跟随 GitHub 明暗主题切换，且全部由 `--demo` 合成数据生成。

**多项目与米勒列导航（支持非 Git 目录与子会话汇总）**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/miller-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/miller-light.svg" />
  <img alt="多项目与目录米勒列导航及子会话汇总" src="docs/media/miller-light.svg" width="100%" />
</picture>

**跨轮次连续文件时间线与并排 Diff（`c` + `v`）**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/timeline-split-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/timeline-split-light.svg" />
  <img alt="连续多轮时间线与并排差异视图" src="docs/media/timeline-split-light.svg" width="100%" />
</picture>

**各层级独立排序与行信息底部浮层（`,` / `m`）**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/menu-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/menu-light.svg" />
  <img alt="层级排序浮层菜单" src="docs/media/menu-light.svg" width="100%" />
</picture>

## 常用按键

| 按键 | 功能 |
| --- | --- |
| `h` / `l`、方向键、`Enter`、`Esc` | 返回 / 进入层级 |
| `j` / `k`、`↑` / `↓` | 移动选择项 |
| `J` / `K` | 直接滚动右侧 diff 预览（无需切焦点） |
| `/` 或 `f` | 筛选当前高亮栏（`Esc` 清除） |
| `,` / `m` | 打开当前栏排序 / 行信息菜单 |
| `c` | 切换单块 diff 与文件连续时间线 |
| `v` / `w` / `t` | 切换并排 / 自动换行 / 主题（跟随终端 → 深色 → 浅色） |
| `[` / `]` | 跳到上一条 / 下一条修改 |
| `s` / `y` | 切换会话 / 复制文件完整路径 |
| `?` / `q` | 帮助 / 退出 |

## 统计范围

数据来自本机 Codex 历史中已记录且执行成功（`status=completed`）的 `fileChange` 条目；通过 shell 脚本或外部工具写入且未留下 `fileChange` 的修改无法还原。增删行数为历次修改的累计值，不代表相对当前磁盘文件的净变化。

## 文档

- [English README](README.md)
- [使用说明](docs/usage.md)：完整操作、排序与行信息菜单、启动参数、偏好路径与统计边界
- [开发说明](docs/development.md)：模块结构、协议边界、diff 渲染流水线与测试说明

## 许可证

[MIT](LICENSE)。这是独立社区项目，与 OpenAI 无隶属关系。
