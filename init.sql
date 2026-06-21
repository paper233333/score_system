-- 创建数据库
CREATE DATABASE IF NOT EXISTS score_management CHARACTER SET utf8mb4;
USE score_management;

-- 用户表（学生和教师）
CREATE TABLE user (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(32) NOT NULL UNIQUE,
    password VARCHAR(128) NOT NULL,
    role ENUM('student','teacher') NOT NULL,
    real_name VARCHAR(32) NOT NULL,
    class_name VARCHAR(32) DEFAULT NULL
);

-- 课程表
CREATE TABLE course (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(64) NOT NULL,
    teacher_id INT NOT NULL,
    credit INT DEFAULT 2,
    semester VARCHAR(20)
);

-- 成绩表
CREATE TABLE score (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    course_id INT NOT NULL,
    score DECIMAL(5,2) CHECK (score >= 0 AND score <= 100),
    exam_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES user(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES course(id) ON DELETE CASCADE,
    UNIQUE KEY unique_score (student_id, course_id)
);

-- 添加教师
INSERT INTO user (username, password, role, real_name) VALUES 
('teacher1', '123456', 'teacher', '王老师'),
('teacher2', '123456', 'teacher', '李老师');

-- 添加学生
INSERT INTO user (username, password, role, real_name, class_name) VALUES 
('student1', '123456', 'student', '张三', '计算机1班'),
('student2', '123456', 'student', '李四', '计算机1班'),
('student3', '123456', 'student', '王五', '计算机2班');

-- 添加课程
INSERT INTO course (name, teacher_id, credit, semester) VALUES 
('高等数学', 1, 4, '2024-2025-1'),
('大学英语', 2, 3, '2024-2025-1'),
('Python编程', 1, 3, '2024-2025-1');

-- 添加成绩
INSERT INTO score (student_id, course_id, score) VALUES 
(1, 1, 85.5), (1, 2, 78), (2, 1, 92), (3, 3, 88);