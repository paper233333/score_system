from db import get_db_connection

# 登录验证
def authenticate_user(username, password):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password, role, real_name FROM user "
                "WHERE username=%s AND is_deleted = 0",
                (username,)
            )
            user = cur.fetchone()
            if user and user['password'] == password:
                return user
            return None
    finally:
        conn.close()

# 获取学生成绩（支持按课程排序）
def get_student_scores(student_id, sort_by_course=False):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            sql = """
                SELECT c.name as course_name, 
                       s.usual_score, s.exam_score, 
                       s.score as total_score,
                       s.score as score,   -- 兼容旧字段名
                       c.credit, s.exam_time
                FROM score s
                JOIN course c ON s.course_id = c.id
                WHERE s.student_id = %s AND s.is_deleted = 0
            """
            if sort_by_course:
                sql += " ORDER BY c.name ASC"
            cur.execute(sql, (student_id,))
            rows = cur.fetchall()
            # 如果前端需要 'score' 字段，已经包含
            return rows
    finally:
        conn.close()

# 计算学生统计信息
def get_student_summary(student_id):
    scores = get_student_scores(student_id)
    if not scores:
        return {'avg': 0, 'total': 0, 'gpa': 0}
    total = sum(s['total_score'] for s in scores)
    avg = total / len(scores)
    gpa_total = 0
    for s in scores:
        sc = s['total_score']
        if sc >= 90: gpa_total += 4
        elif sc >= 80: gpa_total += 3
        elif sc >= 70: gpa_total += 2
        elif sc >= 60: gpa_total += 1
    gpa = round(gpa_total / len(scores), 2)
    return {'avg': round(avg, 2), 'total': total, 'gpa': gpa}

# 获取所有课程（用于教师端下拉框）
def get_all_courses():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT id, name FROM course WHERE is_deleted=0")
            return cur.fetchall()
    finally:
        conn.close()

# 获取所有学生列表
def get_all_students():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, real_name, class_name FROM user "
                "WHERE role='student' AND is_deleted = 0 ORDER BY real_name"
            )
            return cur.fetchall()
    finally:
        conn.close()

