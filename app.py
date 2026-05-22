import os
os.environ["PYTHONUTF8"] = "1"
 
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.middleware.proxy_fix import ProxyFix
from datetime import date, timedelta, datetime
import hashlib
import traceback
import random
import calendar as cal_module
 
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
app.jinja_env.filters['enumerate'] = enumerate
app.secret_key = "fittrackpro_secret_2024"
 
DB_CFG = dict(host="127.0.0.1", user="root", password="", database="fittrackpro_db", port=3306)
 
def get_db():
    import pymysql
    return pymysql.connect(**DB_CFG, cursorclass=pymysql.cursors.DictCursor, autocommit=True)
 
def hash_pw(pw):
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()
 
def safe_int(v, d=0):
    try: return int(v or d)
    except: return d
 
def safe_float(v, d=0.0):
    try: return float(v or d)
    except: return d
 
 
schema_initialized = False
 
def ensure_schema():
    global schema_initialized
    if schema_initialized:
        return
    try:
        db = get_db()
        cur = db.cursor()
        db_name = DB_CFG["database"]
 
        def table_exists(name):
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM information_schema.tables WHERE table_schema=%s AND table_name=%s",
                (db_name, name)
            )
            return cur.fetchone().get("cnt", 0) > 0
 
        def column_exists(table, col):
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM information_schema.columns WHERE table_schema=%s AND table_name=%s AND column_name=%s",
                (db_name, table, col)
            )
            return cur.fetchone().get("cnt", 0) > 0
 
        if not table_exists("users"):
            cur.execute(
                "CREATE TABLE users ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "name VARCHAR(100) NOT NULL,"
                "email VARCHAR(150) NOT NULL UNIQUE,"
                "password VARCHAR(255) NOT NULL,"
                "goal VARCHAR(50) DEFAULT 'Weight Loss',"
                "level VARCHAR(50) DEFAULT 'Beginner',"
                "diet VARCHAR(50) DEFAULT 'Veg',"
                "xp INT DEFAULT 0,"
                "streak INT DEFAULT 1,"
                "workouts INT DEFAULT 0,"
                "last_login DATE,"
                "current_weight FLOAT DEFAULT NULL,"
                "target_weight FLOAT DEFAULT NULL,"
                "workout_category VARCHAR(50) DEFAULT 'Gym',"
                "height FLOAT DEFAULT NULL,"
                "age INT DEFAULT NULL,"
                "gender VARCHAR(10) DEFAULT NULL,"
                "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
                ")"
            )
        else:
            cols = {
                "current_weight": "FLOAT DEFAULT NULL",
                "target_weight": "FLOAT DEFAULT NULL",
                "workout_category": "VARCHAR(50) DEFAULT 'Gym'",
                "height": "FLOAT DEFAULT NULL",
                "age": "INT DEFAULT NULL",
                "gender": "VARCHAR(10) DEFAULT NULL",
            }
            for col, definition in cols.items():
                if not column_exists("users", col):
                    cur.execute(f"ALTER TABLE users ADD COLUMN {col} {definition}")
 
        if not table_exists("workout_log"):
            cur.execute(
                "CREATE TABLE workout_log ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "user_id INT NOT NULL,"
                "exercise VARCHAR(100),"
                "sets INT DEFAULT 3,"
                "reps INT DEFAULT 10,"
                "xp_earned INT DEFAULT 0,"
                "logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
                "INDEX idx_user_date (user_id, logged_at)"
                ")"
            )
 
        if not table_exists("weight_log"):
            cur.execute(
                "CREATE TABLE weight_log ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "user_id INT NOT NULL,"
                "day_label VARCHAR(10),"
                "kg FLOAT,"
                "logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
                "INDEX idx_user_date (user_id, logged_at)"
                ")"
            )
 
        if not table_exists("food_log"):
            cur.execute(
                "CREATE TABLE food_log ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "user_id INT NOT NULL,"
                "food_name VARCHAR(150),"
                "calories INT DEFAULT 0,"
                "protein FLOAT DEFAULT 0,"
                "logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
                "INDEX idx_user_date (user_id, logged_at)"
                ")"
            )
 
        if not table_exists("workout_plans"):
            cur.execute(
                "CREATE TABLE workout_plans ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "user_id INT NOT NULL,"
                "name VARCHAR(150) NOT NULL,"
                "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
                "INDEX idx_user (user_id)"
                ")"
            )
 
        if not table_exists("workout_plan_exercises"):
            cur.execute(
                "CREATE TABLE workout_plan_exercises ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "plan_id INT NOT NULL,"
                "exercise VARCHAR(100),"
                "sets INT DEFAULT 3,"
                "reps INT DEFAULT 10,"
                "order_num INT DEFAULT 0,"
                "INDEX idx_plan (plan_id)"
                ")"
            )
 
        if not table_exists("calendar_tracking"):
            cur.execute(
                "CREATE TABLE calendar_tracking ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "user_id INT NOT NULL,"
                "track_date DATE NOT NULL,"
                "status ENUM('completed','missed','rest') DEFAULT 'missed',"
                "exercises_done INT DEFAULT 0,"
                "xp_earned INT DEFAULT 0,"
                "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
                "UNIQUE KEY unique_user_date (user_id, track_date),"
                "INDEX idx_user_month (user_id, track_date)"
                ")"
            )
 
        if not table_exists("notifications"):
            cur.execute(
                "CREATE TABLE notifications ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "user_id INT NOT NULL,"
                "title VARCHAR(200) NOT NULL,"
                "message TEXT,"
                "notif_type ENUM('reminder','achievement','goal','system') DEFAULT 'system',"
                "is_read TINYINT(1) DEFAULT 0,"
                "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
                "INDEX idx_user_read (user_id, is_read)"
                ")"
            )
 
        if not table_exists("user_goals"):
            cur.execute(
                "CREATE TABLE user_goals ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "user_id INT NOT NULL,"
                "goal_type VARCHAR(50) NOT NULL,"
                "target_value FLOAT NOT NULL,"
                "current_value FLOAT DEFAULT 0,"
                "unit VARCHAR(20) DEFAULT '',"
                "is_completed TINYINT(1) DEFAULT 0,"
                "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
                "completed_at TIMESTAMP NULL,"
                "INDEX idx_user (user_id)"
                ")"
            )
 
        if not table_exists("daily_recommendations"):
            cur.execute(
                "CREATE TABLE daily_recommendations ("
                "id INT AUTO_INCREMENT PRIMARY KEY,"
                "user_id INT NOT NULL,"
                "rec_date DATE NOT NULL,"
                "rec_type ENUM('workout','diet') NOT NULL,"
                "rec_data JSON,"
                "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
                "UNIQUE KEY unique_user_date_type (user_id, rec_date, rec_type),"
                "INDEX idx_user_date (user_id, rec_date)"
                ")"
            )
 
        db.close()
        schema_initialized = True
    except Exception as e:
        print("Schema migration warning:", traceback.format_exc())
 
 
@app.before_request
def initialize_schema():
    ensure_schema()
 
 
def get_user():
    if "user_id" not in session:
        return None
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT * FROM users WHERE id=%s", (session["user_id"],))
        u = cur.fetchone()
        db.close()
        return u
    except Exception as e:
        print("get_user error:", e)
        return None
 
