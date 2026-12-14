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
2. 参考字体包已随仓库提供（`assets/fonts-ref.zip`，3.6 MB），无需单独下载
3. 在 MCP 配置中添加指向该目录的 filesystem MCP server
4. 参考 `SKILL.md` §通用流程，逐步操作

### 纯手动使用

1. 确认 `assets/fonts-ref.zip` 在（仓库自带，3.6 MB）
2. 参考 `SKILL.md` §通用流程，手动运行各脚本

## 字体包

参考字体包**随仓库分发**：`assets/fonts-ref.zip`（**3,818,863 B ≈ 3.6 MB**，9 个字体），clone 下来即可用，不需要额外下载。

包内只放脚本真正需要的 9 个文件：

| 文件 | 用途 |
|---|---|
| `Roboto-Regular.ttf`（2,339,068 B，真可变，轴 `ital`/`wdth`/`wght`） | 方案A 的 `sans-serif` 度量尺，**必须是这个真字体** |
| `en100/300/400/500/700/900.ttf`（真静态，拉丁 58/58） | 方案B 的英文字体与校验依据 |
| `RobotoFlex-Regular.ttf` / `SysSans-En-Regular.ttf` | `fonts.xml` 其余 family 对照（不参与校验）|

> 🔴 **Release 里的旧 `fonts-ref.zip`（112 MB，2026-05-28）已作废，不要再下载。** 那版里 `Roboto-Regular.ttf` 只有 3,200 B（空壳，`name=MiSans`、无 `fvar`、cmap 2 条，与 `Roboto-Bold.ttf` 是同一个文件），方案A 会稳定报「静态字体却被加 axis」而 FAIL（已实测复现 `RC=1`）。这是包旧了，不是校验器坏了。
>
> 为什么改成随仓库分发：旧版把这个包 `.gitignore` 掉，导致 clone 出来的 skill **必然没有它**，而当时校验器在「包为空」时会静默跳过文件存在性校验 —— 防错机制在最需要它时失效。精简到 3.6 MB 入库后，这条路彻底堵死。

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
│   └── fonts-ref.zip           # 参考字体包（3.6 MB / 9 个字体，随仓库分发）
├── samples/
│   └── old-module/             # 旧版模块样例（脱敏，供参考）
└── .gitignore
```

## 授权

基于 MFGA (MakeFontsGreatAgain) 项目二次开发。
