-- Club Activity Manager schema
-- Import this file via phpMyAdmin or mysql client.
-- It creates all required tables, relationships, and indexes.

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    role ENUM('HOD','TEACHER','STUDENT') NOT NULL DEFAULT 'STUDENT',
    password_hash VARCHAR(255) NOT NULL,
    department VARCHAR(120) NULL,
    semester VARCHAR(20) NULL,
    status ENUM('ACTIVE','PENDING','SUSPENDED') NOT NULL DEFAULT 'ACTIVE',
    reset_token VARCHAR(64) NULL DEFAULT NULL,
    reset_expires DATETIME NULL DEFAULT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS activities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(180) NOT NULL,
    description TEXT,
    date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    location VARCHAR(180) NOT NULL,
    capacity INT NOT NULL DEFAULT 0,
    status ENUM('DRAFT','PUBLISHED','CLOSED') NOT NULL DEFAULT 'DRAFT',
    teacher_id INT NOT NULL,
    student_participated INT NULL,
    funds_utilized DECIMAL(10,2) NULL,
    feedback_url VARCHAR(512) NULL,
    poster_path VARCHAR(255) NULL,
    winner_photo_path VARCHAR(255) NULL,
    team_min INT NOT NULL DEFAULT 1,
    team_max INT NOT NULL DEFAULT 1,
    reg_deadline DATETIME NULL,
    club_category ENUM('TECH','NON_TECH','DANCE','KANNADA','SPORTS','CULTURAL','OTHER') NOT NULL DEFAULT 'OTHER',
    team_mode ENUM('SINGLE','TEAM','BOTH') NOT NULL DEFAULT 'BOTH',
    approval_status ENUM('PENDING','APPROVED','REJECTED') NOT NULL DEFAULT 'PENDING',
    approver_id INT NULL,
    approved_at DATETIME NULL,
    approval_reason TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_activities_users FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_activities_approver FOREIGN KEY (approver_id) REFERENCES users(id) ON DELETE SET NULL,
    KEY idx_activities_status (status),
    KEY idx_activities_status_approval (status, approval_status),
    KEY idx_activities_teacher (teacher_id),
    KEY idx_activities_category (club_category),
    KEY idx_activities_date (date),
    KEY idx_activities_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS registrations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    activity_id INT NOT NULL,
    status ENUM('registered','cancelled') NOT NULL DEFAULT 'registered',
    registered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    team_name VARCHAR(120) NULL,
    team_emails TEXT NULL,
    attended TINYINT(1) NULL,
    certificate_sent TINYINT(1) NOT NULL DEFAULT 0,
    CONSTRAINT fk_reg_user FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_reg_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    KEY idx_registrations_activity (activity_id),
    KEY idx_registrations_status (status),
    KEY idx_registrations_activity_status (activity_id, status),
    KEY idx_registrations_student_status (student_id, status),
    KEY idx_registrations_team (activity_id, team_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS activity_winners (
    id INT AUTO_INCREMENT PRIMARY KEY,
    activity_id INT NOT NULL,
    position ENUM('FIRST','SECOND','THIRD') NOT NULL,
    team_name VARCHAR(120) NULL,
    winner_name VARCHAR(160) NULL,
    image_path VARCHAR(255) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_winner_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    UNIQUE KEY uq_activity_position (activity_id, position)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS feedbacks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    activity_id INT NOT NULL,
    user_id INT NOT NULL,
    rating TINYINT NULL,
    comments TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_feedback_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_feedback_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uq_feedback_user_activity (activity_id, user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS notices (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(180) NOT NULL,
    message TEXT NOT NULL,
    created_by INT NOT NULL,
    audience ENUM('ALL','STUDENTS','TEACHERS') NOT NULL DEFAULT 'ALL',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notice_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE,
    KEY idx_notices_created (created_at),
    KEY idx_notices_audience (audience)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


