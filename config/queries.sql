-- Q1: JOIN
SELECT sc.name AS school, s.name AS student, s.roll_number, a.date, a.status
FROM core_attendance a
JOIN core_student s ON s.id = a.student_id
JOIN core_school sc ON sc.id = s.school_id
ORDER BY a.date;

-- Q2: Aggregation
SELECT s.name, s.roll_number,
       COUNT(a.id) AS total_days,
       SUM(CASE WHEN LOWER(a.status) = 'present' THEN 1 ELSE 0 END) AS present_days,
       ROUND(100.0 * SUM(CASE WHEN LOWER(a.status) = 'present' THEN 1 ELSE 0 END)
             / NULLIF(COUNT(a.id), 0), 1) AS attendance_percent
FROM core_student s
LEFT JOIN core_attendance a ON a.student_id = s.id
GROUP BY s.id, s.name, s.roll_number;

-- Q3: Subquery
SELECT name, roll_number
FROM core_student
WHERE id IN (
    SELECT student_id
    FROM core_attendance
    GROUP BY student_id
    HAVING 100.0 * SUM(CASE WHEN LOWER(status) = 'present' THEN 1 ELSE 0 END) / COUNT(*) < 75
);

-- Q4: VIEW
CREATE OR REPLACE VIEW v_attendance_report AS
SELECT sc.name AS school, s.name AS student, s.roll_number, a.date, a.status
FROM core_attendance a
JOIN core_student s ON s.id = a.student_id
JOIN core_school sc ON sc.id = s.school_id;

-- Q5: Duplicate check
SELECT student_id, date, COUNT(*) AS entries
FROM core_attendance
GROUP BY student_id, date
HAVING COUNT(*) > 1;