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

CREATE TABLE comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    itinerary_id INT NOT NULL,
    content TEXT NOT NULL,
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

CREATE TABLE reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reporter_id INT NOT NULL,

    report_type ENUM('location', 'group', 'user', 'comment') NOT NULL,

    location_id INT NULL,
    group_id INT NULL,
    reported_user_id INT NULL,
    reported_comment_id INT NULL,

    reason TEXT NOT NULL,
    status ENUM('new', 'resolved', 'ignored') DEFAULT 'new',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (reporter_id) REFERENCES users(id),
    FOREIGN KEY (location_id) REFERENCES locations(id),
    FOREIGN KEY (group_id) REFERENCES groups(id),
    FOREIGN KEY (reported_user_id) REFERENCES users(id),
    FOREIGN KEY (reported_comment_id) REFERENCES comments(id) ON DELETE SET NULL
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

CREATE TABLE location_edit_suggestions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    location_id INT NOT NULL,
    suggester_id INT NOT NULL,

    name VARCHAR(255),
    description TEXT,
    address VARCHAR(255),
    category ENUM('food', 'sightseeing', 'hotel', 'other'),
    estimated_cost DECIMAL(12, 2),
    estimated_duration_hours DECIMAL(4, 2),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),

    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (location_id) REFERENCES locations(id) ON DELETE CASCADE,
    FOREIGN KEY (suggester_id) REFERENCES users(id) ON DELETE CASCADE
);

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
 (SELECT id FROM users WHERE username='contributor_user'), 'active'),
('Bảo tàng Chứng tích Chiến tranh', 'Nơi lưu giữ những hiện vật, hình ảnh về chiến tranh.', 
 10.7795, 106.6925, 40000, 2.0, 'sightseeing',
 (SELECT id FROM users WHERE username='contributor_user'), 'active');

DROP TABLE IF EXISTS user_contributions;
CREATE TABLE user_contributions (
    user_id INT PRIMARY KEY,
    points INT DEFAULT 0,
    level ENUM('New', 'Bronze', 'Silver', 'Gold') DEFAULT 'New',
    points_to_next_level INT DEFAULT 100,
    last_calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE contribution_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    giver_id INT NULL,
    action ENUM(
        'photo_upvoted',
        'itinerary_saved',
        'comment_helpful',
        'first_location',
        'reported_spam'
    ) NOT NULL,
    points INT NOT NULL,
    reason VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (giver_id) REFERENCES users(id)
);

DELIMITER $$

CREATE PROCEDURE sp_recalculate_contribution_points(IN target_user_id INT)
BEGIN
    DECLARE total_points INT;

    SELECT COALESCE(SUM(points), 0)
    INTO total_points
    FROM contribution_logs
    WHERE user_id = target_user_id;

    UPDATE user_contributions SET
        points = total_points,
        level = CASE
            WHEN total_points >= 1000 THEN 'Gold'
            WHEN total_points >= 500 THEN 'Silver'
            WHEN total_points >= 100 THEN 'Bronze'
            ELSE 'New'
        END,
        points_to_next_level = CASE
            WHEN total_points >= 1000 THEN 0
            WHEN total_points >= 500 THEN 1000 - total_points
            WHEN total_points >= 100 THEN 500 - total_points
            ELSE 100 - total_points
        END
    WHERE user_id = target_user_id;

    UPDATE users
    SET role = 'Contributor'
    WHERE id = target_user_id
      AND role = 'Traveler'
      AND total_points >= 100;
END $$

DELIMITER ;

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
