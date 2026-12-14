# 老旧字体模块升级

将旧版 Magisk / KernelSU 字体模块升级为基于 **MFGA + OverlayFS** 方案的高质量模块。

支持 KernelSU Next + meta-overlayfs，跨设备 / AI 工具兼容。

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
2. 下载 `fonts-ref.zip` 放到 `assets/fonts-ref.zip`
3. 在 MCP 配置中添加指向该目录的 filesystem MCP server
4. 参考 `SKILL.md` §通用流程，逐步操作

### 纯手动使用

1. 下载 `fonts-ref.zip` 放到 `assets/fonts-ref.zip`
2. 参考 `SKILL.md` §通用流程，手动运行各脚本

## 字体包下载

由于体积较大（约 107MB），参考字体包单独提供 Release 下载：

👉 **[fonts-ref.zip](https://github.com/njzyshare/old-font-module-upgrade/releases/latest/download/fonts-ref.zip)**

下载后放到 `assets/fonts-ref.zip`。

## 项目结构

```
.
├── SKILL.md            # AI 工具指令文件（核心）
├── README.md            # 本项目说明
├── scripts/
│   └── extract_fonts.py # 旧模块分析脚本
├── assets/
│   ├── templates/       # MFGA 基础设施模板
│   └── fonts-ref.zip    # 参考字体包（大文件，独立下载）
├── samples/
│   └── old-module/      # 旧版模块样例（供测试/参考）
└── .gitignore
```

## 授权

基于 MFGA (MakeFontsGreatAgain) 项目二次开发。
