# Calorie Visualizer 📊

本地热量记录 + 可视化报告技能。

## 你会得到什么

- 记录饮食（文字/图片识别后的结构化结果）
- 本地 food_database 查表优先（`add-food`），未命中可在线补全（USDA）并回写缓存
- 自动更新日报图（周柱状 + 月折线 + 预算线）
- 每次成功记录后立即返回最新图片路径（`REPORT_IMAGE:`）

## 示例图片

![Calorie Visualizer Sample Report](docs/sample-report.png)

## 快速用法

```bash
# 记录（直接给热量）
python3 scripts/calorie_visualizer.py add "鸡胸肉沙拉" 420 35

# 记录（食物库优先 + 在线补全）
python3 scripts/calorie_visualizer.py add-food "米饭" --multiplier 1.0

# 只用本地库（禁用在线）
python3 scripts/calorie_visualizer.py add-food "米饭" --offline

# 查看今日汇总
python3 scripts/calorie_visualizer.py summary

# 手动刷新报告图
python3 scripts/calorie_visualizer.py report
```

## 配置项

```bash
python3 scripts/calorie_visualizer.py config daily_goal 2000
python3 scripts/calorie_visualizer.py config user_refused_profile True
```

## 依赖安装（给下载者）

```bash
cd skills/calorie-visualizer
python3 -m pip install -r requirements.txt
```

> 说明：`visual_renderer.py` 依赖本机可用的 Chromium/Chrome 渲染环境（html2image 调用）。

可选在线补全（USDA）：
```bash
export USDA_API_KEY=你的key
```

## 数据与隐私

- 数据保存在本地：`calorie_data.db`
- 不自动上传到第三方平台
