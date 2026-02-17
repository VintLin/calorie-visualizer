---
name: calorie-visualizer
description: AI-powered diet tracking with photo recognition and visual reporting. Track calories, macros, and weight with local SQLite storage and Mermaid visualizations.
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

**Calorie Visualizer** is an AI-powered nutrition tracking engine designed for OpenClaw. It transforms meal photos and natural language descriptions into structured nutritional data and visual reports.

## ✨ Key Features

- 📸 **Multi-modal Logging** - Send a photo of your meal or describe it in natural language. The AI handles the estimation.
- 📊 **Visual Trend Reporting** - Generates Mermaid-based charts for calorie trends and macro distribution.
- 👤 **Smart Profiling** - Automatically calculates your TDEE (Total Daily Energy Expenditure) by reading `USER.md`.
- 🔄 **Polite Inquiry** - If profile data is missing, the skill gently asks for details until you provide them or opt-out.
- 🔒 **Privacy First** - All food logs, weight data, and calorie history are stored in a local SQLite database.
- ⚡ **Zero-Config Goal Setting** - Sets your daily targets automatically based on your physical stats.

## 🚀 Quick Start

### Log Food by Text
```bash
"I had a chicken sandwich for lunch, about 450 calories and 30g protein."
```

### Log Food by Photo
1. Send a photo of your meal.
2. The Agent will analyze the photo and use the `add` command with the `--photo` flag.

### Check Progress
```bash
"Show me my calorie summary for today."
```

### Visual Report
```bash
"Generate a visual report of my calorie intake for the last week."
```

## 🛠 Project Structure

```
calorie-visualizer/
├── scripts/
│   └── calorie_visualizer.py   # Core CLI and logic engine
├── SKILL.md                    # Skill definition
├── README.md                   # User documentation
├── package.json                # Metadata and dependencies
├── CHANGELOG.md                # Version history
└── calorie_data.db             # Local SQLite database (auto-generated)
```

## 🧠 How It Works

1. **Input Parsing**: Accepts natural language or image paths.
2. **Profile Mapping**: Reads `USER.md` (Height, Weight, Age, Gender) to calculate BMR and TDEE using the Mifflin-St Jeor formula.
3. **Estimation**: Uses LLM Vision/Knowledge to estimate calories/macros from photos or vague descriptions.
4. **Persistence**: Stores normalized data in a local SQLite DB.
5. **Visualization**: Generates Mermaid syntax for trend lines and charts, which are rendered by the OpenClaw agent.

## 📝 Troubleshooting

- **TDEE Calculation Missing**: Ensure `USER.md` contains entries like `身高: 175cm` and `体重: 70kg`.
- **Photo Recognition Errors**: Ensure the image is clear and the food is the primary subject. Large plates/cutlery help the AI estimate scale.
- **Database Locked**: Ensure no other process is holding a lock on `calorie_data.db`.
- **Privacy Mode**: If you want to stop the Agent from asking for profile data, run:
  `python3 scripts/calorie_visualizer.py config user_refused_profile True`

## 🔒 Privacy & Security

- **Local Storage**: All nutritional data is stored locally on your machine.
- **No External Sync**: This skill does not automatically sync your data to cloud health services (Apple Health/Google Fit) unless you explicitly add a skill for that purpose.
- **Redaction**: Avoid including sensitive personal identifiers in food names or photo filenames if you plan to share your logs.

## 📄 License
MIT
