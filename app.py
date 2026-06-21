# -*- coding: utf-8 -*-
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
from models import (
    authenticate_user, get_student_scores, get_student_summary,
    get_all_scores_with_info, get_all_courses, get_all_students,
    create_score, update_score, delete_score,
    create_student, create_course, soft_delete_student
)
import os
import pandas as pd
from werkzeug.utils import secure_filename
from db import get_db_connection

app = Flask(__name__)
app.secret_key = 'your-secret-key-123'

# ---------- 上传文件配置 ----------
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'xls'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ==================== 页面路由 ====================
@app.route('/')
def index():
    if 'user_id' in session:
        if session['role'] == 'student':
            return redirect(url_for('student_dashboard'))
        else:
            return redirect(url_for('teacher_dashboard'))
    return redirect(url_for('login_page'))

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/student')
def student_dashboard():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login_page'))
    return render_template('student_dashboard.html', name=session['real_name'])

@app.route('/teacher')
def teacher_dashboard():
    if 'user_id' not in session or session['role'] != 'teacher':
        return redirect(url_for('login_page'))
    return render_template('teacher_dashboard.html', name=session['real_name'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ==================== 公共 API ====================
@app.route('/api/login', methods=['POST'])
def api_login():
    if request.is_json:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
    else:
        username = request.form.get('username')
        password = request.form.get('password')
    user = authenticate_user(username, password)
    if user:
        session['user_id'] = user['id']
        session['role'] = user['role']
        session['real_name'] = user['real_name']
        if request.is_json:
            return jsonify({'code': 200, 'role': user['role']})
        else:
            return redirect(url_for('student_dashboard'))
    else:
        if request.is_json:
            return jsonify({'code': 401, 'message': '用户名或密码错误'}), 401
        else:
            return "用户名或密码错误", 401

@app.route('/api/student/scores')
def api_student_scores():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'code': 403, 'message': '无权访问'}), 403
    sort_by_course = request.args.get('sort') == 'course'
    scores = get_student_scores(session['user_id'], sort_by_course)
    summary = get_student_summary(session['user_id'])
    return jsonify({'code': 200, 'scores': scores, 'summary': summary})

# ==================== 学生端扩展功能 ====================
@app.route('/api/student/export_scores')
def api_export_scores():
    """导出当前学生的成绩为 Excel 文件（含成绩单和统计信息）"""
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'code': 403, 'message': '无权访问'}), 403
    student_id = session['user_id']
    sort_by_course = request.args.get('sort') == 'course'
    scores = get_student_scores(student_id, sort_by_course)
    if not scores:
        return jsonify({'code': 404, 'message': '暂无成绩数据'}), 404
    import io
    df = pd.DataFrame(scores)
    df.rename(columns={
        'course_name': '课程名称',
        'score': '成绩',
        'credit': '学分',
        'exam_time': '考试时间'
    }, inplace=True)
    if 'exam_time' in df.columns:
        df['考试时间'] = pd.to_datetime(df['考试时间']).dt.strftime('%Y-%m-%d %H:%M')
    summary = get_student_summary(student_id)
    summary_df = pd.DataFrame([
        ['平均分', summary['avg']],
        ['总分', summary['total']],
        ['GPA', summary['gpa']]
    ], columns=['统计项', '数值'])
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='成绩单', index=False)
        summary_df.to_excel(writer, sheet_name='统计信息', index=False)
    output.seek(0)
    return send_file(
        output,
        as_attachment=True,
        download_name=f'成绩单_{session["real_name"]}.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

@app.route('/api/student/score_distribution')
def api_score_distribution():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'code': 403, 'message': '无权访问'}), 403
    student_id = session['user_id']
    scores = get_student_scores(student_id, sort_by_course=False)
    if not scores:
        return jsonify({'code': 200, 'distribution': {}})
    bins = [0, 60, 70, 80, 90, 101]
    labels = ['0-59', '60-69', '70-79', '80-89', '90-100']
    from collections import Counter
    counts = {label: 0 for label in labels}
    for s in scores:
        score = s['total_score']
        for i in range(len(bins)-1):
            if bins[i] <= score < bins[i+1]:
                counts[labels[i]] += 1
                break
    return jsonify({'code': 200, 'distribution': counts})

