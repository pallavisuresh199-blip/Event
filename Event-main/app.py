import os
from datetime import datetime
from flask import Flask, render_template, redirect, url_for
from dotenv import load_dotenv
from extensions import db, login_manager
from models import User

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['GOOGLE_CLIENT_ID'] = os.getenv('GOOGLE_CLIENT_ID')

    db.init_app(app)
    login_manager.init_app(app)

    # Google Identity Services (GSI) Verification
    from google.oauth2 import id_token
    from google.auth.transport import requests as google_requests
    from flask import request, jsonify, flash
    from flask_login import login_user

    @app.route("/auth/google-verify", methods=["POST"])
    def google_verify():
        token = request.form.get("credential")
        if not token:
            return jsonify({"success": False, "message": "No credential found"}), 400

        try:
            # Verify the ID token
            idinfo = id_token.verify_oauth2_token(
                token, 
                google_requests.Request(), 
                os.getenv("GOOGLE_CLIENT_ID")
            )

            email = idinfo["email"]
            name = idinfo["name"]

            user = User.query.filter_by(email=email).first()
            if not user:
                # Create a new student user
                user = User(
                    email=email,
                    name=name,
                    role='STUDENT',
                    status='ACTIVE'
                )
                db.session.add(user)
                db.session.commit()
            
            login_user(user)
            return jsonify({"success": True, "redirect": url_for('student.index')})

        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 400

    @app.template_filter('format_semester')
    def format_semester_filter(sem):
        if sem is None or sem == '' or sem == '-': return '-'
        n = int(sem)
        suffix = 'th'
        if n == 1: suffix = 'st'
        elif n == 2: suffix = 'nd'
        elif n == 3: suffix = 'rd'
        return f'{n}<sup>{suffix}</sup>'

    @app.template_filter('nl2br')
    def nl2br_filter(s):
        if not s: return ''
        from markupsafe import Markup
        return Markup(s.replace('\n', '<br>\n'))

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register Blueprints
    from blueprints.auth import auth_bp
    from blueprints.hod import hod_bp
    from blueprints.teacher import teacher_bp
    from blueprints.student import student_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(hod_bp, url_prefix='/hod')
    app.register_blueprint(teacher_bp, url_prefix='/teacher')
    app.register_blueprint(student_bp, url_prefix='/student')

    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
