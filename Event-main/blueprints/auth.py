from datetime import datetime, timedelta
import secrets
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect_to_dashboard()

    if request.method == 'POST':
        identifier = request.form.get('login_id')
        password = request.form.get('password')
        role = request.form.get('role')

        user = User.query.filter((User.email == identifier) | (User.usn == identifier)).first()

        if user and user.check_password(password):
            # Login user regardless of role selected in dropdown
            login_user(user)
            return redirect_to_dashboard()
        else:
            flash('Invalid credentials.', 'danger')
            
    return render_template('auth/login.html')

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect_to_dashboard()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        role = request.form.get('role', '').strip()
        usn = request.form.get('usn', '').strip() if request.form.get('usn') else None
        department = request.form.get('department', '').strip() if request.form.get('department') else None
        semester = request.form.get('semester', '').strip() if request.form.get('semester') else None
        security_question = request.form.get('security_question', '').strip()
        security_answer = request.form.get('security_answer', '').strip()

        # Validation
        if not name or not email or not password or not role:
            flash('Please fill in all required fields.', 'danger')
            return render_template('auth/signup.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('auth/signup.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/signup.html')
        
        if not security_question or not security_answer:
            flash('Please select a security question and provide an answer.', 'danger')
            return render_template('auth/signup.html')

        # Check for existing user
        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please use a different email or login.', 'danger')
            return render_template('auth/signup.html')
        
        if usn and User.query.filter_by(usn=usn).first():
            flash('USN already registered. Please use a different USN or login.', 'danger')
            return render_template('auth/signup.html')
        
        try:
            user = User(
                name=name, 
                email=email, 
                role=role, 
                usn=usn, 
                department=department, 
                semester=semester,
                security_question=security_question,
                security_answer=security_answer.lower() # Standardize answers
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            print(f"Registration error: {str(e)}")
            flash('An error occurred during registration. Please try again.', 'danger')
            return render_template('auth/signup.html')

    return render_template('auth/signup.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Successfully logged out.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    step = request.args.get('step', '1')
    user_id = request.args.get('u') # User ID for step 2
    
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        answer = request.form.get('answer', '').strip().lower()
        
        if step == '1':
            user = User.query.filter((User.email == identifier) | (User.usn == identifier)).first()
            if user:
                if user.security_question:
                    return redirect(url_for('auth.forgot_password', step='2', u=user.id))
                else:
                    # User exists but no security question - generate token directly
                    token = secrets.token_hex(32)
                    user.reset_token = token
                    user.reset_expires = datetime.utcnow() + timedelta(hours=1)
                    db.session.commit()
                    
                    # For debugging/testing
                    reset_url = url_for('auth.reset_password', token=token, _external=True)
                    print(f"\nRESET LINK GENERATED (No Security Question): {reset_url}\n")
                    
                    flash('Password reset link generated. Check console for link (in production, this would be emailed).', 'info')
                    return redirect(url_for('auth.reset_password', token=token))
            else:
                flash('User not found. Please check your email or USN.', 'danger')
                return redirect(url_for('auth.forgot_password'))
                
        elif step == '2' and user_id:
            user = User.query.get(user_id)
            if user and user.security_answer == answer:
                # Generate token and redirect to reset
                token = secrets.token_hex(32)
                user.reset_token = token
                user.reset_expires = datetime.utcnow() + timedelta(hours=1)
                db.session.commit()
                
                # For debugging/testing
                reset_url = url_for('auth.reset_password', token=token, _external=True)
                print(f"\nRESET LINK GENERATED FROM SECURITY QUESTION: {reset_url}\n")
                
                return redirect(url_for('auth.reset_password', token=token))
            else:
                flash('Incorrect answer. Please try again.', 'danger')
                return redirect(url_for('auth.forgot_password', step='2', u=user_id))
        
    # GET request
    user = None
    if step == '2' and user_id:
        user = User.query.get(user_id)
        if not user or not user.security_question:
            return redirect(url_for('auth.forgot_password'))

    return render_template('auth/forgot_password.html', step=step, user=user)

@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    # Check for valid token
    user = User.query.filter_by(reset_token=token).filter(User.reset_expires > datetime.utcnow()).first()
    
    if not user:
        flash('Invalid or expired reset token.', 'danger')
        return redirect(url_for('auth.forgot_password'))
        
    if request.method == 'POST':
        password = request.form.get('password')
        confirm = request.form.get('confirm_password')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
        elif password != confirm:
            flash('Passwords do not match.', 'danger')
        else:
            user.set_password(password)
            user.reset_token = None
            user.reset_expires = None
            db.session.commit()
            flash('Your password has been reset successfully!', 'success')
            return redirect(url_for('auth.login'))
            
    return render_template('auth/reset_password.html', user=user, token=token)

def redirect_to_dashboard():
    if current_user.role == 'HOD':
        return redirect(url_for('hod.index'))
    elif current_user.role == 'TEACHER':
        return redirect(url_for('teacher.index'))
    else:
        return redirect(url_for('student.index'))
