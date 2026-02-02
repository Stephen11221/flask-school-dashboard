from flask import Flask, render_template_string, request, redirect, session
import secrets
import pymysql
from datetime import datetime

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# MySQL database configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'ROOT',  # CHANGE THIS to your MySQL password
    'database': 'school_portal'
}

def get_db_connection():
    """Create a database connection"""
    try:
        conn = pymysql.connect(**db_config)
        return conn
    except pymysql.Error as e:
        print(f"Database connection error: {e}")
        return None

def init_db():
    """Initialize the database and create tables"""
    try:
        conn = pymysql.connect(
            host=db_config['host'],
            user=db_config['user'],
            password=db_config['password']
        )
        cursor = conn.cursor()
        
        # Create database if it doesn't exist (but don't drop if it exists)
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_config['database']}")
        
        # Use the database
        cursor.execute(f"USE {db_config['database']}")
        
        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(255) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role ENUM('admin', 'teacher', 'student') DEFAULT 'student',
                email VARCHAR(255),
                name VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create courses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                code VARCHAR(50) UNIQUE NOT NULL,
                teacher_id INT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(teacher_id) REFERENCES users(id)
            )
        """)
        
        # Create student_courses table (enrollment)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS student_courses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                course_id INT NOT NULL,
                enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(student_id) REFERENCES users(id),
                FOREIGN KEY(course_id) REFERENCES courses(id)
            )
        """)
        
        # Create grades table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS grades (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                course_id INT NOT NULL,
                assignment VARCHAR(255),
                score DECIMAL(5, 2),
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(student_id) REFERENCES users(id),
                FOREIGN KEY(course_id) REFERENCES courses(id)
            )
        """)
        
        # Create school_settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS school_settings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                school_name VARCHAR(255),
                email VARCHAR(255),
                phone VARCHAR(20),
                address TEXT,
                city VARCHAR(100),
                state VARCHAR(100),
                postal_code VARCHAR(20),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        
        # Create branches table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS branches (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                code VARCHAR(50) UNIQUE NOT NULL,
                city VARCHAR(100),
                phone VARCHAR(20),
                email VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create permissions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                course_id INT NOT NULL,
                attendance_date DATE NOT NULL,
                status ENUM('present', 'absent', 'late') NOT NULL,
                remarks VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES users(id),
                FOREIGN KEY (course_id) REFERENCES courses(id),
                UNIQUE(student_id, course_id, attendance_date)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                course_id INT NOT NULL,
                teacher_id INT NOT NULL,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                file_path VARCHAR(255),
                due_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (course_id) REFERENCES courses(id),
                FOREIGN KEY (teacher_id) REFERENCES users(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assignment_submissions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                assignment_id INT NOT NULL,
                student_id INT NOT NULL,
                submission_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                file_path VARCHAR(255),
                score DECIMAL(5,2),
                feedback TEXT,
                FOREIGN KEY (assignment_id) REFERENCES assignments(id),
                FOREIGN KEY (student_id) REFERENCES users(id),
                UNIQUE(assignment_id, student_id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learning_materials (
                id INT AUTO_INCREMENT PRIMARY KEY,
                course_id INT NOT NULL,
                teacher_id INT NOT NULL,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                file_path VARCHAR(255) NOT NULL,
                material_type ENUM('document', 'video', 'image', 'pdf', 'other') DEFAULT 'document',
                uploaded_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (course_id) REFERENCES courses(id),
                FOREIGN KEY (teacher_id) REFERENCES users(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS exam_scores (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                course_id INT NOT NULL,
                exam_type VARCHAR(100),
                exam_date DATE,
                score DECIMAL(5,2),
                max_score DECIMAL(5,2) DEFAULT 100,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES users(id),
                FOREIGN KEY (course_id) REFERENCES courses(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS behavior_records (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                teacher_id INT NOT NULL,
                course_id INT,
                behavior_type ENUM('excellent', 'good', 'satisfactory', 'needs_improvement', 'poor') DEFAULT 'satisfactory',
                incident_date DATE NOT NULL,
                description TEXT,
                action_taken VARCHAR(255),
                severity ENUM('low', 'medium', 'high') DEFAULT 'low',
                recorded_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES users(id),
                FOREIGN KEY (teacher_id) REFERENCES users(id),
                FOREIGN KEY (course_id) REFERENCES courses(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS parent_communications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                teacher_id INT NOT NULL,
                parent_id INT NOT NULL,
                student_id INT NOT NULL,
                subject VARCHAR(255) NOT NULL,
                message TEXT NOT NULL,
                communication_type ENUM('message', 'email', 'call', 'meeting') DEFAULT 'message',
                status ENUM('draft', 'sent', 'read') DEFAULT 'sent',
                sent_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (teacher_id) REFERENCES users(id),
                FOREIGN KEY (parent_id) REFERENCES users(id),
                FOREIGN KEY (student_id) REFERENCES users(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS permissions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                role VARCHAR(50),
                permission VARCHAR(255),
                UNIQUE(role, permission)
            )
        """)
        
        # Insert default admin user
        cursor.execute("INSERT IGNORE INTO users (username, password, role, name, email) VALUES (%s, %s, %s, %s, %s)", 
                      ('admin', 'admin123', 'admin', 'Administrator', 'admin@school.com'))
        
        # Insert default permissions
        permissions = [
            ('admin', 'create_user'),
            ('admin', 'edit_user'),
            ('admin', 'delete_user'),
            ('admin', 'manage_courses'),
            ('admin', 'view_all_grades'),
            ('admin', 'manage_settings'),
            ('teacher', 'manage_students'),
            ('teacher', 'post_grades'),
            ('student', 'view_grades'),
            ('student', 'view_courses'),
        ]
        for role, perm in permissions:
            cursor.execute("INSERT IGNORE INTO permissions (role, permission) VALUES (%s, %s)", (role, perm))
        
        conn.commit()
        cursor.close()
        conn.close()
        print("✓ School Portal Database initialized successfully!")
        print("Default admin user created:")
        print("  Admin: admin / admin123")
    except pymysql.Error as e:
        print(f"✗ Database initialization error: {e}")

# Initialize database on startup
init_db()

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, role, name FROM users WHERE username = %s AND password = %s", (username, password))
            user = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if user:
                session['user'] = username
                session['role'] = user[1]
                session['user_id'] = user[0]
                session['name'] = user[2]
                if user[1] == 'admin':
                    return redirect('/admin-dashboard')
                elif user[1] == 'teacher':
                    return redirect('/teacher-dashboard')
                else:
                    return redirect('/student-dashboard')
            else:
                error = 'Invalid credentials'
                return render_template_string(login_template, error=error)
        else:
            error = 'Database connection error'
            return render_template_string(login_template, error=error)
    
    return render_template_string(login_template, error=None)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/admin-dashboard')
def admin_dashboard():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    stats = {'students': 0, 'teachers': 0, 'courses': 0}
    
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users WHERE role='student'")
        stats['students'] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE role='teacher'")
        stats['teachers'] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM courses")
        stats['courses'] = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
    
    return render_template_string(admin_dashboard_template, stats=stats)

@app.route('/admin-manage-staff')
def admin_manage_staff():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    students = []
    teachers = []
    
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, email, created_at FROM users WHERE role='student' ORDER BY created_at DESC")
        students = cursor.fetchall()
        
        cursor.execute("SELECT id, name, email, created_at FROM users WHERE role='teacher' ORDER BY created_at DESC")
        teachers = cursor.fetchall()
        
        cursor.close()
        conn.close()
    
    return render_template_string(admin_manage_staff_template, students=students, teachers=teachers)

@app.route('/admin-students')
def admin_students():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    students = []
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, email, created_at FROM users WHERE role='student' ORDER BY created_at DESC")
        students = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template_string(admin_students_template, students=students)

@app.route('/admin-teachers')
def admin_teachers():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    teachers = []
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, email, created_at FROM users WHERE role='teacher' ORDER BY created_at DESC")
        teachers = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template_string(admin_teachers_template, teachers=teachers)

@app.route('/admin-manage-users')
def admin_manage_users():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    users = []
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, name, email, role, created_at FROM users ORDER BY created_at DESC")
        users = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template_string(admin_manage_users_template, users=users)

