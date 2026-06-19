# Club Activity Manager - Test Cases

## Setup Instructions

1. **Database Setup:**
   - Create MySQL database: `club-act` (or update `app/config.php` with your DB name)
   - Import `sql/schema.sql` via phpMyAdmin or command line
   - Run `scripts/seed_demo.php` to create demo users

2. **Configuration:**
   - Update `app/config.php` with your database credentials
   - Update `BASE_URL` if your project is in a subfolder
   - Ensure folder is writable: `public/uploads/posters`

## Test Cases

### 1. Database Schema Tests

#### Test 1.1: Verify Database Tables
- [ ] `users` columns: id, name, email, role, password_hash, department, status, created_at
- [ ] `activities` columns: id, title, description, date, start_time, end_time, location, capacity, status, teacher_id, poster_path, winner_photo_path, team_min, team_max, reg_deadline, club_category, created_at, updated_at
- [ ] `registrations` columns: id, student_id, activity_id, status, registered_at, team_name, team_emails
- [ ] `activity_winners` columns: id, activity_id, position, team_name, winner_name, created_at
- [ ] `feedbacks` columns: id, activity_id, user_id, rating, comments, created_at
- [ ] `notices` columns: id, title, message, created_by, audience, created_at
- [ ] Verify all foreign keys

#### Test 1.2: Verify Enums
- [ ] `users.role`: HOD, TEACHER, STUDENT
- [ ] `activities.status`: DRAFT, PUBLISHED, CLOSED
- [ ] `activities.club_category`: TECH, NON_TECH, DANCE, KANNADA, SPORTS, CULTURAL, OTHER
- [ ] `activity_winners.position`: FIRST, SECOND, THIRD

### 2. Signup Tests (unchanged)
- Keep sections 2.1 - 2.9 from previous list

### 3. Login Tests (updated)
- Keep sections 3.1 - 3.6; verify role selection is required on login and mismatch shows error

### 3.7: Login Password Visibility Toggle
- [ ] On `/public/index.php`, type a password
- [ ] Click the eye icon (👁️) to reveal; field switches to text and icon changes to 🙈
- [ ] Click again to hide (back to password)

### 4. RBAC Tests (unchanged)
- Keep sections 4.1 - 4.4

### 5. Activity Management Tests (Teacher)

#### Test 5.1: Create Activity With Poster and Team Rules
- [ ] Login as Teacher, go to `/public/teacher/` -> Create
- [ ] Fill details including:
  - Poster: upload a small JPG/PNG
  - Team Min: 1
  - Team Max: 3
  - Registration Deadline: set future datetime
  - Category: TECH
- [ ] Status: PUBLISHED
- [ ] Submit and ensure activity appears; edit page shows poster preview

#### Test 5.2: Edit Activity (Change Deadline/Category)
- [ ] Change reg_deadline and club_category
- [ ] Save and verify values retained

#### Test 5.3: Close Activity
- [ ] Change status to CLOSED
- [ ] Verify students can no longer join

### 6. Student Registration Tests (Teams & Deadlines)

#### Test 6.1: Join With Unique Team Name
- [ ] Login as Student -> Activities -> Join
- [ ] On join form, enter Team Name: "AlphaCoders" and 2 emails
- [ ] Submit; verify success, and join button toggles to Leave

#### Test 6.2: Team Name Must Be Unique (Optional Field)
- [ ] As another student, try to join same activity with Team Name "AlphaCoders"
- [ ] Verify error: "Team name is already taken for this activity."

#### Test 6.3: Team Size Limit
- [ ] With team_max=3, attempt a 4th member to join same team name
- [ ] Verify error: "This team already reached maximum members."

#### Test 6.4: Deadline Enforcement
- [ ] Teacher sets reg_deadline to past time
- [ ] Student tries to join; verify error: "Registration deadline has passed."

#### Test 6.5: Capacity Enforcement (unchanged)
- [ ] Same as earlier test 6.3 in previous plan

### 7. HOD Dashboard Tests (Categories & Participants)

#### Test 7.1: Category Filter
- [ ] Use category filter to view only TECH
- [ ] Verify only TECH activities are shown

#### Test 7.2: Participants With Team Column
- [ ] Open participants; verify Team column and ordering by team name

### 8. Winners and Reporting (Teacher)

#### Test 8.1: Record Winners
- [ ] Go to `teacher/winners.php?id=...`
- [ ] Set FIRST, SECOND, THIRD (team or winner names)
- [ ] Save; refresh to verify persistence

#### Test 8.2: Printable Report
- [ ] Open `teacher/report.php?id=...`
- [ ] Verify report shows poster, details, winners, registration count
- [ ] Click Print (browser print opens)

### 9. Feedback (Students)

#### Test 9.1: Feedback Only After CLOSED
- [ ] As Student, access `student/feedback.php?id=...` while PUBLISHED -> expect error redirect
- [ ] After status CLOSED -> access page allowed

#### Test 9.2: Submit Feedback
- [ ] Submit rating 4 and a comment
- [ ] Verify success; re-open page and confirm REPLACE semantics (latest overwrites)

### 10. Notices and Notifications

#### Test 10.1: Post Notice (Teacher)
- [ ] Go `teacher/notice_new.php`; post a notice to STUDENTS
- [ ] Verify success message

#### Test 10.2: Post Notice (HOD)
- [ ] Go `hod/notice_new.php`; post a notice to ALL

#### Test 10.3: View Notices (Student)
- [ ] Student -> Navbar bell -> `student/notices.php`
- [ ] Verify notices listed with audience badges and created_at timestamps

### 11. Security and UX (unchanged)
- Keep previous section 10 (SQL injection, XSS, session) and UI checks

## Test Execution Checklist (updated)
- [ ] Schema imported with all new tables and columns
- [ ] Uploads directory writable and poster displays
- [ ] Teachers can set team rules/deadlines/categories/posters
- [ ] Students can join with team info; uniqueness and limits enforced
- [ ] Winners can be recorded and shown in reports
- [ ] Feedback submission works post-closure
- [ ] Notices visible to students; creation works for HOD/Teacher
- [ ] All earlier flows (login/signup/routing) still work

### 12. Approval Workflow (HOD/Teacher)

- [ ] Teacher creates a new activity (status DRAFT). Verify `approval_status` is PENDING by default.
- [ ] HOD dashboard shows approval badge PENDING and Approve/Reject buttons.
- [ ] Click Approve; verify badge changes to APPROVED and approved_at populated.
- [ ] Student list only shows activities with status PUBLISHED and approval_status APPROVED.
- [ ] Click Reject on another activity; verify REJECTED and not visible to students even if PUBLISHED.

### 13. Attendance Tracker (Teacher)

- [ ] After registrations, open Teacher → Attendance for an activity.
- [ ] Check some students as attended; save; reload and verify persisted.
- [ ] Attendance count reflected in analytics participation rate.

### 14. Certificates (removed - portfolio feature removed)
- Portfolio feature has been removed from the system.

### 16. HOD Analytics

- [ ] Navigate to `/public/hod/analytics.php`.
- [ ] Verify totals for events, approved events, registrations, and participation rate.
- [ ] Verify Top Teachers and Top Students sections populate.

