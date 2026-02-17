---
name: calorie-visualizer
description: 本地热量记录与可视化报告（记录后自动更新并返回图片）
metadata:
  openclaw:
    emoji: "📊"
    os:
      - darwin
      - linux
    requires:
      bins:
        - python3
---

# Calorie Visualizer

用于饮食记录与可视化分析的本地技能。

## 核心逻辑

1. 用户发送食物文字或图片（由上层识别热量/蛋白后调用 `add`）。
2. `add`（或 `add-food` 本地查表）写入 `calorie_data.db`。
3. 写入成功后自动调用 `visual_renderer.py` 生成最新报告图。
4. 输出 `REPORT_IMAGE:<path>`，供会话层自动回传图片。

## 目标热量策略（优先级）

1. `config.daily_goal`（手动设置）
2. `USER.md` 推算 TDEE
3. 若用户明确拒绝提供身体信息：仅记录，不追问
4. 都不可用时：默认预算由渲染层使用 `2000 kcal`

## CLI 命令

```bash
# 记录一条（直接给热量）
python3 scripts/calorie_visualizer.py add "食物名" 500 25 [--photo /path/to/image.jpg]

# 记录一条（本地食物库查表）
python3 scripts/calorie_visualizer.py add-food "赛百味鸡腿排三明治" --multiplier 1.0

# 今日汇总
python3 scripts/calorie_visualizer.py summary

# 手动生成报告图
python3 scripts/calorie_visualizer.py report

# 设置配置
python3 scripts/calorie_visualizer.py config daily_goal 2000
python3 scripts/calorie_visualizer.py config user_refused_profile True
```

## 安装依赖（发布给他人时）

```bash
cd skills/calorie-visualizer
python3 -m pip install -r requirements.txt
```

- Python 库：`html2image`、`Pillow`
- 在线补全：可选 USDA API（设置 `USDA_API_KEY`）
- 数据库：SQLite（Python 内置，无需额外安装）
- 渲染：需要系统可用 Chromium/Chrome（由 html2image 调用）

## 数据存储

- `calorie_data.db`（本地 SQLite）
- 不默认同步到外部服务
