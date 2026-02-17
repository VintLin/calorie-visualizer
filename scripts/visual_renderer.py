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
    
    today_dt = datetime.now()

    # Week Chart Data: Sunday as week start (Usage Visualizer style)
    week_map = {d: (v or 0) for d, v in week_rows}
    # Python weekday: Mon=0..Sun=6, so Sunday offset = (weekday+1)%7
    sunday_offset = (today_dt.weekday() + 1) % 7
    week_start = today_dt - timedelta(days=sunday_offset)
    week_dates = [(week_start + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(7)]
    week_labels = [datetime.strptime(d, '%Y-%m-%d').strftime('%m/%d') for d in week_dates]
    week_values = [week_map.get(d, 0) for d in week_dates]
    max_week = max(max(week_values), goal, 1) if week_values else max(goal, 1)
    today_str = today_dt.strftime('%Y-%m-%d')

    # Build week bar chart HTML with day states
    week_bar_html = ""
    for d, lbl, val in zip(week_dates, week_labels, week_values):
        is_today = (d == today_str)
        is_future = (d > today_str)
        bar_color = "#48bb78" if is_today else ("#cbd5e1" if is_future else "#48bb78")
        h_pct = (val / max_week * 100) if max_week > 0 else 0
        value_text = f"{int(val)}" if not is_future else "-"
        fill_h = 0 if is_future else h_pct
        week_bar_html += f'<div class="bar-item"><div style="font-size:10px;color:#64748b;font-weight:700">{value_text}</div><div class="bar-track"><div class="bar-fill" style="height:{fill_h:.1f}%;background:{bar_color};"></div></div><div class="bar-label">{lbl}</div></div>'

    # Month Chart Data: start from day 1 of current month (Usage Visualizer style)
    month_map = {d: (v or 0) for d, v in month_rows}
    month_start = today_dt.replace(day=1)
    days_in_range = (today_dt - month_start).days + 1
    month_dates = [(month_start + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(days_in_range)]
    month_labels = [datetime.strptime(d, '%Y-%m-%d').strftime('%m/%d') for d in month_dates]
    month_values = [month_map.get(d, 0) for d in month_dates]
    max_month = max(max(month_values), goal, 1) if month_values else max(goal, 1)

    # Build month line SVG
    svg_w, svg_h = 620, 140
    if len(month_values) > 1:
        pts = []
        for i, v in enumerate(month_values):
            x = (i / (len(month_values)-1)) * svg_w
            y = svg_h - (v / max_month * svg_h)
            pts.append(f"{x:.1f},{y:.1f}")
        month_line_points = " ".join(pts)
    else:
        month_line_points = f"0,{svg_h} {svg_w},{svg_h}"

    # Highlight non-zero days for better visibility
    month_point_markers = ""
    if len(month_values) > 1:
        for i, v in enumerate(month_values):
            if v > 0:
                x = (i / (len(month_values)-1)) * svg_w
                y = svg_h - (v / max_month * svg_h)
                month_point_markers += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#16a34a" />'

    # Week plot uses fixed geometry: value row 14px + track 120px + label row 14px
    week_goal_y = 14 + max(0, min(120, 120 - (goal / max_week * 120)))
    month_goal_y = max(0, min(140, 140 - (goal / max_month * 140)))

    # Add vertical padding so point markers are never clipped at top/bottom edges
    marker_r = 3.5
    svg_pad = marker_r + 1.5

    def _map_y(v):
        usable_h = max(svg_h - 2 * svg_pad, 1)
        return svg_pad + (1 - (v / max_month)) * usable_h

    month_points_xy = []
    if len(month_values) == 1:
        month_points_xy = [(0, _map_y(month_values[0]))]
    elif len(month_values) > 1:
        for i, v in enumerate(month_values):
            x = (i / (len(month_values)-1)) * svg_w
            y = _map_y(v)
            month_points_xy.append((x, y))

    month_line_points = " ".join([f"{x:.1f},{y:.1f}" for x, y in month_points_xy])
    month_area_points = f"0,{svg_h-svg_pad:.1f} {month_line_points} {svg_w:.1f},{svg_h-svg_pad:.1f}" if month_line_points else ""

    month_point_markers = ""
    for x, y in month_points_xy:
        month_point_markers += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{marker_r}" fill="#16a34a" />'

    month_svg = f'''<svg width="100%" height="140" viewBox="0 0 {svg_w} {svg_h}" preserveAspectRatio="none" style="position:absolute;left:0;right:0;bottom:0;z-index:6;overflow:visible;">
        <polygon points="{month_area_points}" fill="#22c55e" fill-opacity="0.20" />
        <polyline points="{month_line_points}" fill="none" stroke="#16a34a" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" />
        {month_point_markers}
    </svg>'''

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
                position: absolute;
                left: 0;
                right: 0;
                border-top: 2px dashed #fc8181;
                z-index: 10;
                display: flex;
                justify-content: flex-end;
            }}
            .goal-label {{ color: #fc8181; font-size: 10px; font-weight: 700; padding-right: 5px; margin-top: -15px; background: rgba(255,255,255,0.6); }}

            .week-plot {{
                position: absolute;
                left: 15px;
                right: 15px;
                bottom: 8px;
                height: 148px;
            }}

            /* Bar Chart (Week) */
            .bar-container {{
                display: flex; align-items: stretch; height: 100%; gap: 12px;
            }}
            .bar-item {{
                flex: 1;
                display: grid;
                grid-template-rows: 14px 120px 14px;
                align-items: center;
                justify-items: center;
                row-gap: 0;
            }}
            .bar-track {{
                width: 72%;
                height: 120px;
                background: #e9eef5;
                border-radius: 6px;
                position: relative;
                overflow: hidden;
            }}
            .bar-fill {{
                position: absolute;
                left: 0;
                right: 0;
                bottom: 0;
                background: #48bb78;
                border-radius: 6px 6px 0 0;
            }}
            .bar-label {{ font-size: 10px; color: #a0aec0; }}

            /* Line Chart (Month) */
            .month-plot {{
                position: absolute;
                left: 0;
                right: 0;
                bottom: 2px;
                height: 140px;
                z-index: 6;
            }}
            .month-line-wrap {{
                position: absolute;
                inset: 0;
                z-index: 6;
            }}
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
                        <div class="week-plot">
                            <div class="goal-line" style="top: {week_goal_y:.1f}px;">
                                <div class="goal-label">BUDGET {goal}</div>
                            </div>
                            <div class="bar-container">
                                {week_bar_html}
                            </div>
                        </div>
                    </div>
                </div>

                <div class="chart-box">
                    <div class="chart-title">月热量趋势 (kcal)</div>
                    <div class="chart-content">
                        <div class="month-plot">
                            <div class="goal-line" style="top: {month_goal_y:.1f}px;"></div>
                            <div class="month-line-wrap">{month_svg}</div>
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
