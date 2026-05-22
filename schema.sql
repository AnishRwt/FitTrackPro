-- ─────────────────────────────────────────────────────────────
--  FitTrack Pro  –  MySQL Database Schema (v3.0)
--  Run once to set up your database
--  Command: mysql -u root -p < schema.sql
-- ─────────────────────────────────────────────────────────────

CREATE DATABASE  fittrackpro_db;
USE fittrackpro_db;

-- ── USERS TABLE (core) ───────────────────────────────────────
CREATE TABLE users (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(100)  NOT NULL,
    email          VARCHAR(150)  NOT NULL UNIQUE,
    password       VARCHAR(255)  NOT NULL,
    goal           VARCHAR(50)   DEFAULT 'Weight Loss',
    level          VARCHAR(50)   DEFAULT 'Beginner',
    diet           VARCHAR(50)   DEFAULT 'Veg',
    xp             INT           DEFAULT 0,
    streak         INT           DEFAULT 1,
    workouts       INT           DEFAULT 0,
    last_login     DATE,
    current_weight   FLOAT       DEFAULT NULL,
    target_weight    FLOAT       DEFAULT NULL,
    workout_category VARCHAR(50) DEFAULT 'Gym',
    height         FLOAT         DEFAULT NULL,
    age            INT           DEFAULT NULL,
    gender         VARCHAR(10)   DEFAULT NULL,
    created_at     TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
);

-- ── Safely add new columns if upgrading from older versions ──
ALTER TABLE users ADD COLUMN IF NOT EXISTS current_weight   FLOAT       DEFAULT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS target_weight    FLOAT       DEFAULT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS workout_category VARCHAR(50) DEFAULT 'Gym';
ALTER TABLE users ADD COLUMN IF NOT EXISTS height           FLOAT       DEFAULT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS age              INT         DEFAULT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS gender           VARCHAR(10) DEFAULT NULL;

-- ── WORKOUT LOG ──────────────────────────────────────────────
CREATE TABLE workout_log (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    exercise   VARCHAR(100),
    sets       INT DEFAULT 3,
    reps       INT DEFAULT 10,
    xp_earned  INT DEFAULT 0,
    logged_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_date (user_id, logged_at)
);

-- ── WEIGHT LOG ───────────────────────────────────────────────
CREATE TABLE  weight_log (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    day_label  VARCHAR(10),
    kg         FLOAT,
    logged_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_date (user_id, logged_at)
);

-- ── FOOD LOG ─────────────────────────────────────────────────
CREATE TABLE food_log (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    food_name  VARCHAR(150),
    calories   INT DEFAULT 0,
    protein    FLOAT DEFAULT 0,
    logged_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_date (user_id, logged_at)
);

-- ── WORKOUT PLANS (user-created) ─────────────────────────────
CREATE TABLE  workout_plans (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    name       VARCHAR(150) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user (user_id)
);

CREATE TABLE  workout_plan_exercises (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    plan_id     INT NOT NULL,
    exercise    VARCHAR(100),
    sets        INT DEFAULT 3,
    reps        INT DEFAULT 10,
    order_num   INT DEFAULT 0,
    INDEX idx_plan (plan_id)
);

-- ── CALENDAR TRACKING ────────────────────────────────────────
CREATE TABLE  calendar_tracking (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    track_date DATE NOT NULL,
    status     ENUM('completed','missed','rest') DEFAULT 'missed',
    exercises_done INT DEFAULT 0,
    xp_earned  INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_date (user_id, track_date),
    INDEX idx_user_month (user_id, track_date)
);

-- ── NOTIFICATIONS ────────────────────────────────────────────
CREATE TABLE  notifications (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    title      VARCHAR(200) NOT NULL,
    message    TEXT,
    notif_type ENUM('reminder','achievement','goal','system') DEFAULT 'system',
    is_read    TINYINT(1) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_read (user_id, is_read)
);

