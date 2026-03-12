from flask import Flask, render_template, request, redirect, url_for, g, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'blood_donation_final_key' # Session sathi mhatvacha
app.config['DATABASE'] = 'instance/blood_bank.db'

def get_db():
    if 'db' not in g:
        if not os.path.exists('instance'): os.makedirs('instance')
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute('CREATE TABLE IF NOT EXISTS donors (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, blood_group TEXT, phone TEXT, city TEXT)')
        g.db.execute('CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY AUTOINCREMENT, patient_name TEXT, blood_group TEXT, hospital TEXT, phone TEXT)')
    return g.db

@app.teardown_appcontext
def close_db(error):
    if hasattr(g, 'db'): g.db.close()

# --- LOGIN ROUTE ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Ithe tu password badlu shakto, mi 'admin123' thevla aahe
        if request.form['username'] == 'admin' and request.form['password'] == 'admin123':
            session['logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            return "Wrong credentials!"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('index'))

# --- HOME PAGE ---
@app.route('/')
def index():
    db = get_db()
    stock = {'A+': 0, 'B+': 0, 'O+': 0, 'AB+': 0, 'A-': 0, 'B-': 0, 'O-': 0, 'AB-': 0}
    cursor = db.execute('SELECT blood_group, COUNT(*) as count FROM donors GROUP BY blood_group')
    for row in cursor.fetchall():
        stock[row['blood_group']] = row['count']
    reqs = db.execute('SELECT * FROM requests ORDER BY id DESC LIMIT 5').fetchall()
    return render_template('index.html', stock=stock, requests=reqs)

# --- ADMIN DASHBOARD (Secure) ---
@app.route('/admin')
def admin_dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    donors = db.execute('SELECT * FROM donors').fetchall()
    requests = db.execute('SELECT * FROM requests').fetchall()
    return render_template('admin_dashboard.html', donors=donors, requests=requests)

# --- REGISTER, REQUEST, SEARCH & DELETE ROUTES ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        db = get_db()
        db.execute('INSERT INTO donors (name, blood_group, phone, city) VALUES (?, ?, ?, ?)',
                   (request.form['name'], request.form['blood_group'], request.form['phone'], request.form['city']))
        db.commit()
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/request-blood', methods=['GET', 'POST'])
def request_blood():
    if request.method == 'POST':
        db = get_db()
        db.execute('INSERT INTO requests (patient_name, blood_group, hospital, phone) VALUES (?, ?, ?, ?)',
                   (request.form['name'], request.form['blood_group'], request.form['hospital'], request.form['phone']))
        db.commit()
        return redirect(url_for('index'))
    return render_template('request_blood.html')

@app.route('/search', methods=['GET', 'POST'])
def search():
    donors = []
    if request.method == 'POST':
        db = get_db()
        bg = request.form.get('blood_group')
        donors = db.execute('SELECT * FROM donors WHERE blood_group = ?', (bg,)).fetchall()
    return render_template('search.html', donors=donors)

@app.route('/delete-donor/<int:id>')
def delete_donor(id):
    if not session.get('logged_in'): return redirect(url_for('login'))
    db = get_db()
    db.execute('DELETE FROM donors WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/accept-request/<int:id>')
def accept_request(id):
    if not session.get('logged_in'): return redirect(url_for('login'))
    db = get_db()
    db.execute('DELETE FROM requests WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)