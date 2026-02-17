# Calorie Visualizer 📊

AI-powered diet tracking with photo recognition and visual reporting.

## Features

- **Multi-modal Input**: Log food via text or by simply sending a photo.
- **Visual Reports**: See your progress with beautiful charts (Mermaid support).
- **Smart Analysis**: Analyze meal photos to estimate nutrition.
- **Privacy First**: All data stored locally in SQLite.

## Installation

This skill is pre-installed in your workspace.

## Quick Start

### Log by Text
```bash
python scripts/calorie_visualizer.py add "chicken breast" 165 31
```

### Log by Photo
```bash
python scripts/calorie_visualizer.py add-photo /path/to/photo.jpg
```

### Check Progress
```bash
python scripts/calorie_visualizer.py summary
```

### Visual Report
```bash
python scripts/calorie_visualizer.py report
```

## Requirements

- Python 3.7+
- No external dependencies (standard library only)

## Documentation

See `SKILL.md` for full documentation.
