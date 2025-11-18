DROP DATABASE IF EXISTS travel_db;
CREATE DATABASE travel_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE travel_db;

-- 1. Bảng USERS (Logic chuẩn)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    fullname VARCHAR(255),
    avatar_url VARCHAR(512),
    about_me TEXT,
    phone VARCHAR(20),

    role ENUM('Traveler', 'Contributor', 'Moderator') NOT NULL DEFAULT 'Traveler',
    contribution_points INT NOT NULL DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    is_phone_visible BOOLEAN DEFAULT FALSE,
    is_email_visible BOOLEAN DEFAULT FALSE
);

-- 2. Bảng LOCATIONS (Logic đơn giản từ SQL Server: không có người đóng góp, không duyệt)
CREATE TABLE locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    image_url VARCHAR(512),
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    google_place_id VARCHAR(255) UNIQUE,
    estimated_cost DECIMAL(12, 2) DEFAULT 0,
    estimated_duration_hours DECIMAL(4, 2) DEFAULT 1.00,
    
    category ENUM('food', 'sightseeing', 'hotel', 'other') NOT NULL DEFAULT 'other',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Bảng ITINERARIES
CREATE TABLE itineraries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    total_budget DECIMAL(12, 2),
    total_duration_hours DECIMAL(6, 2),

    is_public BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 4. Bảng ITINERARY_LOCATIONS (Bảng nối)
CREATE TABLE itinerary_locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    itinerary_id INT NOT NULL,
    location_id INT NOT NULL,
    order_index INT NOT NULL,
    custom_cost DECIMAL(12, 2),
    custom_duration_hours DECIMAL(4, 2),
    custom_category VARCHAR(50) NULL,
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations(id),
    
    -- Ràng buộc: 1 địa điểm chỉ xuất hiện 1 lần trong 1 lộ trình
    UNIQUE(itinerary_id, location_id),
    -- Ràng buộc: Thứ tự sắp xếp không được trùng nhau trong 1 lộ trình
    UNIQUE(itinerary_id, order_index)
);

-- 5. Bảng SAVED_ITINERARIES
CREATE TABLE saved_itineraries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    itinerary_id INT NOT NULL,
    saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE,

    UNIQUE(user_id, itinerary_id)
);

-- 6. Bảng RATINGS (Thay thế hoàn toàn cho Comments và Likes)
CREATE TABLE ratings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    itinerary_id INT NOT NULL,
    
    rating_stars TINYINT NOT NULL CHECK (rating_stars >= 1 AND rating_stars <= 5),
    review_text TEXT, -- Có thể để trống nếu chỉ muốn chấm sao

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE,

    -- Ràng buộc quan trọng: Mỗi người chỉ đánh giá 1 lần cho 1 lộ trình
    UNIQUE(user_id, itinerary_id)
);

-- 7. Bảng GROUPS (Logic đơn giản: không lọc sở thích/ngôn ngữ)
CREATE TABLE groups (
    id INT AUTO_INCREMENT PRIMARY KEY,
    owner_id INT NOT NULL,
    group_name VARCHAR(255) NOT NULL,
    description TEXT,
    itinerary_id INT NULL,

    filter_min_age INT DEFAULT 18 CHECK (filter_min_age >= 16),
    filter_gender ENUM('any', 'male', 'female') DEFAULT 'any',

    status ENUM('waiting', 'started', 'closed', 'suspended') DEFAULT 'waiting',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE SET NULL
);

-- 8. Bảng GROUP_MEMBERS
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

-- 9. Bảng GROUP_MESSAGES
CREATE TABLE group_messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_group_time (group_id, created_at DESC)
);

-- 10. Bảng REPORTS (Báo cáo user, group, itinerary và RATING)
CREATE TABLE reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reporter_id INT NOT NULL,
    report_type ENUM('group', 'user', 'rating', 'itinerary') NOT NULL,

    group_id INT NULL,
    reported_user_id INT NULL,
    reported_rating_id INT NULL,
    itinerary_id INT NULL,

    reason TEXT NOT NULL,
    status ENUM('new', 'resolved', 'ignored') DEFAULT 'new',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (reported_rating_id) REFERENCES ratings(id) ON DELETE SET NULL,
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE
);

-- 11. Bảng PASSWORD_RESETS (Đã thêm theo yêu cầu)
CREATE TABLE password_resets (
    email VARCHAR(255) NOT NULL,
    token VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_email (email)
);

CREATE TABLE review_images (
    id INT AUTO_INCREMENT PRIMARY KEY,
    rating_id INT NOT NULL, -- Liên kết với bảng ratings
    image_url VARCHAR(512) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (rating_id) REFERENCES ratings(id) ON DELETE CASCADE
);

-- Dữ liệu mẫu (INSERT) để test Rating
INSERT INTO users (username, email, password_hash, fullname, role) VALUES 
('user1', 'user1@gmail.com', 'hash123', 'User One', 'Traveler'),
('user2', 'user2@gmail.com', 'hash123', 'User Two', 'Traveler');

INSERT INTO itineraries (user_id, name, description, is_public) VALUES 
(1, 'Hà Nội Tour', 'Đi chơi mùa thu', TRUE);

-- Test Rating: User 2 đánh giá User 1
INSERT INTO ratings (user_id, itinerary_id, rating_stars, review_text) VALUES 
(2, 1, 5, 'Lộ trình rất tuyệt vời!');