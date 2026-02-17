import sys
import os
import sqlite3
import re
from datetime import datetime, timedelta
from html2image import Html2Image
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'calorie_data.db')
USER_MD_PATH = "/Users/voter/.openclaw/workspace/USER.md"

def get_data_extended():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    date_now = datetime.now()
    today_str = date_now.strftime('%Y-%m-%d')
    
    # Today Summary
    c.execute("SELECT SUM(calories), SUM(protein) FROM entries WHERE date = ?", (today_str,))
    row = c.fetchone()
    consumed = row[0] if row[0] else 0
    protein = row[1] if row[1] else 0
    
    # Today Items
    c.execute("SELECT food_name, calories FROM entries WHERE date = ? ORDER BY created_at DESC", (today_str,))
    items = c.fetchall()
    
    # Goal
    c.execute("SELECT value FROM config WHERE key = 'daily_goal'")
    goal_row = c.fetchone()
    goal = int(goal_row[0]) if goal_row else 0
    if not goal:
        profile = parse_user_md()
        if profile:
            # Simple TDEE calc
            if profile['gender'] == 'male':
                bmr = 10 * profile['weight'] + 6.25 * profile['height'] - 5 * profile['age'] + 5
            else:
                bmr = 10 * profile['weight'] + 6.25 * profile['height'] - 5 * profile['age'] - 161
            goal = int(bmr * 1.2)
        else:
            goal = 2000

    # Week Data (Last 7 days)
    c.execute("SELECT date, SUM(calories) FROM entries GROUP BY date ORDER BY date DESC LIMIT 7")
    week_rows = c.fetchall()[::-1] # Reverse to chronological
    
    # Month Data (Last 30 days)
    c.execute("SELECT date, SUM(calories) FROM entries GROUP BY date ORDER BY date DESC LIMIT 30")
    month_rows = c.fetchall()[::-1]

    conn.close()
    return consumed, protein, goal, items, week_rows, month_rows

