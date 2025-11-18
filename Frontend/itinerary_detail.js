// === HÀM HỖ TRỢ (Copy từ main.js) ===
function formatCurrency(number) {
    if (typeof number !== 'number') number = 0;
    return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(number);
}
function formatCategory(category) {
    switch(category) {
        case 'food': return 'Ẩm thực';
        case 'sightseeing': return 'Tham quan';
        case 'hotel': return 'Nghỉ ngơi';
        default: return 'Khác';
    }
}
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn. Vui lòng đăng nhập lại.");
    window.location.href = "login.html"; 
}

// === BIẾN TOÀN CỤC ===
let token = null;
let loggedInUser = null; // (MỚI)
let currentItineraryId = null;
let currentItineraryData = null;

// === HÀM CHÍNH KHI TẢI TRANG ===
document.addEventListener("DOMContentLoaded", () => {
    
    token = localStorage.getItem("access_token");
    const userInfoString = localStorage.getItem("user_info");

    if (!token || !userInfoString) {
        alert("Vui lòng đăng nhập để tiếp tục.");
        window.location.href = "login.html";
        return;
    }

    try {
        loggedInUser = JSON.parse(userInfoString); // (SỬA)
        updateNavAvatar(loggedInUser.avatar_url); // (SỬA)
    } catch (e) {
        handleAutoLogout();
        return;
    }
    
    // (SỬA) Gọi hàm mới với 'role'
    setupAvatarDropdown(loggedInUser.role);
    
    // 3. Lấy ID từ URL
    const urlParams = new URLSearchParams(window.location.search);
    currentItineraryId = urlParams.get('id');

    if (!currentItineraryId) {
        alert("Không tìm thấy ID lộ trình.");
        window.location.href = "index.html"; 
        return;
    }

    // 4. Tải dữ liệu chi tiết
    loadItineraryDetails(currentItineraryId);

    // 5. Gắn sự kiện cho nút Lưu và Comment
    document.getElementById("save-favorite-btn").addEventListener("click", handleSaveItinerary);
    document.getElementById("review-form").addEventListener("submit", handlePostReview);
    document.getElementById("copy-itinerary-btn").addEventListener("click", handleCopyItinerary);
});

// === (MỚI) CHUẨN HÓA CÁC HÀM NAV ===
function updateNavAvatar(avatarUrl) {
    const avatarImg = document.getElementById("nav-avatar");
    if (avatarImg) {
        avatarImg.src = avatarUrl || "images/default-avatar.png";
    }
}

function setupAvatarDropdown(role) {
    const dropdownMenu = document.getElementById("nav-dropdown-menu");
    if (!dropdownMenu) return;

    let menuHtml = `
        <a href="profile.html" class="dropdown-item">
            <i class="fas fa-user"></i> Trang cá nhân
        </a>
    `;

    // LOGIC PHÂN QUYỀN (UC09)
    if (role === 'Contributor' || role === 'Moderator') {
        menuHtml += `
            <a href="add_destination.html" class="dropdown-item">
                <i class="fas fa-map-marker-alt"></i> Đóng góp Địa điểm
            </a>
        `;
    }

    menuHtml += `
        <button id="logout-btn" class="dropdown-item">
            <i class="fas fa-sign-out-alt"></i> Đăng xuất
        </button>
    `;
    dropdownMenu.innerHTML = menuHtml;
    
    // Gắn sự kiện (phải gắn lại sau khi innerHTML)
    const avatar = document.getElementById("nav-avatar");
    avatar.addEventListener("click", (e) => {
        e.stopPropagation();
        dropdownMenu.classList.toggle("open");
    });
    window.addEventListener("click", () => {
        if (dropdownMenu.classList.contains("open")) {
            dropdownMenu.classList.remove("open");
        }
    });
    document.getElementById("logout-btn").addEventListener("click", () => {
        localStorage.clear(); 
        alert("Đăng xuất thành công!");
        window.location.href = "login.html";
    });
}
// === KẾT THÚC HÀM NAV ===


