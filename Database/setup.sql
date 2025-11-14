DROP DATABASE IF EXISTS travel_db;
CREATE DATABASE travel_db;
USE travel_db;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL, -- Sẽ dùng HASH thay vì lưu text
    fullname VARCHAR(255),
    avatar_url VARCHAR(255),
    about_me TEXT,
    phone VARCHAR(20),
    -- Phân quyền cho 3 tác nhân
    role ENUM('Traveler', 'Contributor', 'Moderator') NOT NULL DEFAULT 'Traveler',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Các trường cho phép ẩn/hiện
    is_phone_visible BOOLEAN DEFAULT FALSE,
    is_email_visible BOOLEAN DEFAULT FALSE
);

CREATE TABLE locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    
    -- ID từ Google (nếu có), để đồng bộ dữ liệu
    google_place_id VARCHAR(255) UNIQUE,
    
    -- Dữ liệu do cộng đồng đóng góp (giải quyết mâu thuẫn thiếu dữ liệu)
    estimated_cost DECIMAL(12, 2) DEFAULT 0, -- Chi phí dự kiến
    estimated_duration_hours DECIMAL(4, 2) DEFAULT 1, -- Thời lượng tham quan (ví dụ: 1.5 giờ)
    category ENUM('food', 'sightseeing', 'hotel', 'other') DEFAULT 'other',

    -- ID người đóng góp
    contributor_id INT, 
    
    -- Trạng thái nghiệp vụ (rất quan trọng)
    -- 'active': Đã duyệt
    -- 'pending_approval': Chờ Moderator duyệt
    -- 'pending_community_verification': Chờ cộng đồng xác thực (cho quán vỉa hè)
    -- 'rejected': Đã từ chối
    status ENUM('active', 'pending_approval', 'pending_community_verification', 'rejected') NOT NULL DEFAULT 'pending_approval',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (contributor_id) REFERENCES users(id)
);

CREATE TABLE itineraries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL, -- Người tạo lộ trình
    name VARCHAR(255) NOT NULL,
    description TEXT,
    
    -- Ngân sách và thời gian gốc của lộ trình này
    total_budget DECIMAL(12, 2),
    total_duration_hours DECIMAL(4, 2),
    
    is_public BOOLEAN DEFAULT FALSE, -- Để chia sẻ (UC06)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Bảng trung gian để lưu các địa điểm trong 1 lộ trình (và thứ tự của chúng)
CREATE TABLE itinerary_locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    itinerary_id INT NOT NULL,
    location_id INT NOT NULL,
    order_index INT NOT NULL, -- Để sắp xếp thứ tự (UC05)
    
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations(id),
    UNIQUE(itinerary_id, location_id)
);

-- Bảng lưu các lộ trình yêu thích của người dùng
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
    
    -- Trạng thái để Moderator kiểm duyệt (UC13)
    status ENUM('visible', 'hidden') DEFAULT 'visible', 
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE
);

-- Bảng này đại diện cho 1 "Nhóm" tìm bạn đồng hành
CREATE TABLE groups (
    id INT AUTO_INCREMENT PRIMARY KEY,
    owner_id INT NOT NULL, -- Người lập nhóm
    
    -- (MỚI) Thông tin riêng của nhóm
    group_name VARCHAR(255) NOT NULL,
    description TEXT,
    
    -- (MỚI) Lộ trình có thể có hoặc không
    itinerary_id INT NULL, 
    
    -- Bộ lọc (UC08)
    filter_min_age INT DEFAULT 18,
    filter_gender ENUM('any', 'male', 'female') DEFAULT 'any',
    filter_interests TEXT, 
    filter_languages VARCHAR(100), 
    
    -- (MỚI) Cập nhật Status
    -- waiting: Đang chờ (Màu xanh lá)
    -- started: Đã bắt đầu (Màu vàng)
    -- closed: Chủ nhóm đã đóng
    -- suspended: Bị admin khóa
    status ENUM('waiting', 'started', 'closed', 'suspended') DEFAULT 'waiting',
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE SET NULL,
    FOREIGN KEY (owner_id) REFERENCES users(id)
);

-- Bảng báo cáo vi phạm (cho địa điểm và cho nhóm)
CREATE TABLE reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reporter_id INT NOT NULL,
    
    -- Loại báo cáo
    report_type ENUM('location', 'group', 'user_in_group') NOT NULL,
    
    -- ID của đối tượng bị báo cáo
    location_id INT NULL, -- (UC11)
    group_id INT NULL,    -- (UC14)
    reported_user_id INT NULL, -- (UC14)
    
    reason TEXT NOT NULL,
    -- Trạng thái để Moderator xử lý
    status ENUM('new', 'resolved', 'ignored') DEFAULT 'new', 
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (reporter_id) REFERENCES users(id),
    FOREIGN KEY (location_id) REFERENCES locations(id),
    FOREIGN KEY (group_id) REFERENCES groups(id),
    FOREIGN KEY (reported_user_id) REFERENCES users(id)
);

-- THÊM BẢNG NÀY VÀO CUỐI FILE setup.sql
CREATE TABLE group_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL,
    user_id INT NOT NULL,
    
    -- Vai trò trong nhóm
    role ENUM('owner', 'member') NOT NULL DEFAULT 'member',
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(group_id, user_id) -- Mỗi người chỉ tham gia 1 lần
);
/* --- Dán vào cuối file SOA-Final/Database/setup.sql --- */

-- Mật khẩu cho tất cả tài khoản mẫu là: 123456
-- Hàm SHA2(..., 256) dùng để băm mật khẩu

-- 1. Tài khoản Traveler (Người dùng thường)
INSERT INTO users (username, email, password_hash, fullname, role)
VALUES (
    'traveler_user', 
    'traveler@gmail.com', 
    SHA2('123456', 256), 
    'Nguyễn Văn A', 
    'Traveler'
);

-- 2. Tài khoản Contributor (Người đóng góp)
INSERT INTO users (username, email, password_hash, fullname, role)
VALUES (
    'contributor_user', 
    'contributor@gmail.com', 
    SHA2('123456', 256), 
    'Trần Thị B', 
    'Contributor'
);

-- 3. Tài khoản Moderator (Quản trị viên)
INSERT INTO users (username, email, password_hash, fullname, role)
VALUES (
    'moderator_user', 
    'moderator@gmail.com', 
    SHA2('123456', 256), 
    'Lê Văn C', 
    'Moderator'
);

-- Thêm một vài địa điểm mẫu (đã được duyệt) để trang chính có nội dung
INSERT INTO locations (name, description, latitude, longitude, estimated_cost, estimated_duration_hours, category, contributor_id, status)
VALUES
(
    'Dinh Độc Lập', 
    'Di tích lịch sử quan trọng tại TP. Hồ Chí Minh.', 
    10.7769, 
    106.6954, 
    65000,
    1.5,
    'sightseeing',
    (SELECT id FROM users WHERE username = 'contributor_user'),
    'active'
),
(
    'Bún Đậu Mắm Tôm Hẻm', 
    'Quán bún đậu nhỏ nhưng rất đông khách.', 
    10.7725, 
    106.6980, 
    55000,
    1.0,
    'food',
    (SELECT id FROM users WHERE username = 'contributor_user'),
    'active'
),
(
    'Bảo tàng Chứng tích Chiến tranh', 
    'Nơi lưu giữ những hiện vật, hình ảnh về chiến tranh.', 
    10.7795, 
    106.6925, 
    40000,
    2.0,
    'sightseeing',
    (SELECT id FROM users WHERE username = 'contributor_user'),
    'active'
);