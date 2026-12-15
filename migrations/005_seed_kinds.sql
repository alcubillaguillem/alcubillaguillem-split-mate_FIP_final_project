-- 005: the demo trip is a trip (004 made every existing group a flat).
UPDATE groups SET kind = 'trip' WHERE name = 'Trip to Lisbon';
