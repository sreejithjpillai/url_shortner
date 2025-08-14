from flask import Flask, render_template, request, redirect, send_file
import string
import random
import sqlite3
import qrcode
from io import BytesIO

app = Flask(__name__)

# --------------------
# DATABASE SETUP
# --------------------
def init_db():
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            short_code TEXT UNIQUE NOT NULL,
            long_url TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

# --------------------
# HELPER FUNCTIONS
# --------------------
def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

def save_url(short_code, long_url):
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO urls (short_code, long_url) VALUES (?, ?)", (short_code, long_url))
    conn.commit()
    conn.close()

def get_long_url(short_code):
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()
    cursor.execute("SELECT long_url FROM urls WHERE short_code = ?", (short_code,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def short_code_exists(short_code):
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM urls WHERE short_code = ?", (short_code,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def get_all_urls():
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()
    cursor.execute("SELECT short_code, long_url FROM urls ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

# --------------------
# ROUTES
# --------------------
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        long_url = request.form['long_url'].strip()

        if not long_url.startswith(('http://', 'https://')):
            long_url = 'http://' + long_url

        short_code = generate_short_code()
        while short_code_exists(short_code):
            short_code = generate_short_code()

        save_url(short_code, long_url)
        short_url = request.host_url + short_code
        return render_template('index.html', short_url=short_url, urls=get_all_urls(), host_url=request.host_url)

    return render_template('index.html', short_url=None, urls=get_all_urls(), host_url=request.host_url)

@app.route('/<short_code>')
def redirect_to_url(short_code):
    long_url = get_long_url(short_code)
    if long_url:
        return redirect(long_url)
    return "URL not found", 404

@app.route('/qr/<short_code>')
def generate_qr(short_code):
    short_url = request.host_url + short_code
    img = qrcode.make(short_url)
    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")

# --------------------
# RUN APP
# --------------------
if __name__ == '__main__':
    app.run(debug=True, port=5000)
