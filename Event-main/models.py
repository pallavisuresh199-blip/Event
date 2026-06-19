from datetime import datetime
from flask_login import UserMixin
from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    usn = db.Column(db.String(20), unique=True, nullable=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    role = db.Column(db.Enum('HOD', 'TEACHER', 'STUDENT'), nullable=False, default='STUDENT')
    password_hash = db.Column(db.String(255), nullable=True)
    department = db.Column(db.String(120), nullable=True)
    semester = db.Column(db.String(20), nullable=True)
    status = db.Column(db.Enum('ACTIVE', 'PENDING', 'SUSPENDED'), nullable=False, default='ACTIVE')
    reset_token = db.Column(db.String(64), nullable=True)
    reset_expires = db.Column(db.DateTime, nullable=True)
    security_question = db.Column(db.String(255), nullable=True)
    security_answer = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        # Try Werkzeug check first
        try:
            if self.password_hash.startswith('scrypt:') or self.password_hash.startswith('pbkdf2:'):
                return check_password_hash(self.password_hash, password)
        except ValueError:
            pass
            
        # Try legacy Bcrypt (common in PHP)
        if self.password_hash.startswith('$2y$') or self.password_hash.startswith('$2b$') or self.password_hash.startswith('$2a$'):
            import bcrypt
            # PHP uses $2y$, Python bcrypt uses $2b$. They are compatible.
            h = self.password_hash.replace('$2y$', '$2b$')
            if bcrypt.checkpw(password.encode('utf-8'), h.encode('utf-8')):
                # Auto-upgrade to Werkzeug hash
                self.set_password(password)
                db.session.commit()
                return True
        
        # Fallback for plain text (migration stage)
        if self.password_hash == password:
            self.set_password(password)
            db.session.commit()
            return True
            
        return False

class Activity(db.Model):
    __tablename__ = 'activities'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text)
    date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    location = db.Column(db.String(180), nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.Enum('DRAFT', 'PUBLISHED', 'CLOSED'), nullable=False, default='DRAFT')
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    poster_path = db.Column(db.String(255), nullable=True)
    winner_photo_path = db.Column(db.String(255), nullable=True)
    team_min = db.Column(db.Integer, nullable=False, default=1)
    team_max = db.Column(db.Integer, nullable=False, default=1)
    reg_deadline = db.Column(db.DateTime, nullable=True)
    club_category = db.Column(db.Enum('TECH', 'NON_TECH', 'DANCE', 'KANNADA', 'SPORTS', 'CULTURAL', 'OTHER'), nullable=False, default='OTHER')
    team_mode = db.Column(db.Enum('SINGLE', 'TEAM', 'BOTH'), nullable=False, default='BOTH')
    type = db.Column(db.String(20), nullable=False, default='activity') # activity or event
    
    # Event specific fields
    objectives = db.Column(db.Text, nullable=True)
    key_topics = db.Column(db.Text, nullable=True)
    benefits = db.Column(db.Text, nullable=True)
    outcomes = db.Column(db.Text, nullable=True)
    conclusion = db.Column(db.Text, nullable=True)
    
    # Resource Person
    resource_person_name = db.Column(db.String(160), nullable=True)
    resource_person_designation = db.Column(db.String(160), nullable=True)
    resource_person_org = db.Column(db.String(160), nullable=True)
    resource_person_contact = db.Column(db.String(20), nullable=True)
    resource_person_email = db.Column(db.String(150), nullable=True)
    
    # Institutional Performance (IIC)
    weightage = db.Column(db.Numeric(10, 2), default=0.00)
    iic_quarter = db.Column(db.String(10), nullable=True)
    iic_level = db.Column(db.String(10), nullable=True)
    iic_mode = db.Column(db.String(20), nullable=True)
    iic_key_outputs = db.Column(db.Text, nullable=True)
    iic_kpi_metrics = db.Column(db.Text, nullable=True)

    # Missing fields found in PHP
    duration_minutes = db.Column(db.Integer, nullable=True)
    faculty_participated = db.Column(db.Integer, nullable=True)
    student_participated = db.Column(db.Integer, nullable=True)
    funds_utilized = db.Column(db.Numeric(10, 2), nullable=True)
    kpi_participants_target = db.Column(db.Integer, nullable=True)
    kpi_ideas_target = db.Column(db.Integer, nullable=True)
    kpi_prototypes_target = db.Column(db.Integer, nullable=True)
    attendance_list_path = db.Column(db.Text, nullable=True)
    feedback_url = db.Column(db.String(500), nullable=True)

    approval_status = db.Column(db.Enum('PENDING', 'APPROVED', 'REJECTED'), nullable=False, default='PENDING')
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    approved_at = db.Column(db.DateTime, nullable=True)
    approval_reason = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    teacher = db.relationship('User', foreign_keys=[teacher_id], backref='created_activities')
    # Use string names for child classes defined later
    gallery = db.relationship('ActivityGallery', backref='activity', cascade='all, delete-orphan')
    attendance_proofs = db.relationship('EventAttendance', backref='activity', cascade='all, delete-orphan')
    registrations = db.relationship('Registration', backref='activity', cascade='all, delete-orphan')
    winners = db.relationship('ActivityWinner', backref='activity', cascade='all, delete-orphan')
    feedbacks = db.relationship('Feedback', backref='activity', cascade='all, delete-orphan')
    teams = db.relationship('Team', backref='activity', cascade='all, delete-orphan')
    approver = db.relationship('User', foreign_keys=[approver_id], backref='approved_activities')

