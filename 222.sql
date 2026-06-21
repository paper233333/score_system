USE score_management;

-- 为每门课程设置统一的考试时间（根据课程 ID）
UPDATE `score` SET `exam_time` = '2025-01-10 09:00:00'  WHERE `course_id` = 1; -- 高等数学
UPDATE `score` SET `exam_time` = '2025-01-12 14:00:00' WHERE `course_id` = 2; -- 大学英语
UPDATE `score` SET `exam_time` = '2025-01-15 10:30:00' WHERE `course_id` = 3; -- 数据结构
UPDATE `score` SET `exam_time` = '2025-01-18 08:30:00' WHERE `course_id` = 4; -- 数据库原理
UPDATE `score` SET `exam_time` = '2025-01-20 15:00:00' WHERE `course_id` = 5; -- 计算机网络
UPDATE `score` SET `exam_time` = '2025-01-22 13:00:00' WHERE `course_id` = 6; -- Python编程