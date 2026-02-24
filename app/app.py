from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import mysql.connector
from datetime import datetime, timedelta
from functools import wraps

app = Flask(__name__)
app.secret_key = "escape_room_secret"

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="1234",  # Βάλετε εδώ τον κωδικό της MySQL σας
        database="escape_room_db"
    )

# Decorators για role-based access control
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Πρέπει να συνδεθείτε για να δείτε αυτή τη σελίδα', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Πρέπει να συνδεθείτε', 'warning')
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                flash('Δεν έχετε δικαίωμα πρόσβασης', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM user WHERE username = %s AND password = %s", (username, password))
        user = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if user:
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['first_name'] = user['first_name']
            flash(f'Καλωσήρθατε, {user["first_name"]}!', 'success')
            
            # Redirect ανάλογα με το role
            if user['role'] == 'manager':
                return redirect(url_for('manager'))
            elif user['role'] == 'gamemaster':
                return redirect(url_for('gamemaster'))
            else:
                return redirect(url_for('index'))
        else:
            flash('Λάθος username ή password', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Αποσυνδεθήκατε επιτυχώς', 'success')
    return redirect(url_for('login'))

@app.route('/')
def index():
    # Αν δεν έχει συνδεθεί, στέλνουμε στο login
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Λήψη δωματίων με μέσο rating
    query = """
        SELECT r.*, 
               COALESCE(AVG(CAST(rev.rating AS DECIMAL)), 0) as avg_rating,
               COUNT(rev.review_id) as review_count
        FROM room r
        LEFT JOIN booking b ON r.room_id = b.room_id
        LEFT JOIN review rev ON b.booking_id = rev.booking_id
        GROUP BY r.room_id
    """
    cursor.execute(query)
    rooms = cursor.fetchall()
    
    # Λήψη themes για κάθε δωμάτιο
    for room in rooms:
        cursor.execute("SELECT theme_name FROM room_theme WHERE room_id = %s", (room['room_id'],))
        themes = cursor.fetchall()
        room['themes'] = [t['theme_name'] for t in themes]
    
    cursor.close()
    conn.close()
    return render_template('index.html', rooms=rooms)

@app.route('/search')
def search():
    query_text = request.args.get('q', '')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    search_query = """
        SELECT r.*, 
               COALESCE(AVG(CAST(rev.rating AS DECIMAL)), 0) as avg_rating
        FROM room r
        LEFT JOIN booking b ON r.room_id = b.room_id
        LEFT JOIN review rev ON b.booking_id = rev.booking_id
        WHERE r.room_name LIKE %s OR r.room_description LIKE %s
        GROUP BY r.room_id
    """
    search_param = f"%{query_text}%"
    cursor.execute(search_query, (search_param, search_param))
    rooms = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('search.html', rooms=rooms, query=query_text)

@app.route('/room/<int:room_id>')
def room_detail(room_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Πληροφορίες δωματίου
    cursor.execute("SELECT * FROM room WHERE room_id = %s", (room_id,))
    room = cursor.fetchone()
    
    if not room:
        flash("Το δωμάτιο δεν βρέθηκε", "danger")
        return redirect(url_for('index'))
    
    # Themes
    cursor.execute("SELECT theme_name FROM room_theme WHERE room_id = %s", (room_id,))
    room['themes'] = [t['theme_name'] for t in cursor.fetchall()]
    
    # Hints (για GameMaster view)
    cursor.execute("SELECT * FROM hint WHERE room_id = %s ORDER BY hint_number", (room_id,))
    room['hints'] = cursor.fetchall()
    
    # Reviews με username
    cursor.execute("""
        SELECT rev.*, u.username 
        FROM review rev
        JOIN user u ON rev.user_id = u.user_id
        JOIN booking b ON rev.booking_id = b.booking_id
        WHERE b.room_id = %s
        ORDER BY rev.review_date DESC
    """, (room_id,))
    reviews = cursor.fetchall()
    
    # Μέσος όρος rating
    cursor.execute("""
        SELECT AVG(CAST(rev.rating AS DECIMAL)) as avg_rating, COUNT(*) as count
        FROM review rev
        JOIN booking b ON rev.booking_id = b.booking_id
        WHERE b.room_id = %s
    """, (room_id,))
    rating_info = cursor.fetchone()
    
    cursor.close()
    conn.close()
    return render_template('room_detail.html', room=room, reviews=reviews, rating_info=rating_info)

@app.route('/book', methods=['GET', 'POST'])
@login_required
def booking():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        user_id = request.form['user_id']
        room_id = request.form['room_id']
        booking_date = request.form['booking_date']
        slot_hour = request.form['slot_hour']
        num_players = request.form.get('num_players', 2)
        
        # Συνδυασμός ημερομηνίας και ώρας
        start_time = f"{booking_date} {slot_hour}"
        
        try:
            # Έλεγχος αν υπάρχει ήδη κράτηση για αυτή την ώρα
            cursor.execute("""
                SELECT * FROM booking 
                WHERE room_id = %s AND start_time = %s AND booking_status != 'cancelled'
            """, (room_id, start_time))
            existing = cursor.fetchone()
            
            if existing:
                flash("Αυτή η ώρα είναι ήδη κρατημένη. Επιλέξτε άλλη ώρα.", "danger")
            else:
                # Εισαγωγή κράτησης
                query = """
                    INSERT INTO booking (booking_created_at, start_time, num_players, booking_status, room_id, user_id) 
                    VALUES (NOW(), %s, %s, 'confirmed', %s, %s)
                """
                cursor.execute(query, (start_time, num_players, room_id, user_id))
                conn.commit()
                
                # Δημιουργία Payment εγγραφής
                booking_id = cursor.lastrowid
                cursor.execute("SELECT price FROM room WHERE room_id = %s", (room_id,))
                room_price = cursor.fetchone()['price']
                
                query_pay = """
                    INSERT INTO payment (booking_id, amount, payment_status) 
                    VALUES (%s, %s, 'Unpaid')
                """
                cursor.execute(query_pay, (booking_id, room_price))
                conn.commit()
                
                flash(f"Η κράτηση #{booking_id} καταχωρήθηκε επιτυχώς!", "success")
                # Redirect ανάλογα με το role
                if session.get('role') == 'manager':
                    return redirect(url_for('manager_bookings'))
                else:
                    return redirect(url_for('index'))
                
        except Exception as e:
            conn.rollback()
            flash(f"Σφάλμα: {e}", "danger")
    
    # GET: Λήψη δωματίων
    cursor.execute("SELECT room_id, room_name, price, duration_minutes FROM room")
    rooms = cursor.fetchall()
    
    # Δημιουργία default time slots (09:00 - 21:00 ανά 2 ώρες)
    default_slots = ['09:00', '11:00', '13:00', '15:00', '17:00', '19:00', '21:00']
    
    # Οργάνωση slots ανά room_id
    timeslots = {}
    for room in rooms:
        timeslots[room['room_id']] = default_slots
    
    cursor.close()
    conn.close()
    return render_template('booking.html', rooms=rooms, timeslots=timeslots)

@app.route('/api/timeslots/<int:room_id>')
def get_timeslots(room_id):
    # Επιστρέφουμε default slots
    default_slots = ['09:00', '11:00', '13:00', '15:00', '17:00', '19:00', '21:00']
    return jsonify(default_slots)

@app.route('/review/add', methods=['POST'])
def add_review():
    booking_id = request.form['booking_id']
    user_id = request.form['user_id']
    rating = request.form['rating']
    comment = request.form['comment']
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Έλεγχος αν υπάρχει ήδη review για αυτό το booking
        cursor.execute("SELECT * FROM review WHERE booking_id = %s", (booking_id,))
        if cursor.fetchone():
            flash("Υπάρχει ήδη αξιολόγηση για αυτή την κράτηση", "danger")
        else:
            cursor.execute("""
                INSERT INTO review (booking_id, user_id, rating, comment, review_date)
                VALUES (%s, %s, %s, %s, CURDATE())
            """, (booking_id, user_id, rating, comment))
            conn.commit()
            flash("Η αξιολόγηση καταχωρήθηκε!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}", "danger")
    
    cursor.close()
    conn.close()
    
    return redirect(request.referrer or url_for('index'))

@app.route('/gamemaster')
@role_required('gamemaster', 'manager')
def gamemaster():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Πρόγραμμα κρατήσεων (σημερινές + επερχόμενες)
    cursor.execute("""
        SELECT b.*, r.room_name, r.duration_minutes, u.username,
               p.payment_status, p.payment_id
        FROM booking b
        JOIN room r ON b.room_id = r.room_id
        JOIN user u ON b.user_id = u.user_id
        LEFT JOIN payment p ON b.booking_id = p.booking_id
        WHERE b.booking_status IN ('confirmed', 'pending')
        ORDER BY b.start_time ASC
    """)
    upcoming = cursor.fetchall()
    
    # Ολοκληρωμένες κρατήσεις χωρίς GameSession (για καταχώρηση αποτελέσματος)
    cursor.execute("""
        SELECT b.*, r.room_name, u.username
        FROM booking b
        JOIN room r ON b.room_id = r.room_id
        JOIN user u ON b.user_id = u.user_id
        LEFT JOIN gamesession gs ON b.booking_id = gs.booking_id
        WHERE b.booking_status = 'completed' AND gs.booking_id IS NULL
        ORDER BY b.start_time DESC
    """)
    pending_sessions = cursor.fetchall()
    
    # Gamemasters για dropdown
    cursor.execute("SELECT user_id, username FROM user WHERE role = 'gamemaster'")
    gamemasters = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('gamemaster.html', upcoming=upcoming, pending_sessions=pending_sessions, gamemasters=gamemasters)

@app.route('/gamemaster/session', methods=['POST'])
@role_required('gamemaster', 'manager')
def add_gamesession():
    booking_id = request.form['booking_id']
    game_result = request.form['game_result']
    completion_time = request.form['completion_time']
    hints_used = request.form['hints_used']
    score = request.form['score']
    gamemaster_id = request.form['gamemaster_id']
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO gamesession (booking_id, game_result, completion_time, hints_used_count, score, gamemaster_user_id)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (booking_id, game_result, completion_time, hints_used, score, gamemaster_id))
        conn.commit()
        flash("Το αποτέλεσμα καταχωρήθηκε!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}", "danger")
    
    cursor.close()
    conn.close()
    return redirect(url_for('gamemaster'))

@app.route('/booking/status/<int:booking_id>/<status>')
@role_required('gamemaster', 'manager')
def change_booking_status(booking_id, status):
    if status not in ['pending', 'confirmed', 'cancelled', 'completed']:
        flash("Μη έγκυρο status", "danger")
        return redirect(request.referrer or url_for('gamemaster'))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("UPDATE booking SET booking_status = %s WHERE booking_id = %s", (status, booking_id))
        conn.commit()
        flash(f"Η κράτηση ενημερώθηκε σε {status}", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}", "danger")
    
    cursor.close()
    conn.close()
    return redirect(request.referrer or url_for('gamemaster'))

@app.route('/manager')
@role_required('manager')
def manager():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Συνολικά έσοδα (Query G)
    cursor.execute("SELECT SUM(amount) AS total FROM payment WHERE payment_status = 'Paid'")
    revenue = cursor.fetchone()
    
    # Έσοδα ανά δωμάτιο
    cursor.execute("""
        SELECT r.room_name, SUM(p.amount) as room_revenue, COUNT(b.booking_id) as booking_count
        FROM room r
        LEFT JOIN booking b ON r.room_id = b.room_id
        LEFT JOIN payment p ON b.booking_id = p.booking_id AND p.payment_status = 'Paid'
        GROUP BY r.room_id
    """)
    room_revenues = cursor.fetchall()
    
    # Leaderboard
    cursor.execute("SELECT * FROM leaderboard_view LIMIT 10")
    leaderboard = cursor.fetchall()
    
    # Στατιστικά κρατήσεων
    cursor.execute("""
        SELECT booking_status, COUNT(*) as count
        FROM booking
        GROUP BY booking_status
    """)
    booking_stats = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('manager.html', revenue=revenue, room_revenues=room_revenues, 
                         leaderboard=leaderboard, booking_stats=booking_stats)

@app.route('/manager/users')
def manager_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT u.*, 
               COUNT(DISTINCT b.booking_id) as booking_count,
               COUNT(DISTINCT tm.team_id) as team_count
        FROM user u
        LEFT JOIN booking b ON u.user_id = b.user_id
        LEFT JOIN team_member tm ON u.user_id = tm.user_id
        GROUP BY u.user_id
        ORDER BY u.role, u.username
    """)
    users = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('users.html', users=users)

@app.route('/manager/users/add', methods=['POST'])
@role_required('manager')
def add_user():
    username = request.form['username']
    password = request.form['password']
    email = request.form['email']
    first_name = request.form['first_name']
    last_name = request.form['last_name']
    phone = request.form.get('phone', '')
    role = request.form['role']
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO user (username, password, email, first_name, last_name, phone, role, registration_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, CURDATE())
        """, (username, password, email, first_name, last_name, phone, role))
        conn.commit()
        flash(f"Ο χρήστης {username} δημιουργήθηκε επιτυχώς!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}", "danger")
    
    cursor.close()
    conn.close()
    return redirect(url_for('manager_users'))

@app.route('/manager/users/edit/<int:user_id>', methods=['POST'])
@role_required('manager')
def edit_user(user_id):
    email = request.form['email']
    first_name = request.form['first_name']
    last_name = request.form['last_name']
    phone = request.form.get('phone', '')
    role = request.form['role']
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            UPDATE user 
            SET email = %s, first_name = %s, last_name = %s, phone = %s, role = %s
            WHERE user_id = %s
        """, (email, first_name, last_name, phone, role, user_id))
        conn.commit()
        flash("Ο χρήστης ενημερώθηκε επιτυχώς!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}", "danger")
    
    cursor.close()
    conn.close()
    return redirect(url_for('manager_users'))

@app.route('/manager/users/delete/<int:user_id>')
@role_required('manager')
def delete_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM user WHERE user_id = %s", (user_id,))
        conn.commit()
        flash("Ο χρήστης διαγράφηκε επιτυχώς!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}. Ίσως υπάρχουν συσχετισμένες κρατήσεις.", "danger")
    
    cursor.close()
    conn.close()
    return redirect(url_for('manager_users'))

@app.route('/manager/rooms')
@role_required('manager')
def manager_rooms():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT r.*, 
               COUNT(DISTINCT b.booking_id) as booking_count,
               COUNT(DISTINCT h.hint_number) as hint_count
        FROM room r
        LEFT JOIN booking b ON r.room_id = b.room_id
        LEFT JOIN hint h ON r.room_id = h.room_id
        GROUP BY r.room_id
    """)
    rooms = cursor.fetchall()
    
    # Themes για κάθε δωμάτιο
    for room in rooms:
        cursor.execute("SELECT theme_name FROM room_theme WHERE room_id = %s", (room['room_id'],))
        room['themes'] = [t['theme_name'] for t in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    return render_template('manager_rooms.html', rooms=rooms)

@app.route('/manager/rooms/add', methods=['POST'])
@role_required('manager')
def add_room():
    room_name = request.form['room_name']
    room_description = request.form['room_description']
    difficulty_level = request.form['difficulty_level']
    max_players = request.form['max_players']
    min_players = request.form['min_players']
    duration_minutes = request.form['duration_minutes']
    price = request.form['price']
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO room (room_name, room_description, difficulty_level, max_players, min_players, duration_minutes, price)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (room_name, room_description, difficulty_level, max_players, min_players, duration_minutes, price))
        conn.commit()
        flash(f"Το δωμάτιο '{room_name}' δημιουργήθηκε επιτυχώς!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}", "danger")
    
    cursor.close()
    conn.close()
    return redirect(url_for('manager_rooms'))

