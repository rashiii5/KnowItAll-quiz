from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = 'supersecretkey'

DB_FILE = 'kowitall.db'
teacher_secret_key = 'IAmTeacher'

# Function to create and connect to the database
def create_connection():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Create user table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )''')

    # Create quizzes table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT DEFAULT ''
        )''')

    # Create questions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            option1 TEXT NOT NULL,
            option2 TEXT NOT NULL,
            option3 TEXT NOT NULL,
            option4 TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        )''')

    conn.commit()
    return conn

# Function to create a new user
def create(username, password, role):
    query = "INSERT INTO user VALUES (?, ?, ?)"
    print(query)
    conn = create_connection()
    cur = conn.cursor()
    cur.execute(query, (username, password, role))
    conn.commit()
    conn.close()

# Function to find a user by username
def find_by_username(username):
    query = "SELECT username, password, role FROM user WHERE username = ?"
    conn = create_connection()
    cur = conn.cursor()
    cur.execute(query, (username,))
    row = cur.fetchone()
    conn.close()

    if row:
        return {'username': row[0], 'password': row[1], 'role': row[2]}
    else:
        return None

# Function to get a database connection
def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

# Check Password
def is_strong_password(password):
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    has_upper = has_special = has_lower = has_digit = False
    special_characters = set("!@#$%^&*(),.?\":{}|<>")

    for char in password:
        if char.isupper():
            has_upper = True
        elif char.islower():
            has_lower = True
        elif char.isdigit():
            has_digit = True
        elif char in special_characters:
            has_special = True

    if not has_upper:
        return False, "Password must contain at least one uppercase letter"
    if not has_lower:
        return False, "Password must contain at least one lowercase letter"
    if not has_digit:
        return False, "Password must contain at least one digit"
    if not has_special:
        return False, "Password must contain at least one special character"
    
    return True, "Password is strong"

@app.route('/')
def index():
    return render_template('index.html')

# Login route and logic
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        print(f"Received login request with username: {username} and password: {password}")

        user = find_by_username(username)

        if user:
            print(f"User found in database: {user}")
            if user['password'] == password:
                session['username'] = username
                session['role'] = user['role']
                print("Login successful!")
                return redirect(url_for('quiz_main'))
            else:
                print("Incorrect password")
        else:
            print("User not found")

        error_message = 'Invalid username or password'
        return render_template('login.html', error_message=error_message)
    else:
        return render_template('login.html')

# User creation route and logic
@app.route('/create_user', methods=['GET', 'POST'])
def create_user():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        teacher_pass = request.form.get('teacher_pass')
        print(role)

        if find_by_username(username):
            error_message = 'Username already exists'
            return render_template('create_user.html', error_message=error_message)
        
        checkpassword,error_message=is_strong_password(password)
        if not checkpassword:
            return render_template('create_user.html', error_message=error_message)
        
        if role=='teacher':
            if teacher_pass!=teacher_secret_key:
                error_message = 'Incorrect Teacher Code'
                return render_template('create_user.html', error_message=error_message)
        
        create(username, password, role)
        return redirect(url_for('login'))
    return render_template('create_user.html')

# Quiz main page route and logic
@app.route('/quiz_main')
def quiz_main():
    conn = get_db_connection()
    quizzes = conn.execute('SELECT * FROM quizzes').fetchall()
    conn.close()

    username = session.get('username')
    user = find_by_username(username)
    print(user)
    if user and user['role'] == 'teacher':
        can_create_quiz = True
    else:
        can_create_quiz = False

    return render_template('quiz_main.html', quizzes=quizzes, can_create_quiz=can_create_quiz)

# Route to create a new quiz
@app.route('/create_quiz', methods=('GET', 'POST'))
def create_quiz():
    if request.method == 'POST':
        quiz_name = request.form['quiz_name']
        quiz_description = request.form['quiz_description']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO quizzes (name, description) VALUES (?, ?)', (quiz_name, quiz_description))
        quiz_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return redirect(url_for('add_question', quiz_id=quiz_id))
    
    return render_template('create_quiz.html')

# Route to add a question to a quiz
@app.route('/add_question/<int:quiz_id>', methods=('GET', 'POST'))
def add_question(quiz_id):
    if request.method == 'POST':
        question = request.form['question']
        option1 = request.form['option1']
        option2 = request.form['option2']
        option3 = request.form['option3']
        option4 = request.form['option4']
        correct_option = request.form['correct_option']
        
        conn = get_db_connection()
        conn.execute('INSERT INTO questions (quiz_id, question, option1, option2, option3, option4, correct_option) VALUES (?, ?, ?, ?, ?, ?, ?)',
                     (quiz_id, question, option1, option2, option3, option4, correct_option))
        conn.commit()
        conn.close()
        
        if 'add_another' in request.form:
            return redirect(url_for('add_question', quiz_id=quiz_id))
        else:
            return redirect(url_for('all_questions', quiz_id=quiz_id))
    
    return render_template('add_question.html', quiz_id=quiz_id)

# Route to display all questions in a quiz
@app.route('/all_questions/<int:quiz_id>')
def all_questions(quiz_id):
    conn = get_db_connection()
    quiz_name = conn.execute('SELECT name FROM quizzes WHERE id = ?', (quiz_id,)).fetchone()['name']
    quiz_description = conn.execute('SELECT description FROM quizzes WHERE id = ?', (quiz_id,)).fetchone()['description']
    questions = conn.execute('SELECT * FROM questions WHERE quiz_id = ?', (quiz_id,)).fetchall()
    conn.close()

    return render_template('all_questions.html', quiz_name=quiz_name, quiz_description=quiz_description, questions=questions)

#Route to delete a quiz
@app.route('/delete_quiz')
def delete_quiz():
    conn = get_db_connection()
    quizzes = conn.execute('SELECT * FROM quizzes').fetchall()
    conn.close()
    return render_template('delete_quiz.html', quizzes=quizzes)

#Logic to delete a quiz
@app.route('/del_quiz/<int:quiz_id>')
def del_quiz(quiz_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM quizzes WHERE id = ?', (quiz_id,))
    conn.commit()
    conn.close()
    print("deleted")
    return redirect(url_for('quiz_main'))

@app.route('/edit_quiz', methods=['GET','POST'])
def edit_quiz():
    conn = get_db_connection()
    quizzes = conn.execute('SELECT id, name FROM quizzes').fetchall()
    conn.close()

    if request.method == 'POST':
        op = request.form['operation']
        quiz_id = request.form['quiz_id']

        if (op == 'add'):
            return redirect(url_for('add_question', quiz_id=quiz_id))
        elif (op == 'delete'):
            return redirect(url_for('del_question', quiz_id=quiz_id))
        elif (op == 'update'):
            return redirect(url_for('update_quiz', quiz_id=quiz_id))
    
    return render_template('quiz_edit.html', quizzes=quizzes)

@app.route('/update_quiz/<int:quiz_id>',methods=('GET', 'POST'))
def update_quiz(quiz_id):
    conn = get_db_connection()
    quiz_name = conn.execute('SELECT name FROM quizzes WHERE id = ?', (quiz_id,)).fetchone()['name']
    questions = conn.execute('SELECT * FROM questions WHERE quiz_id = ?', (quiz_id,)).fetchall()
    conn.close()

    if request.method == 'POST':
        question_id = request.form['question_id']

        return redirect(url_for('update_question', question_id=question_id))

    return render_template('quiz_update.html', quiz_name=quiz_name, questions=questions)

@app.route('/update_question/<int:question_id>', methods=('GET', 'POST'))
def update_question(question_id):
    conn = get_db_connection()
    question = conn.execute('SELECT * FROM questions WHERE id = ?', (question_id,)).fetchone()
    conn.close()
    
    if request.method == 'POST':
        updated_question = request.form['question']
        updated_option1 = request.form['option1']
        updated_option2 = request.form['option2']
        updated_option3 = request.form['option3']
        updated_option4 = request.form['option4']
        updated_correct_option = request.form['correct_option']
        
        conn = get_db_connection()
        conn.execute('''UPDATE questions SET question = ?, option1 = ?, option2 = ?, option3 = ?, option4 = ?, correct_option = ? WHERE id = ?''', 
                     (updated_question, updated_option1, updated_option2, updated_option3, updated_option4, updated_correct_option, question_id))
        conn.commit()
        conn.close()

        return redirect(url_for('edit_quiz'))

    return render_template('update_question.html',question=question)

@app.route('/del_question/<int:quiz_id>', methods=('GET', 'POST'))
def del_question(quiz_id):
    conn = get_db_connection()
    quiz_name = conn.execute('SELECT name FROM quizzes WHERE id = ?', (quiz_id,)).fetchone()['name']
    questions = conn.execute('SELECT * FROM questions WHERE quiz_id = ?', (quiz_id,)).fetchall()
    conn.close()

    if request.method == 'POST':
        question_id = request.form['question_id']

        conn = get_db_connection()
        conn.execute('DELETE FROM questions WHERE id = ?', (question_id,))
        conn.commit()
        conn.close()

    return render_template('del_question.html', quiz_name=quiz_name, questions=questions)

# Route to start a quiz
@app.route('/quiz/<int:quiz_id>')
def quiz(quiz_id):
    conn = get_db_connection()
    quiz = conn.execute('SELECT * FROM quizzes WHERE id = ?', (quiz_id,)).fetchone()
    questions = conn.execute('SELECT * FROM questions WHERE quiz_id = ?', (quiz_id,)).fetchall()
    conn.close()

    session['quiz'] = {'name': quiz[1],'description':quiz[2]}
    session['quiz_id'] = quiz_id
    session['current_question'] = 0
    session['score'] = 0
    session['questions'] = [dict(q) for q in questions]

    return render_template('quiz.html', quiz=quiz, question=session['questions'][0])

# Route to handle the next question in a quiz
@app.route('/next_question', methods=['POST'])
def next_question():
    selected_option = request.form.get('option')
    current_question = session.get('current_question')
    questions = session.get('questions')

    if selected_option == questions[current_question]['correct_option']:
        print('Correct')
        session['score'] += 1
    session['current_question'] += 1
    
    if session['current_question'] >= len(questions):
        return redirect(url_for('quiz_result', quiz_id=session['quiz_id']))

    return render_template('quiz.html', quiz=session['quiz'], question=session['questions'][session['current_question']])

# Route to display quiz result
@app.route('/quiz_result/<int:quiz_id>')
def quiz_result(quiz_id):
    score = session.get('score')
    total_questions = len(session.get('questions'))

    session.pop('quiz_id', None)
    session.pop('current_question', None)
    session.pop('score', None)
    session.pop('questions', None)

    return render_template('quiz_result.html', quiz_id=quiz_id, score=score, total_questions=total_questions)

if __name__ == '__main__':
    app.run(debug=True)
