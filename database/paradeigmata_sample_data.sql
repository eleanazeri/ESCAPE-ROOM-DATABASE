-- Sample Data για Escape Room Database

USE escape_room_db;

-- Clear existing data
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE gamesession;
TRUNCATE TABLE review;
TRUNCATE TABLE payment;
TRUNCATE TABLE booking;
TRUNCATE TABLE team_member;
TRUNCATE TABLE team;
TRUNCATE TABLE hint;
TRUNCATE TABLE room_theme;
TRUNCATE TABLE room;
TRUNCATE TABLE user;
SET FOREIGN_KEY_CHECKS = 1;

-- Users (5 users)
INSERT INTO user (user_id, username, email, password, role, first_name, last_name, phone, registration_date) VALUES
(1, 'thunder', 'eq3@os@gmai.co', 'S3y105Z', 'player', 'Nikos', 'Psara', '69824 84312', '2024-11-02'),
(2, 'admin1', 'marinosPapa@gm.co', 'S2y105ZN', 'manager', 'Maria', 'Psara', '69783 63315', '2023-11-04'),
(3, 'john_k', 'john12@email.com', 'S2y1053kzfe', 'gamemaster', 'Giannis', 'Koutra', '69784 38055', '2022-10-16'),
(4, 'owner', 'parag@psag.co', 'e1bdc13e9y', 'manager', 'Panagiot', 'Loukid', '69743 91897', '2023-10-10'),
(5, 'minos', 'onimisenot@eni.m', '9f4dcc13', 'player', 'Minas', 'Saropo', '69465 38535', '2024-01-02');

-- Teams (5 teams)
INSERT INTO team (team_id, team_name, team_created_date) VALUES
(1, 'oNikites', '2021-12-05'),
(2, 'kamikaoufka', '2023-02-23'),
(3, 'escapademocs', '2022-06-12'),
(4, 'paradox', '2024-09-10'),
(5, 'safegadia', '2025-07-17');

-- Team Members
INSERT INTO team_member (user_id, team_id) VALUES
(1, 1), (2, 1), (3, 2), (4, 3), (5, 4);

-- Rooms (5 rooms)
INSERT INTO room (room_id, room_name, difficulty_level, room_description, max_players, min_players, duration_minutes, price) VALUES
(1, 'Prison Break', 'Hard', 'Άνοιξε την κλειδαριά και απέδρασε!', 6, 3, 60, 85),
(2, 'Luna Park', 'Medium', 'Είσαι σε ένα λούνα παρκ', 5, 2, 60, 90),
(3, 'The Great Wizard', 'Hard', 'Βρες το μαγικό ραβδί!', 8, 3, 75, 85),
(4, 'Inception', 'Easy', NULL, 6, 2, 55, 70),
(5, 'Into the Woods', 'Medium', 'Χαθήκατε στο δάσος', 5, 3, 60, 70);

-- Room Themes
INSERT INTO room_theme (room_id, theme_name) VALUES
(1, 'Terror, Live actor'),
(2, 'Mystery'),
(3, 'Mystery'),
(4, 'Horror, Live actor');

-- Hints
INSERT INTO hint (room_id, hint_number, hint_description, penalty_minutes) VALUES
(1, 1, 'Look under the table', 10),
(1, 2, 'Use the key', 5),
(2, 1, 'Check behind the painting', 5),
(3, 1, 'Open the book', 5);

-- Bookings (3 bookings)
INSERT INTO booking (booking_id, booking_created_at, start_time, booking_status, num_players, room_id, user_id) VALUES
(1, '2024-09-05 16:40:00', '2024-09-05 16:40:00', 'completed', 6, 1, 1),
(2, '2025-06-10 19:00:00', '2025-06-11 19:00:00', 'pending', 4, 3, 3),
(3, '2025-11-10 21:00:00', '2025-11-13 21:00:00', 'confirmed', 4, 5, 5);

-- Payments (3 payments)
INSERT INTO payment (payment_id, booking_id, amount, payment_method, payment_status, transaction_date) VALUES
(1210, 1, 85, 'CreditCard', 'Paid', '2025-05-11'),
(1211, 3, 90, 'DebitCard', 'Unpaid', '2025-11-28'),
(1212, 4, 85, NULL, 'Unpaid', '2025-05-12');

-- Reviews (4 reviews)
INSERT INTO review (review_id, booking_id, rating, user_id, comment, review_date) VALUES
(1, 1, 5, 1, 'ΤΕΛΕΙΟ!', '2023-05-13'),
(2, 1, 5, 1, 'Αξίζεται!', '2024-01-14'),
(3, 5, 4, 5, 'Πολύ καλό', '2025-06-06'),
(4, 3, 3, 2, 'Οκ', '2025-06-07');

-- Game Sessions (2 sessions)
INSERT INTO gamesession (booking_id, game_result, completion_time, hints_used_count, score, gamemaster_user_id) VALUES
(1, 'Win', 55, 2, 950, 3),
(3, 'Loss', 60, 5, 300, 3);

-- Views που χρησιμοποιούνται στην εφαρμογή
CREATE OR REPLACE VIEW schedule_view AS
SELECT b.booking_id, b.start_time, r.room_name, u.username, b.booking_status
FROM booking b
JOIN room r ON b.room_id = r.room_id
JOIN user u ON b.user_id = u.user_id
ORDER BY b.start_time;

CREATE OR REPLACE VIEW leaderboard_view AS
SELECT u.username, gs.score, r.room_name
FROM gamesession gs
JOIN booking b ON gs.booking_id = b.booking_id
JOIN user u ON b.user_id = u.user_id
JOIN room r ON b.room_id = r.room_id
WHERE gs.game_result = 'Win'
ORDER BY gs.score DESC;

SELECT 'Sample data inserted successfully!' AS Status;