def fmt_time(s):
    return "%02d:%02d" % (s // 60, s % 60)
 
# ── EXERCISE IMAGES ───────────────────────────────────────────
_G = "/static/GIFs"
GIF = {
    "Push-ups":          f"{_G}/pushup.gif",
    "Knee Push-ups":     f"{_G}/Knee-Pushup.gif",
    "Wall Push-ups":     f"{_G}/wall_pushup.gif",
    "Wide Push-ups":     f"{_G}/wide arm pushup.gif",
    "Archer Push-ups":   f"{_G}/Archer-Push-Up.gif",
    "Bench Press":       f"{_G}/bench-press.gif",
    "Incline Press":     f"{_G}/incline-press.gif",
    "Chest Flyes":       f"{_G}/chest fly.gif",
    "Cable Flyes":       f"{_G}/cable fly.gif",
    "Dips":              f"{_G}/dips.gif",
    "Chest Stretch":     f"{_G}/chest-stretch.gif",
    "Squats":            f"{_G}/squat.gif",
    "Bodyweight Squats": f"{_G}/bodyweight squat.gif",
    "Lunges":            f"{_G}/lunges.gif",
    "Reverse Lunges":    f"{_G}/reverse lunges.gif",
    "Jump Squats":       f"{_G}/jump squat.gif",
    "Pistol Squats":     f"{_G}/Pistol-Squat.gif",
    "Glute Bridge":      f"{_G}/glute bridge.gif",
    "Calf Raises":       f"{_G}/calf raises.gif",
    "Step-ups":          f"{_G}/step-up.gif",
    "Bulgarian Split":   f"{_G}/bulgarian split.gif",
    "Box Jumps":         f"{_G}/Box-jump.gif",
    "Leg Press":         f"{_G}/leg press.gif",
    "Deadlift":          f"{_G}/deadlift.gif",
    "Mountain running":  f"{_G}/mountain running.gif",
    "Bicep Curls":       f"{_G}/biceps curl.gif",
    "Hammer Curls":      f"{_G}/hammer curl.gif",
    "Barbell Curls":     f"{_G}/barbell curl.gif",
    "Concentration Curl":f"{_G}/concentration curl.gif",
    "Preacher Curls":    f"{_G}/preacher curl.gif",
    "Cable Curls":       f"{_G}/cable curl.gif",
    "Drag Curls":        f"{_G}/drag curl.gif",
    "Tricep Dips":       f"{_G}/tricep-dips.gif",
    "Diamond Push-ups":  f"{_G}/diamond-push-ups.gif",
    "Wrist Curls":       f"{_G}/wrist curl.gif",
    "Reverse Curls":     f"{_G}/reverse curl.gif",
    "Dead Hangs":        f"{_G}/Dead-Hangs.jpg",
    "Farmer Walk":       f"{_G}/farmers-Walk.webp",
    "Plate Pinch":       f"{_G}/Plate-pinch.jpg",
    "Wrist Roller":      f"{_G}/wrist-roller.webp",
    "Towel Pull-ups":    f"{_G}/Dead-Hangs.jpg",
    "Shoulder Press":    f"{_G}/shoulder press.gif",
    "Lateral Raises":    f"{_G}/lateral raises.gif",
    "Front Raises":      f"{_G}/front raises.gif",
    "Arnold Press":      f"{_G}/arnold-press.gif",
    "Face Pulls":        f"{_G}/face pulls.gif",
    "Upright Rows":      f"{_G}/upright rows.gif",
    "Barbell OHP":       f"{_G}/barbell curl.gif",
    "Cable fly":         f"{_G}/cable fly.gif",
    "Handstand Push-up": f"{_G}/pushups.gif",
    "Crunches":          f"{_G}/crunches.gif",
    "Plank":             f"{_G}/plank.gif",
    "Heel Touch":        f"{_G}/Heel-Touch.gif",
    "V Crunch":          f"{_G}/V-crunches.gif",
    "Flutter Kicks":     f"{_G}/flutter-kick.webp",
    "Reverse Crunches":  f"{_G}/Reverse-Crunch.gif",
    "Leg Raises":        f"{_G}/leg-raise.gif",
    "Rusian Twist":      f"{_G}/Russian Twist.gif",
    "V-Ups":             f"{_G}/V-Up.gif",
    "Ab Wheel":          f"{_G}/Ab-wheel.gif",
    "Hanging Leg Raise": f"{_G}/hanging leg raises.gif",
    "Sit-ups":           f"{_G}/Sit-Ups.gif",
    "Mountain Climbers": f"{_G}/mountain running.gif",
    "Superman":          f"{_G}/superman.webp",
    "Resistance Rows":   f"{_G}/Resistance-row.gif",
    "Lat Pulldown":      f"{_G}/lat pulldown.gif",
    "Bent Over Rows":    f"{_G}/bent-over-row.webp",
    "Cable Row":         f"{_G}/cable-row.gif",
    "T-Bar Row":         f"{_G}/T bar row.gif",
    "Pull-ups":          f"{_G}/Pull-Ups.gif",
    "Weighted Pull-ups": f"{_G}/Pull-Ups.gif",
    "Muscle-ups":        f"{_G}/Muscle-up.gif",
    "Burpees":           f"{_G}/Burpees.webp",
    "Jumping Jacks":     f"{_G}/jumping jack.gif",
    "High Knees":        f"{_G}/high_knees.gif",
    "Sprint Intervals":  f"{_G}/high_knees.gif",
    "Sun Salutation":    f"{_G}/sun salutation.png",
    "Downward Dog":      f"{_G}/downward dog.png",
    "Warrior Pose":      f"{_G}/warrior pose.png",
    "Tree Pose":         f"{_G}/tree pose.png",
    "Cobra Pose":        f"{_G}/cobra pose.jpg",
    "Child's Pose":      f"{_G}/child pose.jpg",
    "Childs Pose":       f"{_G}/child pose.jpg",
}

def normalize_ex_name(name):
    if not name:
        return ""
    normalized = name.replace("’", "'").replace("'", "").strip().lower()
    normalized = "".join(normalized.split())
    return normalized
 
 
def gif(name):
    if name in GIF:
        return GIF[name]
    normalized_name = normalize_ex_name(name)
    for key, path in GIF.items():
        if normalize_ex_name(key) == normalized_name:
            return path
    return f"{_G}/squats.jpg"
 
# Emoji icons for each exercise (used in cards and logs)
EMOJI_MAP = {
    "Push-ups":"🫸","Knee Push-ups":"🫸","Wall Push-ups":"🫸","Wide Push-ups":"🫸","Archer Push-ups":"🏹",
    "Bench Press":"🏋️","Incline Press":"🏋️","Chest Flyes":"🦅","Cable Flyes":"🔗","Dips":"💪","Chest Stretch":"🤸",
    "Squats":"🦵","Bodyweight Squats":"🦵","Lunges":"🚶","Reverse Lunges":"🚶","Jump Squats":"⬆️",
    "Pistol Squats":"🎯","Glute Bridge":"🌉","Calf Raises":"🦶","Step-ups":"🪜","Bulgarian Split":"🦵",
    "Box Jumps":"📦","Leg Press":"🦿","Deadlift":"🏋️",
    "Bicep Curls":"💪","Hammer Curls":"🔨","Barbell Curls":"🏋️","Concentration Curl":"🎯",
    "Preacher Curls":"🙏","Cable Curls":"🔗","Drag Curls":"↕️","Tricep Dips":"💪","Diamond Push-ups":"💎",
    "Wrist Curls":"✊","Reverse Curls":"🔄","Dead Hangs":"🤲","Farmer Walk":"🚶","Plate Pinch":"🤏",
    "Wrist Roller":"🎡","Towel Pull-ups":"🧗",
    "Shoulder Press":"⬆️","Lateral Raises":"↔️","Front Raises":"⬆️","Arnold Press":"🏅",
    "Face Pulls":"🎯","Upright Rows":"⬆️","Barbell OHP":"🏋️","Cable Lateral":"↔️","Handstand Push-up":"🤸",
    "Crunches":"🔥","Plank":"📏","Heel Touch":"👟","V Crunch":"✌️","Flutter Kicks":"🦶",
    "Reverse Crunches":"🔄","Leg Raises":"🦵","Rusian Twist":"🌀","V-Ups":"✌️","Ab Wheel":"🛞",
    "Hanging Leg Raise":"🦵","Sit-ups":"🏃","Mountain Climbers":"⛰️",
    "Superman":"🦸","Resistance Rows":"🚣","Lat Pulldown":"⬇️","Bent Over Rows":"🏋️",
    "Cable Row":"🚣","T-Bar Row":"🏋️","Pull-ups":"🧗","Weighted Pull-ups":"🧗","Muscle-ups":"💪",
    "Burpees":"🤸","Jumping Jacks":"⭐","High Knees":"🦵","Sprint Intervals":"🏃",
    "Sun Salutation":"☀️","Downward Dog":"🐕","Warrior Pose":"⚔️","Tree Pose":"🌳",
    "Cobra Pose":"🐍","Child's Pose":"🧒","Childs Pose":"🧒","Mountain running":"⛰️",
}
 
# ── STATIC DATA ───────────────────────────────────────────────
EXERCISES = {
    "Gym":    ["Bench Press","Squats","Deadlift","Pull-ups","Shoulder Press","Bicep Curls"],
    "Home":   ["Push-ups","Sit-ups","Plank","Burpees","Lunges","Jumping Jacks"],
    "Yoga":   ["Sun Salutation","Downward Dog","Warrior Pose","Tree Pose","Child's Pose","Cobra Pose"],
    "Cardio": ["Jumping Jacks","High Knees","Burpees","Mountain Climbers","Sprint Intervals","Jump Squats"],
    "HIIT":   ["Burpees","Jump Squats","High Knees","Mountain Climbers","Plank","Sprint Intervals"],
}
MEALS = {
    "Veg":     ["Oats + Banana","Dal + Rice","Paneer Sabji","Sprouts Salad","Tofu Stir Fry","Chickpea Curry"],
    "Non-Veg": ["Egg Omelette","Grilled Chicken","Tuna Salad","Salmon Bowl","Turkey Wrap","Boiled Eggs"],
}
MEAL_ICONS = {"Veg": ["🥣","🍛","🧀","🥗","🍲","🫘"], "Non-Veg": ["🍳","🍗","🥗","🐟","🌯","🥚"]}
MEAL_CALS = [280,330,380,430,480,530]
LEVELS = [("Rookie",200),("Warrior",500),("Champion",1000),("Legend",2000),("Elite",99999)]
PRESET_TIMERS = [("Warm Up",300),("Rest",60),("HIIT",45),("Cooldown",600),("Stretch",120),("Full Session",3600)]
TIPS_LOSS = ["Eat 500 kcal less than you burn daily","Get 1.6-2g protein per kg bodyweight","Drink at least 3 liters of water daily","Eat 4-5 smaller meals for steady energy"]
TIPS_GAIN = ["Eat 300 kcal more than you burn daily","Get 1.6-2g protein per kg bodyweight","Drink at least 3 liters of water daily","Focus on progressive overload each week"]
TIPS_ENDURANCE = ["Eat complex carbs before workouts","Stay hydrated during training","Get 7-8 hours of sleep","Include recovery days in your plan"]
 
# ── CHALLENGE DATA ─────────────────────────────────────────────
CHALLENGES_META = {
    "chest":    {"title":"Chest Challenge","emoji":"💪","img":"https://images.unsplash.com/photo-1581009146145-b5ef050c2e1e?w=800&q=80","color":"#f97316"},
    "legs":     {"title":"Legs Challenge","emoji":"🦵","img":"https://images.unsplash.com/photo-1574680096145-d05b474e2155?w=800&q=80","color":"#22c55e"},
    "biceps":   {"title":"Biceps Challenge","emoji":"💎","img":"https://images.unsplash.com/photo-1583454110551-21f2fa2afe61?w=800&q=80","color":"#6366f1"},
    "forearm":  {"title":"Forearm Challenge","emoji":"🤜","img":"https://images.unsplash.com/photo-1598971639058-fab3c3109a00?w=800&q=80","color":"#f59e0b"},
    "shoulder": {"title":"Shoulder Challenge","emoji":"🏋️","img":"https://images.unsplash.com/photo-1541534741688-6078c6bfb5c5?w=800&q=80","color":"#a78bfa"},
    "abs":      {"title":"Abs Challenge","emoji":"🔥","img":"https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=800&q=80","color":"#ef4444"},
    "back":     {"title":"Back Challenge","emoji":"🦅","img":"https://images.unsplash.com/photo-1532029837206-abbe2b7620e3?w=800&q=80","color":"#06b6d4"},
    "hiit":     {"title":"HIIT Challenge","emoji":"⚡","img":"https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=800&q=80","color":"#ec4899"},
    "cardio":   {"title":"Cardio Challenge","emoji":"🏃","img":"https://images.unsplash.com/photo-1538805060514-97d9cc17730c?w=800&q=80","color":"#14b8a6"},
    "yoga":     {"title":"Yoga Challenge","emoji":"🧘","img":"https://images.unsplash.com/photo-1544367567-0f2fcb009e0b?w=800&q=80","color":"#8b5cf6"},
    "home":     {"title":"Home Workout","emoji":"🏠","img":"https://images.unsplash.com/photo-1616803689943-5601631c7fec?w=800&q=80","color":"#f59e0b"},
    "fullbody": {"title":"Full Body Burn","emoji":"🔥","img":"https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=800&q=80","color":"#ef4444"},
}
 
 
CHALLENGE_EXERCISES = {
    "chest": {
        "beginner": [{"name":"Push-ups","reps":"x10"},{"name":"Knee Push-ups","reps":"x12"},{"name":"Wall Push-ups","reps":"x15"},{"name":"Chest Stretch","reps":"00:30"}],
        "intermediate": [{"name":"Push-ups","reps":"x20"},{"name":"Wide Push-ups","reps":"x15"},{"name":"Bench Press","reps":"x12"},{"name":"Chest Flyes","reps":"x12"},{"name":"Dips","reps":"x10"}],
        "advanced": [{"name":"Archer Push-ups","reps":"x12"},{"name":"Bench Press","reps":"x15"},{"name":"Incline Press","reps":"x12"},{"name":"Cable Flyes","reps":"x15"},{"name":"Dips","reps":"x15"}],
    },
    "legs": {
        "beginner": [{"name":"Bodyweight Squats","reps":"x15"},{"name":"Lunges","reps":"x10"},{"name":"Glute Bridge","reps":"x12"}],
        "intermediate": [{"name":"Squats","reps":"x20"},{"name":"Jump Squats","reps":"x15"},{"name":"Reverse Lunges","reps":"x12"},{"name":"Calf Raises","reps":"x20"}],
        "advanced": [{"name":"Pistol Squats","reps":"x8"},{"name":"Deadlift","reps":"x12"},{"name":"Bulgarian Split","reps":"x10"},{"name":"Box Jumps","reps":"x12"},{"name":"Leg Press","reps":"x15"}],
    },
    "biceps": {
        "beginner": [{"name":"Bicep Curls","reps":"x10"},{"name":"Hammer Curls","reps":"x10"}],
        "intermediate": [{"name":"Barbell Curls","reps":"x12"},{"name":"Concentration Curl","reps":"x10"},{"name":"Hammer Curls","reps":"x12"},{"name":"Pull-ups","reps":"x8"}],
        "advanced": [{"name":"Barbell Curls","reps":"x15"},{"name":"Preacher Curls","reps":"x12"},{"name":"Cable Curls","reps":"x15"},{"name":"Drag Curls","reps":"x10"},{"name":"Pull-ups","reps":"x12"}],
    },
    "forearm": {
        "beginner": [{"name":"Wrist Curls","reps":"x15"},{"name":"Reverse Curls","reps":"x12"},{"name":"Dead Hangs","reps":"00:20"}],
        "intermediate": [{"name":"Wrist Curls","reps":"x20"},{"name":"Farmer Walk","reps":"00:30"},{"name":"Plate Pinch","reps":"00:20"},{"name":"Dead Hangs","reps":"00:30"}],
        "advanced": [{"name":"Wrist Roller","reps":"x3"},{"name":"Farmer Walk","reps":"00:45"},{"name":"Towel Pull-ups","reps":"x8"},{"name":"Plate Pinch","reps":"00:40"}],
    },
    "shoulder": {
        "beginner": [{"name":"Shoulder Press","reps":"x10"},{"name":"Lateral Raises","reps":"x12"},{"name":"Front Raises","reps":"x10"}],
        "intermediate": [{"name":"Arnold Press","reps":"x12"},{"name":"Lateral Raises","reps":"x15"},{"name":"Face Pulls","reps":"x15"},{"name":"Upright Rows","reps":"x12"}],
        "advanced": [{"name":"Barbell OHP","reps":"x15"},{"name":"Arnold Press","reps":"x15"},{"name":"Cable Lateral","reps":"x15"},{"name":"Handstand Push-up","reps":"x8"},{"name":"Face Pulls","reps":"x20"}],
    },
    "abs": {
        "beginner": [{"name":"Crunches","reps":"x15"},{"name":"Plank","reps":"00:20"},{"name":"Heel Touch","reps":"x20"}],
        "intermediate": [{"name":"V Crunch","reps":"x12"},{"name":"Flutter Kicks","reps":"00:40"},{"name":"Plank","reps":"00:40"},{"name":"Reverse Crunches","reps":"x15"},{"name":"Leg Raises","reps":"x12"}],
        "advanced": [{"name":"V-Ups","reps":"x15"},{"name":"Ab Wheel","reps":"x12"},{"name":"Hanging Leg Raise","reps":"x12"},{"name":"Plank","reps":"01:00"}],
    },
    "back": {
        "beginner": [{"name":"Superman","reps":"x12"},{"name":"Resistance Rows","reps":"x12"},{"name":"Lat Pulldown","reps":"x10"}],
        "intermediate": [{"name":"Pull-ups","reps":"x8"},{"name":"Bent Over Rows","reps":"x12"},{"name":"Lat Pulldown","reps":"x12"},{"name":"Cable Row","reps":"x12"}],
        "advanced": [{"name":"Weighted Pull-ups","reps":"x10"},{"name":"Deadlift","reps":"x8"},{"name":"T-Bar Row","reps":"x12"},{"name":"Muscle-ups","reps":"x6"},{"name":"Face Pulls","reps":"x15"}],
    },
    "hiit": {
        "beginner": [{"name":"Jumping Jacks","reps":"00:30"},{"name":"High Knees","reps":"00:20"},{"name":"Burpees","reps":"x8"},{"name":"Plank","reps":"00:20"}],
        "intermediate": [{"name":"Burpees","reps":"x15"},{"name":"Jump Squats","reps":"x15"},{"name":"High Knees","reps":"00:40"},{"name":"Mountain Climbers","reps":"00:30"},{"name":"Plank","reps":"00:40"}],
        "advanced": [{"name":"Burpees","reps":"x25"},{"name":"Jump Squats","reps":"x20"},{"name":"Sprint Intervals","reps":"00:45"},{"name":"Mountain Climbers","reps":"00:45"},{"name":"High Knees","reps":"01:00"}],
    },
    "cardio": {
        "beginner": [{"name":"Jumping Jacks","reps":"00:30"},{"name":"High Knees","reps":"00:20"},{"name":"Mountain Climbers","reps":"00:20"}],
        "intermediate": [{"name":"Jumping Jacks","reps":"01:00"},{"name":"Burpees","reps":"x12"},{"name":"Sprint Intervals","reps":"00:30"},{"name":"High Knees","reps":"00:40"}],
        "advanced": [{"name":"Sprint Intervals","reps":"01:00"},{"name":"Burpees","reps":"x20"},{"name":"Jump Squats","reps":"x20"},{"name":"Mountain Climbers","reps":"01:00"},{"name":"High Knees","reps":"01:00"}],
    },
    "yoga": {
        "beginner": [{"name":"Sun Salutation","reps":"x5"},{"name":"Downward Dog","reps":"00:30"},{"name":"Warrior Pose","reps":"00:20"},{"name":"Child's Pose","reps":"00:30"}],
        "intermediate": [{"name":"Sun Salutation","reps":"x10"},{"name":"Warrior Pose","reps":"00:40"},{"name":"Tree Pose","reps":"00:30"},{"name":"Cobra Pose","reps":"00:30"},{"name":"Downward Dog","reps":"00:40"}],
        "advanced": [{"name":"Sun Salutation","reps":"x15"},{"name":"Warrior Pose","reps":"01:00"},{"name":"Tree Pose","reps":"01:00"},{"name":"Cobra Pose","reps":"00:45"},{"name":"Downward Dog","reps":"01:00"}],
    },
    "home": {
        "beginner": [{"name":"Push-ups","reps":"x10"},{"name":"Sit-ups","reps":"x15"},{"name":"Plank","reps":"00:20"},{"name":"Lunges","reps":"x10"}],
        "intermediate": [{"name":"Push-ups","reps":"x20"},{"name":"Burpees","reps":"x12"},{"name":"Plank","reps":"00:40"},{"name":"Lunges","reps":"x15"},{"name":"Flutter Kicks","reps":"00:30"}],
        "advanced": [{"name":"Diamond Push-ups","reps":"x15"},{"name":"Burpees","reps":"x20"},{"name":"Plank","reps":"01:00"},{"name":"Jump Squats","reps":"x20"},{"name":"Mountain Climbers","reps":"00:45"}],
    },
    "fullbody": {
        "beginner": [{"name":"Jumping Jacks","reps":"00:30"},{"name":"Push-ups","reps":"x10"},{"name":"Bodyweight Squats","reps":"x15"},{"name":"Plank","reps":"00:20"}],
        "intermediate": [{"name":"Burpees","reps":"x12"},{"name":"Push-ups","reps":"x20"},{"name":"Squats","reps":"x20"},{"name":"Pull-ups","reps":"x8"},{"name":"Plank","reps":"00:40"}],
        "advanced": [{"name":"Burpees","reps":"x20"},{"name":"Deadlift","reps":"x12"},{"name":"Pull-ups","reps":"x12"},{"name":"Jump Squats","reps":"x20"},{"name":"Plank","reps":"01:00"},{"name":"Mountain Climbers","reps":"00:45"}],
    },
}
 
LEVEL_LABELS = {
    "beginner":     {"label":"Beginner","emoji":"🌱","color":"#22c55e"},
    "intermediate": {"label":"Intermediate","emoji":"⚡","color":"#f59e0b"},
    "advanced":     {"label":"Advanced","emoji":"🔥","color":"#ef4444"},
}
 
ALL_EXERCISES = {
    "Gym": [{"name":"Bench Press","muscle":"Chest"},{"name":"Squats","muscle":"Legs"},{"name":"Deadlift","muscle":"Back"},{"name":"Pull-ups","muscle":"Back"},{"name":"Shoulder Press","muscle":"Shoulders"},{"name":"Bicep Curls","muscle":"Arms"},{"name":"Tricep Dips","muscle":"Arms"},{"name":"Leg Press","muscle":"Legs"},{"name":"Lat Pulldown","muscle":"Back"},{"name":"Cable Row","muscle":"Back"}],
    "Home": [{"name":"Push-ups","muscle":"Chest"},{"name":"Sit-ups","muscle":"Abs"},{"name":"Plank","muscle":"Abs"},{"name":"Burpees","muscle":"Full Body"},{"name":"Lunges","muscle":"Legs"},{"name":"Jumping Jacks","muscle":"Full Body"},{"name":"Mountain Climbers","muscle":"Abs"},{"name":"Glute Bridge","muscle":"Legs"},{"name":"Diamond Push-ups","muscle":"Arms"},{"name":"Flutter Kicks","muscle":"Abs"}],
    "Yoga": [{"name":"Sun Salutation","muscle":"Full Body"},{"name":"Downward Dog","muscle":"Back"},{"name":"Warrior Pose","muscle":"Legs"},{"name":"Tree Pose","muscle":"Balance"},{"name":"Cobra Pose","muscle":"Back"},{"name":"Child's Pose","muscle":"Back"}],
}
 
for cat in ALL_EXERCISES:
    for ex in ALL_EXERCISES[cat]:
        ex["gif"] = gif(ex["name"])
 
# ── HELPERS ───────────────────────────────────────────────────
def get_level(xp):
    prev = 0
    for name, mx in LEVELS:
        if xp < mx: return name, mx, prev
        prev = mx
    return "Elite", 99999, 2000
 
def get_level_pct(xp):
    prev = 0
    for name, mx in LEVELS:
        if xp < mx: return min(round((xp-prev)/(mx-prev)*100),100)
        prev = mx
    return 100
 
def generate_muscle_challenge_days(muscle, level):
    raw_exercises = CHALLENGE_EXERCISES.get(muscle, {}).get(level, [])
    if not raw_exercises:
        raw_exercises = CHALLENGE_EXERCISES["abs"]["beginner"]
    exercises = [{"name": e["name"], "reps": e["reps"], "gif": gif(e["name"])} for e in raw_exercises]
    days = []
    for d in range(1, 31):
        if d % 7 == 0:
            days.append({"day": d, "duration": None, "exercises": []})
        else:
            random.seed(d * 7 + hash(muscle + level) % 100)
            count = random.randint(min(3, len(exercises)), min(5, len(exercises)))
            day_exs = random.sample(exercises, min(count, len(exercises)))
            mins = 15 + (d % 15)
            secs = (d * 11) % 60
            days.append({"day": d, "duration": "%d:%02d" % (mins, secs), "exercises": day_exs})
    return days
 
def calc_daily_calories(user):
    weight = safe_float(user.get("current_weight"), 70)
    goal = user.get("goal", "Weight Loss")
    bmr = weight * 24
    if goal == "Weight Loss": return int(bmr - 500)
    elif goal == "Muscle Gain": return int(bmr + 300)
    return int(bmr)
 
def calc_bmi(user):
    w = safe_float(user.get("current_weight"), 0)
    h = safe_float(user.get("height"), 0)
    if w > 0 and h > 0:
        bmi = round(w / ((h/100)**2), 1)
        if bmi < 18.5: cat = "Underweight"
        elif bmi < 25: cat = "Normal"
        elif bmi < 30: cat = "Overweight"
        else: cat = "Obese"
        return bmi, cat
    return None, None
 
def get_workout_recommendation(user):
    cat = user.get("workout_category", "Gym")
    level = user.get("level", "Beginner")
    ex_list = EXERCISES.get(cat, EXERCISES["Gym"])
    random.seed(date.today().toordinal())
    count = 4 if level == "Beginner" else 5 if level == "Intermediate" else 6
    picked = random.sample(ex_list, min(count, len(ex_list)))
    recs = []
    for name in picked:
        if level == "Beginner": s, r = 3, 10
        elif level == "Intermediate": s, r = 4, 12
        else: s, r = 4, 15
        recs.append({"name": name, "sets": s, "reps": r})
    return recs
 
# ══════════════════════════════════════════════════════════════
#  ROUTES
# ══════════════════════════════════════════════════════════════
 
@app.route("/")
def index():
    if "user_id" in session: return redirect(url_for("home"))
    return render_template("landing.html")
 
@app.route("/login", methods=["GET","POST"])
def login():
    error = ""
    if request.method == "POST":
        try:
            email = request.form.get("email","").strip()
            pw = request.form.get("password","")
            hashed = hash_pw(pw)
            db = get_db(); cur = db.cursor()
            cur.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, hashed))
            user = cur.fetchone(); db.close()
            if user:
                session["user_id"] = int(user["id"])
                session["user_name"] = str(user["name"])
                return redirect(url_for("home"))
            error = "Wrong email or password."
        except Exception as e:
            print("LOGIN ERROR:", traceback.format_exc())
            error = "Error: " + str(e)
    return render_template("auth.html", tab="login", error=error)
 
