---
name: 老旧字体模块升级
description: 将老旧Magisk/KSU字体模块升级为基于MFGA+OverlayFS方案的高质量模块。支持方案1空壳Roboto（含中英公用/中英分离双分支）、方案2强制映射中英文字体修复小米澎湃OS天气APP界面排版错乱、方案3智能自动决策。可用于KernelSU Next + meta-overlayfs，跨设备/AI工具。
agent_created: true
---

# 老旧字体模块升级

将旧版字体模块升级为 MFGA 方案模块，在 KernelSU Next + meta-overlayfs 下工作。

## 常规指令

```
/老旧字体模块升级 <旧模块路径>              # 快速升级（自动方案3）
/老旧字体模块升级 <旧模块路径> --scheme 1    # 指定方案1
/老旧字体模块升级 <旧模块路径> --scheme 2    # 指定方案2
```

或直接描述：`帮我把这个旧字体模块升级一下`

## 资源说明

- `assets/templates/` — MFGA 基础设施（fonts.xml, customize.sh, search_dirs.sh, lang/, webroot/ 等）
- `assets/fonts-ref.zip` — 参考字体包（中文100-700.ttf、英文en100-900.ttf、Roboto空壳18文件含斜体、RobotoFlex 等所有 fallback 依赖）
- `scripts/extract_fonts.py` — 旧模块分析脚本
- `samples/old-module/` — 旧模块样例（脱敏），含 fonts.xml、config.sh、module.prop 等配置参考

## 方案分支（先选再执行）

### 方案1（空壳Roboto转换方式）
`sans-serif` 族使用空壳 `Roboto-*.ttf`（18文件，各2KB，仅含度量数据）提供行高/间距参数，斜体由 Android 自动合成。分解为两个分支：

**分支A — 中英文公用（MFGA官方方案）：**
- 中文和英文共用同一套 100-900.ttf（中文 TTF 文件已含拉丁字形），英文字形也从中文字体文件取
- fallback 顺序：sans-serif(空壳Roboto) → unnamed(100-900.ttf)
- 无需 en*.ttf 文件，不搬运英文字体可缩小模块体积
- **适用**：字体拉丁字好且不需要适配小米澎湃OS天气界面
- **缺点**：可能造成小米澎湃OS天气APP界面排版错乱

**分支B — 中文有分离（MFGA官方修改版）：**
- 中文用 100-900.ttf，英文用独立 en*.ttf 文件，两者分离
- fallback 顺序：sans-serif(空壳Roboto) → unnamed(en*.ttf) → unnamed(100-900.ttf)
- **en*.ttf 必须放在 100-900.ttf 之前**，否则中文字体的拉丁字形会先命中
- 英文从旧模块读取，无则从 fonts-ref.zip 取
- **适用**：需要英文独立且不需要适配小米澎湃OS天气界面
- **缺点**：可能造成小米澎湃OS天气APP界面排版错乱

### 方案2（真实映射英文字符方式）
`sans-serif` 族直接映射真实英文字体（en*.ttf），**不使用空壳Roboto提供度量参数**。fallback 顺序：sans-serif(en*.ttf) → unnamed(RobotoFlex可变字体) → zh-Hans(100-900.ttf)

**专为修复小米澎湃OS天气APP界面排版错乱设计。** 字符间距依赖字体设计质量。

### 方案3（智能自动方案 — 推荐新手）
自动分析用户文件，通过问答确定最优路线。

## 工作流程

1. **分析模块** → `python scripts/extract_fonts.py <旧模块路径>` → 列出字重让用户选
2. **身份确认** → 问 ID/名称/简介，逐项确认
3. **方案/分支选择** → 告知差异让用户决定
4. **英文处理** → 分支A无需搬运英文（缩小体积），分支B/方案2问是否复用旧模块英文
5. **Fallback** → 问非标准条目是否保留
6. **构建 fonts.xml** → 按方案生成（注意 fallback 顺序）
7. **module.prop** → 模板填入身份信息
8. **通知文本** → 问是否修改，给中文翻译其他语言
9. **输出命名** → `{名称去符号}-{ID}-NJZY-MFGA.zip`

## 注意事项

- font_fallback.xml 由 search_dirs.sh 自动覆盖
- 单字重(仅400)告知用户伪粗体风险
- 方案1两分支均可能造成小米澎湃OS天气APP界面排版错乱
- 分支B的 en*.ttf fallback 必须放在中文 100-900.ttf 之前，否则不生效
- 分支A 不搬运英文文件可缩小模块体积（中文字体已含拉丁字形）
- 模块必须卸载→重启→安装→重启（meta-overlayfs 需刷新）
