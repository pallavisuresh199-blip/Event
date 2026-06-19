# External Feedback Flow - How It Works

## Visual Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    STUDENT DASHBOARD                         │
│                                                              │
│  Completed Activities - Give Feedback                        │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Activity: "byte"                                   │    │
│  │  Date: 15 May, 2026                                │    │
│  │  Location: 4th Floor Seminar Hall                  │    │
│  │                                                     │    │
│  │  ┌──────────────────────────────────────┐         │    │
│  │  │  [Give Feedback] ← CLICK THIS        │         │    │
│  │  └──────────────────────────────────────┘         │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ Student clicks button
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    BACKEND PROCESSING                        │
│                                                              │
│  1. Check if student attended ✓                             │
│  2. Check if feedback already exists ✗                      │
│  3. Create feedback record in database ✓                    │
│  4. Redirect to external form URL                           │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              EXTERNAL FEEDBACK FORM (Google Form)            │
│                                                              │
│  Student fills out the feedback form...                     │
│  [Submit] ← Student submits the form                        │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ Student returns to dashboard
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    STUDENT DASHBOARD                         │
│                                                              │
│  Completed Activities - Give Feedback                        │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Activity: "byte"                                   │    │
│  │  Date: 15 May, 2026                                │    │
│  │  Location: 4th Floor Seminar Hall                  │    │
│  │                                                     │    │
│  │  ┌──────────────────────────────────────┐         │    │
│  │  │  ✓ Feedback Submitted (DISABLED)     │         │    │
│  │  └──────────────────────────────────────┘         │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## Key Points

### ✅ What Happens When Student Clicks "Give Feedback"

1. **Instant Database Update**: Feedback record created immediately
2. **Redirect**: Student sent to external form (Google Form, etc.)
3. **Button Disabled**: On next dashboard visit, shows "Feedback Submitted"
4. **One-Time Action**: Cannot click the button again

### ✅ Who Can See Feedback Requests

- ✓ Students who **registered** for the activity
- ✓ Students who **attended** the activity (`attended = True`)
- ✓ Activity status is **CLOSED**
- ✗ Students who didn't attend
- ✗ Students who already submitted feedback

### ✅ Button States

| Condition | Button Text | Button State | Action |
|-----------|-------------|--------------|--------|
| No feedback submitted | "Give Feedback" | Yellow, Enabled | Opens external form |
| Feedback submitted | "Feedback Submitted" | Green, Disabled | No action |

## Teacher Responsibilities

1. **Mark Attendance**: Set `attended = True` for students who participated
2. **Add Feedback URL**: Configure external feedback form URL in activity settings
3. **Close Activity**: Change activity status to "CLOSED" when event is complete

## Database Schema

```sql
-- Feedback table record created on button click
INSERT INTO feedbacks (
    activity_id,
    user_id,
    rating,
    comments,
    created_at
) VALUES (
    4,                                      -- Activity ID
    123,                                    -- Student ID
    5,                                      -- Default rating
    'Feedback submitted via external form', -- Comment
    '2026-05-20 10:30:00'                  -- Timestamp
);
```

## Benefits of This Approach

✅ **Simple**: One click, no confirmation needed
✅ **Fast**: Immediate feedback to user
✅ **Reliable**: Button state persists across sessions
✅ **Clean**: No intermediate pages
✅ **Secure**: Validates attendance before allowing feedback

## Edge Cases Handled

1. **Student not registered**: Shows error message
2. **Student didn't attend**: Shows warning message
3. **Activity not closed**: Shows info message
4. **Already submitted**: Shows info message, redirects to dashboard
5. **No external URL**: Falls back to internal feedback form
6. **Double-click prevention**: Database check prevents duplicate records
