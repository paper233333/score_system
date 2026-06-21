-- 临时关闭安全更新模式
SET SQL_SAFE_UPDATES = 0;

-- 执行您的 UPDATE
UPDATE user u
JOIN class c ON u.class_name = c.name
SET u.class_id = c.id
WHERE u.role = 'student' AND u.class_name IS NOT NULL;

-- 重新开启安全更新模式
SET SQL_SAFE_UPDATES = 1;