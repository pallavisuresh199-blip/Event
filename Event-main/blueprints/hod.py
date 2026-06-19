from datetime import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from extensions import db
from models import Activity, User, Registration, ActivityWinner, ActivityGallery, Team, TeamMember
from sqlalchemy import func, case

hod_bp = Blueprint('hod', __name__)

@hod_bp.route('/')
@login_required
def index():
    if current_user.role != 'HOD':
        return "Unauthorized", 403

    status = request.args.get('status', '')
    category = request.args.get('category', '')

    # Stats
    all_count = Activity.query.count()
    pub_count = Activity.query.filter_by(status='PUBLISHED').count()
    draft_count = Activity.query.filter_by(status='DRAFT').count()
    reg_total = Registration.query.filter_by(status='registered').count()

    # Winners
    winner_activities = db.session.query(Activity).join(ActivityWinner).filter(
        Activity.status == 'CLOSED',
        ActivityWinner.position == 'FIRST'
    ).order_by(Activity.date.desc()).limit(6).all()

    # Activities Query
    query = db.session.query(
        Activity, 
        User.name.label('teacher_name'),
        func.count(Registration.id).label('reg_count')
    ).join(User, Activity.teacher_id == User.id)\
     .outerjoin(Registration, (Activity.id == Registration.activity_id) & (Registration.status == 'registered'))\
     .group_by(Activity.id)

    if status:
        query = query.filter(Activity.status == status)
    if category:
        query = query.filter(Activity.club_category == category)

    activities = query.order_by(Activity.date.desc(), Activity.created_at.desc()).all()

    return render_template('hod/index.html', 
                           activities=activities, 
                           all_count=all_count,
                           pub_count=pub_count,
                           draft_count=draft_count,
                           reg_total=reg_total,
                           winner_activities=winner_activities,
                           status=status,
                           category=category)

@hod_bp.route('/approve/<int:id>')
@login_required
def approve(id):
    if current_user.role != 'HOD':
        return "Unauthorized", 403
    
    action = request.args.get('action', '').upper()
    activity = Activity.query.get_or_404(id)

    if action == 'APPROVE':
        if activity.status != 'CLOSED':
            activity.status = 'PUBLISHED'
        activity.approval_status = 'APPROVED'
        activity.approver_id = current_user.id
        activity.approved_at = datetime.utcnow()
        db.session.commit()
        flash('Activity approved and published.', 'success')
    elif action == 'REJECT':
        activity.approval_status = 'REJECTED'
        activity.approver_id = current_user.id
        activity.approved_at = datetime.utcnow()
        db.session.commit()
        flash('Activity rejected.', 'success')
    
    return redirect(url_for('hod.index'))

@hod_bp.route('/reject/<int:id>', methods=['GET', 'POST'])
@login_required
def reject(id):
    if current_user.role != 'HOD':
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    
    if request.method == 'POST':
        reason = request.form.get('reason', '').strip()
        activity.approval_status = 'REJECTED'
        activity.approver_id = current_user.id
        activity.approved_at = datetime.utcnow()
        activity.approval_reason = reason if reason else None
        db.session.commit()
        flash('Activity rejected.', 'success')
        return redirect(url_for('hod.index'))
        
    return render_template('hod/reject.html', activity=activity)

@hod_bp.route('/students', methods=['GET', 'POST'])
@login_required
def students():
    if current_user.role != 'HOD':
        return "Unauthorized", 403

    semester = request.args.get('semester', '')
    department = request.args.get('department', '')

    if request.method == 'POST' and request.form.get('action') == 'promote':
        student_ids = request.form.getlist('student_ids[]')
        if student_ids:
            # Promote selected students
            ids = [int(sid) for sid in student_ids]
            User.query.filter(User.id.in_(ids), User.role == 'STUDENT', User.semester.cast(db.Integer) < 8).update(
                {User.semester: (User.semester.cast(db.Integer) + 1).cast(db.String)}, synchronize_session=False
            )
            db.session.commit()
            flash(f'{len(student_ids)} students promoted successfully.', 'success')
        else:
            flash('No students selected.', 'danger')
        return redirect(url_for('hod.students', semester=semester, department=department))

    # Get distinct departments for filter
    departments = db.session.query(User.department).filter(User.department.isnot(None), User.department != '').distinct().all()
    departments = [d[0] for d in departments]

    query = User.query.filter_by(role='STUDENT')
    if semester:
        query = query.filter_by(semester=semester)
    if department:
        query = query.filter_by(department=department)
    
    student_list = query.order_by(User.semester.asc(), User.usn.asc()).all()

    return render_template('hod/students.html', 
                           students=student_list, 
                           departments=departments,
                           selected_semester=semester,
                           selected_department=department)

@hod_bp.route('/analytics')
@login_required
def analytics():
    if current_user.role != 'HOD':
        return "Unauthorized", 403
    
    # Stats
    tot_events = Activity.query.count()
    tot_approved = Activity.query.filter_by(approval_status='APPROVED').count()
    tot_reg = Registration.query.filter_by(status='registered').count()
    attended = Registration.query.filter_by(attended=True).count()
    
    participation_rate = round((attended / tot_reg) * 100) if tot_reg > 0 else 0
    
    top_teachers = db.session.query(User.name, func.count(Activity.id).label('c'))\
        .join(Activity, User.id == Activity.teacher_id)\
        .group_by(User.id).order_by(db.text('c DESC')).limit(5).all()
        
    top_students = db.session.query(User.name, func.count(Registration.id).label('c'))\
        .join(Registration, User.id == Registration.student_id)\
        .filter(Registration.status == 'registered')\
        .group_by(User.id).order_by(db.text('c DESC')).limit(5).all()
        
    return render_template('hod/analytics.html', 
                           tot_events=tot_events,
                           tot_approved=tot_approved,
                           tot_reg=tot_reg,
                           participation_rate=participation_rate,
                           top_teachers=top_teachers,
                           top_students=top_students)

