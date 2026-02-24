-- 1. Manager
-- Έχει πλήρη πρόσβαση σε όλα (Δημιουργία δωματίων, διαγραφή χρηστών, έλεγχος οικονομικών)
CREATE USER 'manager_user'@'localhost' IDENTIFIED BY 'managerPass123';
GRANT ALL PRIVILEGES ON escape_room_db.* TO 'manager_user'@'localhost';

-- 2. Game Master 
-- Βλέπει το πρόγραμμα και τα hints, και περνάει τα αποτελέσματα (GameSession).
CREATE USER 'gm_user'@'localhost' IDENTIFIED BY 'gmPass123';

-- Δικαιώματα Ανάγνωσης (για να βλέπει πρόγραμμα, δωμάτια και hints)
GRANT SELECT ON escape_room_db.Schedule_view TO 'gm_user'@'localhost';
GRANT SELECT ON escape_room_db.Booking TO 'gm_user'@'localhost';
GRANT SELECT ON escape_room_db.Room TO 'gm_user'@'localhost';
GRANT SELECT ON escape_room_db.Hint TO 'gm_user'@'localhost';

-- Δικαιώματα Ενημέρωσης (για να αλλάζει status κράτησης/πληρωμής και να βάζει το session)
GRANT UPDATE ON escape_room_db.Booking TO 'gm_user'@'localhost';
GRANT UPDATE ON escape_room_db.Payment TO 'gm_user'@'localhost';
GRANT INSERT, UPDATE, SELECT ON escape_room_db.GameSession TO 'gm_user'@'localhost';


-- 3. Παίκτης (Player) 
-- Ο τελικός χρήστης που κάνει εγγραφή, κράτηση, πληρωμή και κριτική.
CREATE USER 'player_user'@'localhost' IDENTIFIED BY 'playerPass123';

-- Να βλέπει τα Δωμάτια και τα Θέματα (για να διαλέξει)
GRANT SELECT ON escape_room_db.Room TO 'player_user'@'localhost';
GRANT SELECT ON escape_room_db.Room_Theme TO 'player_user'@'localhost';
GRANT SELECT ON escape_room_db.Room_reviews_view TO 'player_user'@'localhost'; -- Να βλέπει σχόλια άλλων

-- Να διαχειρίζεται το Προφίλ του (User)
GRANT INSERT, UPDATE, SELECT ON escape_room_db.User TO 'player_user'@'localhost';

-- Να κάνει Κρατήσεις (Booking) και Πληρωμές (Payment)
GRANT INSERT, SELECT ON escape_room_db.Booking TO 'player_user'@'localhost';
GRANT INSERT, SELECT, UPDATE ON escape_room_db.Payment TO 'player_user'@'localhost';

-- Να μπαίνει σε Ομάδες (Team)
GRANT INSERT, SELECT ON escape_room_db.Team TO 'player_user'@'localhost';
GRANT INSERT, SELECT, DELETE ON escape_room_db.Team_Member TO 'player_user'@'localhost';

-- Να γράφει Κριτικές (Review)
GRANT INSERT, SELECT ON escape_room_db.Review TO 'player_user'@'localhost';

-- Να βλέπει το ιστορικό του (GameSession)
GRANT SELECT ON escape_room_db.GameSession TO 'player_user'@'localhost';

FLUSH PRIVILEGES;