@app.route("/signup", methods=["GET","POST"])
def signup():
    error = ""
    if request.method == "POST":
        try:
            name = request.form.get("name","").strip()
            email = request.form.get("email","").strip()
            pw = request.form.get("password","")
            goal = request.form.get("goal","Weight Loss")
            level = request.form.get("level","Beginner")
            diet = request.form.get("diet","Veg")
            workout_cat = request.form.get("workout_category","Gym")
            current_w = safe_float(request.form.get("current_weight"))
            target_w = safe_float(request.form.get("target_weight")) or None
            hashed = hash_pw(pw)
            today = date.today()
            if not name or not email or not pw:
                return render_template("auth.html", tab="signup", error="All fields required.")
            db = get_db(); cur = db.cursor()
            cur.execute("SELECT id FROM users WHERE email=%s", (email,))
            if cur.fetchone():
                db.close()
                return render_template("auth.html", tab="signup", error="Email already registered.")
            cur.execute(
                "INSERT INTO users (name,email,password,goal,level,diet,xp,streak,workouts,last_login,current_weight,target_weight,workout_category)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (name, email, hashed, goal, level, diet, 0, 1, 0, today, current_w, target_w, workout_cat)
            )
            new_id = cur.lastrowid; db.close()
            session["user_id"] = int(new_id)
            session["user_name"] = name
            return redirect(url_for("home"))
        except Exception as e:
            print("SIGNUP ERROR:", traceback.format_exc())
            error = "Error: " + str(e)
    return render_template("auth.html", tab="signup", error=error)
 
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))
 
