import pymysql

def get_db_connection():
    conn = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',  # 改成你设置的实际密码
        database='score_management',
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    return conn

def get_grading_template(course_id):
    """获取指定课程的占比模板"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT usual_percent, exam_percent 
                FROM grading_template 
                WHERE course_id = %s
            """, (course_id,))
            return cur.fetchone()
    finally:
        conn.close()