def generate_image():
    consumed, protein, goal, items, week_rows, month_rows = get_data_extended()
    progress_percent = min(100, (consumed / goal) * 100) if goal > 0 else 0
    
    target_carb = (goal * 0.4) / 4
    target_pro = (goal * 0.3) / 4
    target_fat = (goal * 0.3) / 9
    cur_carb = consumed * 0.45 / 4 
    cur_fat = consumed * 0.25 / 9  
    
    # Week Chart Data (always show 7 days, including zero-value placeholders)
    week_map = {d: (v or 0) for d, v in week_rows}
    today_dt = datetime.now()
    last_7_dates = [(today_dt - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(6, -1, -1)]
    week_labels = [d[5:] for d in last_7_dates]
    week_values = [week_map.get(d, 0) for d in last_7_dates]
    max_week = max(week_values + [goal]) * 1.2 if week_values else goal * 1.2

    # Month Chart Data
    month_labels = [r[0][-5:] for r in month_rows]
    month_values = [r[1] for r in month_rows]
    max_month = max(month_values + [goal]) * 1.2 if month_values else goal * 1.2

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            html, body {{
                margin: 0;
                width: 100%;
                height: 100%;
            }}
            body {{
                background-color: #f0f2f5;
                box-sizing: border-box;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            }}
            .frame {{
                width: 1200px;
                height: 675px;
                position: relative;
                box-sizing: border-box;
            }}
            .container {{
                position: absolute;
                left: 18px;
                width: 1164px;
                height: 620px;
                top: 27px;
                display: flex;
                background: white;
                border-radius: 64px;
                box-shadow: 0 8px 18px rgba(0,0,0,0.06);
                overflow: hidden;
                box-sizing: border-box;
            }}
            .container::after {{
                content: "";
                position: absolute;
                inset: 0;
                border: 4px solid #c9d8ed;
                border-radius: 64px;
                pointer-events: none;
                box-sizing: border-box;
                z-index: 50;
            }}
            /* Left Panel */
            .left-panel {{
                width: 380px; padding: 30px;
                border-right: 1px solid #edf2f7;
                display: flex; flex-direction: column;
                box-sizing: border-box;
            }}
            .main-circle-container {{
                position: relative; width: 170px; height: 170px; margin: 0 auto 20px;
            }}
            .progress-ring {{ transform: rotate(-90deg); transform-origin: 50% 50%; }}
            .circle-inner-content {{
                position: absolute; top: 0; left: 0; width: 100%; height: 100%;
                display: flex; flex-direction: column; justify-content: center; align-items: center;
            }}
            .inner-label {{ font-size: 14px; color: #718096; }}
            .inner-value {{ font-size: 42px; font-weight: 800; color: #1a202c; }}
            .inner-sub {{ font-size: 12px; color: #a0aec0; margin-top: 2px; }}
            
            .macro-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 25px; }}
            .macro-item {{ text-align: center; }}
            .macro-label {{ font-size: 12px; color: #718096; margin-bottom: 5px; font-weight: 600; }}
            .macro-bar-bg {{ height: 6px; background: #edf2f7; border-radius: 3px; overflow: hidden; margin-bottom: 6px; }}
            .macro-bar-fill {{ height: 100%; border-radius: 3px; }}

            .food-list {{ flex: 1; overflow: hidden; }}
            .food-item {{
                display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #f7fafc;
            }}
            .food-name {{ font-weight: 600; font-size: 14px; color: #4a5568; }}
            .food-cal {{ color: #718096; font-size: 13px; font-weight: 700; }}

            /* Right Panel */
            .right-panel {{
                flex: 1; padding: 40px; display: flex; flex-direction: column; gap: 30px;
                box-sizing: border-box;
                min-height: 0;
            }}
            .chart-box {{ flex: 1; display: flex; flex-direction: column; min-height: 0; }}
            .chart-title {{ font-size: 18px; font-weight: 700; color: #2d3748; margin-bottom: 15px; }}
            
            .chart-content {{ flex: 1; position: relative; border-left: 2px solid #edf2f7; border-bottom: 2px solid #edf2f7; min-height: 0; }}
            .goal-line {{
                position: absolute; width: 100%; border-top: 2px dashed #fc8181; z-index: 10;
                display: flex; align-items: flex-end; justify-content: flex-end;
            }}
            .goal-label {{ color: #fc8181; font-size: 10px; font-weight: 700; padding-right: 5px; margin-top: -15px; }}

            /* Bar Chart (Week) */
            .bar-container {{
                display: flex; align-items: flex-end; height: 100%; padding: 0 15px; gap: 12px;
            }}
            .bar-item {{ flex: 1; display: flex; flex-direction: column; align-items: center; gap: 8px; }}
            .bar-fill {{ width: 100%; background: #48bb78; border-radius: 6px 6px 0 0; min-height: 2px; }}
            .bar-label {{ font-size: 10px; color: #a0aec0; }}

            /* Line Chart (Month) */
            .line-container {{
                display: flex; align-items: flex-end; height: 100%; padding: 0 5px; width: 100%; gap: 2px;
            }}
            .dot-item {{ flex: 1; display: flex; flex-direction: column; align-items: center; position: relative; }}
            .dot {{ width: 4px; height: 4px; background: #4299e1; border-radius: 50%; z-index: 5; }}
        </style>
    </head>
    <body>
        <div class="frame">
        <div class="container">
            <div class="left-panel">
                <div class="main-circle-container">
                    <svg width="170" height="170" class="progress-ring">
                        <circle stroke="#edf2f7" stroke-width="12" fill="transparent" r="75" cx="85" cy="85" />
                        <circle stroke="#48bb78" stroke-width="12" stroke-linecap="round" fill="transparent" 
                                r="75" cx="85" cy="85" 
                                stroke-dasharray="471.2" 
                                stroke-dashoffset="{471.2 * (1 - progress_percent / 100)}" />
                    </svg>
                    <div class="circle-inner-content">
                        <div class="inner-label">饮食摄入</div>
                        <div class="inner-value">{int(consumed)}</div>
                        <div class="inner-sub">目标 {goal} kcal</div>
                    </div>
                </div>
                
                <div class="macro-grid">
                    <div class="macro-item">
                        <div class="macro-label">碳水</div>
                        <div class="macro-bar-bg"><div class="macro-bar-fill" style="width: {min(100, (cur_carb/target_carb)*100)}%; background: #63b3ed;"></div></div>
                        <div style="font-size: 10px;">{int(cur_carb)}g/{int(target_carb)}g</div>
                    </div>
                    <div class="macro-item">
                        <div class="macro-label">蛋白质</div>
                        <div class="macro-bar-bg"><div class="macro-bar-fill" style="width: {min(100, (protein/target_pro)*100)}%; background: #f6ad55;"></div></div>
                        <div style="font-size: 10px;">{int(protein)}g/{int(target_pro)}g</div>
                    </div>
                    <div class="macro-item">
                        <div class="macro-label">脂肪</div>
                        <div class="macro-bar-bg"><div class="macro-bar-fill" style="width: {min(100, (cur_fat/target_fat)*100)}%; background: #fc8181;"></div></div>
                        <div style="font-size: 10px;">{int(cur_fat)}g/{int(target_fat)}g</div>
                    </div>
                </div>
                
                <div class="food-list">
                    {"".join([f'<div class="food-item"><div class="food-name">{item[0]}</div><div class="food-cal">{item[1]} kcal</div></div>' for item in items[:5]])}
                </div>
            </div>

            <div class="right-panel">
                <div class="chart-box">
                    <div class="chart-title">周热量摄入 (kcal)</div>
                    <div class="chart-content">
                        <div class="goal-line" style="top: {max(0, 100 - (goal/max_week)*100)}%;">
                            <div class="goal-label">BUDGET {goal}</div>
                        </div>
                        <div class="bar-container">
                            {"".join([f'<div class="bar-item"><div class="bar-fill" style="height: {(v/max_week)*100}%;"></div><div class="bar-label">{l}</div></div>' for l, v in zip(week_labels, week_values)])}
                        </div>
                    </div>
                </div>

                <div class="chart-box">
                    <div class="chart-title">月热量趋势 (kcal)</div>
                    <div class="chart-content">
                        <div class="goal-line" style="top: {max(0, 100 - (goal/max_month)*100)}%;"></div>
                        <div class="line-container">
                            {"".join([f'<div class="dot-item"><div class="dot" style="margin-bottom: calc({(v/max_month)*100}% - 2px);"></div></div>' for v in month_values])}
                        </div>
                    </div>
                </div>
            </div>
        </div>
        </div>
    </body>
    </html>
    """
    
    output_path = os.path.join(BASE_DIR, 'daily_report.png')
    raw_output_path = os.path.join(BASE_DIR, 'daily_report_raw.png')

    # 1) Render on a taller canvas to avoid bottom clipping
    hti = Html2Image(output_path=BASE_DIR)
    hti.screenshot(html_str=html, save_as='daily_report_raw.png', size=(1200, 900))

    # 2) Smart-crop to visible content bounds (Usage Visualizer approach)
    img = Image.open(raw_output_path)
    w, h = img.size
    px = img.load()
    bg = px[0, 0]

    threshold = 5
    top, bottom, left, right = h, 0, w, 0
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if abs(p[0]-bg[0]) > threshold or abs(p[1]-bg[1]) > threshold or abs(p[2]-bg[2]) > threshold:
                top = min(top, y)
                bottom = max(bottom, y)
                left = min(left, x)
                right = max(right, x)

    # Keep rounded corners fully visible with extra bottom padding
    pad_x = 10
    pad_top = 16
    pad_bottom = 16
    left = max(0, left - pad_x)
    right = min(w, right + pad_x)
    top = max(0, top - pad_top)
    bottom = min(h, bottom + pad_bottom)

    cropped = img.crop((left, top, right, bottom))
    cropped.save(output_path)

    try:
        os.remove(raw_output_path)
    except Exception:
        pass

    print(f"IMAGE_PATH:{output_path}")

def parse_user_md():
    if not os.path.exists(USER_MD_PATH): return None
    with open(USER_MD_PATH, 'r') as f:
        content = f.read()
    info = {}
    h = re.search(r"身高[:：]\s*(\d+)", content)
    w = re.search(r"体重[:：]\s*(\d+(?:\.\d+)?)", content)
    a = re.search(r"年龄[:：]\s*(\d+)", content)
    g = re.search(r"性别[:：]\s*(男|女)", content)
    if h: info['height'] = float(h.group(1))
    if w: info['weight'] = float(w.group(1))
    if a: info['age'] = int(a.group(1))
    if g: info['gender'] = 'male' if '男' in g.group(1) else 'female'
    return info if len(info) >= 4 else None

if __name__ == "__main__":
    generate_image()
