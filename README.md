# Calorie Visualizer 📊

AI-powered diet tracking with photo recognition and visual reporting for OpenClaw.

## Overview

**Calorie Visualizer** is a personal nutrition assistant that lives in your OpenClaw workspace. It takes the friction out of calorie counting by allowing you to log meals through photos or natural language, providing instant feedback and long-term visual trends.

## Features

- ✅ **Photo-to-Nutrition**: Send a photo, get an estimate. Uses AI vision to identify foods and portions.
- ✅ **Natural Language Input**: "A latte and a croissant" -> 450 kcal. No searching through databases.
- ✅ **Automated TDEE**: Integrates with your `USER.md` profile to set realistic daily targets.
- ✅ **Visual Analytics**: Weekly trend charts and daily progress bars.
- ✅ **Privacy-Centric**: 100% local SQLite storage. Your data never leaves your machine.

## Installation

```bash
clawhub install VintLin/calorie-visualizer
```

## Setup

The skill automatically attempts to read your physical stats from `USER.md`. Ensure your profile includes:
- Height (e.g., `身高: 175cm`)
- Weight (e.g., `体重: 70kg`)
- Age (e.g., `年龄: 28`)
- Gender (e.g., `性别: 男`)

## Usage

### Logging
- **Text**: `I ate a 500 calorie burger.`
- **Photo**: Attach an image of your meal to the chat.

### Commands
- `summary`: Get today's intake vs goal.
- `report`: Generate a 7-day trend chart.
- `weight <lbs>`: Log your current weight.

## Developer

Developed by **VintLin**.

## License

MIT
