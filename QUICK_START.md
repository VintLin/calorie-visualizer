# Quick Start - Calorie Visualizer

## 1) 记录一条饮食

```bash
python3 scripts/calorie_visualizer.py add "三明治" 450 20
```

也可直接用本地食物库查表记录（本地优先，未命中可在线补全）：

```bash
python3 scripts/calorie_visualizer.py add-food "赛百味鸡腿排三明治" --multiplier 1.0

# 仅本地库
python3 scripts/calorie_visualizer.py add-food "米饭" --offline
```

成功后会：
- 写入数据库
- 自动重算并生成最新报告图
- 输出 `REPORT_IMAGE:<图片路径>`

## 2) 查看今日汇总

```bash
python3 scripts/calorie_visualizer.py summary
```

## 3) 手动生成报告图

```bash
python3 scripts/calorie_visualizer.py report
```

## 4) 设置预算热量（可选）

```bash
python3 scripts/calorie_visualizer.py config daily_goal 2000
```