@app.route('/api/student/gpa_trend')
def api_gpa_trend():
    """按学期返回平均绩点（折线图）"""
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'code': 403}), 403
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT term, AVG(
                    CASE 
                        WHEN score >= 90 THEN 4.0
                        WHEN score >= 80 THEN 3.0
                        WHEN score >= 70 THEN 2.0
                        WHEN score >= 60 THEN 1.0
                        ELSE 0.0
                    END
                ) as avg_gpa
                FROM score
                WHERE student_id = %s AND is_deleted = 0 AND term IS NOT NULL AND term != ''
                GROUP BY term
                ORDER BY term
            """, (session['user_id'],))
            rows = cur.fetchall()
            terms = [row['term'] for row in rows]
            gpas = [round(row['avg_gpa'], 2) for row in rows]
    finally:
        conn.close()
    return jsonify({'code': 200, 'terms': terms, 'gpas': gpas})

# ==================== 教师端基础 API ====================
@app.route('/api/teacher/scores')
def api_teacher_scores():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403, 'message': '无权访问'}), 403
    teacher_id = session['user_id']
    sort_student = request.args.get('sort_student') == '1'
    sort_course = request.args.get('sort_course') == '1'
    filter_course = request.args.get('course_id', type=int)

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 修改 SQL：增加 LEFT JOIN class 获取班级名称
            sql = """
                SELECT s.id, u.id as student_id, u.real_name as student_name,
                       cls.name as class_name,   -- 新增班级字段
                       c.name as course_name,
                       s.usual_score, s.exam_score, s.score as total_score,
                       s.exam_time
                FROM score s
                JOIN user u ON s.student_id = u.id
                LEFT JOIN class cls ON u.class_id = cls.id   -- 左连接班级表
                JOIN course c ON s.course_id = c.id
                WHERE u.role = 'student' AND s.is_deleted = 0
                  AND c.teacher_id = %s
            """
            params = [teacher_id]
            if filter_course:
                sql += " AND c.id = %s"
                params.append(filter_course)
            if sort_student:
                sql += " ORDER BY u.real_name ASC"
            elif sort_course:
                sql += " ORDER BY c.name ASC"
            cur.execute(sql, params)
            scores = cur.fetchall()

            # 如果班级名称为空，替换为 '未分班'（前端显示友好）
            for row in scores:
                if row.get('class_name') is None:
                    row['class_name'] = '未分班'

            # 课程列表（仅该教师教的课程）
            cur.execute("SELECT id, name FROM course WHERE teacher_id = %s AND is_deleted = 0", (teacher_id,))
            courses = cur.fetchall()

            # 学生列表（所有学生，用于下拉框）
            cur.execute("""
                SELECT id, real_name, class_name FROM user
                WHERE role='student' AND is_deleted=0 ORDER BY real_name
            """)
            students = cur.fetchall()
    finally:
        conn.close()

    scores_list = [dict(score) for score in scores] if scores else []
    courses_list = [dict(c) for c in courses] if courses else []
    students_list = [dict(s) for s in students] if students else []
    return jsonify({
        'code': 200,
        'scores': scores_list,
        'courses': courses_list,
        'students': students_list
    })

@app.route('/api/teacher/score', methods=['POST'])
def api_create_score():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403, 'message': '无权访问'}), 403
    data = request.get_json()
    usual_score = data.get('usual_score')
    exam_score = data.get('exam_score')
    if usual_score is None or exam_score is None:
        return jsonify({'code': 400, 'message': '平时成绩和期末成绩都必须填写'}), 400
    # 处理学生
    student_id = data.get('student_id')
    if not student_id:
        student_name = data.get('student_name')
        if not student_name:
            return jsonify({'code': 400, 'message': '请填写学生姓名'}), 400
        class_name = data.get('class_name', '未分班')
        student_id = create_student(student_name, class_name)
    # 处理课程
    course_id = data.get('course_id')
    if not course_id:
        course_name = data.get('course_name')
        if not course_name:
            return jsonify({'code': 400, 'message': '请填写课程名称'}), 400
        credit = data.get('credit', 2)
        semester = data.get('semester')
        course_id = create_course(course_name, session['user_id'], credit, semester)
    try:
        create_score(student_id, course_id, usual_score, exam_score)
        return jsonify({'code': 200, 'message': '成绩添加成功'})
    except Exception as e:
        return jsonify({'code': 400, 'message': str(e)}), 400

@app.route('/api/teacher/score/<int:score_id>', methods=['PUT'])
def api_update_score(score_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403, 'message': '无权访问'}), 403
    data = request.get_json()
    usual_score = data.get('usual_score')
    exam_score = data.get('exam_score')
    if usual_score is None or exam_score is None:
        return jsonify({'code': 400, 'message': '请同时提供平时成绩和期末成绩'}), 400
    update_score(score_id, usual_score, exam_score, session['user_id'])
    return jsonify({'code': 200, 'message': '成绩已更新'})

@app.route('/api/teacher/score/<int:score_id>', methods=['DELETE'])
def api_delete_score(score_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403, 'message': '无权访问'}), 403
    delete_score(score_id)
    return jsonify({'code': 200, 'message': '成绩已删除'})

@app.route('/api/teacher/student/<int:student_id>', methods=['DELETE'])
def api_delete_student(student_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    soft_delete_student(student_id)
    return jsonify({'code': 200, 'message': '学生已删除'})

# ==================== 批量导入/导出成绩 ====================
@app.route('/api/teacher/export_scores', methods=['GET'])
def export_scores():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    teacher_id = session['user_id']
    course_id = request.args.get('course_id', type=int)
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            if course_id:
                # 检查课程是否属于该教师
                cur.execute("SELECT id, name FROM course WHERE id=%s AND teacher_id=%s", (course_id, teacher_id))
                course = cur.fetchone()
                if not course:
                    return jsonify({'code': 403, 'message': '无权导出此课程'}), 403
                cur.execute('''
                    SELECT u.real_name AS 学生姓名, 
                           c.name AS 课程名称,
                           s.usual_score AS 平时成绩, 
                           s.exam_score AS 期末成绩
                    FROM score s
                    JOIN user u ON s.student_id = u.id
                    JOIN course c ON s.course_id = c.id
                    WHERE s.course_id = %s 
                      AND s.is_deleted = 0 
                      AND u.is_deleted = 0
                ''', (course_id,))
                rows = cur.fetchall()
                filename = f'{course["name"]}_成绩.xlsx'
            else:
                # 导出该教师所有课程的成绩
                cur.execute('''
                    SELECT u.real_name AS 学生姓名, 
                           c.name AS 课程名称,
                           s.usual_score AS 平时成绩, 
                           s.exam_score AS 期末成绩
                    FROM score s
                    JOIN user u ON s.student_id = u.id
                    JOIN course c ON s.course_id = c.id
                    WHERE s.is_deleted = 0 
                      AND u.is_deleted = 0
                      AND c.teacher_id = %s
                    ORDER BY c.name, u.real_name
                ''', (teacher_id,))
                rows = cur.fetchall()
                filename = '全部成绩.xlsx'
        if not rows:
            return jsonify({'code': 404, 'message': '无数据可导出'}), 404
        df = pd.DataFrame([dict(row) for row in rows])
        # 确保列顺序与需求一致
        df = df[['学生姓名', '课程名称', '平时成绩', '期末成绩']]
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        df.to_excel(filepath, index=False)
        return send_file(filepath, as_attachment=True, download_name=filename)
    finally:
        conn.close()


@app.route('/api/teacher/import_scores', methods=['POST'])
def import_scores():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403

    teacher_id = session['user_id']  # 用于更新日志的 operator_id

    file = request.files.get('file')
    if not file or not allowed_file(file.filename):
        return jsonify({'code': 400, 'message': '请上传 xlsx 或 xls 文件'}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    try:
        df = pd.read_excel(filepath)
        # 期望列名：学生姓名、课程名称、平时成绩、期末成绩
        required = ['学生姓名', '课程名称', '平时成绩', '期末成绩']
        if not all(col in df.columns for col in required):
            return jsonify({'code': 400, 'message': f'Excel 缺少必要列：{", ".join(required)}'}), 400

        conn = get_db_connection()
        success, fail = 0, 0
        error_messages = []

        for idx, row in df.iterrows():
            student_name = str(row['学生姓名']).strip()
            course_name = str(row['课程名称']).strip()
            usual_score = row['平时成绩']
            exam_score = row['期末成绩']

            # 数值校验
            try:
                usual_score = float(usual_score)
                exam_score = float(exam_score)
                if not (0 <= usual_score <= 100) or not (0 <= exam_score <= 100):
                    error_messages.append(f"第{idx + 2}行：成绩超出0-100范围")
                    fail += 1
                    continue
            except (ValueError, TypeError):
                error_messages.append(f"第{idx + 2}行：成绩不是有效数字")
                fail += 1
                continue

            # 查询学生和课程
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM user WHERE real_name=%s AND role='student' AND is_deleted=0",
                            (student_name,))
                student = cur.fetchone()
                if not student:
                    error_messages.append(f"第{idx + 2}行：学生 '{student_name}' 不存在")
                    fail += 1
                    continue

                cur.execute("SELECT id FROM course WHERE name=%s AND is_deleted=0", (course_name,))
                course = cur.fetchone()
                if not course:
                    error_messages.append(f"第{idx + 2}行：课程 '{course_name}' 不存在")
                    fail += 1
                    continue

                # 检查该学生该课程是否已有有效成绩
                cur.execute("SELECT id, score FROM score WHERE student_id=%s AND course_id=%s AND is_deleted=0",
                            (student['id'], course['id']))
                existing = cur.fetchone()

            try:
                if existing:
                    # 更新成绩（调用 update_score）
                    update_score(existing['id'], usual_score, exam_score, teacher_id)
                else:
                    # 新增成绩
                    create_score(student['id'], course['id'], usual_score, exam_score)
                success += 1
            except Exception as e:
                error_messages.append(f"第{idx + 2}行：{str(e)}")
                fail += 1

        conn.close()

        # 将错误信息打印到控制台（便于调试）
        if error_messages:
            print("导入错误详情：")
            for err in error_messages:
                print(err)

        return jsonify({
            'code': 200,
            'message': f'导入完成：成功 {success} 条，失败 {fail} 条',
            'errors': error_messages[:20]  # 返回部分错误信息，供前端显示
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)

# ==================== 成绩统计图表 ====================
@app.route('/api/teacher/course_stats')
def course_stats():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    teacher_id = session['user_id']
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('''
                SELECT c.id, c.name,
                       ROUND(AVG(s.score), 2) as avg_score,
                       MAX(s.score) as max_score,
                       MIN(s.score) as min_score,
                       ROUND(SUM(CASE WHEN s.score >= 60 THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) as pass_rate,
                       ROUND(SUM(CASE WHEN s.score >= 90 THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) as excellent_rate
                FROM score s
                JOIN course c ON s.course_id = c.id
                WHERE s.is_deleted = 0 AND c.teacher_id = %s
                GROUP BY c.id
            ''', (teacher_id,))
            stats = cur.fetchall()
        return jsonify({'code': 200, 'stats': [dict(row) for row in stats]})
    finally:
        conn.close()

@app.route('/api/teacher/score_histogram')
def score_histogram():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    teacher_id = session['user_id']
    course_id = request.args.get('course_id', type=int)
    conn = get_db_connection()
    bins = [(0,59), (60,69), (70,79), (80,89), (90,100)]
    result = {}
    try:
        with conn.cursor() as cur:
            # 如果指定了课程，检查是否属于该教师
            if course_id:
                cur.execute("SELECT id FROM course WHERE id=%s AND teacher_id=%s", (course_id, teacher_id))
                if not cur.fetchone():
                    return jsonify({'code': 403, 'message': '无权查看此课程'}), 403
            for low, high in bins:
                if course_id:
                    cur.execute('''
                        SELECT COUNT(*) as cnt FROM score
                        WHERE course_id=%s AND score BETWEEN %s AND %s AND is_deleted=0
                    ''', (course_id, low, high))
                else:
                    # 全部课程时，只统计该教师所教课程的成绩
                    cur.execute('''
                        SELECT COUNT(*) as cnt FROM score s
                        JOIN course c ON s.course_id = c.id
                        WHERE s.score BETWEEN %s AND %s AND s.is_deleted=0 AND c.teacher_id = %s
                    ''', (low, high, teacher_id))
                cnt = cur.fetchone()['cnt']
                result[f'{low}-{high}'] = cnt
        return jsonify({'code': 200, 'histogram': result})
    finally:
        conn.close()

# ==================== 成绩构成自定义 ====================
@app.route('/api/teacher/grading_template/<int:course_id>', methods=['GET', 'POST'])
def grading_template(course_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    teacher_id = session['user_id']
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 检查课程是否属于该教师
            cur.execute("SELECT id FROM course WHERE id=%s AND teacher_id=%s", (course_id, teacher_id))
            if not cur.fetchone():
                return jsonify({'code': 403, 'message': '无权操作此课程'}), 403

            if request.method == 'GET':
                cur.execute('SELECT * FROM grading_template WHERE course_id=%s', (course_id,))
                row = cur.fetchone()
                return jsonify({'code': 200, 'template': dict(row) if row else None})

            # POST 方法：保存模板并更新成绩总评
            data = request.get_json()
            usual = data.get('usual_percent', 40)
            exam = data.get('exam_percent', 60)
            if usual + exam != 100:
                return jsonify({'code': 400, 'message': '占比之和必须为100'}), 400

            # 1. 保存或更新 grading_template
            cur.execute('''
                INSERT INTO grading_template (course_id, usual_percent, exam_percent)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE usual_percent=%s, exam_percent=%s
            ''', (course_id, usual, exam, usual, exam))

            # 2. 更新该课程所有成绩的总评（score 字段）
            #    总评 = 平时成绩 * usual% + 期末成绩 * exam%
            cur.execute('''
                UPDATE score
                SET score = usual_score * %s / 100 + exam_score * %s / 100
                WHERE course_id = %s AND is_deleted = 0
            ''', (usual, exam, course_id))

            conn.commit()
            return jsonify({'code': 200, 'message': '保存成功，总评已更新'})
    finally:
        conn.close()

# ==================== 课程与班级管理 ====================
@app.route('/api/teacher/courses', methods=['GET'])
def api_courses():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT id, name, credit, semester FROM course WHERE is_deleted=0')
            courses = cur.fetchall()
        return jsonify({'code': 200, 'courses': [dict(c) for c in courses]})
    finally:
        conn.close()

@app.route('/api/teacher/course', methods=['POST'])
def api_create_course():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    data = request.get_json()
    name = data.get('name')
    credit = data.get('credit', 2)
    semester = data.get('semester')
    if not name:
        return jsonify({'code': 400, 'message': '课程名称不能为空'}), 400
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM course WHERE name=%s", (name,))
            if cur.fetchone():
                return jsonify({'code': 400, 'message': '课程名称已存在，请使用其他名称'}), 400
            cur.execute('INSERT INTO course (name, teacher_id, credit, semester) VALUES (%s, %s, %s, %s)',
                        (name, session['user_id'], credit, semester))
            conn.commit()
        return jsonify({'code': 200, 'message': '课程创建成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/teacher/course/<int:course_id>', methods=['PUT'])
def api_update_course(course_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    teacher_id = session['user_id']
    data = request.get_json()
    name = data.get('name')
    credit = data.get('credit', 2)
    semester = data.get('semester')
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 检查是否属于该教师
            cur.execute("SELECT id FROM course WHERE id=%s AND teacher_id=%s", (course_id, teacher_id))
            if not cur.fetchone():
                return jsonify({'code': 403, 'message': '无权修改此课程'}), 403
            if name:
                cur.execute("SELECT id FROM course WHERE name=%s AND id != %s", (name, course_id))
                if cur.fetchone():
                    return jsonify({'code': 400, 'message': '课程名称已存在'}), 400
            cur.execute('UPDATE course SET name=%s, credit=%s, semester=%s WHERE id=%s',
                        (name, credit, semester, course_id))
            conn.commit()
        return jsonify({'code': 200, 'message': '课程更新成功'})
    finally:
        conn.close()

@app.route('/api/teacher/course/<int:course_id>', methods=['DELETE'])
def api_delete_course(course_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    teacher_id = session['user_id']
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM course WHERE id=%s AND teacher_id=%s", (course_id, teacher_id))
            if not cur.fetchone():
                return jsonify({'code': 403, 'message': '无权删除此课程'}), 403
            cur.execute('UPDATE course SET is_deleted=1 WHERE id=%s', (course_id,))
            conn.commit()
        return jsonify({'code': 200, 'message': '课程已删除'})
    finally:
        conn.close()


@app.route('/api/teacher/classes', methods=['GET'])
def api_classes():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT id, name, major, grade FROM class')
            classes = cur.fetchall()
        return jsonify({'code': 200, 'classes': [dict(c) for c in classes]})
    finally:
        conn.close()

@app.route('/api/teacher/class', methods=['POST'])
def api_create_class():
    data = request.get_json()
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('INSERT INTO class (name, major, grade) VALUES (%s, %s, %s)',
                        (data['name'], data.get('major'), data.get('grade')))
            conn.commit()
        return jsonify({'code': 200, 'message': '班级创建成功'})
    finally:
        conn.close()

@app.route('/api/teacher/class/<int:class_id>', methods=['PUT'])
def api_update_class(class_id):
    data = request.get_json()
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('UPDATE class SET name=%s, major=%s, grade=%s WHERE id=%s',
                        (data['name'], data.get('major'), data.get('grade'), class_id))
            conn.commit()
        return jsonify({'code': 200, 'message': '班级更新成功'})
    finally:
        conn.close()

@app.route('/api/teacher/class/<int:class_id>', methods=['DELETE'])
def api_delete_class(class_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('DELETE FROM class WHERE id=%s', (class_id,))
            conn.commit()
        return jsonify({'code': 200, 'message': '班级已删除'})
    finally:
        conn.close()

@app.route('/api/teacher/student/<int:student_id>/class', methods=['PUT'])
def assign_student_class(student_id):
    data = request.get_json()
    class_id = data.get('class_id')
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('UPDATE user SET class_id=%s WHERE id=%s', (class_id, student_id))
            conn.commit()
        return jsonify({'code': 200, 'message': '分配成功'})
    finally:
        conn.close()

# ==================== 成绩申诉处理 ====================
@app.route('/api/student/appeal', methods=['POST'])
def create_appeal():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'code': 403}), 403
    data = request.get_json()
    score_id = data.get('score_id')
    reason = data.get('reason')
    if not score_id or not reason:
        return jsonify({'code': 400, 'message': '参数不全'}), 400
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('''
                INSERT INTO appeal (score_id, student_id, reason)
                VALUES (%s, %s, %s)
            ''', (score_id, session['user_id'], reason))
            conn.commit()
        return jsonify({'code': 200, 'message': '申诉已提交'})
    finally:
        conn.close()

@app.route('/api/teacher/appeals', methods=['GET'])
def list_appeals():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    teacher_id = session['user_id']
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('''
                SELECT a.id, a.reason, a.status, a.created_at, a.teacher_reply,
                       u.real_name as student_name, c.name as course_name, s.score
                FROM appeal a
                JOIN score s ON a.score_id = s.id
                JOIN user u ON a.student_id = u.id
                JOIN course c ON s.course_id = c.id
                WHERE a.status = 'pending' AND c.teacher_id = %s
                ORDER BY a.created_at DESC
            ''', (teacher_id,))
            appeals = cur.fetchall()
        return jsonify({'code': 200, 'appeals': [dict(a) for a in appeals]})
    finally:
        conn.close()

@app.route('/api/teacher/appeal/<int:appeal_id>', methods=['PUT'])
def handle_appeal(appeal_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'code': 403}), 403
    data = request.get_json()
    status = data.get('status')
    reply = data.get('reply', '')
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('''
                UPDATE appeal SET status=%s, teacher_reply=%s, replied_at=NOW()
                WHERE id=%s
            ''', (status, reply, appeal_id))
            conn.commit()
        return jsonify({'code': 200, 'message': '处理完成'})
    finally:
        conn.close()

# ==================== 启动服务器 ====================
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)