# 软删除学生（同时软删除该学生的所有成绩）
def soft_delete_student(student_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 软删除学生
            cur.execute("UPDATE user SET is_deleted = 1 WHERE id = %s AND role='student'", (student_id,))
            # 软删除该学生的所有成绩
            cur.execute("UPDATE score SET is_deleted = 1 WHERE student_id = %s", (student_id,))
            conn.commit()
            return cur.rowcount
    finally:
        conn.close()

# ========== 教师端补充的函数 ==========

# 获取所有成绩记录（含学生姓名、课程名称），支持排序和筛选，只显示未软删除的成绩
def get_all_scores_with_info(sort_by_student=False, sort_by_course=False, filter_course=None):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            sql = """
                SELECT s.id, u.id as student_id, u.real_name as student_name, 
                       cls.name as class_name,  -- 新增班级字段
                       c.name as course_name, 
                       s.usual_score, s.exam_score, 
                       s.score as total_score,
                       s.exam_time
                FROM score s
                JOIN user u ON s.student_id = u.id
                LEFT JOIN class cls ON u.class_id = cls.id  -- 左连接班级表
                JOIN course c ON s.course_id = c.id
                WHERE u.role = 'student' AND s.is_deleted = 0
            """
            params = []
            if filter_course:
                sql += " AND c.id = %s"
                params.append(filter_course)
            if sort_by_student:
                sql += " ORDER BY u.real_name ASC"
            elif sort_by_course:
                sql += " ORDER BY c.name ASC"
            cur.execute(sql, params)
            rows = cur.fetchall()
            # 确保 class_name 不为空，前端显示 "未分班"
            for row in rows:
                if row.get('class_name') is None:
                    row['class_name'] = '未分班'
            return rows
    finally:
        conn.close()

# 新增成绩
def create_score(student_id, course_id, usual_score, exam_score):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 获取该课程的成绩构成模板
            cur.execute("SELECT usual_percent, exam_percent FROM grading_template WHERE course_id=%s", (course_id,))
            template = cur.fetchone()
            if template:
                usual_percent = template['usual_percent']
                exam_percent = template['exam_percent']
            else:
                usual_percent, exam_percent = 50, 50  # 默认各占50%

            # 计算总评成绩
            total_score = round((usual_score * usual_percent + exam_score * exam_percent) / 100, 2)

            # 检查是否已存在有效成绩
            cur.execute("SELECT id FROM score WHERE student_id=%s AND course_id=%s AND is_deleted=0",
                        (student_id, course_id))
            if cur.fetchone():
                raise Exception("该学生此课程已有成绩，请使用修改功能")

            cur.execute("""
                INSERT INTO score (student_id, course_id, usual_score, exam_score, score)
                VALUES (%s, %s, %s, %s, %s)
            """, (student_id, course_id, usual_score, exam_score, total_score))
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()

# 修改成绩
def update_score(score_id, new_usual_score, new_exam_score, operator_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 获取旧成绩及课程id
            cur.execute("SELECT student_id, course_id, score FROM score WHERE id=%s", (score_id,))
            old = cur.fetchone()
            if not old:
                return 0

            # 获取课程占比
            cur.execute("SELECT usual_percent, exam_percent FROM grading_template WHERE course_id=%s",
                        (old['course_id'],))
            template = cur.fetchone()
            usual_percent = template['usual_percent'] if template else 50
            exam_percent = template['exam_percent'] if template else 50

            # 计算新总评
            new_total = round((new_usual_score * usual_percent + new_exam_score * exam_percent) / 100, 2)

            # 更新
            cur.execute("""
                UPDATE score 
                SET usual_score=%s, exam_score=%s, score=%s 
                WHERE id=%s
            """, (new_usual_score, new_exam_score, new_total, score_id))

            # 插入日志
            cur.execute("""
                INSERT INTO score_log (score_id, student_id, course_id, old_score, new_score, operator_id)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (score_id, old['student_id'], old['course_id'], old['score'], new_total, operator_id))
            conn.commit()
            return cur.rowcount
    finally:
        conn.close()

# 删除成绩（软删除）
def delete_score(score_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE score SET is_deleted = 1 WHERE id = %s", (score_id,))
            conn.commit()
            return cur.rowcount
    finally:
        conn.close()

def create_student(real_name, class_name):
    """创建新学生，返回新学生的id"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            import time
            username = f"stu_{int(time.time())}"
            password = "123456"
            cur.execute(
                "INSERT INTO user (username, password, role, real_name, class_name) VALUES (%s, %s, 'student', %s, %s)",
                (username, password, real_name, class_name)
            )
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()

def create_course(name, teacher_id=None, credit=2, semester=None):
    """创建新课程，返回课程id。如果课程名+学期已存在，则直接返回已有id（避免重复）"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            if semester:
                cur.execute(
                    "SELECT id FROM course WHERE name=%s AND semester=%s",
                    (name, semester)
                )
            else:
                cur.execute(
                    "SELECT id FROM course WHERE name=%s AND (semester IS NULL OR semester='')",
                    (name,)
                )
            existing = cur.fetchone()
            if existing:
                return existing['id']

            cur.execute(
                "INSERT INTO course (name, teacher_id, credit, semester) VALUES (%s, %s, %s, %s)",
                (name, teacher_id, credit, semester)
            )
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()


def save_grading_template(course_id, usual_percent, exam_percent):
    """保存或更新成绩构成模板，并立即更新该课程所有成绩的总评"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 1. 使用 INSERT ... ON DUPLICATE KEY UPDATE 保存模板
            cur.execute("""
                INSERT INTO grading_template (course_id, usual_percent, exam_percent)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                    usual_percent = VALUES(usual_percent),
                    exam_percent = VALUES(exam_percent)
            """, (course_id, usual_percent, exam_percent))

            # 2. 更新该课程所有成绩的总评（使用新占比）
            cur.execute("""
                UPDATE score
                SET score = usual_score * %s / 100 + exam_score * %s / 100
                WHERE course_id = %s AND is_deleted = 0
            """, (usual_percent, exam_percent, course_id))

            conn.commit()
            return True
    finally:
        conn.close()