---
name: calorie-visualizer
description: Track daily calorie and protein intake via photo or text, and generate visual reports. Use when user mentions food they ate, wants to know remaining calories, or asks for a visual report. Stores data in SQLite.
metadata: { "openclaw": { "emoji": "📊", "requires": { "python": ">=3.7" } } }
---

# Calorie Visualizer

AI-powered diet tracking with photo recognition and visual reporting.

## Features

- **Multi-modal Input**: Support both text and photo-based food logging.
- **Photo Intelligence**: Store meal photos and extract nutritional info (via LLM integration).
- **Visual Reports**: Generate Mermaid charts for热量 trends and macro distribution.
- **Local Database**: SQLite-based storage for privacy and speed.

## Usage

### Adding Food (Text)
```bash
python scripts/calorie_visualizer.py add "chicken breast" 165 31
python scripts/calorie_visualizer.py add "banana" 100 1
```

### Adding Food (Photo)
```bash
python scripts/calorie_visualizer.py add-photo /path/to/meal.jpg
```
*Note: This stores the photo path. The agent will use LLM to analyze the photo content.*

### Viewing Today's Summary
```bash
python scripts/calorie_visualizer.py summary
```

### Generating Visual Report
```bash
python scripts/calorie_visualizer.py report
```
Generates a Mermaid chart code for daily/weekly trends.

### Setting Goals
```bash
python scripts/calorie_visualizer.py goal 2000
```

### Weight Tracking
```bash
python scripts/calorie_visualizer.py weight 175
```

## Database Schema

**entries**
- id (INTEGER)
- date (TEXT)
- food_name (TEXT)
- calories (INTEGER)
- protein (INTEGER)
- photo_path (TEXT) - Nullable
- created_at (TIMESTAMP)

**daily_goal**
- id (INTEGER)
- calorie_goal (INTEGER)

**weight_log**
- id (INTEGER)
- date (TEXT)
- weight_lbs (REAL)

## Agent Instructions

**Important:** The skill is located at `workspace/skills/calorie-visualizer/`.

### 1. 获取用户身体数据 (User Profiling)
本 Skill 采用“主动检索 + 礼貌询问”的逻辑：
1. **自动读取**: 每次运行都会尝试解析 `/Users/voter/.openclaw/workspace/USER.md` 中的身高、体重、年龄、性别等信息。
2. **缺省处理**: 若 `USER.md` 数据缺失且用户未明确拒绝，Agent 将在反馈中包含一条轻量提示，询问是否提供参数以计算 TDEE。
3. **拒绝处理**: 若用户回复“不要再问了”或“不想提供”，Agent 应执行 `python scripts/calorie_visualizer.py config user_refused_profile True`，之后将不再主动询问，仅保持纯工具属性。

### 2. 照片记录逻辑 (Photo Logging)
1. **录入路径**: `python3 workspace/skills/calorie-visualizer/scripts/calorie_visualizer.py add "食物名" 热量 蛋白质 --photo "图片路径"`
2. **分析步骤**: 
    - 接收图片后，Agent 需调用 Vision 能力识别食物种类与分量（以餐具为参照）。
    - 结合识别结果计算热量/蛋白质。
    - 调用 `add` 命令并带上 `--photo` 参数完成入库。

### 3. 可视化报告 (Reporting)
- 运行 `python3 workspace/skills/calorie-visualizer/scripts/calorie_visualizer.py report` 获取 Mermaid 趋势图。
- Agent 需将输出的 Mermaid 代码渲染为图表呈现给用户。