// === HÀM TẢI DỮ LIỆU ===
async function loadItineraryDetails(id) {
    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/itinerary-details/${id}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (res.ok) {
            const data = await res.json();
            currentItineraryData = data;
            renderDetails(data.info);
            renderTimeline(data.locations);
            renderComments(data.comments);
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail || "Không thể tải chi tiết lộ trình.");
        }
    } catch (error) {
        document.querySelector(".detail-container").innerHTML = `<p class="error-msg">Lỗi: ${error.message}</p>`;
    }
}

// === HÀM "VẼ" RA GIAO DIỆN ===

function renderDetails(info) {
    document.getElementById("itinerary-name").textContent = info.name;
    
    // (SỬA) Cập nhật lại logic link
    const authorUsername = info.author_username || "";
    document.getElementById("itinerary-author").innerHTML = `
        Tác giả: 
        <a href="profile.html?username=${authorUsername}" class="profile-link">
            <strong>${info.author_name}</strong>
        </a>
    `;
    document.getElementById("itinerary-author").insertAdjacentHTML('afterend', ratingHtml);
    document.getElementById("itinerary-description").textContent = info.description || "Chưa có mô tả.";
    const ratingHtml = `
        <div style="margin: 10px 0;">
            <span style="font-size: 1.5rem; font-weight:bold; color:#333;">${parseFloat(info.avg_rating).toFixed(1)}</span>
            ${generateStars(Math.round(info.avg_rating))}
            <span style="color:#666; font-size: 0.9rem;">(${info.review_count} đánh giá)</span>
        </div>
    `;
    const saveBtn = document.getElementById("save-favorite-btn");
    if (info.is_saved_by_user) {
        saveBtn.textContent = "Đã lưu vào yêu thích";
        saveBtn.disabled = true;
        saveBtn.classList.add("saved");
    }
}

function renderTimeline(locations) {
    const container = document.getElementById("timeline-locations");
    if (!locations || locations.length === 0) {
        container.innerHTML = "<h4>Lộ trình này chưa có địa điểm nào.</h4>";
        return;
    }
    
    container.innerHTML = "<h3>Timeline Lộ trình</h3>";
    locations.forEach(loc => {
        
        // (MỚI) Thêm nút báo cáo địa điểm (UC11)
        let reportButton = `
            <span class="comment-actions">
                <a href="#" class="comment-report-btn" 
                   onclick="event.preventDefault(); handleReportLocation(${loc.id});">
                   Báo cáo địa điểm
                </a>
            </span>
        `;

        container.innerHTML += `
            <div class="location-item">
                <div class="location-item-order">${loc.order_index + 1}</div>
                <div style="flex: 1;"> <p class="location-name">${loc.name}</p>
                    <p class="location-category">
                        (${formatCategory(loc.category)}) - 
                        ${formatCurrency(loc.estimated_cost)} - 
                        ${loc.estimated_duration_hours} giờ
                    </p>
                </div>
                ${reportButton} 
            </div>
        `;
    });
}

function renderComments(comments) {
    const container = document.getElementById("comments-list");
    document.getElementById("comment-count").textContent = comments.length;
    
    if (!comments || comments.length === 0) {
        container.innerHTML = "<p>Chưa có bình luận nào.</p>";
        return;
    }

    container.innerHTML = "";
    comments.forEach(comment => {
        const authorUsername = comment.author_username || "";
        
        // (MỚI) Logic nút báo cáo
        let reportButton = '';
        if (loggedInUser.username !== authorUsername) {
            reportButton = `
                <span class="comment-actions">
                    <a href="#" class="comment-report-btn" 
                       onclick="event.preventDefault(); handleReportComment(${comment.id});">
                       Báo cáo
                    </a>
                </span>
            `;
        }

        container.innerHTML += `
            <div class="comment">
                ${reportButton} 
                <p class="comment-author">
                    <a href="profile.html?username=${authorUsername}" class="profile-link">
                        ${comment.author_name}
                    </a>
                </p>
                <p class="comment-date">${new Date(comment.created_at).toLocaleString('vi-VN')}</p>
                <p class="comment-body">${comment.content}</p>
            </div>
        `;
    });
}

