DROP DATABASE IF EXISTS travel_db;
CREATE DATABASE travel_db;
USE travel_db;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    fullname VARCHAR(255),
    avatar_url VARCHAR(255),
    about_me TEXT,
    phone VARCHAR(20),

    role ENUM('Traveler', 'Contributor', 'Moderator') NOT NULL DEFAULT 'Traveler',
    contribution_points INT NOT NULL DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    is_phone_visible BOOLEAN DEFAULT FALSE,
    is_email_visible BOOLEAN DEFAULT FALSE
);

CREATE TABLE locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    image_url VARCHAR(512) NULL,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    google_place_id VARCHAR(255) UNIQUE,
    estimated_cost DECIMAL(12, 2) DEFAULT 0,
    estimated_duration_hours DECIMAL(4, 2) DEFAULT 1,
    category ENUM('food', 'sightseeing', 'hotel', 'other') DEFAULT 'other',

    contributor_id INT,

    status ENUM('active', 'pending_approval', 'pending_community_verification', 'rejected') 
        NOT NULL DEFAULT 'pending_approval',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (contributor_id) REFERENCES users(id)
);

CREATE TABLE itineraries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,

    total_budget DECIMAL(12, 2),
    total_duration_hours DECIMAL(4, 2),

    is_public BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE itinerary_locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    itinerary_id INT NOT NULL,
    location_id INT NOT NULL,
    order_index INT NOT NULL,
    custom_cost DECIMAL(12, 2) NULL,
    custom_duration_hours DECIMAL(4, 2) NULL,
    custom_category VARCHAR(50) NULL,
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations(id),
    UNIQUE(itinerary_id, location_id)
);

CREATE TABLE saved_itineraries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    itinerary_id INT NOT NULL,

    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE,
    UNIQUE(user_id, itinerary_id)
);

CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    itinerary_id INT NOT NULL,
    content TEXT, -- Nội dung review (có thể để trống nếu chỉ chấm sao)
    rating INT NOT NULL DEFAULT 5 CHECK (rating >= 1 AND rating <= 5), -- Điểm số 1-5
    status ENUM('visible', 'hidden') DEFAULT 'visible',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE
);

CREATE TABLE groups (
    id INT AUTO_INCREMENT PRIMARY KEY,
    owner_id INT NOT NULL,

    group_name VARCHAR(255) NOT NULL,
    description TEXT,

    itinerary_id INT NULL,

    filter_min_age INT DEFAULT 18,
    filter_gender ENUM('any', 'male', 'female') DEFAULT 'any',
    filter_interests TEXT,
    filter_languages VARCHAR(100),

    status ENUM('waiting', 'started', 'closed', 'suspended') DEFAULT 'waiting',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE SET NULL,
    FOREIGN KEY (owner_id) REFERENCES users(id)
);

-- BẢNG REPORTS QUAN TRỌNG - ĐÃ CẬP NHẬT
CREATE TABLE reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reporter_id INT NOT NULL,
    report_type ENUM('location', 'group', 'user', 'review', 'itinerary') NOT NULL, -- Đổi 'comment' thành 'review'

    location_id INT NULL,
    group_id INT NULL,
    reported_user_id INT NULL,
    reported_review_id INT NULL, -- Đổi tên cột này
    itinerary_id INT NULL,

    reason TEXT NOT NULL,
    status ENUM('new', 'resolved', 'ignored') DEFAULT 'new',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (reporter_id) REFERENCES users(id),
    FOREIGN KEY (location_id) REFERENCES locations(id),
    FOREIGN KEY (group_id) REFERENCES groups(id),
    FOREIGN KEY (reported_user_id) REFERENCES users(id),
    FOREIGN KEY (reported_review_id) REFERENCES reviews(id) ON DELETE SET NULL,
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE
);

CREATE TABLE group_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL,
    user_id INT NOT NULL,

    role ENUM('owner', 'member') NOT NULL DEFAULT 'member',
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(group_id, user_id)
);

-- Dữ liệu mẫu
INSERT INTO users (username, email, password_hash, fullname, role)
VALUES 
('traveler_user', 'traveler@gmail.com', SHA2('123456', 256), 'Nguyễn Văn A', 'Traveler'),
('contributor_user', 'contributor@gmail.com', SHA2('123456', 256), 'Trần Thị B', 'Contributor'),
('moderator_user', 'moderator@gmail.com', SHA2('123456', 256), 'Lê Văn C', 'Moderator');

INSERT INTO locations (name, description, latitude, longitude, estimated_cost, estimated_duration_hours, category, contributor_id, status)
VALUES
('Dinh Độc Lập', 'Di tích lịch sử quan trọng tại TP. Hồ Chí Minh.', 10.7769, 106.6954, 65000, 1.5, 'sightseeing',
 (SELECT id FROM users WHERE username='contributor_user'), 'active'),
('Bún Đậu Mắm Tôm Hẻm', 'Quán bún đậu nhỏ nhưng rất đông khách.', 10.7725, 106.6980, 55000, 1.0, 'food',
 (SELECT id FROM users WHERE username='contributor_user'), 'active');

-- Tạo dữ liệu báo cáo mẫu để test
INSERT INTO itineraries (user_id, name, description, is_public) 
VALUES 
((SELECT id FROM users WHERE username='traveler_user'), 'Lộ trình test bị báo cáo', 'Mô tả lộ trình test', TRUE);

INSERT INTO reports (reporter_id, report_type, itinerary_id, reason, status) 
VALUES 
((SELECT id FROM users WHERE username='contributor_user'), 'itinerary', 
 (SELECT id FROM itineraries WHERE name='Lộ trình test bị báo cáo'), 
 'Nội dung không phù hợp', 'new');

INSERT INTO reports (reporter_id, report_type, group_id, reason, status) 
VALUES 
((SELECT id FROM users WHERE username='traveler_user'), 'group', 
 1, 'Nhóm có hành vi không phù hợp', 'new');

-- Bảng chat nhóm
CREATE TABLE group_messages (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    group_id    INT          NOT NULL,
    user_id     INT          NOT NULL,
    message     TEXT         NOT NULL,
    created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_group_time (group_id, created_at DESC),
    INDEX idx_after      (group_id, id),
    
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)  REFERENCES users(id)   ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE password_resets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    token VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,  -- SỬA: Đổi TIMESTAMP thành DATETIME
    INDEX idx_email (email),
    INDEX idx_token (token)
);