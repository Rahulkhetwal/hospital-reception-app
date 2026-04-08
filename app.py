from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from datetime import datetime, date
import os

app = Flask(__name__)
app.secret_key = 'hospital_secret_key'

# Initialize database
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    # Patients table
    c.execute('''CREATE TABLE IF NOT EXISTS patients (
        patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        mobile TEXT NOT NULL,
        age INTEGER,
        address TEXT,
        created_date DATE
    )''')
    
    # Billing table
    c.execute('''CREATE TABLE IF NOT EXISTS billing (
        bill_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        token_number INTEGER,
        doctor_name TEXT,
        fee REAL,
        bill_date DATE,
        FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
    )''')
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )''')
    
    # Default receptionist
    c.execute("INSERT OR IGNORE INTO users (username, password) VALUES ('recep', '1234')")
    
    conn.commit()
    conn.close()

# Login decorator
def login_required(f):
    def wrap(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first!')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrap.__name__ = f.__name__
    return wrap

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user[0]
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials!')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    today = date.today().isoformat()
    
    # Daily stats
    c.execute("SELECT COUNT(*) FROM billing WHERE bill_date=?", (today,))
    daily_patients = c.fetchone()[0]
    
    c.execute("SELECT SUM(fee) FROM billing WHERE bill_date=?", (today,))
    daily_revenue = c.fetchone()[0] or 0
    
# Recent billed patients
    c.execute("""SELECT p.name, p.mobile, b.token_number, b.doctor_name, b.fee 
                 FROM patients p JOIN billing b ON p.patient_id = b.patient_id 
                 ORDER BY b.bill_id DESC LIMIT 10""")
    recent_patients = c.fetchall()
    
    # Total patients
    c.execute("SELECT COUNT(*) FROM patients")
    total_patients = c.fetchone()[0]
    
    # Recent registered patients
    c.execute("""SELECT patient_id, name, mobile 
                 FROM patients 
                 ORDER BY patient_id DESC LIMIT 5""")
    recent_registered = c.fetchall()
    
    conn.close()
    
    return render_template('dashboard.html', 
                         daily_patients=daily_patients,
                         daily_revenue=daily_revenue,
                         recent_patients=recent_patients,
                         total_patients=total_patients,
                         recent_registered=recent_registered,
                         current_date=today)

@app.route('/register', methods=['GET', 'POST'])
@login_required
def register_patient():
    if request.method == 'POST':
        name = request.form['patient_name']
        mobile = request.form['mobile']
        age = request.form.get('age', '')
        address = request.form.get('address', '')
        
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        
        c.execute("INSERT INTO patients (name, mobile, age, address, created_date) VALUES (?, ?, ?, ?, ?)",
                 (name, mobile, age or None, address, date.today().isoformat()))
        
        patient_id = c.lastrowid
        
        conn.commit()
        conn.close()
        
        flash(f'Patient {name} registered! ID: {patient_id}')
        return redirect(url_for('register_patient'))
    
    return render_template('register.html')

@app.route('/search', methods=['GET', 'POST'])
@login_required
def search_patient():
    patients = []
    if request.method == 'POST':
        search_term = request.form['search_term']
        
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        
        c.execute("""SELECT patient_id, name, mobile, age, address 
                     FROM patients 
                     WHERE name LIKE ? OR mobile LIKE ? OR CAST(patient_id AS TEXT) LIKE ?""",
                 (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%'))
        patients = c.fetchall()
        
        conn.close()
    
    return render_template('search.html', patients=patients)

@app.route('/billing/<int:patient_id>', methods=['GET', 'POST'])
@login_required
def billing(patient_id):
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    c.execute("SELECT name, mobile FROM patients WHERE patient_id=?", (patient_id,))
    patient = c.fetchone()
    
    if not patient:
        flash('Patient not found!')
        return redirect(url_for('search_patient'))
    
    patient_name, mobile = patient
    
    token_number = None
    doctor_name = None
    fee = None
    
    if request.method == 'POST':
        doctor_name = request.form['doctor_name']
        fee = float(request.form['fee'])
        
        today = date.today().isoformat()
        c.execute("SELECT COALESCE(MAX(token_number), 0) + 1 FROM billing WHERE bill_date=?", (today,))
        token_number = c.fetchone()[0]
        
        c.execute("INSERT INTO billing (patient_id, token_number, doctor_name, fee, bill_date) VALUES (?, ?, ?, ?, ?)",
                 (patient_id, token_number, doctor_name, fee, today))
        
        conn.commit()
        conn.close()
        
        return render_template('bill.html', 
                             patient_id=patient_id,
                             patient_name=patient_name,
                             mobile=mobile,
                             token_number=token_number,
                             doctor_name=doctor_name,
                             fee=fee,
                             bill_date=today)
    
    conn.close()
    return render_template('billing.html', patient_name=patient_name, patient_id=patient_id, mobile=mobile)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)