@app.route('/manager/rooms/edit/<int:room_id>', methods=['POST'])
@role_required('manager')
def edit_room(room_id):
    room_name = request.form['room_name']
    room_description = request.form['room_description']
    difficulty_level = request.form['difficulty_level']
    max_players = request.form['max_players']
    min_players = request.form['min_players']
    duration_minutes = request.form['duration_minutes']
    price = request.form['price']
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            UPDATE room 
            SET room_name = %s, room_description = %s, difficulty_level = %s, 
                max_players = %s, min_players = %s, duration_minutes = %s, price = %s
            WHERE room_id = %s
        """, (room_name, room_description, difficulty_level, max_players, min_players, duration_minutes, price, room_id))
        conn.commit()
        flash("Το δωμάτιο ενημερώθηκε επιτυχώς!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}", "danger")
    
    cursor.close()
    conn.close()
    return redirect(url_for('manager_rooms'))

@app.route('/manager/rooms/delete/<int:room_id>')
@role_required('manager')
def delete_room(room_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM room WHERE room_id = %s", (room_id,))
        conn.commit()
        flash("Το δωμάτιο διαγράφηκε επιτυχώς!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}. Ίσως υπάρχουν συσχετισμένες κρατήσεις.", "danger")
    
    cursor.close()
    conn.close()
    return redirect(url_for('manager_rooms'))

@app.route('/manager/bookings')
@role_required('manager')
def manager_bookings():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT b.*, r.room_name, u.username, p.payment_status, p.payment_id
        FROM booking b
        JOIN room r ON b.room_id = r.room_id
        JOIN user u ON b.user_id = u.user_id
        LEFT JOIN payment p ON b.booking_id = p.booking_id
        ORDER BY b.start_time DESC
    """)
    bookings = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('manager_bookings.html', bookings=bookings)

@app.route('/payment/status/<int:payment_id>/<status>')
@role_required('gamemaster', 'manager')
def change_payment_status(payment_id, status):
    if status not in ['Paid', 'Unpaid', 'Refunded']:
        flash("Μη έγκυρο payment status", "danger")
        return redirect(request.referrer or url_for('gamemaster'))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("UPDATE payment SET payment_status = %s WHERE payment_id = %s", (status, payment_id))
        conn.commit()
        flash(f"Η πληρωμή ενημερώθηκε σε {status}", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Σφάλμα: {e}", "danger")
    
    cursor.close()
    conn.close()
    return redirect(request.referrer or url_for('gamemaster'))

@app.route('/teams')
def teams():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT t.*, COUNT(tm.user_id) as member_count
        FROM team t
        LEFT JOIN team_member tm ON t.team_id = tm.team_id
        GROUP BY t.team_id
    """)
    teams = cursor.fetchall()
    
    # Μέλη για κάθε team
    for team in teams:
        cursor.execute("""
            SELECT u.username, u.first_name, u.last_name
            FROM team_member tm
            JOIN user u ON tm.user_id = u.user_id
            WHERE tm.team_id = %s
        """, (team['team_id'],))
        team['members'] = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('teams.html', teams=teams)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
