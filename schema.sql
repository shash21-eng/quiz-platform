-- Run this once to set up the database schema
-- mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS quizapp;
USE quizapp;

-- Users
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(64)  NOT NULL,
    created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP
);

-- Quizzes
CREATE TABLE IF NOT EXISTS quizzes (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    created_by  INT          NOT NULL,
    created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE
);

-- Questions
CREATE TABLE IF NOT EXISTS questions (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    quiz_id        INT  NOT NULL,
    question_text  TEXT NOT NULL,
    correct_option TINYINT NOT NULL,   -- 1-4 matching options table
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
);

-- Options (4 per question)
CREATE TABLE IF NOT EXISTS options (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    question_id   INT         NOT NULL,
    option_number TINYINT     NOT NULL,  -- 1, 2, 3, 4
    option_text   VARCHAR(500) NOT NULL,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

-- Attempts (one row per quiz submission)
CREATE TABLE IF NOT EXISTS attempts (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    user_id   INT      NOT NULL,
    quiz_id   INT      NOT NULL,
    score     INT      NOT NULL,
    total     INT      NOT NULL,
    taken_at  DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
);
