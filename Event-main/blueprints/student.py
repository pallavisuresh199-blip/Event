from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import case
from flask_login import login_required, current_user
from extensions import db
from models import Activity, User, Registration, ActivityWinner, ActivityGallery, Team, TeamMember
from datetime import datetime

student_bp = Blueprint('student', __name__)

@student_bp.route('/')
@login_required
def index():
    if current_user.role != 'STUDENT':
        return "Unauthorized", 403

    # Only published activities (filter out events)
    activities = Activity.query.filter_by(status='PUBLISHED', approval_status='APPROVED', type='activity')\
                           .order_by(Activity.date.desc()).all()

    # Get activities student is already registered for
    registrations = Registration.query.filter_by(student_id=current_user.id, status='registered').all()
    registered_activity_ids = [r.activity_id for r in registrations]
    
    # Get CLOSED activities where student is registered (for feedback)
    closed_activities = Activity.query.filter_by(status='CLOSED', approval_status='APPROVED', type='activity')\
                           .order_by(Activity.date.desc()).all()
    
    # Check which closed activities student registered for AND attended
    from models import Feedback
    closed_with_attendance = []
    for activity in closed_activities:
        # Check if student is registered AND attended (teacher marked attendance)
        reg = Registration.query.filter_by(activity_id=activity.id, student_id=current_user.id).first()
        if reg and reg.attended:  # ONLY show if teacher marked them as attended
            # Check if feedback already given
            existing_feedback = Feedback.query.filter_by(activity_id=activity.id, user_id=current_user.id).first()
            closed_with_attendance.append({
                'activity': activity,
                'has_feedback': existing_feedback is not None,
                'attended': True
            })

    return render_template('student/index.html', 
                           activities=activities, 
                           registered_activity_ids=registered_activity_ids,
                           closed_activities=closed_with_attendance)

@student_bp.route('/activity/<int:id>')
@login_required
def activity_view(id):
    if current_user.role != 'STUDENT':
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    if activity.type != 'activity':
        from flask import abort
        abort(404)

    is_registered = Registration.query.filter_by(activity_id=id, student_id=current_user.id).first() is not None
    
    # Check for winners
    has_winners = ActivityWinner.query.filter_by(activity_id=id).count() > 0
    
    mode_labels = {
        'SINGLE': 'Single participant',
        'TEAM': 'Teams only',
        'BOTH': 'Single or Teams'
    }
    mode_label = mode_labels.get(activity.team_mode, 'Single or Teams')
    
    return render_template('student/activity.html', 
                           activity=activity, 
                           is_registered=is_registered, 
                           has_winners=has_winners,
                           mode_label=mode_label)

@student_bp.route('/register/<int:id>', methods=['GET', 'POST'])
@login_required
def register(id):
    if current_user.role != 'STUDENT':
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    if activity.type != 'activity':
        from flask import abort
        abort(404)
        
    action = request.args.get('action', 'join')
    
    if action == 'join':
        if activity.status != 'PUBLISHED':
            flash('Activity not available.', 'danger')
            return redirect(url_for('student.index'))
            
        if activity.reg_deadline and datetime.utcnow() > activity.reg_deadline:
            flash('Registration deadline has passed.', 'danger')
            return redirect(url_for('student.index'))
            
        # Capacity check
        reg_count = Registration.query.filter_by(activity_id=id, status='registered').count()
        if activity.capacity > 0 and reg_count >= activity.capacity:
            flash('Activity is full.', 'danger')
            return redirect(url_for('student.index'))

        if request.method == 'POST':
            team_name = request.form.get('team_name', '').strip()
            team_size = int(request.form.get('team_size', 1))
            
            # Team validation logic
            
            try:
                # Team name uniqueness
                if team_size > 1 and team_name:
                    existing_team = Team.query.filter_by(activity_id=id, team_name=team_name).first()
                    if existing_team:
                        raise Exception('Team name already taken.')
                
                # Create Registration
                reg = Registration(activity_id=id, student_id=current_user.id, team_name=team_name if team_name else None)
                db.session.add(reg)
                
                # Create Team
                team = Team(activity_id=id, team_name=team_name if team_name else None, leader_id=current_user.id)
                db.session.add(team)
                db.session.flush() # Get team.id
                
                # Add Leader as first member
                leader_member = TeamMember(
                    team_id=team.id, 
                    student_id=current_user.id,
                    name=current_user.name,
                    usn=current_user.usn,
                    email=current_user.email,
                    department=current_user.department,
                    semester=current_user.semester,
                    is_lead=True
                )
                db.session.add(leader_member)
                
                # Add other members
                if team_size > 1:
                    for m in range(2, team_size + 1):
                        m_name = request.form.get(f'member_name_{m}')
                        m_usn = request.form.get(f'member_usn_{m}')
                        m_dept = request.form.get(f'member_dept_{m}')
                        m_sem = request.form.get(f'member_sem_{m}')
                        
                        if not all([m_name, m_usn, m_dept, m_sem]):
                            raise Exception(f'Missing details for member #{m}')
                            
                        member = TeamMember(
                            team_id=team.id,
                            name=m_name,
                            usn=m_usn,
                            department=m_dept,
                            semester=m_sem,
                            is_lead=False
                        )
                        db.session.add(member)
                
                db.session.commit()
                flash('You joined the activity successfully!', 'success')
                return redirect(url_for('student.index'))
                
            except Exception as e:
                db.session.rollback()
                flash(str(e), 'danger')
                return redirect(url_for('student.register', id=id, action='join'))

        # GET request: render join form
        return render_template('student/register.html', activity=activity)

    elif action == 'leave':
        team = Team.query.filter_by(activity_id=id, leader_id=current_user.id).first()
        if team:
            db.session.delete(team) # Cascades to team_members
        
        Registration.query.filter_by(activity_id=id, student_id=current_user.id).delete()
        db.session.commit()
        flash('You left the activity.', 'info')
        return redirect(url_for('student.index'))
    
    return redirect(url_for('student.index'))

