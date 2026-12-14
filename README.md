# 老旧字体模块升级

将旧版 Magisk / KernelSU 字体模块升级为基于 **MFGA 17.1.1 + OverlayFS** 方案的高质量模块。

支持 KernelSU Next + meta-overlayfs，跨设备 / AI 工具兼容。

**结构一句话**：壳 = 官方 MFGA 17.1.1 包（脚本 / WebUI / Emoji / zygisk 原样不动），只换四样 —— `fonts.xml`、字体、`module.prop` 的版本两行、`lang` 四语言通知署名。A/B 的唯一差异是 `sans-serif` 段怎么调英文。

## 安装方式

### WorkBuddy / Codex / 兼容 AI 工具

在 AI 对话框输入以下命令即可安装：

```
/clawhub install https://github.com/njzyshare/old-font-module-upgrade
```

> **clawhub** 是 WorkBuddy / Codex 的官方 Skill 管理 CLI，也可通过 `/skill` 或聊天输入框的"+"菜单安装。

安装后，在对话框中输入：

```
/老旧字体模块升级 <旧模块路径>
```

或直接描述：`帮我把这个旧字体模块升级一下`

### Claude Desktop / 其他标准 MCP 客户端

1. 克隆本仓库到本地：
   ```bash
   git clone https://github.com/njzyshare/old-font-module-upgrade.git
   ```
2. 核心校验包随仓库提供（`assets/fonts-ref-core.zip`，3.6 MB），无需单独下载；本地另有完整模具 `assets/fonts-ref.zip`（220 MB）
3. 在 MCP 配置中添加指向该目录的 filesystem MCP server
4. 参考 `SKILL.md` §通用流程，逐步操作

### 纯手动使用

1. 确认 `assets/fonts-ref-core.zip` 或 `assets/fonts-ref.zip` 至少一个在（前者仓库自带）
2. 参考 `SKILL.md` §通用流程，手动运行各脚本

## 字体包

分两个包，职责不同：

| 包 | 内容 | 分发方式 |
|---|---|---|
| `assets/fonts-ref.zip` | **完整参照模具**：35 个字体 / 220 MB。旧模块能拿到的（中文字槽、`en*.ttf`）不放，其余全在——Roboto、补字、Emoji、Unicode 全套 | 本地 + `_备查/` + [Release 下载](https://github.com/njzyshare/old-font-module-upgrade/releases/download/fonts-ref-full-20261215/fonts-ref-full.zip)，**不进 git**（220 MB 太大） |
| `assets/fonts-ref-core.zip` | **核心校验包**：9 个字体 / 3,818,863 B。只有校验器真正读的文件 | **随仓库分发**，clone 下来即可用 |

`build_fonts_xml.py` 默认优先完整模具，缺失时自动降级到核心包；两者 A/B 校验均 PASS。

核心包内容：

| 文件 | 用途 |
|---|---|
| `Roboto-Regular.ttf`（2,339,068 B，真可变，轴 `ital`/`wdth`/`wght`） | 方案A 的 `sans-serif` 度量尺，**必须是这个真字体** |
| `en100/300/400/500/700/900.ttf`（真静态，拉丁 58/58） | 方案B 的英文字体与校验依据 |
| `RobotoFlex-Regular.ttf` / `SysSans-En-Regular.ttf` | `fonts.xml` 其余 family 对照（不参与校验）|

> 🔴 **唯一不能用的是 Release 上那个旧 `fonts-ref.zip`（112 MB，2026-05-28）。** 那版 `Roboto-Regular.ttf` 只有 3,200 B（空壳，`name=MiSans`、无 `fvar`、cmap 2 条，与 `Roboto-Bold.ttf` 同一个文件），方案A 稳定报「静态字体却被加 axis」而 FAIL（实测 `RC=1`）。本地 220 MB 模具里这份是 2,339,068 B 真可变，能过。
>
> 为什么核心包要随仓库分发：旧版把参考包 `.gitignore` 掉，clone 出来的 skill 必然没有它，而当时校验器在「包为空」时静默跳过存在性校验——防错机制在最需要时失效。3.6 MB 的核心包入库后这条路堵死。

**补字/Emoji 不依赖旧模块完整**：它们来自官方 17.1.1 壳（`system/fonts/` 29 个字体 / 272 MB），出包时原样搬运。用只有 `module.prop` + 一个 `400.ttf`（17.6 MB）的残缺旧模块实测，成品 190.9 MB / 89 项，29 个壳字体一个不少、逐字节一致，只有 `200/300/400/700.ttf` 四槽按规则替换。

## 项目结构

```
.
├── SKILL.md                    # AI 工具指令文件（核心）
├── README.md                   # 本项目说明
├── scripts/
│   ├── extract_fonts.py        # 旧模块分析（真身检测 + 方案推荐）
│   └── build_fonts_xml.py      # 按方案生成 fonts.xml + 硬性校验（出包必跑）
├── assets/
│   ├── templates/              # MFGA 17.1.1 全套壳（脚本/WebUI/lang/zygisk/bin）
│   ├── fonts-ref.zip           # 完整参照模具（220 MB / 35 字体，本地保留，不进 git）
│   └── fonts-ref-core.zip      # 核心校验包（3.6 MB / 9 字体，随仓库分发）
├── samples/
│   └── old-module/             # 旧版模块样例（脱敏，供参考）
└── .gitignore
```

## 授权

基于 MFGA (MakeFontsGreatAgain) 项目二次开发。