@app.route("/home")
def home():
    user = get_user()
    if not user: return redirect(url_for("login"))
    try:
        uid = int(user["id"])
        db = get_db(); cur = db.cursor()
        cur.execute("SELECT id,xp,streak FROM users ORDER BY xp DESC LIMIT 8")
        lb_raw = cur.fetchall()
        lb = [{"tag":"User #%d"%(int(r["id"])+1000),"xp":safe_int(r["xp"]),"streak":safe_int(r["streak"]),"is_you":int(r["id"])==uid,"rank":i+1} for i,r in enumerate(lb_raw)]
        # Workout counts per day (last 7 days)
        cur.execute("SELECT DATE_FORMAT(logged_at,'%%a') as day_label,COUNT(*) as cnt FROM workout_log WHERE user_id=%s GROUP BY DATE(logged_at) ORDER BY DATE(logged_at) DESC LIMIT 7",(uid,))
        wk = list(reversed(cur.fetchall()))
        cur.execute("SELECT DATE_FORMAT(logged_at,'%%a') as day_label,SUM(calories) as cal FROM food_log WHERE user_id=%s GROUP BY DATE(logged_at) ORDER BY DATE(logged_at) DESC LIMIT 7",(uid,))
        cd = list(reversed(cur.fetchall()))
        cur.execute("SELECT DATE(logged_at) as d FROM workout_log WHERE user_id=%s AND logged_at>=%s",(uid,(date.today()-timedelta(days=28))))
        worked = {str(r["d"]) for r in cur.fetchall()}
        cur.execute("SELECT COALESCE(SUM(calories),0) as total FROM food_log WHERE user_id=%s AND DATE(logged_at)=CURDATE()",(uid,))
        eaten = safe_int(cur.fetchone()["total"])
        db.close()
        today_str = date.today().strftime("%Y-%m-%d")
        activity = []
        for i in range(28):
            d = (date.today()-timedelta(days=27-i)).strftime("%Y-%m-%d")
            activity.append("today" if d==today_str else ("worked" if d in worked else "rest"))
        xp = safe_int(user["xp"])
        lv_name, lv_max, _ = get_level(xp)
        return render_template("home.html", user=user, lb=lb,
            workout_labels=[r["day_label"] for r in wk],
            workout_vals=[safe_int(r["cnt"]) for r in wk],
            cal_labels=[r["day_label"] for r in cd],
            cal_vals=[safe_int(r["cal"]) for r in cd],
            activity=activity, lv_name=lv_name, lv_max=lv_max,
            lv_pct=get_level_pct(xp), eaten=eaten, cal_goal=2000)
    except Exception as e:
        print("HOME ERROR:", traceback.format_exc())
        return "<h2 style='color:white;font-family:sans-serif;padding:40px'>Error: %s</h2>"%e
 
