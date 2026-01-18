from flask import render_template, request, redirect, session, flash, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from . import auth_bp
from flask import current_app as app
import pymysql

# Koneksi DB menggunakan config.py
def get_db():
    db = pymysql.connect(
        host=app.config['MYSQL_HOST'],
        user=app.config['MYSQL_USER'],
        password=app.config['MYSQL_PASSWORD'],
        database=app.config['MYSQL_DB'],
        cursorclass=pymysql.cursors.DictCursor
    )
    return db

# ================= REGISTER =================
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        fullname = request.form['fullname']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm_password']

        if password != confirm:
            flash('Password tidak sama')
            return redirect(url_for('auth.register'))

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if user:
            flash('Email sudah terdaftar')
            cursor.close()
            db.close()
            return redirect(url_for('auth.register'))

        hash_pw = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO users (fullname, email, password, role) VALUES (%s,%s,%s,%s)",
            (fullname, email, hash_pw, 'petugas')
        )
        db.commit()
        cursor.close()
        db.close()

        flash('Registrasi berhasil, silakan login')
        return redirect(url_for('auth.login'))

    # ⬇️ INI YANG PENTING
    return render_template('register.html')


# ================= LOGIN =================
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        if not email or not password:
            flash('Email dan password wajib diisi')
            return redirect(url_for('auth.login'))

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user and check_password_hash(user['password'], password):
            session['login'] = True
            session['user_id'] = user['id']
            session['fullname'] = user['fullname']
            session['email'] = user['email']
            session['role'] = user['role']

            return redirect(url_for('dashboard'))

        # 🔴 INI YANG PENTING
        flash('Email atau password salah', 'danger')
        return redirect(url_for('auth.login'))

    return render_template('login.html')
