# FitTrack Pro 💪

A full-featured fitness tracking web application built with Flask, MySQL, and modern HTML/CSS/JS.

## Features
- **Auth**: Sign up with weight, target, and workout category; Login
- **Dashboard**: Leaderboard, XP/Level system, charts, activity grid
- **Workout Logging**: 5 categories (Gym/Home/Yoga/Cardio/HIIT) with XP
- **Weight Tracker**: Log daily weight with progress chart
- **Calorie Tracker**: Donut chart, macros, weekly bar chart
- **Diet Plan**: Personalized meals, BMI, workout recommendations
- **Calendar**: Monthly green/red tracking (completed/missed)
- **Timer**: Presets (Warm Up, Rest, HIIT, etc.)
- **Challenges**: 7 muscle groups × 3 difficulty levels, 30-day plans
- **Workout Builder**: Create custom routines, save, log
- **Camera**: Optional webcam verification via WebRTC

## Setup

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start MySQL & Create Database
```bash
mysql -u root -p < schema.sql
```

### 3. Run the App
```bash
python app.py
```

### 4. Open in Browser
```
http://127.0.0.1:5000/
```

## Test Accounts
| Email | Password | Goal |
|-------|----------|------|
| demo@test.com | demo123 | Weight Loss |
| alex@test.com | alex123 | Muscle Gain |
| sam@test.com | sam123 | Endurance |

## Tech Stack
- **Backend**: Python Flask
- **Database**: MySQL (PyMySQL)
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js
- **Fonts**: Poppins, Bebas Neue (Google Fonts)