@app.route("/workout", methods=["GET","POST"])
def workout():
    user = get_user()
    if not user: return redirect(url_for("login"))
    msg = ""
    try:
        uid = int(user["id"])
        db = get_db(); cur = db.cursor()
        if request.method == "POST":
            ex = request.form.get("exercise","")
            sets = safe_int(request.form.get("sets",3))
            reps = safe_int(request.form.get("reps",10))
            xp_e = sets * reps * 2
            cur.execute("INSERT INTO workout_log (user_id,exercise,sets,reps,xp_earned) VALUES (%s,%s,%s,%s,%s)",(uid,ex,sets,reps,xp_e))
            cur.execute("UPDATE users SET xp=xp+%s,workouts=workouts+1 WHERE id=%s",(xp_e,uid))
            # Auto-mark calendar as completed
            cur.execute("INSERT INTO calendar_tracking (user_id,track_date,status,exercises_done,xp_earned) VALUES (%s,CURDATE(),'completed',1,%s) ON DUPLICATE KEY UPDATE status='completed',exercises_done=exercises_done+1,xp_earned=xp_earned+%s",(uid,xp_e,xp_e))
            user = get_user()
            msg = "Logged %s! +%d XP" % (ex, xp_e)
        cur.execute("SELECT * FROM workout_log WHERE user_id=%s AND DATE(logged_at)=CURDATE() ORDER BY logged_at DESC",(uid,))
        logs = cur.fetchall(); db.close()
        # Put user's preferred category first, include GIFs and emojis
        user_cat = user.get("workout_category", "Gym")
        ordered_exercises = {}
        if user_cat in EXERCISES:
            ordered_exercises[user_cat] = [{"name": ex, "gif": gif(ex), "emoji": EMOJI_MAP.get(ex,"💪")} for ex in EXERCISES[user_cat]]
        for cat in EXERCISES:
            if cat not in ordered_exercises:
                ordered_exercises[cat] = [{"name": ex, "gif": gif(ex), "emoji": EMOJI_MAP.get(ex,"💪")} for ex in EXERCISES[cat]]
        return render_template("workout.html", user=user, exercises=ordered_exercises, logs=logs, msg=msg, gif_map=GIF)
    except Exception as e:
        return "<h2 style='color:white;padding:40px'>Workout Error: %s</h2>"%e
 
