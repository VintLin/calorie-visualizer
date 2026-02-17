# Calorie Visualizer - Quick Start 📊

## Setup

The skill is ready. Just send your food details or photos!

## Usage

### Log Food
```
"I had lunch: grilled chicken salad, 350 calories, 30g protein"
```
Or send a photo directly.

### Check Status
```
"How many calories left today?"
"Show me my report"
```

## Commands

```bash
# Add food
python3 scripts/calorie_visualizer.py add "food" calories protein

# Add photo
python3 scripts/calorie_visualizer.py add-photo /path/to/image.jpg

# Summary
python3 scripts/calorie_visualizer.py summary

# Report
python3 scripts/calorie_visualizer.py report

# Set goal
python3 scripts/calorie_visualizer.py goal 2000
```

## Database

Data is stored in `calorie_data.db` in the skill folder.
