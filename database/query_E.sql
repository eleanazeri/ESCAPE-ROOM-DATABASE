SELECT email FROM User WHERE role = 'manager'
UNION
SELECT email FROM User WHERE role = 'gamemaster';