@app.route("/calories", methods=["GET","POST"])
def calories():
    user = get_user()
    if not user: return redirect(url_for("login"))
    msg = ""
    try:
        uid = int(user["id"])
        db = get_db(); cur = db.cursor()
        if request.method == "POST":
            fname = request.form.get("food_name","").strip()
            fcal = safe_int(request.form.get("food_cal",0))
            if fname:
                cur.execute("INSERT INTO food_log (user_id,food_name,calories) VALUES (%s,%s,%s)",(uid,fname,fcal))
                msg = fname + " added!"
        cur.execute("SELECT * FROM food_log WHERE user_id=%s AND DATE(logged_at)=CURDATE() ORDER BY logged_at",(uid,))
        today_food = cur.fetchall()
        cur.execute("SELECT DATE_FORMAT(logged_at,'%%a') as day_label,SUM(calories) as cal FROM food_log WHERE user_id=%s GROUP BY DATE(logged_at) ORDER BY DATE(logged_at) DESC LIMIT 7",(uid,))
        weekly = list(reversed(cur.fetchall())); db.close()
        eaten = sum(safe_int(f["calories"]) for f in today_food)
        cal_goal = calc_daily_calories(user)
        # Macro estimates
        protein_g = int(cal_goal * 0.30 / 4)
        carbs_g = int(cal_goal * 0.45 / 4)
        fats_g = int(cal_goal * 0.25 / 9)
        return render_template("calories.html", user=user, today_food=today_food,
            cal_labels=[r["day_label"] for r in weekly],
            cal_vals=[safe_int(r["cal"]) for r in weekly],
            eaten=eaten, cal_goal=cal_goal, msg=msg,
            protein_g=protein_g, carbs_g=carbs_g, fats_g=fats_g)
    except Exception as e:
        return "<h2 style='color:white;padding:40px'>Calories Error: %s</h2>"%e
 
@app.route("/diet")
def diet():
    user = get_user()
    if not user: return redirect(url_for("login"))
    dk = user["diet"] if user["diet"] in MEALS else "Veg"
    goal = user.get("goal","Weight Loss")
    level = user.get("level","Beginner")
    icons = MEAL_ICONS.get(dk, MEAL_ICONS["Veg"])
    # Goal+Level specific meals
    if goal == "Weight Loss":
        if dk == "Veg":
            meal_names = ["Oats + Banana","Sprouts Salad","Dal + Brown Rice","Tofu Stir Fry","Mixed Veggie Soup","Green Smoothie"]
        else:
            meal_names = ["Egg White Omelette","Grilled Chicken Salad","Tuna Lettuce Wrap","Boiled Eggs + Veggies","Turkey Breast + Greens","Salmon + Asparagus"]
        cals = [220,280,350,300,250,180] if level=="Beginner" else [250,320,380,340,280,220] if level=="Intermediate" else [280,350,420,380,300,250]
    elif goal == "Muscle Gain":
        if dk == "Veg":
            meal_names = ["Peanut Butter Oats","Paneer Tikka + Rice","Chickpea Curry + Roti","Tofu + Quinoa Bowl","Protein Smoothie","Cottage Cheese Salad"]
        else:
            meal_names = ["Egg Omelette + Toast","Grilled Chicken + Rice","Salmon Bowl + Avocado","Steak + Sweet Potato","Protein Shake + Banana","Turkey Wrap + Cheese"]
        cals = [380,480,520,450,350,420] if level=="Beginner" else [420,520,580,500,400,460] if level=="Intermediate" else [480,580,650,560,450,520]
    else:
        if dk == "Veg":
            meal_names = ["Banana Smoothie + Oats","Energy Trail Mix","Dal + Rice + Curd","Sweet Potato + Peanuts","Fruit Bowl + Honey","Veggie Pasta"]
        else:
            meal_names = ["Egg + Whole Wheat Toast","Greek Yogurt + Granola","Chicken Pasta","Fish + Brown Rice","Energy Bar + Banana","Lean Beef + Veggies"]
        cals = [320,280,400,350,250,380] if level=="Beginner" else [360,320,450,400,300,420] if level=="Intermediate" else [400,360,500,450,350,460]
    meals = list(zip(meal_names, icons, cals))
    # Level-specific day plans
    if dk == "Veg":
        if level == "Beginner":
            day_plan = [("7 AM","Oats + Banana + Green Tea"),("10 AM","Mixed Nuts"),("1 PM","Dal + Rice + Salad"),("4 PM","Fruit + Yogurt"),("8 PM","Roti + Sabji")]
        elif level == "Intermediate":
            day_plan = [("6:30 AM","Protein Oats + Banana"),("9:30 AM","Nuts + Protein Shake"),("1 PM","Dal + Brown Rice + Paneer"),("4 PM","PB Toast + Banana"),("7:30 PM","Tofu + Roti + Veggies")]
        else:
            day_plan = [("6 AM","Pre-workout Banana"),("7 AM","Protein Oats + Nuts + Seeds"),("10 AM","Paneer Roll + Shake"),("1 PM","Quinoa + Dal + Salad"),("4 PM","PB Smoothie + Energy Bar"),("8 PM","Tofu + Brown Rice + Veggies")]
    else:
        if level == "Beginner":
            day_plan = [("7 AM","2 Eggs + Toast + Coffee"),("10 AM","Greek Yogurt"),("1 PM","Chicken + Rice + Salad"),("4 PM","Banana + Nuts"),("8 PM","Fish + Veggies")]
        elif level == "Intermediate":
            day_plan = [("6:30 AM","3 Egg Omelette + Toast"),("9:30 AM","Protein Shake + Nuts"),("1 PM","Grilled Chicken + Brown Rice"),("4 PM","Protein Bar + Banana"),("7:30 PM","Salmon + Sweet Potato")]
        else:
            day_plan = [("6 AM","Pre-workout Banana"),("7 AM","4 Eggs + Avocado Toast"),("10 AM","Chicken Breast + Shake"),("1 PM","Steak + Quinoa + Greens"),("4 PM","Protein Smoothie + Nuts"),("8 PM","Salmon + Sweet Potato + Asparagus")]
    if goal == "Muscle Gain": tips = TIPS_GAIN
    elif goal == "Endurance": tips = TIPS_ENDURANCE
    else: tips = TIPS_LOSS
    daily_cal = calc_daily_calories(user)
    protein_target = int(safe_float(user.get("current_weight"), 70) * (2.0 if goal=="Muscle Gain" else 1.6 if goal=="Endurance" else 1.8))
    bmi, bmi_category = calc_bmi(user)
    workout_rec = get_workout_recommendation(user)
    return render_template("diet.html", user=user, meals=meals,
        day_plan=day_plan, tips=tips,
        daily_calories=daily_cal, protein_target=protein_target,
        bmi=bmi, bmi_category=bmi_category, workout_rec=workout_rec)
 
 