@app.route('/admin-create-user', methods=['GET', 'POST'])
def admin_create_user():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        role = request.form.get('role', '').strip()
        
        # Validate required fields
        if not all([username, password, name, email, role]):
            error = 'All fields are required'
        elif role not in ['admin', 'teacher', 'student']:
            error = 'Invalid role selected'
        else:
            conn = get_db_connection()
            cursor = None
            try:
                if conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT INTO users (username, password, name, email, role) VALUES (%s, %s, %s, %s, %s)",
                        (username, password, name, email, role)
                    )
                    conn.commit()
                    cursor.close()
                    conn.close()
                    return redirect('/admin-manage-users')
                else:
                    error = 'Database connection failed'
            except pymysql.IntegrityError:
                error = f'Username "{username}" already exists'
            except pymysql.Error as e:
                error = f'Database error: {str(e)}'
            except Exception as e:
                error = f'Unexpected error: {str(e)}'
            finally:
                if cursor:
                    try:
                        cursor.close()
                    except:
                        pass
                if conn:
                    try:
                        conn.close()
                    except:
                        pass
    
    return render_template_string(admin_create_user_template, error=error)

@app.route('/admin-edit-user/<int:user_id>', methods=['GET', 'POST'])
def admin_edit_user(user_id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    user_data = None
    
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        role = request.form.get('role')
        
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET name=%s, email=%s, role=%s WHERE id=%s",
                (name, email, role, user_id)
            )
            conn.commit()
            cursor.close()
            conn.close()
            return redirect('/admin-manage-users')
    
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, name, email, role FROM users WHERE id=%s", (user_id,))
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()
    
    return render_template_string(admin_edit_user_template, user=user_data)