-- ── USER GOALS ───────────────────────────────────────────────
CREATE TABLE user_goals (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    user_id       INT NOT NULL,
    goal_type     VARCHAR(50) NOT NULL,
    target_value  FLOAT NOT NULL,
    current_value FLOAT DEFAULT 0,
    unit          VARCHAR(20) DEFAULT '',
    is_completed  TINYINT(1) DEFAULT 0,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at  TIMESTAMP NULL,
    INDEX idx_user (user_id)
);

-- ── DAILY RECOMMENDATIONS CACHE ──────────────────────────────
CREATE TABLE  daily_recommendations (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    user_id       INT NOT NULL,
    rec_date      DATE NOT NULL,
    rec_type      ENUM('workout','diet') NOT NULL,
    rec_data      JSON,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_date_type (user_id, rec_date, rec_type),
    INDEX idx_user_date (user_id, rec_date)
);

-- ─────────────────────────────────────────────────────────────
--  SAMPLE DATA
-- ─────────────────────────────────────────────────────────────


-- Sample weight logs for demo user
INSERT INTO weight_log (user_id, day_label, kg, logged_at) VALUES
  (1, 'Mon', 75.5, DATE_SUB(NOW(), INTERVAL 6 DAY)),
  (1, 'Tue', 75.3, DATE_SUB(NOW(), INTERVAL 5 DAY)),
  (1, 'Wed', 75.0, DATE_SUB(NOW(), INTERVAL 4 DAY)),
  (1, 'Thu', 74.8, DATE_SUB(NOW(), INTERVAL 3 DAY)),
  (1, 'Fri', 74.6, DATE_SUB(NOW(), INTERVAL 2 DAY)),
  (1, 'Sat', 74.5, DATE_SUB(NOW(), INTERVAL 1 DAY)),
  (1, 'Sun', 74.3, NOW())
ON DUPLICATE KEY UPDATE id=id;

-- Sample food logs
INSERT INTO food_log (user_id, food_name, calories, logged_at) VALUES
  (1, 'Oats + Banana', 320, NOW()),
  (1, 'Dal + Rice', 450, NOW()),
  (1, 'Paneer Sabji', 380, NOW())
ON DUPLICATE KEY UPDATE id=id;

-- Sample workout logs
INSERT INTO workout_log (user_id, exercise, sets, reps, xp_earned, logged_at) VALUES
  (1, 'Push-ups', 3, 15, 90, DATE_SUB(NOW(), INTERVAL 1 DAY)),
  (1, 'Squats', 4, 12, 96, DATE_SUB(NOW(), INTERVAL 1 DAY)),
  (1, 'Plank', 3, 10, 60, NOW()),
  (1, 'Burpees', 3, 10, 60, NOW())
ON DUPLICATE KEY UPDATE id=id;

-- Sample calendar tracking
INSERT INTO calendar_tracking (user_id, track_date, status, exercises_done, xp_earned) VALUES
  (1, DATE_SUB(CURDATE(), INTERVAL 5 DAY), 'completed', 4, 120),
  (1, DATE_SUB(CURDATE(), INTERVAL 4 DAY), 'completed', 3, 90),
  (1, DATE_SUB(CURDATE(), INTERVAL 3 DAY), 'missed', 0, 0),
  (1, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 'completed', 5, 150),
  (1, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 'completed', 4, 120),
  (1, CURDATE(), 'completed', 2, 60)
ON DUPLICATE KEY UPDATE id=id;

-- Sample notifications
INSERT INTO notifications (user_id, title, message, notif_type) VALUES
  (1, '🔥 5-Day Streak!', 'You''ve been consistent for 5 days. Keep it up!', 'achievement'),
  (1, '💪 Time to Train!', 'Don''t forget your workout today. Your body will thank you!', 'reminder'),
  (1, '🎯 Goal Check', 'You''re 7kg away from your target weight. Stay focused!', 'goal')
ON DUPLICATE KEY UPDATE id=id;

-- Sample goals
INSERT INTO user_goals (user_id, goal_type, target_value, current_value, unit) VALUES
  (1, 'weight_loss', 7.0, 2.5, 'kg'),
  (1, 'workouts_month', 20, 8, 'sessions'),
  (1, 'streak_days', 30, 5, 'days')
ON DUPLICATE KEY UPDATE id=id;