// === HÀM XỬ LÝ SỰ KIỆN ===

async function handleSaveItinerary() {
    const saveBtn = document.getElementById("save-favorite-btn");
    saveBtn.disabled = true;
    
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/save-favorite", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ itinerary_id: currentItineraryId })
        });

        if (res.ok) {
            saveBtn.textContent = "Đã lưu thành công!";
            saveBtn.classList.add("saved");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail);
        }
    } catch (error) {
        alert(`Lỗi: ${error.message}`);
        saveBtn.disabled = false;
    }
}

async function handlePostReview(event) {
    event.preventDefault();
    
    const contentInput = document.getElementById("review-content");
    const content = contentInput.value.trim();
    const msgElement = document.getElementById("detail-msg");
    
    // Lấy giá trị sao đã chọn (radio button)
    const ratingInput = document.querySelector('input[name="rating"]:checked');
    
    // Validate
    if (!ratingInput) {
        alert("Vui lòng chọn số sao đánh giá!");
        return;
    }
    
    const rating = parseInt(ratingInput.value);
    
    // (Tùy chọn) Yêu cầu nội dung nếu đánh giá thấp
    if (rating <= 3 && content.length < 5) {
        msgElement.textContent = "Với đánh giá thấp, vui lòng cho biết lý do cụ thể hơn.";
        msgElement.style.color = "red";
        return;
    }

    const submitBtn = event.target.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.textContent = "Đang gửi...";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/post-review", {
            method: "POST",
            headers: { 
                'Authorization': `Bearer ${token}`, 
                'Content-Type': 'application/json' 
            },
            body: JSON.stringify({
                itinerary_id: parseInt(currentItineraryId),
                content: content,
                rating: rating
            })
        });

        if (res.ok) {
            msgElement.textContent = "Đánh giá thành công!";
            msgElement.style.color = "green";
            
            // Reset form
            contentInput.value = "";
            // Reset sao về 5
            document.getElementById("star5").checked = true; 
            
            // Tải lại chi tiết để cập nhật danh sách review và điểm trung bình
            loadItineraryDetails(currentItineraryId);
            
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail || "Lỗi khi gửi đánh giá.");
        }
    } catch (e) {
        msgElement.textContent = `Lỗi: ${e.message}`;
        msgElement.style.color = "red";
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Gửi Đánh giá";
    }
}
// (MỚI) HÀM XỬ LÝ BÁO CÁO BÌNH LUẬN (UC13)
async function handleReportComment(commentId) {
    const reason = prompt("Vui lòng nhập lý do báo cáo bình luận này:");
    if (!reason || reason.length < 5) {
        alert("Lý do báo cáo phải có ít nhất 5 ký tự.");
        return;
    }

    try {
        const payload = {
            comment_id: commentId,
            reason: reason
        };

        const res = await fetch("http://127.0.0.1:8000/bff/reports/comment", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            alert("Báo cáo của bạn đã được gửi. Cảm ơn bạn!");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        alert(`Lỗi: ${error.message}`);
    }
}

// (MỚI) HÀM XỬ LÝ BÁO CÁO ĐỊA ĐIỂM (UC11)
async function handleReportLocation(locationId) {
    const reason = prompt("Vui lòng nhập lý do báo cáo địa điểm này (ví dụ: đóng cửa, sai thông tin):");
    if (!reason || reason.length < 5) {
        alert("Lý do báo cáo phải có ít nhất 5 ký tự.");
        return;
    }

    try {
        const payload = {
            report_type: 'location',
            location_id: locationId,
            reason: reason
        };

        const res = await fetch("http://127.0.0.1:8000/bff/reports/create", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            alert("Báo cáo của bạn đã được gửi. Cảm ơn bạn!");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        alert(`Lỗi: ${error.message}`);
    }
}

// (MỚI) HÀM XỬ LÝ BÁO CÁO ĐỊA ĐIỂM (UC11)
async function handleReportLocation(locationId) {
    const reason = prompt("Vui lòng nhập lý do báo cáo địa điểm này (ví dụ: đóng cửa, sai thông tin):");
    if (!reason || reason.length < 5) {
        alert("Lý do báo cáo phải có ít nhất 5 ký tự.");
        return;
    }

    try {
        const payload = {
            report_type: 'location', // Đúng theo CSDL
            location_id: locationId,
            reason: reason,
            group_id: null, // Không liên quan đến nhóm
            reported_user_id: null // Không báo cáo user
        };

        // Dùng chung API báo cáo
        const res = await fetch("http://127.0.0.1:8000/bff/reports/create", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            alert("Báo cáo của bạn đã được gửi. Cảm ơn bạn!");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        alert(`Lỗi: ${error.message}`);
    }
}

function handleCopyItinerary() {
    if (!currentItineraryData) {
        alert("Lỗi: Dữ liệu lộ trình chưa tải xong. Vui lòng thử lại.");
        return;
    }
    
    // (MỚI) Chuẩn bị data để copy
    // Chúng ta chỉ copy những gì create_itinerary.js cần
    const dataToCopy = {
        name: currentItineraryData.info.name + " (Bản sao)",
        description: currentItineraryData.info.description,
        locations: currentItineraryData.locations.map(loc => ({
            // Lấy TẤT CẢ dữ liệu của địa điểm gốc
            id: loc.id,
            name: loc.name,
            description: loc.description,
            image_url: loc.image_url,
            latitude: loc.latitude,
            longitude: loc.longitude,
            estimated_cost: loc.estimated_cost,
            estimated_duration_hours: loc.estimated_duration_hours,
            category: loc.category
        }))
    };
    
    try {
        // (MỚI) Dùng sessionStorage để truyền data qua trang khác
        sessionStorage.setItem("itineraryToCopy", JSON.stringify(dataToCopy));
        alert("Đã sao chép! Đang chuyển bạn đến trang tùy chỉnh...");
        window.location.href = "create_itinerary.html";
    } catch (e) {
        // Có thể lỗi nếu CSDL quá lớn
        alert("Lỗi khi sao chép: " + e.message);
    }
}

function checkAndLoadCopiedItinerary() {
    const dataString = sessionStorage.getItem("itineraryToCopy");
    if (!dataString) return; // Không có gì để copy

    try {
        const data = JSON.parse(dataString);
        
        // 1. Điền thông tin
        document.getElementById("itinerary-name").value = data.name;
        document.getElementById("itinerary-description").value = data.description;
        
        // 2. Điền timeline (thêm các trường custom)
        timelineLocations = data.locations.map(loc => ({
            ...loc, // Lấy tất cả data gốc (id, name, desc, image, lat, lng, v.v.)
            // Khởi tạo trường custom bằng giá trị gốc
            custom_cost: loc.estimated_cost,
            custom_duration_hours: loc.estimated_duration_hours,
            custom_category: loc.category
        }));

        // 3. Vẽ lại
        renderTimeline();
        
        // 4. Xóa khỏi session
        sessionStorage.removeItem("itineraryToCopy");

    } catch (e) {
        console.error("Lỗi parse data copy:", e);
        sessionStorage.removeItem("itineraryToCopy");
    }
}
function handleCopyItinerary() {
    if (!currentItineraryData) {
        alert("Lỗi: Dữ liệu lộ trình chưa tải xong. Vui lòng thử lại.");
        return;
    }
    
    // (MỚI) Chuẩn bị data để copy
    // Chúng ta copy mọi thứ mà create_itinerary.js cần
    const dataToCopy = {
        name: currentItineraryData.info.name + " (Bản sao)",
        description: currentItineraryData.info.description,
        
        // Lấy locations và khởi tạo các trường 'custom'
        locations: currentItineraryData.locations.map(loc => ({
            // Lấy tất cả data gốc (id, name, desc, image, lat, lng, v.v.)
            id: loc.id,
            name: loc.name,
            description: loc.description,
            image_url: loc.image_url,
            latitude: loc.latitude,
            longitude: loc.longitude,
            estimated_cost: loc.estimated_cost,
            estimated_duration_hours: loc.estimated_duration_hours,
            category: loc.category,
            
            // Khởi tạo trường custom bằng giá trị gốc
            // (Quan trọng để logic "Sửa" ở trang create hoạt động)
            custom_cost: loc.estimated_cost,
            custom_duration_hours: loc.estimated_duration_hours,
            custom_category: loc.category
        }))
    };
    
    try {
        // (MỚI) Dùng sessionStorage để truyền data qua trang khác
        sessionStorage.setItem("itineraryToCopy", JSON.stringify(dataToCopy));
        
        // (SỬA) Xóa alert và đi thẳng
        window.location.href = "create_itinerary.html";
    } catch (e) {
        // Có thể lỗi nếu CSDL quá lớn
        alert("Lỗi khi sao chép: " + e.message);
    }
}

function generateStars(rating) {
    let html = '<span class="stars-display">';
    for (let i = 1; i <= 5; i++) {
        if (i <= rating) {
            html += '<i class="fas fa-star"></i>';
        } else {
            html += '<i class="far fa-star"></i>'; // Sao rỗng
        }
    }
    html += '</span>';
    return html;
}

function renderReviews(reviews) {
    const container = document.getElementById("reviews-list");
    const countElement = document.getElementById("review-count");
    
    if (countElement) countElement.textContent = reviews.length;
    
    if (!reviews || reviews.length === 0) {
        container.innerHTML = "<p style='color: #777; font-style: italic;'>Chưa có đánh giá nào. Hãy là người đầu tiên đánh giá!</p>";
        return;
    }

    container.innerHTML = "";
    reviews.forEach(rev => {
        const authorUsername = rev.author_username || "";
        
        // Logic nút báo cáo: Không hiện nếu là review của chính mình
        let reportButton = '';
        if (loggedInUser && loggedInUser.username !== authorUsername) {
            reportButton = `
                <span class="comment-actions" style="float: right; font-size: 0.8rem;">
                    <a href="#" class="comment-report-btn" 
                       style="color: #888; text-decoration: none;"
                       onclick="event.preventDefault(); handleReportReview(${rev.id});">
                       <i class="fas fa-flag"></i> Báo cáo
                    </a>
                </span>
            `;
        }

        container.innerHTML += `
            <div class="comment" style="border-bottom: 1px solid #eee; padding: 15px 0;">
                ${reportButton}
                <div class="comment-header" style="display: flex; align-items: center; margin-bottom: 5px;">
                    <img src="${rev.author_avatar || 'images/default-avatar.png'}" 
                         style="width: 32px; height: 32px; border-radius: 50%; margin-right: 10px; object-fit: cover;">
                    
                    <div>
                        <p class="comment-author" style="margin: 0; font-weight: bold; color: #0056b3;">
                            <a href="profile.html?username=${authorUsername}" class="profile-link" style="text-decoration: none; color: inherit;">
                                ${rev.author_name}
                            </a>
                        </p>
                        <div style="line-height: 1;">${generateStars(rev.rating)}</div>
                    </div>
                </div>
                
                <p class="comment-body" style="margin: 5px 0; color: #333;">${rev.content}</p>
                <p class="comment-date" style="margin: 0; font-size: 0.8rem; color: #999;">
                    ${new Date(rev.created_at).toLocaleString('vi-VN')}
                </p>
            </div>
        `;
    });
}