@app.route("/calendar")
def calendar_page():
    user = get_user()
    if not user: return redirect(url_for("login"))
    try:
        uid = int(user["id"])
        year = safe_int(request.args.get("year"), date.today().year)
        month = safe_int(request.args.get("month"), date.today().month)
        if month < 1: month, year = 12, year - 1
        if month > 12: month, year = 1, year + 1
        db = get_db(); cur = db.cursor()
        # Get calendar tracking data for this month
        cur.execute("SELECT track_date, status FROM calendar_tracking WHERE user_id=%s AND YEAR(track_date)=%s AND MONTH(track_date)=%s", (uid, year, month))
        tracking = {str(r["track_date"]): r["status"] for r in cur.fetchall()}
        # Also check workout_log for auto-detection
        cur.execute("SELECT DISTINCT DATE(logged_at) as d FROM workout_log WHERE user_id=%s AND YEAR(logged_at)=%s AND MONTH(logged_at)=%s", (uid, year, month))
        worked_dates = {str(r["d"]) for r in cur.fetchall()}
        db.close()
        # Build calendar grid
        first_weekday = cal_module.monthrange(year, month)[0]
        days_in_month = cal_module.monthrange(year, month)[1]
        today = date.today()
        calendar_days = []
        # Empty cells for padding (adjust for Sunday-start)
        start_pad = (first_weekday + 1) % 7
        for _ in range(start_pad):
            calendar_days.append({"day": 0, "status": "empty"})
        completed_count = 0
        missed_count = 0
        for d in range(1, days_in_month + 1):
            current_date = date(year, month, d)
            date_str = str(current_date)
            is_today = current_date == today
            is_future = current_date > today
            is_completed = tracking.get(date_str) == "completed" or date_str in worked_dates
            if is_future:
                status = "future"
            elif is_completed:
                status = "completed"
                completed_count += 1
            elif is_today:
                status = "today"
            else:
                status = "missed"
                missed_count += 1
            calendar_days.append({
                "day": d, "status": status, "date_str": date_str,
                "is_completed": is_completed, "can_toggle": current_date <= today
            })
        # Calculate streak
        streak = safe_int(user.get("streak", 0))
        past_days = completed_count + missed_count
        completion_pct = round(completed_count / max(past_days, 1) * 100)
        # Nav
        prev_month = month - 1 if month > 1 else 12
        prev_year = year if month > 1 else year - 1
        next_month = month + 1 if month < 12 else 1
        next_year = year if month < 12 else year + 1
        month_name = cal_module.month_name[month]
        return render_template("calendar.html", user=user,
            calendar_days=calendar_days, year=year, month=month,
            month_name=month_name, prev_year=prev_year, prev_month=prev_month,
            next_year=next_year, next_month=next_month,
            completed_count=completed_count, missed_count=missed_count,
            streak=streak, completion_pct=completion_pct)
    except Exception as e:
        print("CALENDAR ERROR:", traceback.format_exc())
        return "<h2 style='color:white;padding:40px'>Calendar Error: %s</h2>"%e
 
@app.route("/calendar/toggle", methods=["POST"])
def calendar_toggle():
    user = get_user()
    if not user: return redirect(url_for("login"))
    try:
        uid = int(user["id"])
        track_date = request.form.get("date")
        action = request.form.get("action", "complete")
        db = get_db(); cur = db.cursor()
        if action == "complete":
            cur.execute("INSERT INTO calendar_tracking (user_id,track_date,status) VALUES (%s,%s,'completed') ON DUPLICATE KEY UPDATE status='completed'", (uid, track_date))
        elif action == "uncomplete":
            cur.execute("DELETE FROM calendar_tracking WHERE user_id=%s AND track_date=%s", (uid, track_date))
        else:
            cur.execute("INSERT INTO calendar_tracking (user_id,track_date,status) VALUES (%s,%s,'missed') ON DUPLICATE KEY UPDATE status='missed'", (uid, track_date))
        db.close()
    except Exception as e:
        print("TOGGLE ERROR:", e)
    return redirect(url_for("calendar_page"))
 
@app.route("/timer")
def timer():
    user = get_user()
    if not user: return redirect(url_for("login"))
    return render_template("timer.html", user=user, presets=[(l,s,fmt_time(s)) for l,s in PRESET_TIMERS])
 
@app.route("/challenges")
def challenges():
    user = get_user()
    if not user: return redirect(url_for("login"))
    return render_template("challenges.html", user=user)
 
@app.route("/challenge/<muscle>/<level>")
def challenge(muscle, level):
    user = get_user()
    if not user: return redirect(url_for("login"))
    try:
        if muscle not in CHALLENGES_META or level not in LEVEL_LABELS:
            return redirect(url_for("challenges"))
        meta       = CHALLENGES_META[muscle]
        level_info = LEVEL_LABELS[level]
        uid        = int(user["id"])
        db = get_db(); cur = db.cursor()
 
        # Per-challenge progress: count days completed for THIS muscle+level only
        cur.execute(
            "SELECT days_done FROM challenge_progress "
            "WHERE user_id=%s AND muscle=%s AND level=%s",
            (uid, muscle, level)
        )
        row       = cur.fetchone()
        days_done = int(row["days_done"]) if row else 0
        current_day = min(days_done + 1, 30)
        db.close()
 
        total_pct = round(days_done / 30 * 100)
        days_left = 30 - days_done
        challenge_days = generate_muscle_challenge_days(muscle, level)
 
        return render_template("challenge.html", user=user,
            meta={"title": meta["title"], "emoji": meta["emoji"], "img": meta["img"],
                  "color": level_info["color"], "bg": "linear-gradient(135deg,#0f0c29,#1a1040)",
                  "desc": "%s %s · 30 Day Challenge" % (level_info["emoji"], level_info["label"]),
                  "days": 30, "level": level_info["label"]},
            challenge_days=challenge_days, current_day=current_day,
            total_pct=total_pct, days_left=days_left,
            muscle=muscle, level=level)
    except Exception as e:
        print("CHALLENGE ERROR:", traceback.format_exc())
        return "<h2 style='color:white;padding:40px'>Error: %s</h2>" % e
 
