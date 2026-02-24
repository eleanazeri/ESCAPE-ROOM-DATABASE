SELECT User.first_name, User.last_name, Room.room_name, Booking.start_time 
FROM Booking 
JOIN User ON Booking.user_id = User.user_id
JOIN Room ON Booking.room_id = Room.room_id
WHERE Booking.booking_id = 1;