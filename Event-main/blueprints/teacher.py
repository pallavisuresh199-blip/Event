from datetime import datetime
import os
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import Activity, User, Registration, ActivityWinner, ActivityGallery, Team, TeamMember
from sqlalchemy import func, case

teacher_bp = Blueprint('teacher', __name__)

@teacher_bp.route('/')
@login_required
def index():
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403

    status = request.args.get('status', '')
    
    # Logic from PHP: Show only 'activity' type on index
    query = db.session.query(
        Activity,
        func.count(Registration.id).label('reg_count')
    ).outerjoin(Registration, (Activity.id == Registration.activity_id) & (Registration.status == 'registered'))\
     .filter(Activity.type == 'activity')\
     .group_by(Activity.id)

    # For teachers, show only their own activities
    if current_user.role == 'TEACHER':
        query = query.filter(Activity.teacher_id == current_user.id)

    if status:
        query = query.filter(Activity.status == status)

    activities = query.order_by(Activity.created_at.desc()).all()

    # Stats for the teacher (only their own activities)
    my_query = db.session.query(Activity).filter(Activity.teacher_id == current_user.id, Activity.type == 'activity')
    total = my_query.count()
    published = my_query.filter(Activity.status == 'PUBLISHED').count()
    drafts = my_query.filter(Activity.status == 'DRAFT').count()
    
    # Total registrations for teacher's activities
    regs = db.session.query(func.count(Registration.id))\
             .join(Activity, Registration.activity_id == Activity.id)\
             .filter(Activity.teacher_id == current_user.id, Activity.type == 'activity', Registration.status == 'registered').scalar() or 0

    return render_template('teacher/index.html', 
                           activities=activities, 
                           status=status,
                           total=total,
                           published=published,
                           drafts=drafts,
                           regs=regs)

@teacher_bp.route('/events')
@login_required
def events():
    if current_user.role not in ['TEACHER', 'HOD']:
        return "Unauthorized", 403

    # Logic from teacher/events.php
    query = db.session.query(
        Activity,
        func.count(Registration.id).label('reg_count')
    ).outerjoin(Registration, (Activity.id == Registration.activity_id) & (Registration.status == 'registered'))\
     .filter(Activity.type == 'event')\
     .group_by(Activity.id)

    if current_user.role == 'TEACHER':
        query = query.filter(Activity.teacher_id == current_user.id)

    activities = query.order_by(Activity.created_at.desc()).all()

    # Stats for the teacher (only their own events)
    my_query = db.session.query(Activity).filter(Activity.teacher_id == current_user.id, Activity.type == 'event')
    total = my_query.count()
    published = my_query.filter(Activity.status == 'PUBLISHED').count()
    drafts = my_query.filter(Activity.status == 'DRAFT').count()

    return render_template('teacher/events.html', 
                          activities=activities,
                          total=total,
                          published=published,
                          drafts=drafts)

@teacher_bp.route('/quarterly')
@login_required
def quarterly_activities():
    q = request.args.get('q', 'Q1')
    activities = Activity.query.filter_by(teacher_id=current_user.id, iic_quarter=q).all()
    return render_template('teacher/quarterly_activities.html', activities=activities, q=q)

