USE score_management;   -- 请替换为您的实际数据库名
SELECT s.*, u.real_name AS student_name, c.name AS course_name,
       cls.name AS class_name
FROM score s
JOIN user u ON s.student_id = u.id
LEFT JOIN class cls ON u.class_id = cls.id
JOIN course c ON s.course_id = c.id
LIMIT 1000;USE score_management;   -- 请替换为您的实际数据库名
SELECT s.*, u.real_name AS student_name, c.name AS course_name,
       cls.name AS class_name
FROM score s
JOIN user u ON s.student_id = u.id
LEFT JOIN class cls ON u.class_id = cls.id
JOIN course c ON s.course_id = c.id
LIMIT 1000;