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
    filter_interests TEXT NULL,
    filter_languages VARCHAR(255) NULL,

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

    filter_min_age INT DEFAULT 18 CHECK (filter_min_age >= 16),
    filter_gender ENUM('any', 'male', 'female') DEFAULT 'any',
    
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
-- 10. Bảng REPORTS (Đã cập nhật thêm location_id và report_type 'location')
CREATE TABLE reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reporter_id INT NOT NULL,
    report_type ENUM('group', 'user', 'rating', 'itinerary', 'location') NOT NULL,
    group_id INT NULL,
    reported_user_id INT NULL,
    reported_rating_id INT NULL,
    itinerary_id INT NULL,
    location_id INT NULL,
    reason TEXT NOT NULL,
    status ENUM('new', 'resolved', 'ignored') DEFAULT 'new',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (reported_rating_id) REFERENCES ratings(id) ON DELETE SET NULL,
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (itinerary_id) REFERENCES itineraries(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations(id) ON DELETE CASCADE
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

USE travel_db;

-- ==================================================
-- 1. DỮ LIỆU MẪU CHO BẢNG USERS
-- ==================================================
-- Password mặc định cho tất cả là '123456' (đã hash SHA256)
INSERT INTO users (username, email, password_hash, fullname, role, avatar_url, about_me, phone, is_email_visible, is_phone_visible) VALUES 
('moderator_user', 'moderator@pockettrip.com', SHA2('123456', 256), 'Quản Trị viên', 'Moderator', 'https://i.pravatar.cc/150?img=1', 'Quản trị viên hệ thống.', '0909000001', TRUE, FALSE),
('contributor_hn', 'hanoi_expert@pockettrip.com', SHA2('123456', 256), 'Thổ Địa Hà Nội', 'Contributor', 'https://i.pravatar.cc/150?img=3', 'Yêu Hà Nội, thích phở và cà phê trứng.', '0909000002', TRUE, TRUE),
('contributor_sg', 'saigon_vibes@pockettrip.com', SHA2('123456', 256), 'Sài Gòn Vi Vu', 'Contributor', 'https://i.pravatar.cc/150?img=4', 'Chuyên review các quán ăn đường phố Sài Gòn.', '0909000003', TRUE, FALSE),
('traveler_an', 'an.nguyen@gmail.com', SHA2('123456', 256), 'Nguyễn Văn An', 'Traveler', 'https://i.pravatar.cc/150?img=8', 'Thích đi du lịch bụi.', '0912345678', FALSE, FALSE),
('traveler_inh', 'binh.le@yahoo.com', SHA2('123456', 256), 'Lê Thanh Bình', 'Traveler', 'https://i.pravatar.cc/150?img=9', 'Tìm bạn đồng hành đi Đà Lạt.', '0987654321', TRUE, TRUE),
('traveler_chi', 'chi.tran@outlook.com', SHA2('123456', 256), 'Trần Kim Chi', 'Traveler', 'https://i.pravatar.cc/150?img=5', 'Yêu biển và hải sản.', '0901234567', FALSE, TRUE),
('traveler_dung', 'dung.pham@gmail.com', SHA2('123456', 256), 'Phạm Tuấn Dũng', 'Traveler', 'https://i.pravatar.cc/150?img=11', 'Thích leo núi, trekking.', NULL, FALSE, FALSE),
('traveler_em', 'em.hoang@gmail.com', SHA2('123456', 256), 'Hoàng Thu Em', 'Traveler', 'https://i.pravatar.cc/150?img=2', 'Mê chụp ảnh check-in.', '0933445566', TRUE, FALSE),
('traveler_phat', 'phat.lam@gmail.com', SHA2('123456', 256), 'Lâm Tấn Phát', 'Traveler', 'https://i.pravatar.cc/150?img=12', 'Đang tìm kèo đi phượt xuyên Việt.', NULL, TRUE, TRUE),
('traveler_giang', 'giang.vu@gmail.com', SHA2('123456', 256), 'Vũ Hương Giang', 'Traveler', 'https://i.pravatar.cc/150?img=20', 'Thích du lịch nghỉ dưỡng.', '0998877665', FALSE, FALSE);

-- ==================================================
-- 2. DỮ LIỆU MẪU CHO BẢNG LOCATIONS
-- (Đã sửa: Bỏ cột contributor_id và status để khớp với CREATE TABLE)
-- ==================================================
INSERT INTO locations (name, description, latitude, longitude, estimated_cost, estimated_duration_hours, category, image_url) VALUES
-- Sài Gòn
('Dinh Độc Lập', 'Di tích lịch sử quan trọng, nơi lưu giữ nhiều hiện vật về cuộc chiến tranh Việt Nam.', 10.7769, 106.6954, 40000, 2.0, 'sightseeing', 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/42/Reunification_Palace%2C_Ho_Chi_Minh_City.jpg/800px-Reunification_Palace%2C_Ho_Chi_Minh_City.jpg'),
('Nhà thờ Đức Bà', 'Công trình kiến trúc Pháp cổ kính, biểu tượng của Sài Gòn.', 10.7798, 106.6990, 0, 0.5, 'sightseeing', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/Notre_Dame_Cathedral_Saigon.jpg/800px-Notre_Dame_Cathedral_Saigon.jpg'),
('Phố đi bộ Nguyễn Huệ', 'Khu phố sầm uất, nơi diễn ra nhiều hoạt động vui chơi giải trí về đêm.', 10.7736, 106.7033, 0, 1.5, 'sightseeing', 'https://vcdn-dulich.vnecdn.net/2020/04/22/pho-di-bo-nguyen-hue-vnexpress-1587528450.jpg'),
('Cơm tấm Ba Ghiền', 'Quán cơm tấm nổi tiếng với miếng sườn nướng khổng lồ.', 10.7915, 106.6768, 85000, 0.8, 'food', 'https://cdn.tgdd.vn/Files/2020/06/16/1263390/review-com-tam-ba-ghien-noi-tieng-sai-gon-co-ngon-nhu-loi-don-202006161051133397.jpg'),
('Bánh Mì Huỳnh Hoa', 'Tiệm bánh mì nổi tiếng nhất Sài Gòn, luôn đông khách xếp hàng.', 10.7718, 106.6933, 65000, 0.3, 'food', 'https://static.vinwonders.com/production/banh-mi-huynh-hoa-1.jpg'),

-- Hà Nội
('Hồ Hoàn Kiếm', 'Trái tim của thủ đô Hà Nội, gắn liền với truyền thuyết rùa thần.', 21.0285, 105.8542, 0, 1.0, 'sightseeing', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/7b/Thap_Rua.jpg/800px-Thap_Rua.jpg'),
('Phở Gia Truyền Bát Đàn', 'Quán phở bò nổi tiếng lâu đời, hương vị đậm đà chuẩn Bắc.', 21.0314, 105.8472, 50000, 0.6, 'food', 'https://cdn.tgdd.vn/2021/07/CookProduct/1-1200x676-30.jpg'),
('Lăng Chủ tịch Hồ Chí Minh', 'Nơi an nghỉ của vị lãnh tụ vĩ đại của dân tộc Việt Nam.', 21.0368, 105.8347, 0, 1.5, 'sightseeing', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/72/Ho_Chi_Minh_Mausoleum_-_Hanoi.jpg/800px-Ho_Chi_Minh_Mausoleum_-_Hanoi.jpg'),
('Bún Chả Hương Liên', 'Quán bún chả Obama từng ghé thăm.', 21.0185, 105.8545, 60000, 1.0, 'food', 'https://cdn.daynauan.info.vn/wp-content/uploads/2021/02/bun-cha-huong-lien.jpg'),

-- Đà Lạt
('Quảng trường Lâm Viên', 'Biểu tượng của Đà Lạt với nụ hoa Atiso và hoa Dã Quỳ khổng lồ.', 11.9404, 108.4372, 0, 1.0, 'sightseeing', 'https://cdn.vntrip.vn/cam-nang/wp-content/uploads/2017/08/quang-truong-lam-vien-da-lat-1.jpg'),
('Chợ Đêm Đà Lạt', 'Thiên đường ăn vặt với bánh tráng nướng, sữa đậu nành nóng.', 11.9426, 108.4362, 100000, 2.0, 'food', 'https://ik.imagekit.io/tvlk/blog/2022/10/cho-dem-da-lat-1.jpg'),
('Langbiang', 'Nóc nhà của Đà Lạt, địa điểm lý tưởng để ngắm toàn cảnh thành phố.', 11.9924, 108.4348, 50000, 3.0, 'sightseeing', 'https://tudidalat.com/wp-content/uploads/2019/07/langbiang.jpg'),

-- Đà Nẵng
('Cầu Rồng', 'Cây cầu độc đáo có khả năng phun lửa và phun nước vào cuối tuần.', 16.0611, 108.2237, 0, 0.5, 'sightseeing', 'https://danangfantasticity.com/wp-content/uploads/2016/08/cau-rong-da-nang-01.jpg'),
('Bà Nà Hills', 'Khu du lịch nổi tiếng với Cầu Vàng và làng Pháp.', 16.0016, 107.9964, 850000, 6.0, 'sightseeing', 'https://ik.imagekit.io/tvlk/blog/2022/11/ba-na-hills-1.jpg'),
('Mỳ Quảng Ếch Bếp Trang', 'Đặc sản Đà Nẵng với hương vị ếch đậm đà.', 16.0655, 108.2196, 55000, 1.0, 'food', 'https://cdn.toplist.vn/images/800px/my-quang-ech-bep-trang-332749.jpg');

-- ==================================================
-- 3. DỮ LIỆU MẪU CHO BẢNG ITINERARIES
-- ==================================================
INSERT INTO itineraries (user_id, name, description, total_budget, total_duration_hours, is_public) VALUES
(2, 'Hà Nội Phố Cổ 1 Ngày', 'Khám phá nét đẹp cổ kính và ẩm thực Hà Nội trong 1 ngày.', 200000, 5.0, TRUE),
(3, 'Foodtour Sài Gòn Siêu No', 'Lộ trình ăn sập Sài Gòn cho các tín đồ ẩm thực.', 300000, 4.0, TRUE),
(5, 'Đà Lạt Mộng Mơ Cuối Tuần', 'Check-in những điểm hot nhất Đà Lạt.', 500000, 8.0, TRUE),
(4, 'Dạo chơi Quận 1', 'Đi dạo quanh các điểm du lịch nổi tiếng ở trung tâm Sài Gòn.', 100000, 3.0, TRUE),
(6, 'Khám phá Đà Nẵng', 'Lịch trình tham quan Cầu Rồng và ăn đặc sản.', 200000, 4.0, FALSE), -- Riêng tư
(2, 'Hà Nội - Cafe và Sách', 'Một buổi sáng thư giãn tại Hà Nội.', 150000, 3.0, TRUE),
(3, 'Sài Gòn Nightlife', 'Trải nghiệm Sài Gòn về đêm.', 500000, 4.0, TRUE),
(7, 'Leo núi Langbiang', 'Hành trình chinh phục đỉnh Langbiang.', 100000, 4.0, TRUE),
(8, 'Sống ảo tại Đà Nẵng', 'Chụp ảnh cháy máy tại Bà Nà Hills.', 900000, 7.0, TRUE),
(5, 'Ăn vặt chợ đêm Đà Lạt', 'Thưởng thức bánh tráng nướng và sữa đậu nành.', 150000, 2.0, TRUE);

-- ==================================================
-- 4. DỮ LIỆU MẪU CHO BẢNG ITINERARY_LOCATIONS
-- ==================================================
-- Lộ trình 1: Hà Nội Phố Cổ (Phở Bát Đàn -> Lăng Bác -> Hồ Gươm)
INSERT INTO itinerary_locations (itinerary_id, location_id, order_index, custom_cost, custom_duration_hours, custom_category) VALUES
(1, 7, 1, 55000, 0.7, 'food'), -- Phở
(1, 8, 2, 0, 1.5, 'sightseeing'), -- Lăng Bác
(1, 6, 3, 20000, 1.5, 'sightseeing'); -- Hồ Gươm (cafe)

-- Lộ trình 2: Foodtour SG (Cơm tấm -> Bánh mì -> Phố đi bộ)
INSERT INTO itinerary_locations (itinerary_id, location_id, order_index, custom_cost, custom_duration_hours, custom_category) VALUES
(2, 4, 1, 90000, 1.0, 'food'), -- Cơm tấm
(2, 5, 2, 70000, 0.5, 'food'), -- Bánh mì
(2, 3, 3, 50000, 2.0, 'sightseeing'); -- Phố đi bộ (ăn vặt)

-- Lộ trình 3: Đà Lạt (Langbiang -> Quảng trường -> Chợ đêm)
INSERT INTO itinerary_locations (itinerary_id, location_id, order_index, custom_cost, custom_duration_hours, custom_category) VALUES
(3, 12, 1, 60000, 3.5, 'sightseeing'), -- Langbiang
(3, 10, 2, 0, 1.0, 'sightseeing'), -- Quảng trường
(3, 11, 3, 150000, 2.5, 'food'); -- Chợ đêm

-- Lộ trình 4: Dạo chơi Q1 (Dinh Độc Lập -> Nhà thờ Đức Bà)
INSERT INTO itinerary_locations (itinerary_id, location_id, order_index, custom_cost, custom_duration_hours, custom_category) VALUES
(4, 1, 1, 40000, 2.0, 'sightseeing'),
(4, 2, 2, 0, 0.5, 'sightseeing');

-- Lộ trình 8: Bà Nà (Mỳ Quảng -> Bà Nà Hills)
INSERT INTO itinerary_locations (itinerary_id, location_id, order_index, custom_cost, custom_duration_hours, custom_category) VALUES
(9, 15, 1, 60000, 1.0, 'food'),
(9, 14, 2, 850000, 6.0, 'sightseeing');

-- ==================================================
-- 5. DỮ LIỆU MẪU CHO BẢNG RATINGS (REVIEW)
-- ==================================================
INSERT INTO ratings (user_id, itinerary_id, rating_stars, review_text) VALUES
(4, 1, 5, 'Lộ trình rất hợp lý, phở ngon tuyệt vời!'),
(5, 1, 4, 'Hà Nội đẹp nhưng hơi đông đúc. Lăng Bác xếp hàng hơi lâu.'),
(6, 2, 5, 'Ăn no căng bụng luôn, bánh mì Huỳnh Hoa đúng là danh bất hư truyền.'),
(7, 2, 5, 'Tuyệt vời ông mặt trời.'),
(4, 3, 4, 'Đà Lạt mùa này đẹp lắm, nhưng Langbiang đi bộ hơi mệt.'),
(8, 3, 5, 'Chợ đêm đông vui, đồ ăn rẻ.'),
(9, 9, 5, 'Bà Nà Hills quá đẹp, đáng đồng tiền bát gạo.'),
(2, 4, 3, 'Lộ trình hơi ngắn, đi tí là hết chỗ chơi.');

-- ==================================================
-- 6. DỮ LIỆU MẪU CHO BẢNG GROUPS
-- ==================================================
INSERT INTO groups (owner_id, group_name, description, itinerary_id, filter_min_age, filter_gender, status) VALUES
(5, 'Tìm bạn đi Đà Lạt săn mây', 'Mình cần tìm 2 bạn nữ đi cùng cho vui, chụp hình có tâm.', 3, 20, 'female', 'waiting'),
(6, 'Phượt xe máy Sài Gòn - Vũng Tàu', 'Cuối tuần này anh em nào rảnh thì join nhé.', NULL, 18, 'any', 'waiting'),
(9, 'Hà Nội trà đá chém gió', 'Tụ tập cafe cuối tuần, không phân biệt tuổi tác.', 1, 18, 'any', 'started'),
(8, 'Bà Nà Hills check-in', 'Cần tìm bạn đi chung share tiền taxi lên Bà Nà.', 9, 22, 'any', 'waiting'),
(4, 'Nhóm đã đi về (Closed)', 'Nhóm cũ đi Vũng Tàu.', NULL, 18, 'any', 'closed');

-- ==================================================
-- 7. DỮ LIỆU MẪU CHO BẢNG GROUP_MEMBERS
-- ==================================================
INSERT INTO group_members (group_id, user_id, role) VALUES
-- Nhóm 1 (Đà Lạt): Chủ là user 5
(1, 5, 'owner'),
(1, 6, 'member'),
(1, 10, 'member'),

-- Nhóm 2 (Vũng Tàu): Chủ là user 6
(2, 6, 'owner'),
(2, 7, 'member'),

-- Nhóm 3 (Hà Nội): Chủ là user 9
(3, 9, 'owner'),
(3, 2, 'member'),
(3, 4, 'member'),

-- Nhóm 4 (Bà Nà): Chủ là user 8
(4, 8, 'owner');

-- ==================================================
-- 8. DỮ LIỆU MẪU CHO BẢNG GROUP_MESSAGES
-- ==================================================
INSERT INTO group_messages (group_id, user_id, message) VALUES
(1, 5, 'Chào mọi người, mình dự định đi vào thứ 6 tuần sau nhé.'),
(1, 6, 'Ok bạn ơi, mình rảnh hôm đó.'),
(1, 10, 'Mình cũng đi được, hẹn gặp ở bến xe nhé.'),
(2, 6, 'Anh em chuẩn bị xe cộ cẩn thận nha.'),
(2, 7, 'Đã đổ đầy bình xăng!'),
(3, 9, 'Cuối tuần này 8h ở bờ hồ nha anh em.'),
(3, 2, 'Ok chốt đơn.');

-- ==================================================
-- 9. DỮ LIỆU MẪU CHO BẢNG SAVED_ITINERARIES
-- ==================================================
INSERT INTO saved_itineraries (user_id, itinerary_id) VALUES
(4, 1), (4, 2),
(5, 3), (5, 9),
(6, 1), (6, 3);

-- ==================================================
-- 10. DỮ LIỆU MẪU CHO BẢNG REPORTS
-- (Đã sửa: reported_rating_id thay vì reported_review_id trong INSERT)
-- ==================================================
INSERT INTO reports (reporter_id, report_type, reported_rating_id, reason, status) 
VALUES 
(2, 'rating', 8, 'Review thiếu xây dựng, spam.', 'new');

INSERT INTO reports (reporter_id, report_type, group_id, reason, status) 
VALUES 
(4, 'group', 2, 'Nhóm này rủ rê đua xe trái phép.', 'new');

INSERT INTO reports (reporter_id, report_type, reported_user_id, reason, status) 
VALUES 
(5, 'user', 7, 'Người dùng này có hành vi quấy rối.', 'resolved');