@teacher_bp.route('/activity/new', methods=['GET', 'POST'])
@teacher_bp.route('/activity/edit/<int:id>', methods=['GET', 'POST'], endpoint='edit_activity')
@login_required
def new_activity(id=None):
    if current_user.role not in ['TEACHER', 'HOD']:
        return "Unauthorized", 403
    
    activity = None
    if id:
        if current_user.role == 'HOD':
            activity = Activity.query.get_or_404(id)
        else:
            activity = Activity.query.filter_by(id=id, teacher_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        # Basic fields
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        date_str = request.form.get('date')
        end_date_str = request.form.get('end_date')
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        location = request.form.get('location', '').strip()
        capacity = int(request.form.get('capacity', 0))
        status = request.form.get('status', 'PUBLISHED')
        club_category = request.form.get('club_category', 'OTHER')
        team_mode = request.form.get('team_mode', 'BOTH')
        team_min = int(request.form.get('team_min', 1))
        team_max = int(request.form.get('team_max', 1))
        reg_deadline_str = request.form.get('reg_deadline')
        act_type = request.form.get('type', 'activity')

        # Resource Person
        rp_name = request.form.get('resource_person_name')
        rp_desig = request.form.get('resource_person_designation')
        rp_org = request.form.get('resource_person_org')
        rp_contact = request.form.get('resource_person_contact')
        rp_email = request.form.get('resource_person_email')

        # IIC
        weightage = float(request.form.get('weightage', 0.00))
        iic_quarter = request.form.get('iic_quarter')
        iic_level = request.form.get('iic_level')
        iic_mode = request.form.get('iic_mode')
        iic_key_outputs = request.form.get('iic_key_outputs')
        iic_kpi_metrics = request.form.get('iic_kpi_metrics')

        # Event specific
        objectives = request.form.get('objectives')
        key_topics = request.form.get('key_topics')
        benefits = request.form.get('benefits')
        outcomes = request.form.get('outcomes')
        conclusion = request.form.get('conclusion')

        if not activity:
            activity = Activity(teacher_id=current_user.id)
            db.session.add(activity)

        activity.title = title
        activity.description = description
        activity.date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else None
        activity.end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else activity.date
        activity.start_time = datetime.strptime(start_time_str, '%H:%M').time() if start_time_str else None
        activity.end_time = datetime.strptime(end_time_str, '%H:%M').time() if end_time_str else None
        activity.location = location
        activity.capacity = capacity
        activity.status = status
        activity.club_category = club_category
        activity.team_mode = team_mode
        activity.team_min = team_min
        activity.team_max = team_max
        activity.type = act_type
        
        if reg_deadline_str:
            activity.reg_deadline = datetime.strptime(reg_deadline_str, '%Y-%m-%dT%H:%M')

        activity.resource_person_name = rp_name
        activity.resource_person_designation = rp_desig
        activity.resource_person_org = rp_org
        activity.resource_person_contact = rp_contact
        activity.resource_person_email = rp_email
        
        activity.weightage = weightage
        activity.iic_quarter = iic_quarter
        activity.iic_level = iic_level
        activity.iic_mode = iic_mode
        activity.iic_key_outputs = iic_key_outputs
        activity.iic_kpi_metrics = iic_kpi_metrics
        
        activity.objectives = objectives
        activity.key_topics = key_topics
        activity.benefits = benefits
        activity.outcomes = outcomes
        activity.conclusion = conclusion

        # Poster upload handling
        if 'poster' in request.files:
            file = request.files['poster']
            if file and file.filename != '':
                from werkzeug.utils import secure_filename
                upload_folder = os.path.join('static', 'uploads', 'posters')
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                
                filename = secure_filename(f"poster_{activity.id}_{int(datetime.utcnow().timestamp())}_{file.filename}")
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                activity.poster_path = f"uploads/posters/{filename}"

        db.session.commit()
        flash('Activity saved successfully!', 'success')
        return redirect(url_for('teacher.index'))

    return render_template('teacher/activity_form.html', activity=activity, act_type=request.args.get('type', 'activity'))

@teacher_bp.route('/send-certificates/<int:id>')
@login_required
def send_certificates(id):
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403
        
    activity = Activity.query.filter_by(id=id, teacher_id=current_user.id).first_or_404()
    
    # Fetch attended students not yet sent
    pending = Registration.query.filter_by(activity_id=id, attended=True, certificate_sent=False).all()
    
    sent_count = 0
    for reg in pending:
        # Simulate mailing
        # In a real app, you'd use Flask-Mail here
        reg.certificate_sent = True
        sent_count += 1
        
    db.session.commit()
    flash(f'Processed {sent_count} certificates. (Mailing simulated)', 'success')
    return redirect(url_for('teacher.index'))

@teacher_bp.route('/end-activity/<int:id>', methods=['GET', 'POST'])
@login_required
def end_activity(id):
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403
        
    activity = Activity.query.filter_by(id=id, teacher_id=current_user.id).first_or_404()
    if activity.status == 'CLOSED':
        flash('Activity is already closed.', 'info')
        return redirect(url_for('teacher.index'))
        
    if request.method == 'POST':
        activity.duration_minutes = request.form.get('duration_minutes', type=int)
        activity.faculty_participated = request.form.get('faculty_participated', type=int)
        activity.student_participated = request.form.get('student_participated', type=int)
        activity.funds_utilized = request.form.get('funds_utilized', type=float)
        activity.feedback_url = request.form.get('feedback_url', '').strip() or None
        
        # Handle Spot Registrations
        spot_usns_raw = request.form.get('spot_registrations', '')
        import re
        spot_usns = [u.strip() for u in re.split(r'[,\n\r]+', spot_usns_raw) if u.strip()]
        
        for usn in spot_usns:
            student = User.query.filter_by(usn=usn, role='STUDENT').first()
            if student:
                existing = Registration.query.filter_by(activity_id=id, student_id=student.id).first()
                if not existing:
                    reg = Registration(activity_id=id, student_id=student.id, status='registered', attended=True)
                    db.session.add(reg)
                    # Create Team (Individual)
                    team = Team(activity_id=id, leader_id=student.id)
                    db.session.add(team)
                    db.session.flush()
                    member = TeamMember(team_id=team.id, student_id=student.id, name=student.name, 
                                        usn=student.usn, email=student.email, 
                                        department=student.department, semester=student.semester, is_lead=True)
                    db.session.add(member)
            else:
                flash(f"Student with USN '{usn}' not found.", 'warning')
        
        from werkzeug.utils import secure_filename
        
        # Handle Poster Upload (can be updated here too)
        if 'poster' in request.files:
            file = request.files['poster']
            if file and file.filename != '':
                upload_folder = os.path.join('static', 'uploads', 'posters')
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                
                filename = secure_filename(f"poster_{id}_{int(datetime.utcnow().timestamp())}_{file.filename}")
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                activity.poster_path = f"uploads/posters/{filename}"

        # Handle Attendance List Upload
        if 'attendance_list' in request.files:
            file = request.files['attendance_list']
            if file and file.filename != '':
                upload_folder = os.path.join('static', 'uploads', 'attendance')
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                
                filename = secure_filename(f"attendance_{id}_{int(datetime.utcnow().timestamp())}_{file.filename}")
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                activity.attendance_list_path = f"uploads/attendance/{filename}"

        activity.status = 'CLOSED'
        db.session.commit()
        flash('Activity closed successfully.', 'success')
        return redirect(url_for('teacher.index'))
        
    return render_template('teacher/end_activity.html', activity=activity)

@teacher_bp.route('/winners/<int:id>', methods=['GET', 'POST'])
@login_required
def winners(id):
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403
        
    activity = Activity.query.filter_by(id=id, teacher_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        form_type = request.form.get('form_type')
        
        if form_type == 'gallery':
            files = request.files.getlist('gallery_photos[]')
            for file in files:
                if file and file.filename:
                    from werkzeug.utils import secure_filename
                    upload_folder = os.path.join('static', 'uploads', 'gallery')
                    if not os.path.exists(upload_folder):
                        os.makedirs(upload_folder)
                    
                    filename = secure_filename(f"gallery_{id}_{int(datetime.utcnow().timestamp())}_{file.filename}")
                    file.save(os.path.join(upload_folder, filename))
                    gal = ActivityGallery(activity_id=id, image_path=f"uploads/gallery/{filename}")
                    db.session.add(gal)
            db.session.commit()
            flash('Gallery photos uploaded.', 'success')
            
        elif form_type == 'winners':
            positions = ['FIRST', 'SECOND', 'THIRD']
            prefixes = ['first', 'second', 'third']
            
            for pos, prefix in zip(positions, prefixes):
                winner_type = request.form.get(f'{prefix}_type')
                team_name = request.form.get(f'{prefix}_team_sel') or request.form.get(f'{prefix}_team')
                winner_name = request.form.get(f'{prefix}_name_sel') or request.form.get(f'{prefix}_name')
                
                if team_name or winner_name:
                    # Fetch existing if any
                    win = ActivityWinner.query.filter_by(activity_id=id, position=pos).first()
                    if not win:
                        win = ActivityWinner(activity_id=id, position=pos)
                        db.session.add(win)
                    
                    win.team_name = team_name if winner_type == 'team' else None
                    win.winner_name = winner_name if winner_type == 'individual' else None
                    
                    # Update USN/Dept if found in participants
                    if winner_type == 'individual' and winner_name:
                        parts = User.query.filter_by(name=winner_name, role='STUDENT').first()
                        if parts:
                            win.winner_usn = parts.usn
                            win.winner_dept = parts.department
                            win.winner_sem = parts.semester
                            
                    # Photo upload
                    photo = request.files.get(f'{prefix}_photo')
                    if photo and photo.filename:
                        from werkzeug.utils import secure_filename
                        upload_folder = os.path.join('static', 'uploads', 'winners')
                        if not os.path.exists(upload_folder):
                            os.makedirs(upload_folder)
                        
                        filename = secure_filename(f"winner_{id}_{pos}_{int(datetime.utcnow().timestamp())}_{photo.filename}")
                        photo.save(os.path.join(upload_folder, filename))
                        win.image_path = f"uploads/winners/{filename}"
            
            db.session.commit()
            flash('Winners updated successfully.', 'success')
            
        return redirect(url_for('teacher.winners', id=id))
        
    winners_map = {w.position: w for w in ActivityWinner.query.filter_by(activity_id=id).all()}
    gallery = ActivityGallery.query.filter_by(activity_id=id).all()
    
    # Fetch participant names for dropdowns
    participants = User.query.join(Registration).filter(Registration.activity_id == id).all()
    teams = db.session.query(Team.team_name).filter(Team.activity_id == id, Team.team_name != None).distinct().all()
    teams = [t[0] for t in teams]

    return render_template('teacher/winners.html', 
                           activity=activity, 
                           winners_map=winners_map, 
                           gallery=gallery,
                           participants=participants,
                           teams=teams)

@teacher_bp.route('/feedback/<int:id>')
@login_required
def feedback_view(id):
    if current_user.role not in ['TEACHER', 'HOD']:
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    feedbacks = db.session.query(Feedback, User.name, User.email)\
                  .join(User, User.id == Feedback.user_id)\
                  .filter(Feedback.activity_id == id)\
                  .order_by(Feedback.created_at.desc()).all()
                  
    # Calculate stats
    avg_rating = db.session.query(db.func.avg(Feedback.rating)).filter(Feedback.activity_id == id).scalar() or 0
    avg_interactivity = db.session.query(db.func.avg(Feedback.interactivity_rating)).filter(Feedback.activity_id == id).scalar() or 0
    
    return render_template('teacher/feedback_view.html', 
                           activity=activity, 
                           feedbacks=feedbacks,
                           avg_rating=round(float(avg_rating), 1),
                           avg_interactivity=round(float(avg_interactivity), 1),
                           count=len(feedbacks))

@teacher_bp.route('/attendance/<int:id>', methods=['GET', 'POST'])
@login_required
def attendance(id):
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403
    
    activity = Activity.query.filter_by(id=id, teacher_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        attend_ids = request.form.getlist('attend[]')
        attend_ids = [int(aid) for aid in attend_ids]
        
        # Reset then set attended
        Registration.query.filter_by(activity_id=id).update({Registration.attended: False})
        if attend_ids:
            Registration.query.filter(Registration.activity_id == id, Registration.id.in_(attend_ids)).update({Registration.attended: True}, synchronize_session=False)
        
        db.session.commit()
        flash('Attendance saved.', 'success')
        return redirect(url_for('teacher.attendance', id=id))
        
    registrations = db.session.query(
        Registration.id.label('reg_id'),
        User.name,
        User.usn,
        User.department,
        User.semester,
        Registration.team_name,
        Registration.registered_at,
        Registration.attended
    ).join(User, Registration.student_id == User.id)\
     .filter(Registration.activity_id == id, Registration.status == 'registered')\
     .order_by(Registration.team_name.is_(None), Registration.team_name, User.usn.asc()).all()
     
    return render_template('teacher/attendance.html', activity=activity, registrations=registrations)

@teacher_bp.route('/participants/<int:id>')
@login_required
def participants(id):
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403
        
    activity = Activity.query.filter_by(id=id, teacher_id=current_user.id).first_or_404()
    
    # Use same logic as HOD participants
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
     
    return render_template('teacher/participants.html', 
                           activity=activity, 
                           participants=participants,
                           team_mode=activity.team_mode)

@teacher_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_activity(id):
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403
        
    activity = Activity.query.filter_by(id=id, teacher_id=current_user.id).first_or_404()
    db.session.delete(activity)
    db.session.commit()
    flash('Activity deleted.', 'warning')
    return redirect(url_for('teacher.index'))

@teacher_bp.route('/report/<int:id>')
@login_required
def report_view(id):
    if current_user.role not in ['TEACHER', 'HOD']:
        return "Unauthorized", 403
        
    activity = Activity.query.get_or_404(id)
    
    # Registration count
    reg_count = Registration.query.filter_by(activity_id=id, status='registered').count()
    
    # Winners
    winners = ActivityWinner.query.filter_by(activity_id=id).order_by(
        case(
            { 'FIRST': 1, 'SECOND': 2, 'THIRD': 3 },
            value=ActivityWinner.position
        ).asc()
    ).all()
    
    # Gallery
    gallery = ActivityGallery.query.filter_by(activity_id=id).all()
    
        # Participants (Attended)
    participants = db.session.query(
        Team.team_name,
        TeamMember.name,
        TeamMember.usn,
        TeamMember.department,
        TeamMember.semester,
        TeamMember.joined_at,
        TeamMember.is_lead
    ).join(TeamMember, TeamMember.team_id == Team.id)\
     .join(Registration, (Registration.student_id == TeamMember.student_id) & (Registration.activity_id == Team.activity_id))\
     .filter(Team.activity_id == id, Registration.attended == True)\
     .order_by(Team.created_at.asc(), Team.id, TeamMember.is_lead.desc(), TeamMember.usn.asc(), TeamMember.name.asc()).all()
     
    return render_template('teacher/report.html', 
                           activity=activity, 
                           reg_count=reg_count, 
                           winners=winners, 
                           gallery=gallery,
                           participants=participants)

@teacher_bp.route('/quarterly-report/<q>')
@login_required
def quarterly_report_view(q):
    if current_user.role not in ['TEACHER', 'HOD']:
        return "Unauthorized", 403
        
    activities = Activity.query.filter_by(teacher_id=current_user.id, iic_quarter=q, status='PUBLISHED').order_by(Activity.date.asc()).all()
    
    report_data = []
    for activity in activities:
        reg_count = Registration.query.filter_by(activity_id=activity.id, status='registered').count()
        winners = ActivityWinner.query.filter_by(activity_id=activity.id).order_by(db.text("FIELD(position, 'FIRST', 'SECOND', 'THIRD')")).all()
        gallery = ActivityGallery.query.filter_by(activity_id=activity.id).all()
        
        # Participants (Attended)
        participants = db.session.query(
            Team.team_name,
            TeamMember.name,
            TeamMember.usn,
            TeamMember.department,
            TeamMember.semester,
            TeamMember.joined_at,
            TeamMember.is_lead
        ).join(TeamMember, TeamMember.team_id == Team.id)\
         .join(Registration, (Registration.student_id == TeamMember.student_id) & (Registration.activity_id == Team.activity_id))\
         .filter(Team.activity_id == activity.id, Registration.attended == True)\
         .order_by(Team.created_at.asc(), Team.id, TeamMember.is_lead.desc(), TeamMember.usn.asc(), TeamMember.name.asc()).all()
         
        report_data.append({
            'activity': activity,
            'reg_count': reg_count,
            'winners': winners,
            'gallery': gallery,
            'participants': participants
        })
        
    return render_template('teacher/quarterly_report.html', 
                           q=q, 
                           report_data=report_data,
                           total_events=len(activities))

@teacher_bp.route('/notices')
@login_required
def notices():
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403
        
    from models import Notice
    # Teachers see notices for ALL or TEACHERS
    notices = db.session.query(Notice, User.name)\
                .join(User, User.id == Notice.created_by)\
                .filter(Notice.audience.in_(['ALL', 'TEACHERS']))\
                .order_by(Notice.created_at.desc()).all()
    return render_template('teacher/notices.html', notices=notices)

@teacher_bp.route('/notice/new', methods=['GET', 'POST'])
@login_required
def new_notice():
    if current_user.role != 'TEACHER':
        return "Unauthorized", 403
        
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        message = request.form.get('message', '').strip()
        audience = request.form.get('audience', 'STUDENTS') # Default to students for teachers
        
        if not title or not message:
            flash('Title and message are required.', 'danger')
        else:
            from models import Notice
            notice = Notice(title=title, message=message, audience=audience, created_by=current_user.id)
            db.session.add(notice)
            db.session.commit()
            flash('Notice published successfully!', 'success')
            return redirect(url_for('teacher.notices'))
            
    return render_template('teacher/notice_form.html')
