SELECT user_id 
FROM User 
WHERE role = 'player' 
AND user_id NOT IN (
    SELECT user_id 
    FROM Booking
);