@app.route('/admin-delete-user/<int:user_id>', methods=['POST'])
def admin_delete_user(user_id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    # Don't allow deleting your own account
    if session.get('user_id') == user_id:
        return redirect('/admin-manage-users')
    
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM users WHERE id=%s", (user_id,))
            conn.commit()
        except pymysql.Error as e:
            print(f"Error deleting user: {e}")
        finally:
            cursor.close()
            conn.close()
    
    return redirect('/admin-manage-users')

@app.route('/admin-settings', methods=['GET', 'POST'])
def admin_settings():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    settings = {}
    
    if request.method == 'POST':
        school_name = request.form.get('school_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        city = request.form.get('city')
        
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE school_settings SET school_name=%s, email=%s, phone=%s, address=%s, city=%s WHERE id=1",
                (school_name, email, phone, address, city)
            )
            conn.commit()
            cursor.close()
            conn.close()
            return redirect('/admin-settings')
    
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT school_name, email, phone, address, city FROM school_settings WHERE id=1")
        result = cursor.fetchone()
        if result:
            settings = {'school_name': result[0], 'email': result[1], 'phone': result[2], 'address': result[3], 'city': result[4]}
        cursor.close()
        conn.close()
    
    return render_template_string(admin_settings_template, settings=settings)

@app.route('/admin-branches')
def admin_branches():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    branches = []
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, code, city, phone, email FROM branches ORDER BY created_at DESC")
        branches = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template_string(admin_branches_template, branches=branches)

@app.route('/admin-create-branch', methods=['GET', 'POST'])
def admin_create_branch():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    error_message = None
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip()
        city = request.form.get('city', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        
        if not name or not code:
            error_message = 'Branch Name and Code are required'
        else:
            conn = get_db_connection()
            cursor = None
            try:
                if conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT INTO branches (name, code, city, phone, email) VALUES (%s, %s, %s, %s, %s)",
                        (name, code, city, phone, email)
                    )
                    conn.commit()
                    cursor.close()
                    conn.close()
                    return redirect('/admin-branches')
                else:
                    error_message = 'Database connection failed'
            except pymysql.IntegrityError:
                error_message = f'Branch code "{code}" already exists'
            except pymysql.Error as e:
                error_message = f'Database error: {str(e)}'
            except Exception as e:
                error_message = f'Unexpected error: {str(e)}'
            finally:
                if cursor:
                    try:
                        cursor.close()
                    except:
                        pass
                if conn:
                    try:
                        conn.close()
                    except:
                        pass
    
    return render_template_string(admin_create_branch_template, error_message=error_message)

@app.route('/admin-edit-branch/<int:branch_id>', methods=['GET', 'POST'])
def admin_edit_branch(branch_id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    error_message = None
    branch_data = None
    conn = get_db_connection()
    cursor = None
    
    # Fetch branch data on GET
    if request.method == 'GET':
        try:
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, name, code, city, phone, email FROM branches WHERE id=%s", (branch_id,))
                branch_data = cursor.fetchone()
                if not branch_data:
                    error_message = 'Branch not found'
        except pymysql.Error as e:
            error_message = f'Database error: {str(e)}'
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass
            if conn:
                try:
                    conn.close()
                except:
                    pass
        return render_template_string(admin_edit_branch_template, branch=branch_data, error_message=error_message)
    
    # Handle POST request
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip()
        city = request.form.get('city', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        
        if not name or not code:
            error_message = 'Branch Name and Code are required'
            # Fetch current branch data to show in form
            try:
                if conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT id, name, code, city, phone, email FROM branches WHERE id=%s", (branch_id,))
                    branch_data = cursor.fetchone()
            except pymysql.Error:
                pass
            finally:
                if cursor:
                    try:
                        cursor.close()
                    except:
                        pass
                if conn:
                    try:
                        conn.close()
                    except:
                        pass
            return render_template_string(admin_edit_branch_template, branch=branch_data, error_message=error_message)
        
        try:
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE branches SET name=%s, code=%s, city=%s, phone=%s, email=%s WHERE id=%s",
                    (name, code, city, phone, email, branch_id)
                )
                conn.commit()
                cursor.close()
                conn.close()
                return redirect('/admin-branches')
        except pymysql.IntegrityError:
            error_message = f'Branch code "{code}" already exists'
        except pymysql.Error as e:
            error_message = f'Database error: {str(e)}'
        except Exception as e:
            error_message = f'Unexpected error: {str(e)}'
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass
            if conn:
                try:
                    conn.close()
                except:
                    pass
        
        # Fetch current branch data to show in form
        try:
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, name, code, city, phone, email FROM branches WHERE id=%s", (branch_id,))
                branch_data = cursor.fetchone()
        except pymysql.Error:
            pass
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass
            if conn:
                try:
                    conn.close()
                except:
                    pass
        
        return render_template_string(admin_edit_branch_template, branch=branch_data, error_message=error_message)

@app.route('/admin-delete-branch/<int:branch_id>', methods=['POST'])
def admin_delete_branch(branch_id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM branches WHERE id=%s", (branch_id,))
            conn.commit()
        except pymysql.Error as e:
            print(f"Error deleting branch: {e}")
        finally:
            cursor.close()
            conn.close()
    
    return redirect('/admin-branches')

@app.route('/admin-view-all-grades')
def admin_view_all_grades():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/login')
    
    conn = get_db_connection()
    grades = []
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.name, c.name, g.assignment, g.score, g.date
            FROM grades g
            JOIN users u ON g.student_id = u.id
            JOIN courses c ON g.course_id = c.id
            ORDER BY g.date DESC
        """)
        grades = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template_string(admin_view_all_grades_template, grades=grades)

@app.route('/teacher-dashboard')
def teacher_dashboard():
    if 'user' not in session or session.get('role') != 'teacher':
        return redirect('/login')
    
    conn = get_db_connection()
    courses = []
    students = []
    stats = {'total_students': 0, 'total_courses': 0, 'avg_attendance': 0, 'recent_messages': 0}
    
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, code FROM courses WHERE teacher_id = %s", (session['user_id'],))
        courses = cursor.fetchall()
        
        # Get all students taught by this teacher
        cursor.execute("""
            SELECT DISTINCT u.id, u.name, u.username
            FROM users u
            JOIN student_courses sc ON u.id = sc.student_id
            JOIN courses c ON sc.course_id = c.id
            WHERE c.teacher_id = %s AND u.role = 'student'
            ORDER BY u.name
        """, (session['user_id'],))
        students = cursor.fetchall()
        
        # Calculate statistics
        stats['total_students'] = len(students)
        stats['total_courses'] = len(courses)
        
        # Average attendance
        cursor.execute("""
            SELECT AVG(CASE WHEN status='present' THEN 1 ELSE 0 END) * 100
            FROM attendance a
            JOIN courses c ON a.course_id = c.id
            WHERE c.teacher_id = %s
        """, (session['user_id'],))
        result = cursor.fetchone()
        stats['avg_attendance'] = round(result[0], 1) if result[0] else 0
        
        # Recent parent messages
        cursor.execute("""
            SELECT COUNT(*) FROM parent_communications
            WHERE teacher_id = %s AND DATE(sent_date) = CURDATE()
        """, (session['user_id'],))
        result = cursor.fetchone()
        stats['recent_messages'] = result[0] if result else 0
        
        cursor.close()
        conn.close()
    
    return render_template_string(teacher_dashboard_template, name=session['name'], courses=courses, students=students, stats=stats)

@app.route('/student-dashboard')
def student_dashboard():
    if 'user' not in session or session.get('role') != 'student':
        return redirect('/login')
    
    conn = get_db_connection()
    courses = []
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.id, c.name, c.code, u.name
            FROM courses c
            JOIN student_courses sc ON c.id = sc.course_id
            JOIN users u ON c.teacher_id = u.id
            WHERE sc.student_id = %s
        """, (session['user_id'],))
        courses = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template_string(student_dashboard_template, name=session['name'], courses=courses)

@app.route('/student-grades')
def student_grades():
    if 'user' not in session or session.get('role') != 'student':
        return redirect('/login')
    
    conn = get_db_connection()
    grades = []
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.name, g.assignment, g.score
            FROM grades g
            JOIN courses c ON g.course_id = c.id
            WHERE g.student_id = %s
            ORDER BY g.date DESC
        """, (session['user_id'],))
        grades = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template_string(student_grades_template, name=session['name'], grades=grades)

# ==================== TEACHER FEATURES ====================

@app.route('/teacher-mark-attendance/<int:course_id>', methods=['GET', 'POST'])
def teacher_mark_attendance(course_id):
    if 'user' not in session or session.get('role') != 'teacher':
        return redirect('/login')
    
    conn = get_db_connection()
    students = []
    course_name = ''
    message = ''
    
    try:
        if conn:
            cursor = conn.cursor()
            # Verify teacher owns this course
            cursor.execute("SELECT name FROM courses WHERE id=%s AND teacher_id=%s", (course_id, session['user_id']))
            result = cursor.fetchone()
            if result:
                course_name = result[0]
            else:
                return redirect('/teacher-dashboard')
            
            # Get enrolled students
            cursor.execute("""
                SELECT u.id, u.name, u.username
                FROM users u
                JOIN student_courses sc ON u.id = sc.student_id
                WHERE sc.course_id = %s
                ORDER BY u.name
            """, (course_id,))
            students = cursor.fetchall()
            
            if request.method == 'POST':
                attendance_date = request.form.get('attendance_date')
                for student in students:
                    status = request.form.get(f'status_{student[0]}', 'absent')
                    remarks = request.form.get(f'remarks_{student[0]}', '')
                    
                    cursor.execute("""
                        INSERT INTO attendance (student_id, course_id, attendance_date, status, remarks)
                        VALUES (%s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE status=%s, remarks=%s
                    """, (student[0], course_id, attendance_date, status, remarks, status, remarks))
                
                conn.commit()
                message = 'Attendance marked successfully!'
            
            cursor.close()
    except pymysql.Error as e:
        message = f'Error: {str(e)}'
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
    
    return render_template_string(teacher_mark_attendance_template, 
                                course_id=course_id, 
                                course_name=course_name, 
                                students=students,
                                message=message,
                                name=session['name'])

@app.route('/teacher-upload-materials/<int:course_id>', methods=['GET', 'POST'])
def teacher_upload_materials(course_id):
    if 'user' not in session or session.get('role') != 'teacher':
        return redirect('/login')
    
    conn = get_db_connection()
    materials = []
    course_name = ''
    message = ''
    
    try:
        if conn:
            cursor = conn.cursor()
            # Verify teacher owns this course
            cursor.execute("SELECT name FROM courses WHERE id=%s AND teacher_id=%s", (course_id, session['user_id']))
            result = cursor.fetchone()
            if result:
                course_name = result[0]
            else:
                return redirect('/teacher-dashboard')
            
            if request.method == 'POST':
                title = request.form.get('title', '').strip()
                description = request.form.get('description', '').strip()
                material_type = request.form.get('material_type', 'document')
                
                if not title:
                    message = 'Title is required'
                else:
                    # In production, handle file upload here
                    file_path = f"materials/{course_id}/{title}"
                    cursor.execute("""
                        INSERT INTO learning_materials (course_id, teacher_id, title, description, file_path, material_type)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (course_id, session['user_id'], title, description, file_path, material_type))
                    conn.commit()
                    message = 'Material uploaded successfully!'
            
            cursor.execute("""
                SELECT id, title, description, material_type, uploaded_date
                FROM learning_materials
                WHERE course_id = %s
                ORDER BY uploaded_date DESC
            """, (course_id,))
            materials = cursor.fetchall()
            
            cursor.close()
    except pymysql.Error as e:
        message = f'Error: {str(e)}'
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
    
    return render_template_string(teacher_upload_materials_template,
                                course_id=course_id,
                                course_name=course_name,
                                materials=materials,
                                message=message,
                                name=session['name'])

@app.route('/teacher-enter-scores/<int:course_id>', methods=['GET', 'POST'])
def teacher_enter_scores(course_id):
    if 'user' not in session or session.get('role') != 'teacher':
        return redirect('/login')
    
    conn = get_db_connection()
    students = []
    course_name = ''
    message = ''
    
    try:
        if conn:
            cursor = conn.cursor()
            # Verify teacher owns this course
            cursor.execute("SELECT name FROM courses WHERE id=%s AND teacher_id=%s", (course_id, session['user_id']))
            result = cursor.fetchone()
            if result:
                course_name = result[0]
            else:
                return redirect('/teacher-dashboard')
            
            # Get enrolled students with their current scores
            cursor.execute("""
                SELECT u.id, u.name, COALESCE(es.score, '') as score
                FROM users u
                JOIN student_courses sc ON u.id = sc.student_id
                LEFT JOIN exam_scores es ON u.id = es.student_id AND es.course_id = %s
                WHERE sc.course_id = %s
                ORDER BY u.name
            """, (course_id, course_id))
            students = cursor.fetchall()
            
            if request.method == 'POST':
                exam_type = request.form.get('exam_type', '').strip()
                exam_date = request.form.get('exam_date')
                
                if not exam_type or not exam_date:
                    message = 'Exam type and date are required'
                else:
                    for student in students:
                        score = request.form.get(f'score_{student[0]}', '')
                        if score:
                            try:
                                score = float(score)
                                cursor.execute("""
                                    INSERT INTO exam_scores (student_id, course_id, exam_type, exam_date, score, max_score)
                                    VALUES (%s, %s, %s, %s, %s, 100)
                                    ON DUPLICATE KEY UPDATE score=%s
                                """, (student[0], course_id, exam_type, exam_date, score, score))
                            except ValueError:
                                pass
                    
                    conn.commit()
                    message = 'Scores entered successfully!'
            
            cursor.close()
    except pymysql.Error as e:
        message = f'Error: {str(e)}'
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
    
    return render_template_string(teacher_enter_scores_template,
                                course_id=course_id,
                                course_name=course_name,
                                students=students,
                                message=message,
                                name=session['name'])

@app.route('/teacher-monitor-performance/<int:course_id>', methods=['GET', 'POST'])
def teacher_monitor_performance(course_id):
    if 'user' not in session or session.get('role') != 'teacher':
        return redirect('/login')
    
    conn = get_db_connection()
    students = []
    course_name = ''
    message = ''
    
    try:
        if conn:
            cursor = conn.cursor()
            # Verify teacher owns this course
            cursor.execute("SELECT name FROM courses WHERE id=%s AND teacher_id=%s", (course_id, session['user_id']))
            result = cursor.fetchone()
            if result:
                course_name = result[0]
            else:
                return redirect('/teacher-dashboard')
            
            # Get enrolled students
            cursor.execute("""
                SELECT u.id, u.name
                FROM users u
                JOIN student_courses sc ON u.id = sc.student_id
                WHERE sc.course_id = %s
                ORDER BY u.name
            """, (course_id,))
            students = cursor.fetchall()
            
            if request.method == 'POST':
                for student in students:
                    behavior_type = request.form.get(f'behavior_{student[0]}', 'satisfactory')
                    incident_date = request.form.get(f'date_{student[0]}')
                    description = request.form.get(f'description_{student[0]}', '')
                    
                    if incident_date:
                        cursor.execute("""
                            INSERT INTO behavior_records (student_id, teacher_id, course_id, behavior_type, incident_date, description)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, (student[0], session['user_id'], course_id, behavior_type, incident_date, description))
                
                conn.commit()
                message = 'Performance records updated successfully!'
            
            cursor.close()
    except pymysql.Error as e:
        message = f'Error: {str(e)}'
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
    
    return render_template_string(teacher_monitor_performance_template,
                                course_id=course_id,
                                course_name=course_name,
                                students=students,
                                message=message,
                                name=session['name'])

@app.route('/teacher-communicate-parents/<int:student_id>', methods=['GET', 'POST'])
def teacher_communicate_parents(student_id):
    if 'user' not in session or session.get('role') != 'teacher':
        return redirect('/login')
    
    conn = get_db_connection()
    student_name = ''
    messages = []
    message = ''
    
    try:
        if conn:
            cursor = conn.cursor()
            # Get student info
            cursor.execute("SELECT name FROM users WHERE id=%s AND role='student'", (student_id,))
            result = cursor.fetchone()
            if result:
                student_name = result[0]
            else:
                return redirect('/teacher-dashboard')
            
            if request.method == 'POST':
                subject = request.form.get('subject', '').strip()
                comm_message = request.form.get('message', '').strip()
                comm_type = request.form.get('type', 'message')
                
                if not subject or not comm_message:
                    message = 'Subject and message are required'
                else:
                    # Insert communication record (parent_id would be student's parent, for now using admin as placeholder)
                    cursor.execute("""
                        INSERT INTO parent_communications (teacher_id, parent_id, student_id, subject, message, communication_type)
                        VALUES (%s, 1, %s, %s, %s, %s)
                    """, (session['user_id'], student_id, subject, comm_message, comm_type))
                    conn.commit()
                    message = 'Message sent to parents!'
            
            # Get conversation history
            cursor.execute("""
                SELECT subject, message, communication_type, sent_date
                FROM parent_communications
                WHERE teacher_id=%s AND student_id=%s
                ORDER BY sent_date DESC
                LIMIT 10
            """, (session['user_id'], student_id))
            messages = cursor.fetchall()
            
            cursor.close()
    except pymysql.Error as e:
        message = f'Error: {str(e)}'
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
    
    return render_template_string(teacher_communicate_parents_template,
                                student_id=student_id,
                                student_name=student_name,
                                messages=messages,
                                message=message,
                                name=session['name'])

@app.route('/teacher-generate-report/<int:course_id>')
def teacher_generate_report(course_id):
    if 'user' not in session or session.get('role') != 'teacher':
        return redirect('/login')
    
    conn = get_db_connection()
    course_name = ''
    report_data = {}
    
    try:
        if conn:
            cursor = conn.cursor()
            # Verify teacher owns this course
            cursor.execute("SELECT name FROM courses WHERE id=%s AND teacher_id=%s", (course_id, session['user_id']))
            result = cursor.fetchone()
            if result:
                course_name = result[0]
            else:
                return redirect('/teacher-dashboard')
            
            # Get students enrolled
            cursor.execute("""
                SELECT u.id, u.name
                FROM users u
                JOIN student_courses sc ON u.id = sc.student_id
                WHERE sc.course_id = %s
                ORDER BY u.name
            """, (course_id,))
            students = cursor.fetchall()
            
            report_data['students'] = []
            
            for student in students:
                # Get attendance stats
                cursor.execute("""
                    SELECT COUNT(*), SUM(CASE WHEN status='present' THEN 1 ELSE 0 END)
                    FROM attendance
                    WHERE student_id=%s AND course_id=%s
                """, (student[0], course_id))
                attend = cursor.fetchone()
                total_classes = attend[0] or 0
                present_classes = attend[1] or 0
                attendance_pct = (present_classes / total_classes * 100) if total_classes > 0 else 0
                
                # Get average exam score
                cursor.execute("""
                    SELECT AVG(score) FROM exam_scores
                    WHERE student_id=%s AND course_id=%s
                """, (student[0], course_id))
                avg_score = cursor.fetchone()[0] or 0
                
                # Get latest behavior record
                cursor.execute("""
                    SELECT behavior_type FROM behavior_records
                    WHERE student_id=%s AND course_id=%s
                    ORDER BY incident_date DESC
                    LIMIT 1
                """, (student[0], course_id))
                behavior = cursor.fetchone()[0] if cursor.fetchone() else 'No records'
                
                report_data['students'].append({
                    'name': student[1],
                    'attendance': f"{attendance_pct:.1f}%",
                    'avg_score': f"{avg_score:.2f}",
                    'behavior': behavior
                })
            
            cursor.close()
    except pymysql.Error as e:
        pass
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
    
    return render_template_string(teacher_generate_report_template,
                                course_id=course_id,
                                course_name=course_name,
                                report_data=report_data,
                                name=session['name'])

@app.route('/')
def home():
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>School Portal</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body>
        <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
            <div class="container-fluid">
                <a class="navbar-brand" href="/">School Portal</a>
            </div>
        </nav>
        <div class="container mt-5">
            <h1>Welcome to School Portal</h1>
            <p class="lead">Manage students, teachers, and courses efficiently</p>
            <a href="/login" class="btn btn-primary btn-lg">Login</a>
        </div>
        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    </body>
    </html>
    ''')

login_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Login - School Portal</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; align-items: center; justify-content: center; min-height: 100vh; background: #f8f9fa; }
        .login-container { width: 100%; max-width: 400px; }
        .card { box-shadow: 0 0 10px rgba(0,0,0,0.1); }
    </style>
</head>
<body>
    <div class="login-container">
        <div class="card">
            <div class="card-body">
                <h3 class="card-title text-center mb-4">School Portal Login</h3>
                {% if error %}
                <div class="alert alert-danger">{{ error }}</div>
                {% endif %}
                <form method="POST">
                    <div class="mb-3">
                        <label for="username" class="form-label">Username</label>
                        <input type="text" class="form-control" id="username" name="username" required>
                    </div>
                    <div class="mb-3">
                        <label for="password" class="form-label">Password</label>
                        <input type="password" class="form-control" id="password" name="password" required>
                    </div>
                    <button type="submit" class="btn btn-primary w-100">Login</button>
                </form>
                <hr>
                <p class="text-muted small text-center"><strong>Demo Credentials:</strong></p>
                <p class="text-muted small text-center">Admin: admin / admin123</p>
                <p class="text-muted small text-center">Teacher: teacher1 / teacher123</p>
                <p class="text-muted small text-center">Student: student1 / student123</p>
            </div>
        </div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_dashboard_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Admin Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
        .stat-card { text-align: center; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link active" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link" href="/admin-manage-users">Manage Users</a>
                <a class="nav-link" href="/admin-manage-staff">Manage Staff</a>
                <a class="nav-link" href="/admin-branches">Branches</a>
                <a class="nav-link" href="/admin-view-all-grades">All Grades</a>
                <a class="nav-link" href="/admin-settings">Settings</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Admin Dashboard</h1>
            <p>School Management System Overview</p>
            
            <div class="row mt-4">
                <div class="col-md-4">
                    <div class="card stat-card text-white" style="background-color: #007bff;">
                        <div class="card-body">
                            <h5 class="card-title">Total Students</h5>
                            <h2>{{ stats.students }}</h2>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card stat-card text-white" style="background-color: #28a745;">
                        <div class="card-body">
                            <h5 class="card-title">Total Teachers</h5>
                            <h2>{{ stats.teachers }}</h2>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card stat-card text-white" style="background-color: #ffc107;">
                        <div class="card-body">
                            <h5 class="card-title">Total Courses</h5>
                            <h2>{{ stats.courses }}</h2>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_students_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Manage Students</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link active" href="/admin-students">Manage Students</a>
                <a class="nav-link" href="/admin-teachers">Manage Teachers</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Manage Students</h1>
            <table class="table table-striped mt-4">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Joined Date</th>
                    </tr>
                </thead>
                <tbody>
                    {% for student in students %}
                    <tr>
                        <td>{{ student[0] }}</td>
                        <td>{{ student[1] }}</td>
                        <td>{{ student[2] }}</td>
                        <td>{{ student[3] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_teachers_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Manage Teachers</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link" href="/admin-students">Manage Students</a>
                <a class="nav-link active" href="/admin-teachers">Manage Teachers</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Manage Teachers</h1>
            <table class="table table-striped mt-4">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Joined Date</th>
                    </tr>
                </thead>
                <tbody>
                    {% for teacher in teachers %}
                    <tr>
                        <td>{{ teacher[0] }}</td>
                        <td>{{ teacher[1] }}</td>
                        <td>{{ teacher[2] }}</td>
                        <td>{{ teacher[3] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

teacher_dashboard_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Teacher Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; background-color: #f8f9fa; }
        .sidebar { background: linear-gradient(135deg, #17a2b8 0%, #117a8b 100%); color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; border-left: 3px solid transparent; }
        .sidebar .nav-link:hover { background-color: rgba(255,255,255,0.1); border-left-color: #fff; }
        .sidebar .nav-link.active { background-color: rgba(255,255,255,0.2); border-left-color: #fff; }
        .main-content { flex: 1; padding: 30px; }
        .stat-card { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .stat-card h3 { color: #17a2b8; font-weight: 600; margin-bottom: 10px; }
        .stat-card p { color: #666; margin: 0; }
        .course-card { border: none; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); transition: all 0.3s; }
        .course-card:hover { transform: translateY(-5px); box-shadow: 0 4px 12px rgba(0,0,0,0.15); }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-info">
        <div class="container-fluid">
            <a class="navbar-brand" href="/"><strong><i class="fas fa-book"></i> School Portal</strong></a>
            <span class="navbar-text text-light">Teacher Panel</span>
            <div class="ms-auto">
                <span class="text-light me-3"><i class="fas fa-user"></i> {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4" style="border-bottom: 2px solid rgba(255,255,255,0.2); padding-bottom: 15px;"><i class="fas fa-bars"></i> Quick Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link active" href="/teacher-dashboard"><i class="fas fa-chart-line"></i> Dashboard</a>
                <hr style="border-color: rgba(255,255,255,0.1); margin: 10px 0;">
                <small class="px-3" style="color: rgba(255,255,255,0.7);">TOOLS</small>
                <a class="nav-link" href="#courses" style="font-size: 0.9rem;"><i class="fas fa-graduation-cap"></i> My Courses</a>
                <a class="nav-link" href="#students" style="font-size: 0.9rem;"><i class="fas fa-users"></i> My Students</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <div class="mb-4">
                <h1 style="color: #333;"><i class="fas fa-chart-pie"></i> Teacher Dashboard</h1>
                <p class="text-muted">Manage your courses, track student performance, and communicate with parents</p>
            </div>
            
            <!-- Statistics Cards -->
            <div class="row mb-4">
                <div class="col-md-3">
                    <div class="stat-card">
                        <h3><i class="fas fa-book-open"></i> {{ stats.total_courses }}</h3>
                        <p>Courses Teaching</p>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="stat-card">
                        <h3><i class="fas fa-graduation-cap"></i> {{ stats.total_students }}</h3>
                        <p>Total Students</p>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="stat-card">
                        <h3><i class="fas fa-check-circle"></i> {{ stats.avg_attendance }}%</h3>
                        <p>Avg Attendance</p>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="stat-card">
                        <h3><i class="fas fa-comments"></i> {{ stats.recent_messages }}</h3>
                        <p>Today's Messages</p>
                    </div>
                </div>
            </div>
            
            <!-- Courses Section -->
            <h3 class="mt-5 mb-4" id="courses"><i class="fas fa-book"></i> Your Courses</h3>
            {% if courses %}
            <div class="row">
                {% for course in courses %}
                <div class="col-lg-6 mb-4">
                    <div class="card course-card">
                        <div class="card-header bg-info text-white">
                            <h5 class="mb-0">{{ course[1] }}</h5>
                            <small>Code: {{ course[2] }}</small>
                        </div>
                        <div class="card-body">
                            <p class="mb-3"><strong>Quick Actions:</strong></p>
                            <div class="d-flex flex-wrap gap-2">
                                <a href="/teacher-mark-attendance/{{ course[0] }}" class="btn btn-sm btn-info"><i class="fas fa-check"></i> Attendance</a>
                                <a href="/teacher-upload-materials/{{ course[0] }}" class="btn btn-sm btn-info"><i class="fas fa-upload"></i> Materials</a>
                                <a href="/teacher-enter-scores/{{ course[0] }}" class="btn btn-sm btn-warning"><i class="fas fa-chart-bar"></i> Scores</a>
                                <a href="/teacher-monitor-performance/{{ course[0] }}" class="btn btn-sm btn-danger"><i class="fas fa-exclamation-circle"></i> Performance</a>
                                <a href="/teacher-generate-report/{{ course[0] }}" class="btn btn-sm btn-success"><i class="fas fa-file-pdf"></i> Report</a>
                            </div>
                        </div>
                    </div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <div class="alert alert-info"><i class="fas fa-info-circle"></i> No courses assigned yet.</div>
            {% endif %}
            
            <!-- Students Section -->
            <h3 class="mt-5 mb-4" id="students"><i class="fas fa-users"></i> Students & Parent Communication</h3>
            {% if students %}
            <div class="card">
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-hover mb-0">
                            <thead class="table-light">
                                <tr>
                                    <th><i class="fas fa-user"></i> Student Name</th>
                                    <th><i class="fas fa-envelope"></i> Username</th>
                                    <th><i class="fas fa-comments"></i> Parent Communication</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for student in students %}
                                <tr>
                                    <td><strong>{{ student[1] }}</strong></td>
                                    <td><code>{{ student[2] }}</code></td>
                                    <td>
                                        <a href="/teacher-communicate-parents/{{ student[0] }}" class="btn btn-primary btn-sm">
                                            <i class="fas fa-comment-dots"></i> Send Message
                                        </a>
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
            {% else %}
            <div class="alert alert-info"><i class="fas fa-info-circle"></i> No students assigned yet.</div>
            {% endif %}
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

student_dashboard_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Student Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #28a745; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #218838; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-success">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Student</a>
            <div class="ms-auto">
                <span class="text-light me-3">Welcome, {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/student-dashboard">Dashboard</a>
                <a class="nav-link" href="/student-grades">View Grades</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Student Dashboard</h1>
            <p class="lead">Welcome, {{ name }}!</p>
            
            <h3 class="mt-4">Your Courses</h3>
            {% if courses %}
            <table class="table table-striped mt-3">
                <thead>
                    <tr>
                        <th>Course Name</th>
                        <th>Code</th>
                        <th>Teacher</th>
                    </tr>
                </thead>
                <tbody>
                    {% for course in courses %}
                    <tr>
                        <td>{{ course[1] }}</td>
                        <td>{{ course[2] }}</td>
                        <td>{{ course[3] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% else %}
            <p>No courses enrolled yet.</p>
            {% endif %}
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_manage_staff_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Manage Staff</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
        .nav-tabs .nav-link { color: #495057; }
        .nav-tabs .nav-link.active { color: #495057; border-bottom: 3px solid #dc3545; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link" href="/admin-manage-users">Manage Users</a>
                <a class="nav-link active" href="/admin-manage-staff">Manage Staff</a>
                <a class="nav-link" href="/admin-branches">Branches</a>
                <a class="nav-link" href="/admin-view-all-grades">All Grades</a>
                <a class="nav-link" href="/admin-settings">Settings</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Manage Staff</h1>
            
            <ul class="nav nav-tabs mt-4 mb-4" id="staffTabs" role="tablist">
                <li class="nav-item" role="presentation">
                    <button class="nav-link active" id="students-tab" data-bs-toggle="tab" data-bs-target="#students" type="button" role="tab" aria-controls="students" aria-selected="true">
                        Students
                    </button>
                </li>
                <li class="nav-item" role="presentation">
                    <button class="nav-link" id="teachers-tab" data-bs-toggle="tab" data-bs-target="#teachers" type="button" role="tab" aria-controls="teachers" aria-selected="false">
                        Teachers
                    </button>
                </li>
            </ul>
            
            <div class="tab-content" id="staffTabContent">
                <div class="tab-pane fade show active" id="students" role="tabpanel" aria-labelledby="students-tab">
                    <h3 class="mb-3">Students</h3>
                    {% if students %}
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Name</th>
                                <th>Email</th>
                                <th>Joined Date</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for student in students %}
                            <tr>
                                <td>{{ student[0] }}</td>
                                <td>{{ student[1] }}</td>
                                <td>{{ student[2] }}</td>
                                <td>{{ student[3] }}</td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                    {% else %}
                    <div class="alert alert-info">No students found.</div>
                    {% endif %}
                </div>
                
                <div class="tab-pane fade" id="teachers" role="tabpanel" aria-labelledby="teachers-tab">
                    <h3 class="mb-3">Teachers</h3>
                    {% if teachers %}
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Name</th>
                                <th>Email</th>
                                <th>Joined Date</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for teacher in teachers %}
                            <tr>
                                <td>{{ teacher[0] }}</td>
                                <td>{{ teacher[1] }}</td>
                                <td>{{ teacher[2] }}</td>
                                <td>{{ teacher[3] }}</td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                    {% else %}
                    <div class="alert alert-info">No teachers found.</div>
                    {% endif %}
                </div>
            </div>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

student_grades_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Student Grades</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #28a745; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #218838; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-success">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Student</a>
            <div class="ms-auto">
                <span class="text-light me-3">Welcome, {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/student-dashboard">Dashboard</a>
                <a class="nav-link active" href="/student-grades">View Grades</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Your Grades</h1>
            
            {% if grades %}
            <table class="table table-striped mt-4">
                <thead>
                    <tr>
                        <th>Course</th>
                        <th>Assignment</th>
                        <th>Score</th>
                    </tr>
                </thead>
                <tbody>
                    {% for grade in grades %}
                    <tr>
                        <td>{{ grade[0] }}</td>
                        <td>{{ grade[1] }}</td>
                        <td>{{ grade[2] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% else %}
            <div class="alert alert-info mt-4">No grades available yet.</div>
            {% endif %}
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

# ==================== TEACHER TEMPLATES ====================

teacher_mark_attendance_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Mark Attendance</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #17a2b8; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #117a8b; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-info">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Teacher</a>
            <div class="ms-auto">
                <span class="text-light me-3">Welcome, {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/teacher-dashboard">Back to Dashboard</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Mark Attendance - {{ course_name }}</h1>
            
            {% if message %}
            <div class="alert alert-success">{{ message }}</div>
            {% endif %}
            
            <form method="POST" class="mt-4">
                <div class="mb-3">
                    <label for="attendance_date" class="form-label">Attendance Date *</label>
                    <input type="date" class="form-control" id="attendance_date" name="attendance_date" required>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Student Name</th>
                                <th>Status</th>
                                <th>Remarks</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for student in students %}
                            <tr>
                                <td>{{ student[1] }}</td>
                                <td>
                                    <select class="form-select form-select-sm" name="status_{{ student[0] }}">
                                        <option value="present">Present</option>
                                        <option value="absent">Absent</option>
                                        <option value="late">Late</option>
                                    </select>
                                </td>
                                <td>
                                    <input type="text" class="form-control form-control-sm" name="remarks_{{ student[0] }}" placeholder="Optional remarks">
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                
                <button type="submit" class="btn btn-primary">Mark Attendance</button>
                <a href="/teacher-dashboard" class="btn btn-secondary">Cancel</a>
            </form>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

teacher_upload_materials_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Upload Learning Materials</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #17a2b8; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #117a8b; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-info">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Teacher</a>
            <div class="ms-auto">
                <span class="text-light me-3">Welcome, {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/teacher-dashboard">Back to Dashboard</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Upload Learning Materials - {{ course_name }}</h1>
            
            {% if message %}
            <div class="alert alert-success">{{ message }}</div>
            {% endif %}
            
            <div class="card mt-4">
                <div class="card-body">
                    <h5 class="card-title">Add New Material</h5>
                    <form method="POST">
                        <div class="mb-3">
                            <label for="title" class="form-label">Material Title *</label>
                            <input type="text" class="form-control" id="title" name="title" required>
                        </div>
                        
                        <div class="mb-3">
                            <label for="description" class="form-label">Description</label>
                            <textarea class="form-control" id="description" name="description" rows="3"></textarea>
                        </div>
                        
                        <div class="mb-3">
                            <label for="material_type" class="form-label">Material Type *</label>
                            <select class="form-select" id="material_type" name="material_type" required>
                                <option value="document">Document</option>
                                <option value="video">Video</option>
                                <option value="image">Image</option>
                                <option value="pdf">PDF</option>
                                <option value="other">Other</option>
                            </select>
                        </div>
                        
                        <button type="submit" class="btn btn-primary">Upload Material</button>
                        <a href="/teacher-dashboard" class="btn btn-secondary">Cancel</a>
                    </form>
                </div>
            </div>
            
            <h3 class="mt-5">Uploaded Materials</h3>
            {% if materials %}
            <div class="table-responsive mt-3">
                <table class="table table-striped">
                    <thead>
                        <tr>
                            <th>Title</th>
                            <th>Type</th>
                            <th>Uploaded</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for material in materials %}
                        <tr>
                            <td>{{ material[1] }}</td>
                            <td><span class="badge bg-info">{{ material[3] }}</span></td>
                            <td>{{ material[4] }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
            {% else %}
            <div class="alert alert-info mt-3">No materials uploaded yet.</div>
            {% endif %}
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

teacher_enter_scores_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Enter Exam Scores</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #17a2b8; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #117a8b; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-info">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Teacher</a>
            <div class="ms-auto">
                <span class="text-light me-3">Welcome, {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/teacher-dashboard">Back to Dashboard</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Enter Exam/Test Scores - {{ course_name }}</h1>
            
            {% if message %}
            <div class="alert alert-success">{{ message }}</div>
            {% endif %}
            
            <form method="POST" class="mt-4">
                <div class="row mb-4">
                    <div class="col-md-6">
                        <label for="exam_type" class="form-label">Exam/Test Type *</label>
                        <input type="text" class="form-control" id="exam_type" name="exam_type" placeholder="e.g., Midterm, Quiz 1" required>
                    </div>
                    <div class="col-md-6">
                        <label for="exam_date" class="form-label">Exam Date *</label>
                        <input type="date" class="form-control" id="exam_date" name="exam_date" required>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Student Name</th>
                                <th>Score (out of 100)</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for student in students %}
                            <tr>
                                <td>{{ student[1] }}</td>
                                <td>
                                    <input type="number" class="form-control form-control-sm" name="score_{{ student[0] }}" 
                                           min="0" max="100" step="0.5" placeholder="Score">
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                
                <button type="submit" class="btn btn-success">Save Scores</button>
                <a href="/teacher-dashboard" class="btn btn-secondary">Cancel</a>
            </form>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

teacher_monitor_performance_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Monitor Student Performance</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #17a2b8; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #117a8b; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-info">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Teacher</a>
            <div class="ms-auto">
                <span class="text-light me-3">Welcome, {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/teacher-dashboard">Back to Dashboard</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Monitor Student Performance - {{ course_name }}</h1>
            
            {% if message %}
            <div class="alert alert-success">{{ message }}</div>
            {% endif %}
            
            <form method="POST" class="mt-4">
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Student Name</th>
                                <th>Behavior Type</th>
                                <th>Incident Date</th>
                                <th>Description</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for student in students %}
                            <tr>
                                <td>{{ student[1] }}</td>
                                <td>
                                    <select class="form-select form-select-sm" name="behavior_{{ student[0] }}">
                                        <option value="excellent">Excellent</option>
                                        <option value="good">Good</option>
                                        <option value="satisfactory" selected>Satisfactory</option>
                                        <option value="needs_improvement">Needs Improvement</option>
                                        <option value="poor">Poor</option>
                                    </select>
                                </td>
                                <td>
                                    <input type="date" class="form-control form-control-sm" name="date_{{ student[0] }}">
                                </td>
                                <td>
                                    <input type="text" class="form-control form-control-sm" name="description_{{ student[0] }}" 
                                           placeholder="Details or incident description">
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                
                <button type="submit" class="btn btn-danger">Record Performance</button>
                <a href="/teacher-dashboard" class="btn btn-secondary">Cancel</a>
            </form>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

teacher_communicate_parents_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Communicate with Parents</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #17a2b8; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #117a8b; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-info">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Teacher</a>
            <div class="ms-auto">
                <span class="text-light me-3">Welcome, {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/teacher-dashboard">Back to Dashboard</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Communicate with Parents - {{ student_name }}</h1>
            
            {% if message %}
            <div class="alert alert-success">{{ message }}</div>
            {% endif %}
            
            <div class="card mt-4">
                <div class="card-body">
                    <h5 class="card-title">Send New Message</h5>
                    <form method="POST">
                        <div class="mb-3">
                            <label for="subject" class="form-label">Subject *</label>
                            <input type="text" class="form-control" id="subject" name="subject" required>
                        </div>
                        
                        <div class="mb-3">
                            <label for="message" class="form-label">Message *</label>
                            <textarea class="form-control" id="message" name="message" rows="5" required></textarea>
                        </div>
                        
                        <div class="mb-3">
                            <label for="type" class="form-label">Communication Type</label>
                            <select class="form-select" id="type" name="type">
                                <option value="message">Message</option>
                                <option value="email">Email</option>
                                <option value="call">Call</option>
                                <option value="meeting">Meeting</option>
                            </select>
                        </div>
                        
                        <button type="submit" class="btn btn-primary">Send Message</button>
                        <a href="/teacher-dashboard" class="btn btn-secondary">Cancel</a>
                    </form>
                </div>
            </div>
            
            <h3 class="mt-5">Communication History</h3>
            {% if messages %}
            <div class="mt-3">
                {% for msg in messages %}
                <div class="card mb-3">
                    <div class="card-body">
                        <h6 class="card-subtitle mb-2 text-muted">{{ msg[0] }} ({{ msg[2] }})</h6>
                        <p class="card-text">{{ msg[1] }}</p>
                        <small class="text-muted">{{ msg[3] }}</small>
                    </div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <div class="alert alert-info mt-3">No previous communications.</div>
            {% endif %}
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

teacher_generate_report_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Generate Class Report</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #17a2b8; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #117a8b; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-info">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Teacher</a>
            <div class="ms-auto">
                <span class="text-light me-3">Welcome, {{ name }}</span>
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/teacher-dashboard">Back to Dashboard</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Class Report - {{ course_name }}</h1>
            <p class="lead">Generated Report for Class Performance</p>
            
            {% if report_data.students %}
            <div class="table-responsive mt-4">
                <table class="table table-striped table-hover">
                    <thead class="table-light">
                        <tr>
                            <th>Student Name</th>
                            <th>Attendance %</th>
                            <th>Average Score</th>
                            <th>Behavior</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for student in report_data.students %}
                        <tr>
                            <td><strong>{{ student.name }}</strong></td>
                            <td>
                                <span class="badge bg-{% if student.attendance|float > 80 %}success{% elif student.attendance|float > 60 %}warning{% else %}danger{% endif %}">
                                    {{ student.attendance }}
                                </span>
                            </td>
                            <td>
                                <span class="badge bg-{% if student.avg_score|float > 80 %}success{% elif student.avg_score|float > 60 %}warning{% else %}danger{% endif %}">
                                    {{ student.avg_score }}
                                </span>
                            </td>
                            <td>{{ student.behavior }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
            
            <div class="mt-4">
                <button onclick="window.print()" class="btn btn-primary">Print Report</button>
                <a href="/teacher-dashboard" class="btn btn-secondary">Back</a>
            </div>
            {% else %}
            <div class="alert alert-info mt-4">No student data available for report.</div>
            {% endif %}
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_manage_users_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Manage All Users</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link active" href="/admin-manage-users">Manage Users</a>
                <a class="nav-link" href="/admin-manage-staff">Manage Staff</a>
                <a class="nav-link" href="/admin-branches">Branches</a>
                <a class="nav-link" href="/admin-view-all-grades">All Grades</a>
                <a class="nav-link" href="/admin-settings">Settings</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Manage All Users</h1>
            <a href="/admin-create-user" class="btn btn-success mb-3">Create New User</a>
            
            <div class="table-responsive">
                <table class="table table-striped mt-4">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Username</th>
                            <th>Name</th>
                            <th>Email</th>
                            <th>Role</th>
                            <th>Joined</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for u in users %}
                        <tr>
                            <td>{{ u[0] }}</td>
                            <td>{{ u[1] }}</td>
                            <td>{{ u[2] }}</td>
                            <td>{{ u[3] }}</td>
                            <td><span class="badge bg-info">{{ u[4] }}</span></td>
                            <td>{{ u[5] }}</td>
                            <td>
                                <a href="/admin-edit-user/{{ u[0] }}" class="btn btn-warning btn-sm">Edit</a>
                                <form method="POST" action="/admin-delete-user/{{ u[0] }}" style="display: inline;" onsubmit="return confirm('Are you sure you want to delete this user?');">
                                    <button type="submit" class="btn btn-danger btn-sm">Delete</button>
                                </form>
                            </td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_create_user_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Create User</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; align-items: center; justify-content: center; min-height: 100vh; background: #f8f9fa; }
        .form-container { width: 100%; max-width: 500px; }
    </style>
</head>
<body>
    <div class="form-container">
        <div class="card">
            <div class="card-body">
                <h3 class="card-title text-center mb-4">Create New User</h3>
                {% if error %}
                <div class="alert alert-danger">{{ error }}</div>
                {% endif %}
                <form method="POST">
                    <div class="mb-3">
                        <label for="username" class="form-label">Username</label>
                        <input type="text" class="form-control" id="username" name="username" required>
                    </div>
                    <div class="mb-3">
                        <label for="password" class="form-label">Password</label>
                        <input type="password" class="form-control" id="password" name="password" required>
                    </div>
                    <div class="mb-3">
                        <label for="name" class="form-label">Full Name</label>
                        <input type="text" class="form-control" id="name" name="name" required>
                    </div>
                    <div class="mb-3">
                        <label for="email" class="form-label">Email</label>
                        <input type="email" class="form-control" id="email" name="email" required>
                    </div>
                    <div class="mb-3">
                        <label for="role" class="form-label">Role</label>
                        <select class="form-control" id="role" name="role" required>
                            <option value="">Select Role</option>
                            <option value="admin">Admin</option>
                            <option value="teacher">Teacher</option>
                            <option value="student">Student</option>
                        </select>
                    </div>
                    <button type="submit" class="btn btn-primary w-100">Create User</button>
                    <a href="/admin-manage-users" class="btn btn-secondary w-100 mt-2">Cancel</a>
                </form>
            </div>
        </div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_edit_user_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Edit User</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; align-items: center; justify-content: center; min-height: 100vh; background: #f8f9fa; }
        .form-container { width: 100%; max-width: 500px; }
    </style>
</head>
<body>
    <div class="form-container">
        <div class="card">
            <div class="card-body">
                <h3 class="card-title text-center mb-4">Edit User</h3>
                <form method="POST">
                    <div class="mb-3">
                        <label for="name" class="form-label">Full Name</label>
                        <input type="text" class="form-control" id="name" name="name" value="{{ user[2] }}" required>
                    </div>
                    <div class="mb-3">
                        <label for="email" class="form-label">Email</label>
                        <input type="email" class="form-control" id="email" name="email" value="{{ user[3] }}" required>
                    </div>
                    <div class="mb-3">
                        <label for="role" class="form-label">Role</label>
                        <select class="form-control" id="role" name="role" required>
                            <option value="admin" {% if user[4] == 'admin' %}selected{% endif %}>Admin</option>
                            <option value="teacher" {% if user[4] == 'teacher' %}selected{% endif %}>Teacher</option>
                            <option value="student" {% if user[4] == 'student' %}selected{% endif %}>Student</option>
                        </select>
                    </div>
                    <button type="submit" class="btn btn-primary w-100">Update User</button>
                    <a href="/admin-manage-users" class="btn btn-secondary w-100 mt-2">Cancel</a>
                </form>
            </div>
        </div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_settings_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>School Settings</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link" href="/admin-manage-users">Manage Users</a>
                <a class="nav-link" href="/admin-manage-staff">Manage Staff</a>
                <a class="nav-link" href="/admin-branches">Branches</a>
                <a class="nav-link" href="/admin-view-all-grades">All Grades</a>
                <a class="nav-link active" href="/admin-settings">Settings</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>School Settings</h1>
            <form method="POST" style="max-width: 600px;">
                <div class="mb-3">
                    <label for="school_name" class="form-label">School Name</label>
                    <input type="text" class="form-control" id="school_name" name="school_name" value="{{ settings.get('school_name', '') }}" required>
                </div>
                <div class="mb-3">
                    <label for="email" class="form-label">Email</label>
                    <input type="email" class="form-control" id="email" name="email" value="{{ settings.get('email', '') }}" required>
                </div>
                <div class="mb-3">
                    <label for="phone" class="form-label">Phone</label>
                    <input type="tel" class="form-control" id="phone" name="phone" value="{{ settings.get('phone', '') }}" required>
                </div>
                <div class="mb-3">
                    <label for="address" class="form-label">Address</label>
                    <input type="text" class="form-control" id="address" name="address" value="{{ settings.get('address', '') }}" required>
                </div>
                <div class="mb-3">
                    <label for="city" class="form-label">City</label>
                    <input type="text" class="form-control" id="city" name="city" value="{{ settings.get('city', '') }}" required>
                </div>
                <button type="submit" class="btn btn-primary">Save Settings</button>
            </form>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_branches_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Manage Branches</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link" href="/admin-manage-users">Manage Users</a>
                <a class="nav-link" href="/admin-manage-staff">Manage Staff</a>
                <a class="nav-link active" href="/admin-branches">Branches</a>
                <a class="nav-link" href="/admin-view-all-grades">All Grades</a>
                <a class="nav-link" href="/admin-settings">Settings</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Manage Branches/Campuses</h1>
            <a href="/admin-create-branch" class="btn btn-success mb-3">Add New Branch</a>
            
            <div class="table-responsive">
                <table class="table table-striped mt-4">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Branch Name</th>
                            <th>Code</th>
                            <th>City</th>
                            <th>Phone</th>
                            <th>Email</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for branch in branches %}
                        <tr>
                            <td>{{ branch[0] }}</td>
                            <td>{{ branch[1] }}</td>
                            <td>{{ branch[2] }}</td>
                            <td>{{ branch[3] }}</td>
                            <td>{{ branch[4] }}</td>
                            <td>{{ branch[5] }}</td>
                            <td>
                                <a href="/admin-edit-branch/{{ branch[0] }}" class="btn btn-warning btn-sm">Edit</a>
                                <form method="POST" action="/admin-delete-branch/{{ branch[0] }}" style="display: inline;" onsubmit="return confirm('Are you sure you want to delete this branch?');">
                                    <button type="submit" class="btn btn-danger btn-sm">Delete</button>
                                </form>
                            </td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_create_branch_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Create New Branch</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link" href="/admin-manage-users">Manage Users</a>
                <a class="nav-link" href="/admin-manage-staff">Manage Staff</a>
                <a class="nav-link active" href="/admin-branches">Branches</a>
                <a class="nav-link" href="/admin-view-all-grades">All Grades</a>
                <a class="nav-link" href="/admin-settings">Settings</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Create New Branch</h1>
            
            {% if error_message %}
            <div class="alert alert-danger">{{ error_message }}</div>
            {% endif %}
            
            <form method="POST" class="mt-4" style="max-width: 500px;">
                <div class="mb-3">
                    <label for="name" class="form-label">Branch Name *</label>
                    <input type="text" class="form-control" id="name" name="name" value="{{ request.form.get('name', '') }}" required>
                </div>
                
                <div class="mb-3">
                    <label for="code" class="form-label">Branch Code *</label>
                    <input type="text" class="form-control" id="code" name="code" value="{{ request.form.get('code', '') }}" required>
                </div>
                
                <div class="mb-3">
                    <label for="city" class="form-label">City</label>
                    <input type="text" class="form-control" id="city" name="city" value="{{ request.form.get('city', '') }}">
                </div>
                
                <div class="mb-3">
                    <label for="phone" class="form-label">Phone</label>
                    <input type="text" class="form-control" id="phone" name="phone" value="{{ request.form.get('phone', '') }}">
                </div>
                
                <div class="mb-3">
                    <label for="email" class="form-label">Email</label>
                    <input type="email" class="form-control" id="email" name="email" value="{{ request.form.get('email', '') }}">
                </div>
                
                <button type="submit" class="btn btn-success">Create Branch</button>
                <a href="/admin-branches" class="btn btn-secondary">Cancel</a>
            </form>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_edit_branch_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>Edit Branch</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link" href="/admin-manage-users">Manage Users</a>
                <a class="nav-link" href="/admin-manage-staff">Manage Staff</a>
                <a class="nav-link active" href="/admin-branches">Branches</a>
                <a class="nav-link" href="/admin-view-all-grades">All Grades</a>
                <a class="nav-link" href="/admin-settings">Settings</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>Edit Branch</h1>
            
            {% if error_message %}
            <div class="alert alert-danger">{{ error_message }}</div>
            {% endif %}
            
            <form method="POST" class="mt-4" style="max-width: 500px;">
                <div class="mb-3">
                    <label for="name" class="form-label">Branch Name *</label>
                    <input type="text" class="form-control" id="name" name="name" value="{{ branch[1] }}" required>
                </div>
                
                <div class="mb-3">
                    <label for="code" class="form-label">Branch Code *</label>
                    <input type="text" class="form-control" id="code" name="code" value="{{ branch[2] }}" required>
                </div>
                
                <div class="mb-3">
                    <label for="city" class="form-label">City</label>
                    <input type="text" class="form-control" id="city" name="city" value="{{ branch[3] or '' }}">
                </div>
                
                <div class="mb-3">
                    <label for="phone" class="form-label">Phone</label>
                    <input type="text" class="form-control" id="phone" name="phone" value="{{ branch[4] or '' }}">
                </div>
                
                <div class="mb-3">
                    <label for="email" class="form-label">Email</label>
                    <input type="email" class="form-control" id="email" name="email" value="{{ branch[5] or '' }}">
                </div>
                
                <button type="submit" class="btn btn-warning">Update Branch</button>
                <a href="/admin-branches" class="btn btn-secondary">Cancel</a>
            </form>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

admin_view_all_grades_template = '''
<!DOCTYPE html>
<html>
<head>
    <title>All Grades</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { display: flex; flex-direction: column; min-height: 100vh; }
        .sidebar { background-color: #dc3545; color: white; min-height: calc(100vh - 56px); padding: 20px 0; }
        .sidebar .nav-link { color: #ecf0f1; padding: 12px 20px; }
        .sidebar .nav-link:hover { background-color: #c82333; }
        .main-content { flex: 1; padding: 30px; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">School Portal - Admin</a>
            <div class="ms-auto">
                <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
            </div>
        </div>
    </nav>
    
    <div class="d-flex">
        <div class="sidebar" style="width: 250px;">
            <h5 class="px-3 mb-4">Admin Menu</h5>
            <nav class="nav flex-column">
                <a class="nav-link" href="/admin-dashboard">Dashboard</a>
                <a class="nav-link" href="/admin-manage-users">Manage Users</a>
                <a class="nav-link" href="/admin-manage-staff">Manage Staff</a>
                <a class="nav-link" href="/admin-branches">Branches</a>
                <a class="nav-link active" href="/admin-view-all-grades">All Grades</a>
                <a class="nav-link" href="/admin-settings">Settings</a>
            </nav>
        </div>
        
        <div class="main-content" style="flex: 1;">
            <h1>All Student Grades</h1>
            <table class="table table-striped mt-4">
                <thead>
                    <tr>
                        <th>Student Name</th>
                        <th>Course</th>
                        <th>Assignment</th>
                        <th>Score</th>
                        <th>Date</th>
                    </tr>
                </thead>
                <tbody>
                    {% for grade in grades %}
                    <tr>
                        <td>{{ grade[0] }}</td>
                        <td>{{ grade[1] }}</td>
                        <td>{{ grade[2] }}</td>
                        <td>{{ grade[3] }}</td>
                        <td>{{ grade[4] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

if __name__ == '__main__':
    app.run(debug=True, port=5000)
