SELECT DISTINCT user_id 
FROM Booking 
WHERE room_id = 1 
AND user_id IN (
    SELECT user_id 
    FROM Booking 
    WHERE room_id = 2
);