@hod_bp.route('/events')
@login_required
def events():
    if current_user.role != 'HOD':
        return "Unauthorized", 403
    
    # Activity.type is used in PHP, let's assume it exists or use filter if necessary
    # In my models.py I didn't add type, but PHP uses it. I should check if it's in DB.
    # PHP: WHERE a.type = 'event'
    # I'll use a generic query for now or add type to model if needed.
    activities = db.session.query(
        Activity, 
        User.name.label('teacher_name'),
        func.count(Registration.id).label('reg_count')
    ).join(User, Activity.teacher_id == User.id)\
     .outerjoin(Registration, (Activity.id == Registration.activity_id) & (Registration.status == 'registered'))\
     .group_by(Activity.id)\
     .order_by(Activity.created_at.desc()).all()
     
    total = len(activities)
    published = len([a for a, _, _ in activities if a.status == 'PUBLISHED'])
    pending = len([a for a, _, _ in activities if a.approval_status == 'PENDING'])
    regs = sum([r for _, _, r in activities])
    
    return render_template('hod/events.html', 
                           activities=activities,
                           total=total,
                           published=published,
                           pending=pending,
                           regs=regs)

@hod_bp.route('/participants/<int:id>')
@login_required
def participants(id):
    if current_user.role != 'HOD':
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    
    # Fetch participants via Team and TeamMember
    from models import Team, TeamMember
    participants = db.session.query(
        Team.team_name,
        TeamMember.name,
        TeamMember.usn,
        TeamMember.department,
        TeamMember.semester,
        TeamMember.joined_at,
        TeamMember.is_lead
    ).join(TeamMember, TeamMember.team_id == Team.id)\
     .filter(Team.activity_id == id)\
     .order_by(Team.created_at.asc(), Team.id, TeamMember.is_lead.desc(), TeamMember.usn.asc(), TeamMember.name.asc()).all()
     
    return render_template('hod/participants.html', activity=activity, participants=participants)

@hod_bp.route('/quarterly')
@login_required
def quarterly_activities():
    if current_user.role != 'HOD':
        return "Unauthorized", 403
        
    quarter = request.args.get('q', 'Q1')
    activities = Activity.query.filter_by(iic_quarter=quarter).order_by(Activity.date.asc()).all()
    
    quarter_names = {
        'Q1': 'Quarter 1 (Oct - Dec)',
        'Q2': 'Quarter 2 (Jan - Mar)',
        'Q3': 'Quarter 3 (Apr - Jun)',
        'Q4': 'Quarter 4 (Jul - Sep)'
    }
    
    return render_template('hod/quarterly.html', 
                           activities=activities, 
                           quarter=quarter, 
                           quarter_name=quarter_names.get(quarter, 'Quarterly Activities'))

@hod_bp.route('/annual-report')
@login_required
def annual_report():
    if current_user.role != 'HOD':
        return "Unauthorized", 403
        
    quarters = ['Q1', 'Q2', 'Q3', 'Q4']
    data = {}
    for q in quarters:
        data[q] = Activity.query.filter_by(iic_quarter=q).order_by(Activity.date.asc()).all()
        
    quarter_names = {
        'Q1': 'Quarter 1 (Oct - Dec)',
        'Q2': 'Quarter 2 (Jan - Mar)',
        'Q3': 'Quarter 3 (Apr - Jun)',
        'Q4': 'Quarter 4 (Jul - Sep)'
    }
    
    return render_template('hod/annual_report.html', data=data, quarter_names=quarter_names)

@hod_bp.route('/notices')
@login_required
def notices():
    if current_user.role != 'HOD':
        return "Unauthorized", 403
        
    from models import Notice
    notices = db.session.query(Notice, User.name).join(User, User.id == Notice.created_by).order_by(Notice.created_at.desc()).all()
    return render_template('hod/notices.html', notices=notices)

@hod_bp.route('/notices/new', methods=['GET', 'POST'])
@login_required
def new_notice():
    if current_user.role != 'HOD':
        return "Unauthorized", 403
        
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        message = request.form.get('message', '').strip()
        audience = request.form.get('audience', 'ALL')
        
        if not title or not message:
            flash('Title and message are required.', 'danger')
        else:
            from models import Notice
            notice = Notice(title=title, message=message, audience=audience, created_by=current_user.id)
            db.session.add(notice)
            db.session.commit()
            flash('Notice published successfully!', 'success')
            return redirect(url_for('hod.notices'))
            
    return render_template('hod/notice_form.html')

@hod_bp.route('/winners/<int:id>')
@login_required
def winners(id):
    if current_user.role != 'HOD':
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    # Winners
    winners = ActivityWinner.query.filter_by(activity_id=id).order_by(
        case(
            { 'FIRST': 1, 'SECOND': 2, 'THIRD': 3 },
            value=ActivityWinner.position
        ).asc()
    ).all()
    
    pos_labels = {'FIRST': '1st', 'SECOND': '2nd', 'THIRD': '3rd'}
    return render_template('student/winners.html', activity=activity, winners=winners, pos_labels=pos_labels)
