# Attendance-Based Feedback System

## How It Works

### **Rule: Only students marked as "attended" by teacher can see and give feedback**

---

## Scenario 1: Student Registered BUT Did NOT Attend

```
┌─────────────────────────────────────────────────────────────┐
│                    TEACHER DASHBOARD                         │
│                                                              │
│  Activity: "byte" (CLOSED)                                   │
│  Participants:                                               │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Student: John (USN: 1AB21CS001)                   │    │
│  │  Registered: ✓                                     │    │
│  │  Attended: ☐ (NOT CHECKED)  ← Teacher didn't mark │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              STUDENT DASHBOARD (John's View)                 │
│                                                              │
│  Available Activities: [List of open activities]            │
│                                                              │
│  Completed Activities - Give Feedback:                       │
│  ┌────────────────────────────────────────────────────┐    │
│  │  (EMPTY - No activities shown)                     │    │
│  │                                                     │    │
│  │  ❌ "byte" activity NOT shown here                 │    │
│  │  Because teacher didn't mark attendance            │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

**Result:** Student John does NOT see the feedback section at all.

---

## Scenario 2: Student Registered AND Attended (Teacher Marked)

```
┌─────────────────────────────────────────────────────────────┐
│                    TEACHER DASHBOARD                         │
│                                                              │
│  Activity: "byte" (CLOSED)                                   │
│  Participants:                                               │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Student: Sarah (USN: 1AB21CS002)                  │    │
│  │  Registered: ✓                                     │    │
│  │  Attended: ☑ (CHECKED)  ← Teacher marked attended │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              STUDENT DASHBOARD (Sarah's View)                │
│                                                              │
│  Available Activities: [List of open activities]            │
│                                                              │
│  Completed Activities - Give Feedback: 1                     │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Activity: "byte"                                   │    │
│  │  Date: 15 May, 2026                                │    │
│  │  Location: 4th Floor Seminar Hall                  │    │
│  │                                                     │    │
│  │  ┌──────────────────────────────────────┐         │    │
│  │  │  [Give Feedback] ← Button visible    │         │    │
│  │  └──────────────────────────────────────┘         │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

**Result:** Student Sarah SEES the feedback button and can click it.

---

## Database Logic

### Registration Table
```sql
| id | student_id | activity_id | attended | status      |
|----|------------|-------------|----------|-------------|
| 1  | 101        | 4           | NULL     | registered  | ← Not marked, NO feedback shown
| 2  | 102        | 4           | FALSE    | registered  | ← Marked absent, NO feedback shown
| 3  | 103        | 4           | TRUE     | registered  | ← Marked attended, feedback shown ✓
```

### Code Logic
```python
# In student.py index() function
for activity in closed_activities:
    reg = Registration.query.filter_by(
        activity_id=activity.id, 
        student_id=current_user.id
    ).first()
    
    # ONLY add to feedback list if attended = True
    if reg and reg.attended:  # ← This is the key check
        closed_with_attendance.append({
            'activity': activity,
            'has_feedback': existing_feedback is not None,
            'attended': True
        })
```

---

## Teacher Workflow

### Step 1: Close the Activity
- Change activity status to "CLOSED"

### Step 2: Mark Attendance
- Go to participants list
- Check the "Attended" checkbox for students who actually attended
- Save changes

### Step 3: Students Can Now Give Feedback
- Only students with `attended = True` will see the feedback button
- Students without attendance marked will NOT see anything

---

## Student Experience

### If Teacher Marked Attendance (attended = True):
1. ✅ See activity in "Completed Activities - Give Feedback" section
2. ✅ See yellow "Give Feedback" button
3. ✅ Click button → Opens external form
4. ✅ Return to dashboard → See green "Feedback Submitted" button

### If Teacher Did NOT Mark Attendance (attended = NULL or False):
1. ❌ Activity does NOT appear in feedback section
2. ❌ No feedback button visible
3. ❌ Cannot give feedback at all

---

## Benefits

✅ **Teacher Control**: Teachers decide who can give feedback by marking attendance
✅ **Clean Dashboard**: Students only see relevant activities
✅ **No Confusion**: Students who didn't attend won't see feedback requests
✅ **Accurate Data**: Only feedback from actual attendees is collected
✅ **Simple Logic**: One checkbox controls everything

---

## Important Notes

1. **Default State**: If `attended` is NULL or FALSE, student CANNOT see feedback option
2. **Teacher Action Required**: Teachers MUST mark attendance for feedback to appear
3. **One-Way Process**: Once feedback is submitted, button becomes disabled
4. **Activity Must Be Closed**: Feedback only appears for CLOSED activities

---

## Testing Scenarios

| Scenario | Registered | Attended | Feedback Section Visible? | Can Give Feedback? |
|----------|-----------|----------|---------------------------|-------------------|
| 1        | ✓         | NULL     | ❌ No                     | ❌ No             |
| 2        | ✓         | FALSE    | ❌ No                     | ❌ No             |
| 3        | ✓         | TRUE     | ✅ Yes                    | ✅ Yes            |
| 4        | ❌        | -        | ❌ No                     | ❌ No             |
