PRAGMA foreign_keys = ON;

CREATE TABLE students (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT,
  phone TEXT,
  college_id TEXT
);

CREATE TABLE events (
  id TEXT PRIMARY KEY,
  college_id TEXT NOT NULL,
  title TEXT NOT NULL,
  type TEXT,
  description TEXT,
  start_time TEXT,
  end_time TEXT,
  venue TEXT,
  capacity INTEGER,
  status TEXT DEFAULT 'ACTIVE'
);

CREATE TABLE registrations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id TEXT NOT NULL,
  student_id TEXT NOT NULL,
  registered_at TEXT DEFAULT (datetime('now')),
  UNIQUE(event_id, student_id)
);

CREATE TABLE attendance (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id TEXT NOT NULL,
  student_id TEXT NOT NULL,
  checkin_time TEXT DEFAULT (datetime('now')),
  UNIQUE(event_id, student_id)
);

CREATE TABLE feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id TEXT NOT NULL,
  student_id TEXT NOT NULL,
  rating INTEGER CHECK (rating >= 1 AND rating <= 5),
  comment TEXT,
  submitted_at TEXT DEFAULT (datetime('now')),
  UNIQUE(event_id, student_id)
);
