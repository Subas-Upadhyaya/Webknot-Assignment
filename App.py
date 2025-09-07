from flask import Flask, request, jsonify, g
import sqlite3
import uuid
from datetime import datetime

DB = 'events.db'
ADMIN_KEY = 'my_admin_key_123'

app = Flask(__name__)

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        with open('schema.sql', 'r') as f:
            db.executescript(f.read())
        db.commit()

def row_to_dict(r):
    return {k: r[k] for k in r.keys()}

@app.route('/api/admin/events', methods=['POST'])
def create_event():
    data = request.json
    if not data or request.headers.get('X-ADMIN-KEY') != ADMIN_KEY:
        return jsonify({'error': 'unauthorized or bad payload'}), 401
    event_id = str(uuid.uuid4())
    db = get_db()
    db.execute(
        'INSERT INTO events (id, college_id, title, type, description, start_time, end_time, venue, capacity) VALUES (?,?,?,?,?,?,?,?,?)',
        (event_id, data.get('college_id'), data.get('title'), data.get('type'),
         data.get('description'), data.get('start_time'), data.get('end_time'),
         data.get('venue'), data.get('capacity'))
    )
    db.commit()
    return jsonify({'event_id': event_id}), 201

@app.route('/api/events/<event_id>/register', methods=['POST'])
def register_student(event_id):
    data = request.json
    if not data or 'student_id' not in data or 'name' not in data:
        return jsonify({'error': 'bad payload'}), 400
    student_id = data['student_id']
    db = get_db()
    ev = db.execute('SELECT * FROM events WHERE id = ? AND status = ?', (event_id, 'ACTIVE')).fetchone()
    if not ev:
        return jsonify({'error': 'event not found or not active'}), 404
    
    if ev['capacity']:
        reg_count = db.execute('SELECT COUNT(*) as c FROM registrations WHERE event_id = ?', (event_id,)).fetchone()['c']
        if reg_count >= ev['capacity']:
            return jsonify({'error': 'event full'}), 400
    db.execute('INSERT OR IGNORE INTO students (id, name, email, phone, college_id) VALUES (?,?,?,?,?)',
               (student_id, data['name'], data.get('email'), data.get('phone'), data.get('college_id')))
    try:
        db.execute('INSERT INTO registrations (event_id, student_id) VALUES (?,?)', (event_id, student_id))
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({'error': 'already registered'}), 409
    return jsonify({'message': 'registered'}), 201

@app.route('/api/events/<event_id>/attendance', methods=['POST'])
def mark_attendance(event_id):
    data = request.json
    student_id = data.get('student_id')
    if not student_id:
        return jsonify({'error': 'student_id required'}), 400
    db = get_db()
    ev = db.execute('SELECT * FROM events WHERE id = ? AND status = ?', (event_id, 'ACTIVE')).fetchone()
    if not ev:
        return jsonify({'error': 'event not found or not active'}), 404
    reg = db.execute('SELECT * FROM registrations WHERE event_id = ? AND student_id = ?', (event_id, student_id)).fetchone()
    if not reg:
        return jsonify({'error': 'student not registered'}), 400
    try:
        db.execute('INSERT INTO attendance (event_id, student_id) VALUES (?,?)', (event_id, student_id))
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({'error': 'attendance already marked'}), 409
    return jsonify({'message': 'attendance recorded', 'checkin_time': datetime.utcnow().isoformat()+'Z'}), 201

@app.route('/api/events/<event_id>/feedback', methods=['POST'])
def submit_feedback(event_id):
    data = request.json
    student_id = data.get('student_id')
    rating = data.get('rating')
    if not student_id or rating is None:
        return jsonify({'error': 'student_id and rating required'}), 400
    if not (1 <= int(rating) <= 5):
        return jsonify({'error': 'rating must be 1-5'}), 400
    db = get_db()
    att = db.execute('SELECT * FROM attendance WHERE event_id = ? AND student_id = ?', (event_id, student_id)).fetchone()
    if not att:
        return jsonify({'error': 'attendance required to give feedback'}), 400
    try:
        db.execute('INSERT INTO feedback (event_id, student_id, rating, comment) VALUES (?,?,?,?)',
                   (event_id, student_id, rating, data.get('comment')))
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({'error': 'feedback already submitted'}), 409
    return jsonify({'message': 'feedback submitted'}), 201

@app.route('/api/reports/event-popularity')
def event_popularity():
    db = get_db()
    rows = db.execute('''SELECT e.id, e.title, e.type, COUNT(r.id) as registrations
                         FROM events e LEFT JOIN registrations r ON e.id = r.event_id
                         GROUP BY e.id ORDER BY registrations DESC''').fetchall()
    return jsonify([row_to_dict(r) for r in rows])

@app.route('/api/reports/attendance')
def report_attendance():
    event_id = request.args.get('event_id')
    db = get_db()
    total = db.execute('SELECT COUNT(*) as c FROM registrations WHERE event_id = ?', (event_id,)).fetchone()['c']
    attended = db.execute('SELECT COUNT(*) as c FROM attendance WHERE event_id = ?', (event_id,)).fetchone()['c']
    percent = (attended / total * 100) if total else 0
    return jsonify({'event_id': event_id, 'registered': total, 'attended': attended, 'attendance_pct': round(percent,2)})

@app.route('/api/reports/top-active-students')
def top_active():
    db = get_db()
    rows = db.execute('''SELECT s.id, s.name, COUNT(a.id) as attended
                         FROM students s JOIN attendance a ON s.id = a.student_id
                         GROUP BY s.id ORDER BY attended DESC LIMIT 3''').fetchall()
    return jsonify([row_to_dict(r) for r in rows])

if __name__ == '__main__':
    import sys
    if '--initdb' in sys.argv:
        init_db()
        print('DB initialized')
    else:
        app.run(debug=True)