class ActivityGallery(db.Model):
    __tablename__ = 'activity_gallery'
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id', ondelete='CASCADE'), nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class EventAttendance(db.Model):
    __tablename__ = 'event_attendance'
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id', ondelete='CASCADE'), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(10), nullable=True)
    file_name = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Registration(db.Model):
    __tablename__ = 'registrations'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id', ondelete='CASCADE'), nullable=False)
    status = db.Column(db.Enum('registered', 'cancelled'), nullable=False, default='registered')
    registered_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    team_name = db.Column(db.String(120), nullable=True)
    team_emails = db.Column(db.Text, nullable=True)
    attended = db.Column(db.Boolean, nullable=True)
    certificate_sent = db.Column(db.Boolean, nullable=False, default=False)
    
    student = db.relationship('User', backref='registrations')

class ActivityWinner(db.Model):
    __tablename__ = 'activity_winners'
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id', ondelete='CASCADE'), nullable=False)
    position = db.Column(db.Enum('FIRST', 'SECOND', 'THIRD'), nullable=False)
    team_name = db.Column(db.String(120), nullable=True)
    winner_name = db.Column(db.String(160), nullable=True)
    winner_usn = db.Column(db.String(20), nullable=True)
    winner_dept = db.Column(db.String(120), nullable=True)
    winner_sem = db.Column(db.String(20), nullable=True)
    image_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Feedback(db.Model):
    __tablename__ = 'feedbacks'
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    rating = db.Column(db.SmallInteger, nullable=True)
    interactivity_rating = db.Column(db.SmallInteger, nullable=True)
    improvements = db.Column(db.Text, nullable=True)
    suggestions = db.Column(db.Text, nullable=True)
    comments = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    user = db.relationship('User', backref='feedbacks')

class Notice(db.Model):
    __tablename__ = 'notices'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    audience = db.Column(db.Enum('ALL', 'STUDENTS', 'TEACHERS'), nullable=False, default='ALL')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    author = db.relationship('User', backref='notices')

class Team(db.Model):
    __tablename__ = 'teams'
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id', ondelete='CASCADE'), nullable=False)
    team_name = db.Column(db.String(120), nullable=True)
    leader_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    leader = db.relationship('User', backref='led_teams')
    members = db.relationship('TeamMember', backref='team', cascade='all, delete-orphan')

class TeamMember(db.Model):
    __tablename__ = 'team_members'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id', ondelete='CASCADE'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    name = db.Column(db.String(120), nullable=False)
    usn = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(150), nullable=True)
    department = db.Column(db.String(120), nullable=True)
    semester = db.Column(db.String(20), nullable=True)
    is_lead = db.Column(db.Boolean, nullable=False, default=False)
    joined_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    student = db.relationship('User', backref='team_memberships')