@app.route("/workout-builder", methods=["GET", "POST"])
def workout_builder():
    user = get_user()
    if not user: return redirect(url_for("login"))
    msg = ""; error = ""
    try:
        uid = int(user["id"])
        db = get_db(); cur = db.cursor()
        if request.method == "POST":
            action = request.form.get("action", "")
            if action == "save_plan":
                plan_name = request.form.get("plan_name", "").strip()
                exercises = request.form.getlist("exercise_name[]")
                sets_list = request.form.getlist("sets[]")
                reps_list = request.form.getlist("reps[]")
                if not plan_name: error = "Please give your plan a name."
                elif not exercises: error = "Please add at least one exercise."
                else:
                    cur.execute("INSERT INTO workout_plans (user_id, name) VALUES (%s, %s)", (uid, plan_name))
                    plan_id = cur.lastrowid
                    for i, ex in enumerate(exercises):
                        s = safe_int(sets_list[i]) if i < len(sets_list) else 3
                        r = safe_int(reps_list[i]) if i < len(reps_list) else 10
                        cur.execute("INSERT INTO workout_plan_exercises (plan_id, exercise, sets, reps, order_num) VALUES (%s,%s,%s,%s,%s)", (plan_id, ex, s, r, i))
                    cur.execute("UPDATE users SET xp=xp+50 WHERE id=%s", (uid,))
                    msg = "Plan '%s' saved! +50 XP 🎉" % plan_name
            elif action == "delete_plan":
                plan_id = safe_int(request.form.get("plan_id", 0))
                cur.execute("DELETE FROM workout_plan_exercises WHERE plan_id=%s", (plan_id,))
                cur.execute("DELETE FROM workout_plans WHERE id=%s AND user_id=%s", (plan_id, uid))
                msg = "Plan deleted."
            elif action == "log_plan":
                plan_id = safe_int(request.form.get("plan_id", 0))
                cur.execute("SELECT * FROM workout_plan_exercises WHERE plan_id=%s", (plan_id,))
                plan_exs = cur.fetchall()
                total_xp = 0
                for ex in plan_exs:
                    xp_e = safe_int(ex["sets"]) * safe_int(ex["reps"]) * 2
                    cur.execute("INSERT INTO workout_log (user_id,exercise,sets,reps,xp_earned) VALUES (%s,%s,%s,%s,%s)", (uid, ex["exercise"], ex["sets"], ex["reps"], xp_e))
                    total_xp += xp_e
                cur.execute("UPDATE users SET xp=xp+%s, workouts=workouts+1 WHERE id=%s", (total_xp, uid))
                cur.execute("INSERT INTO calendar_tracking (user_id,track_date,status,exercises_done,xp_earned) VALUES (%s,CURDATE(),'completed',%s,%s) ON DUPLICATE KEY UPDATE status='completed',exercises_done=exercises_done+%s,xp_earned=xp_earned+%s",(uid,len(plan_exs),total_xp,len(plan_exs),total_xp))
                msg = "Workout logged! +%d XP 💪" % total_xp
        cur.execute("SELECT * FROM workout_plans WHERE user_id=%s ORDER BY created_at DESC", (uid,))
        plans_raw = cur.fetchall()
        plans = []
        for p in plans_raw:
            cur.execute("SELECT * FROM workout_plan_exercises WHERE plan_id=%s ORDER BY order_num", (p["id"],))
            exs = cur.fetchall()
            plans.append({"plan": p, "exercises": exs})
        db.close()
        return render_template("workout_builder.html", user=user, all_exercises=ALL_EXERCISES, plans=plans, msg=msg, error=error)
    except Exception as e:
        print("BUILDER ERROR:", traceback.format_exc())
        return "<h2 style='color:white;padding:40px'>Builder Error: %s</h2>"%e
 
@app.route('/view-plan/<int:plan_id>')
def view_plan(plan_id):
    try:
        db = get_db(); cur = db.cursor()
        cur.execute("SELECT * FROM workout_plans WHERE id=%s", (plan_id,))
        plan = cur.fetchone()
        if not plan:
            db.close()
            return "<h2 style='color:white;padding:40px'>Plan not found.</h2>", 404
        cur.execute("SELECT username FROM users WHERE id=%s", (plan["user_id"],))
        owner = cur.fetchone()
        cur.execute("SELECT * FROM workout_plan_exercises WHERE plan_id=%s ORDER BY order_num", (plan_id,))
        exercises = cur.fetchall()
        total_xp = sum(e["sets"] * e["reps"] * 2 for e in exercises)
        db.close()
        return render_template("view_plan.html",
            plan=plan,
            exercises=exercises,
            owner=owner["username"] if owner else "Unknown",
            total_xp=total_xp)
    except Exception as e:
        print("VIEW PLAN ERROR:", traceback.format_exc())
        return "<h2 style='color:white;padding:40px'>Error: %s</h2>" % e

@app.route('/workout-player')
def workout_player():
    user = get_user()
    if not user: return redirect(url_for("login"))
    muscle = request.args.get('muscle')
    level  = request.args.get('level')
    day    = request.args.get('day', type=int)
    challenge_days = generate_muscle_challenge_days(muscle, level)
    day_data = next((d for d in challenge_days if d['day'] == day), None)
    return render_template("workout_player.html", user=user, day_data=day_data,
                           muscle=muscle, level=level)
 
 
# ── COMPLETE WORKOUT  ─────────────────────────────────────────
# Called via POST from:
#   • workout-player  (challenge day finished)
#   • any future section that needs auto-activity logging
#
# Form / JSON fields:
#   exercises  – comma-separated exercise names  (required)
#   source     – e.g. "challenge", "gym", "home", "yoga" (optional, for labelling)
#   muscle     – muscle group slug               (optional)
#   level      – difficulty slug                 (optional)
# ─────────────────────────────────────────────────────────────
@app.route('/complete-workout', methods=['POST'])
def complete_workout():
    user = get_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
 
    try:
        uid = int(user["id"])
 
        # Accept both JSON and form submissions
        if request.is_json:
            data      = request.get_json()
            exercises = data.get("exercises", [])   # list of {"name","sets","reps"}
            source    = data.get("source", "challenge")
        else:
            raw       = request.form.get("exercises", "")
            exercises = [{"name": n.strip(), "sets": 3, "reps": 10}
                         for n in raw.split(",") if n.strip()]
            source    = request.form.get("source", "challenge")
 
        if not exercises:
            return jsonify({"ok": False, "error": "No exercises provided"}), 400
 
        db  = get_db()
        cur = db.cursor()
        total_xp = 0
 
        # 1. Log every exercise into workout_log
        for ex in exercises:
            name = ex.get("name", "Exercise")
            sets = safe_int(ex.get("sets", 3))
            reps = safe_int(ex.get("reps", 10))
            xp_e = sets * reps * 2
            cur.execute(
                "INSERT INTO workout_log (user_id, exercise, sets, reps, xp_earned) "
                "VALUES (%s, %s, %s, %s, %s)",
                (uid, name, sets, reps, xp_e)
            )
            total_xp += xp_e
 
        # 2. Update user XP + workout count
        cur.execute(
            "UPDATE users SET xp=xp+%s, workouts=workouts+1 WHERE id=%s",
            (total_xp, uid)
        )
 
        # 3. Mark today as completed in calendar_tracking (activity grid)
        cur.execute(
            "INSERT INTO calendar_tracking "
            "  (user_id, track_date, status, exercises_done, xp_earned) "
            "VALUES (%s, CURDATE(), 'completed', %s, %s) "
            "ON DUPLICATE KEY UPDATE "
            "  status='completed', "
            "  exercises_done = exercises_done + %s, "
            "  xp_earned      = xp_earned      + %s",
            (uid, len(exercises), total_xp,
                  len(exercises), total_xp)
        )
 
        # 3b. Advance per-challenge progress for THIS muscle+level ONLY
        #     Completing Chest-Beginner Day 1 must NOT unlock Chest-Intermediate Day 2
        if request.is_json:
            ch_muscle = data.get("muscle", "")
            ch_level  = data.get("level",  "")
        else:
            ch_muscle = request.form.get("muscle", "")
            ch_level  = request.form.get("level",  "")
 
        if source == "challenge" and ch_muscle and ch_level:
            cur.execute(
                "INSERT INTO challenge_progress (user_id, muscle, level, days_done) "
                "VALUES (%s, %s, %s, 1) "
                "ON DUPLICATE KEY UPDATE days_done = LEAST(days_done + 1, 30)",
                (uid, ch_muscle, ch_level)
            )
 
        # 4. Update streak: if last_login != today, increment streak
        cur.execute("SELECT last_login, streak FROM users WHERE id=%s", (uid,))
        u = cur.fetchone()
        today = date.today()
        last  = u["last_login"]
        streak = safe_int(u["streak"], 1)
        if last is None or last < today:
            if last == today - timedelta(days=1):
                streak += 1          # consecutive day → extend streak
            elif last != today:
                streak = 1           # gap → reset streak
            cur.execute(
                "UPDATE users SET last_login=%s, streak=%s WHERE id=%s",
                (today, streak, uid)
            )
 
        db.close()
 
        new_xp = safe_int(user["xp"]) + total_xp
        lv_name, lv_max, _ = get_level(new_xp)
 
        return jsonify({
            "ok":         True,
            "xp_earned":  total_xp,
            "total_xp":   new_xp,
            "level":      lv_name,
            "streak":     streak,
            "exercises":  len(exercises),
            "source":     source,
        })
 
    except Exception as e:
        print("COMPLETE-WORKOUT ERROR:", traceback.format_exc())
        return jsonify({"ok": False, "error": str(e)}), 500
 
 
if __name__ == "__main__":
    print("\n" + "="*50)
    print("  FitTrack Pro is running!")
    print("  Open: http://127.0.0.1:5000/")
    print("="*50 + "\n")
    app.run(debug=True, use_reloader=True)