Data to Track

•   Event creation: Title, description, type (Workshop/Fest/Seminar/Hackathon),      start_time, end_time, venue, capacity, college_id, created_by.
•	Student registration: Student_id (roll), name, email, phone, department, registration timestamp, event_id.
•	Attendance: Student_id, event_id, checkin_time, method (qr/manual)
•	Feedback: Student_id, event_id, rating (1-5), comments, submitted_at

Database Schema (SQLite) — Tables & key fields

•	Colleges: id (text PK UUID), name, code
•	Students: id (text PK), name, email, phone, college_id
•	Events: id (text PK UUID), college_id, title, type, description, start_time, end_time, venue, capacity, status (ACTIVE/CANCELLED), created_at
•	Registrations: id (integer PK autoinc), event_id, student_id, registered_at — unique(event_id, student_id)
•	Attendance: id (integer PK), event_id, student_id, checkin_time — unique(event_id, student_id)
•	Feedback: id (integer PK), event_id, student_id, rating (integer), comment, submitted_at — unique(event_id, student_id)

ER diagram (ASCII)

colleges 1---* events
students 1---* registrations
events 1---* registrations
registrations 1---0..1 attendance
students 1---* attendance
events 1---* feedback
students 1---* feedback

API Design

Base URL: /api
Admin
•	POST /api/admin/events — create event. Body: event fields + admin_key. Returns event id.
•	PUT /api/admin/events/<event_id>/cancel — cancel event.
Student
•	POST /api/events/<event_id>/register — register student. Body: student info (id, name, email, college_id).
•	POST /api/events/<event_id>/attendance — mark attendance. Body: student_id, optional checkin_time (server time used if missing).
•	POST /api/events/<event_id>/feedback — submit rating 1–5 and comment.
Reports (read-only)
•	GET /api/reports/event-popularity?college_id=&type=&limit= — returns events sorted by registrations.
•	GET /api/reports/attendance?event_id= — attendance count and percentage.
•	GET /api/reports/avg-feedback?event_id= — average rating.
•	GET /api/reports/student-participation?student_id=&college_id= — how many events a student attended.
•	GET /api/reports/top-active-students?college_id=&limit=3 — bonus report.

Workflows (Sequence simple diagrams)

Registration
1.	Student requests POST /events/{id}/register with student details.
2.	Server checks event exists and is ACTIVE and not full; checks duplicate registration.
3.	Create student record (if new) and registration row. Return success.

Attendance (Check-in)
1.	Student or admin scans QR / uses app; client calls POST /events/{id}/attendance with student_id.
2.	Server verifies registration and event active; inserts attendance timestamp.

Reporting
1.	Admin calls relevant GET /api/reports/....
2.	Server performs SQL queries and returns JSON.

Assumptions & Edge cases
•	Duplicate registrations blocked by unique constraint.
•	Late registrations allowed (until event starts) — enforced by start_time checks if required.
•	Cancelled events: no new registrations or attendance/feedback allowed.
•	Missing feedback: excluded from averages.
•	Capacity check: capacity enforced during registration.