@student_bp.route('/winners/<int:id>')
@login_required
def winners(id):
    activity = Activity.query.get_or_404(id)
    # Winners
    winners = ActivityWinner.query.filter_by(activity_id=id).order_by(
        case(
            { 'FIRST': 1, 'SECOND': 2, 'THIRD': 3 },
            value=ActivityWinner.position
        ).asc()
    ).all()
    
    pos_labels = {
        'FIRST': '1st',
        'SECOND': '2nd',
        'THIRD': '3rd'
    }
    
    return render_template('student/winners.html', activity=activity, winners=winners, pos_labels=pos_labels)

@student_bp.route('/certificate/<int:id>')
@login_required
def certificate(id):
    if current_user.role != 'STUDENT':
        return "Unauthorized", 403
        
    registration = Registration.query.filter_by(activity_id=id, student_id=current_user.id, attended=True).first_or_404()
    activity = Activity.query.get(id)
    
    return render_template('student/certificate.html', activity=activity, registration=registration)

@student_bp.route('/feedback/<int:id>', methods=['GET', 'POST'])
@login_required
def feedback(id):
    if current_user.role != 'STUDENT':
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    registration = Registration.query.filter_by(activity_id=id, student_id=current_user.id).first()
    
    if not registration:
        flash('You are not registered for this activity.', 'danger')
        return redirect(url_for('student.index'))
        
    if not registration.attended:
        flash('Only students who attended can provide feedback.', 'warning')
        return redirect(url_for('student.index'))
        
    if activity.status != 'CLOSED':
        flash('Feedback is available after the event is closed.', 'info')
        return redirect(url_for('student.index'))
        
    # Check for existing feedback
    from models import Feedback
    existing_feedback = Feedback.query.filter_by(activity_id=id, user_id=current_user.id).first()
    
    if request.method == 'POST':
        if existing_feedback:
            flash('You have already submitted feedback.', 'info')
            return redirect(url_for('student.index'))
            
        rating = request.form.get('rating')
        interactivity = request.form.get('interactivity_rating')
        comments = request.form.get('comments', '').strip()
        improvements = request.form.get('improvements', '').strip()
        suggestions = request.form.get('suggestions', '').strip()
        
        # If external submit was clicked
        if 'external_submit' in request.form:
            rating = rating or 5 # Default for external tracking
            
        new_feedback = Feedback(
            activity_id=id,
            user_id=current_user.id,
            rating=int(rating) if rating else None,
            interactivity_rating=int(interactivity) if interactivity else None,
            comments=comments if comments else None,
            improvements=improvements if improvements else None,
            suggestions=suggestions if suggestions else None
        )
        db.session.add(new_feedback)
        db.session.commit()
        
        flash('Thanks for your feedback!', 'success')
        return redirect(url_for('student.index'))
        
    return render_template('student/feedback.html', activity=activity, existing_feedback=existing_feedback)

@student_bp.route('/external-feedback/<int:id>')
@login_required
def external_feedback(id):
    """Open external feedback form and mark as submitted immediately"""
    if current_user.role != 'STUDENT':
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    registration = Registration.query.filter_by(activity_id=activity.id, student_id=current_user.id).first()
    
    if not registration:
        flash('You are not registered for this activity.', 'danger')
        return redirect(url_for('student.index'))
    
    if not registration.attended:
        flash('Only students who attended can provide feedback.', 'warning')
        return redirect(url_for('student.index'))
        
    if activity.status != 'CLOSED':
        flash('Feedback is available after the event is closed.', 'info')
        return redirect(url_for('student.index'))
    
    # Check for existing feedback
    from models import Feedback
    existing_feedback = Feedback.query.filter_by(activity_id=id, user_id=current_user.id).first()
    
    if existing_feedback:
        flash('You have already submitted feedback.', 'info')
        return redirect(url_for('student.index'))
    
    if not activity.feedback_url:
        flash('No external feedback form available.', 'warning')
        return redirect(url_for('student.feedback', id=id))
    
    # Create feedback record immediately when they click the button
    new_feedback = Feedback(
        activity_id=id,
        user_id=current_user.id,
        rating=5,  # Default rating for external feedback
        comments="Feedback submitted via external form"
    )
    db.session.add(new_feedback)
    db.session.commit()
    
    # Redirect to external form
    return redirect(activity.feedback_url)

@student_bp.route('/notices')
@login_required
def notices():
    if current_user.role != 'STUDENT':
        return "Unauthorized", 403
        
    from models import Notice
    # Students see notices for ALL or STUDENTS
    notices = db.session.query(Notice, User.name)\
                .join(User, User.id == Notice.created_by)\
                .filter(Notice.audience.in_(['ALL', 'STUDENTS']))\
                .order_by(Notice.created_at.desc()).all()
    return render_template('student/notices.html', notices=notices)
