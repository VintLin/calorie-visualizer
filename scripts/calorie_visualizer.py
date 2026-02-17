#!/usr/bin/env python3
"""
Calorie Visualizer CLI v1.1
Enhanced with User Profile logic and advanced reporting.
"""

import argparse
import sqlite3
import os
import sys
import re
from datetime import datetime

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'calorie_data.db')
USER_MD_PATH = "/Users/voter/.openclaw/workspace/USER.md"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # Entries
    c.execute('''CREATE TABLE IF NOT EXISTS entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT,
        food_name TEXT,
        calories INTEGER,
        protein INTEGER,
        photo_path TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    # User Profile & Config
    c.execute('''CREATE TABLE IF NOT EXISTS config (
        key TEXT PRIMARY KEY,
        value TEXT
    )''')
    # Weight log
    c.execute('''CREATE TABLE IF NOT EXISTS weight_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT,
        weight_kg REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()

def get_config(key, default=None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT value FROM config WHERE key = ?", (key,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else default

def set_config(key, value):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

def parse_user_md():
    """Extract physical info from USER.md"""
    if not os.path.exists(USER_MD_PATH):
        return None
    
    try:
        with open(USER_MD_PATH, 'r', encoding='utf-8') as f:
            content = f.read()
        
        info = {}
        # Simple regex extractors
        height = re.search(r"(?:身高|Height)[:：]\s*(\d+)", content)
        weight = re.search(r"(?:体重|Weight)[:：]\s*(\d+(?:\.\d+)?)", content)
        age = re.search(r"(?:年龄|Age)[:：]\s*(\d+)", content)
        gender = re.search(r"(?:性别|Gender)[:：]\s*(男|女|Male|Female)", content)
        
        if height: info['height'] = float(height.group(1))
        if weight: info['weight'] = float(weight.group(1))
        if age: info['age'] = int(age.group(1))
        if gender: info['gender'] = 'male' if gender.group(1) in ['男', 'Male'] else 'female'
        
        return info if len(info) >= 4 else None
    except Exception:
        return None

def calculate_tdee(profile):
    """Mifflin-St Jeor Formula"""
    if not profile or not all(k in profile for k in ['height', 'weight', 'age', 'gender']):
        return None
    
    if profile['gender'] == 'male':
        bmr = 10 * profile['weight'] + 6.25 * profile['height'] - 5 * profile['age'] + 5
    else:
        bmr = 10 * profile['weight'] + 6.25 * profile['height'] - 5 * profile['age'] - 161
    
    # Default to Sedentary (1.2) if activity level not found
    return bmr * 1.2

def get_daily_target():
    # 1. Check if manually set
    manual_goal = get_config('daily_goal')
    if manual_goal: return int(manual_goal)
    
    # 2. Try USER.md
    profile = parse_user_md()
    if profile:
        return calculate_tdee(profile)
    
    # 3. Check if user refused
    if get_config('user_refused_profile') == 'True':
        return None
    
    return "ASK_USER"

def add_entry(food_name, calories, protein, photo_path=None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    date = datetime.now().strftime('%Y-%m-%d')
    c.execute("INSERT INTO entries (date, food_name, calories, protein, photo_path) VALUES (?, ?, ?, ?, ?)",
              (date, food_name, calories, protein, photo_path))
    conn.commit()
    conn.close()
    
    # Show feedback
    target = get_daily_target()
    print(f"✓ 已记录: {food_name} ({calories} kcal, {protein}g 蛋白质)")
    
    if target == "ASK_USER":
        print("\n[!] 提示: 我目前没有你的身体参数（身高/体重/年龄等），无法为你计算每日热量目标。")
        print("建议在 USER.md 中补充相关信息，或直接告知我。如果你不希望我记录这些信息，请告诉我。")
    elif isinstance(target, (int, float)):
        summary_today(target)

def summary_today(target=None):
    if target is None:
        target = get_daily_target()
        if target == "ASK_USER": target = None
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    date = datetime.now().strftime('%Y-%m-%d')
    c.execute("SELECT SUM(calories), SUM(protein) FROM entries WHERE date = ?", (date,))
    row = c.fetchone()
    conn.close()
    
    total_cal = row[0] if row[0] else 0
    total_pro = row[1] if row[1] else 0
    
    print(f"\n--- 今日统计 ({date}) ---")
    if target and isinstance(target, (int, float)):
        remaining = target - total_cal
        percent = (total_cal / target) * 100
        print(f"热量: {total_cal:.0f} / {target:.0f} kcal ({percent:.1f}%)")
        print(f"剩余: {remaining:.0f} kcal")
    else:
        print(f"今日总计摄入: {total_cal} kcal")
    
    print(f"今日总计蛋白质: {total_pro}g")

def generate_report():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # Last 7 days calories
    c.execute("SELECT date, SUM(calories) FROM entries GROUP BY date ORDER BY date ASC LIMIT 7")
    rows = c.fetchall()
    conn.close()
    
    if not rows:
        print("尚无数据生成报告。")
        return

    print("\n### 饮食趋势分析 (最近7天)")
    print("```mermaid")
    print("xychart-beta")
    print("    title \"每日热量摄入趋势\"")
    print("    x-axis [" + ", ".join([f'"{r[0][-5:]}"' for r in rows]) + "]")
    print("    y-axis \"Calories (kcal)\"")
    print("    line [" + ", ".join([str(r[1]) for r in rows]) + "]")
    print("```")

def main():
    init_db()
    parser = argparse.ArgumentParser(description='Calorie Visualizer CLI')
    subparsers = parser.add_subparsers(dest='command')

    # Add
    add_p = subparsers.add_parser('add')
    add_p.add_argument('food')
    add_p.add_argument('cal', type=int)
    add_p.add_argument('pro', type=int)
    add_p.add_argument('--photo', help='Photo path')

    # Summary
    subparsers.add_parser('summary')
    
    # Report
    subparsers.add_parser('report')

    # Config
    conf_p = subparsers.add_parser('config')
    conf_p.add_argument('key')
    conf_p.add_argument('value')

    args = parser.parse_args()

    if args.command == 'add':
        add_entry(args.food, args.cal, args.pro, args.photo)
    elif args.command == 'summary':
        summary_today()
    elif args.command == 'report':
        generate_report()
    elif args.command == 'config':
        set_config(args.key, args.value)
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
