// Tệp: SOA-Final/Frontend/itinerary_detail.js
// (PHIÊN BẢN ĐÃ FIX LỖI NULL VÀ CẬP NHẬT RATING)

// === HÀM HỖ TRỢ ===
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
let loggedInUser = null;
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
        loggedInUser = JSON.parse(userInfoString);
        updateNavAvatar(loggedInUser.avatar_url);
    } catch (e) {
        handleAutoLogout();
        return;
    }
    
    setupAvatarDropdown(loggedInUser.role);
    
    // Lấy ID từ URL
    const urlParams = new URLSearchParams(window.location.search);
    currentItineraryId = urlParams.get('id');

    if (!currentItineraryId) {
        alert("Không tìm thấy ID lộ trình.");
        window.location.href = "index.html"; 
        return;
    }

    // Tải dữ liệu chi tiết
    loadItineraryDetails(currentItineraryId);

    // Gắn sự kiện
    document.getElementById("save-favorite-btn").addEventListener("click", handleSaveItinerary);
    document.getElementById("review-form").addEventListener("submit", handlePostReview); // Form review
    document.getElementById("copy-itinerary-btn").addEventListener("click", handleCopyItinerary);
});

// === CÁC HÀM NAV ===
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
        <a href="profile.html" class="dropdown-item"><i class="fas fa-user"></i> Trang cá nhân</a>
    `;

    if (role === 'Contributor' || role === 'Moderator') {
        menuHtml += `<a href="add_destination.html" class="dropdown-item"><i class="fas fa-map-marker-alt"></i> Đóng góp Địa điểm</a>`;
    }

    menuHtml += `<button id="logout-btn" class="dropdown-item"><i class="fas fa-sign-out-alt"></i> Đăng xuất</button>`;
    dropdownMenu.innerHTML = menuHtml;
    
    const avatar = document.getElementById("nav-avatar");
    // Reset listener cũ bằng cloneNode
    const newAvatar = avatar.cloneNode(true);
    avatar.parentNode.replaceChild(newAvatar, avatar);

    newAvatar.addEventListener("click", (e) => {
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
            
            // Render các phần
            renderDetails(data.info);
            renderTimeline(data.locations);
            renderReviews(data.comments); // (SỬA) Gọi hàm renderReviews mới
            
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

// === CÁC HÀM RENDER ===

// 1. Render Thông tin chung & Rating trung bình
function renderDetails(info) {
    document.getElementById("itinerary-name").textContent = info.name;
    
    const authorUsername = info.author_username || "";
    const authorEl = document.getElementById("itinerary-author");
    
    authorEl.innerHTML = `
        Tác giả: 
        <a href="profile.html?username=${authorUsername}" class="profile-link">
            <strong>${info.author_name}</strong>
        </a>
    `;

    // (SỬA LỖI KHỞI TẠO) Khai báo ratingHtml trước khi dùng
    const ratingHtml = `
        <div class="rating-container" style="margin: 10px 0;">
            <span style="font-size: 1.5rem; font-weight:bold; color:#333;">${parseFloat(info.avg_rating).toFixed(1)}</span>
            ${generateStars(Math.round(info.avg_rating))}
            <span style="color:#666; font-size: 0.9rem;">(${info.review_count} đánh giá)</span>
        </div>
    `;

    // Xóa rating cũ nếu có để tránh trùng lặp
    if (authorEl.nextElementSibling && authorEl.nextElementSibling.classList.contains('rating-container')) {
        authorEl.nextElementSibling.remove();
    }
    authorEl.insertAdjacentHTML('afterend', ratingHtml);

    document.getElementById("itinerary-description").textContent = info.description || "Chưa có mô tả.";
    
    const saveBtn = document.getElementById("save-favorite-btn");
    if (info.is_saved_by_user) {
        saveBtn.textContent = "Đã lưu vào yêu thích";
        saveBtn.disabled = true;
        saveBtn.classList.add("saved");
    }
}

// 2. Render Timeline
function renderTimeline(locations) {
    const container = document.getElementById("timeline-locations");
    if (!locations || locations.length === 0) {
        container.innerHTML = "<h4>Lộ trình này chưa có địa điểm nào.</h4>";
        return;
    }
    
    container.innerHTML = "<h3>Timeline Lộ trình</h3>";
    locations.forEach(loc => {
        // Nút báo cáo địa điểm
        let reportButton = `
            <span class="comment-actions">
                <a href="#" class="comment-report-btn" 
                   onclick="event.preventDefault(); handleReportLocation(${loc.id});">
                   <i class="fas fa-flag"></i> Báo cáo địa điểm
                </a>
            </span>
        `;

        container.innerHTML += `
            <div class="location-item">
                <div class="location-item-order">${loc.order_index + 1}</div>
                <div style="flex: 1;"> 
                    <p class="location-name">${loc.name}</p>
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

// 3. Render Reviews (Thay thế renderComments cũ)
function renderReviews(reviews) {
    // (SỬA LỖI NULL) Dùng đúng ID trong HTML mới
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
        
        // Nút báo cáo review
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

// Hàm tạo sao (cho cả renderDetails và renderReviews)
function generateStars(rating) {
    let html = '<span class="stars-display" style="color: #ffc107; font-size: 0.9rem;">';
    for (let i = 1; i <= 5; i++) {
        if (i <= rating) {
            html += '<i class="fas fa-star"></i>';
        } else {
            html += '<i class="far fa-star" style="color: #ccc;"></i>';
        }
    }
    html += '</span>';
    return html;
}

// === CÁC HÀM XỬ LÝ SỰ KIỆN ===

async function handlePostReview(event) {
    event.preventDefault();
    
    const contentInput = document.getElementById("review-content");
    const content = contentInput.value.trim();
    const msgElement = document.getElementById("detail-msg");
    
    // Lấy giá trị sao
    const ratingInput = document.querySelector('input[name="rating"]:checked');
    
    if (!ratingInput) {
        alert("Vui lòng chọn số sao đánh giá!");
        return;
    }
    
    const rating = parseInt(ratingInput.value);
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
            
            contentInput.value = "";
            document.getElementById("star5").checked = true; 
            
            // Tải lại trang để thấy review mới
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

async function handleReportReview(reviewId) {
    const reason = prompt("Vui lòng nhập lý do báo cáo đánh giá này:");
    if (!reason || reason.length < 5) {
        alert("Lý do báo cáo phải có ít nhất 5 ký tự.");
        return;
    }

    try {
        const payload = {
            review_id: reviewId, // Backend mong đợi review_id
            reason: reason
        };

        // Gọi API báo cáo review (đã sửa trong backend)
        const res = await fetch("http://127.0.0.1:8000/bff/reports/review", { // URL endpoint mới nếu có, hoặc dùng chung
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            alert("Báo cáo đã được gửi. Cảm ơn bạn!");
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        alert(`Lỗi: ${error.message}`);
    }
}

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

function handleCopyItinerary() {
    if (!currentItineraryData) {
        alert("Lỗi: Dữ liệu chưa tải xong.");
        return;
    }
    
    const dataToCopy = {
        name: currentItineraryData.info.name + " (Bản sao)",
        description: currentItineraryData.info.description,
        locations: currentItineraryData.locations.map(loc => ({
            id: loc.id,
            name: loc.name,
            description: loc.description,
            image_url: loc.image_url,
            latitude: loc.latitude,
            longitude: loc.longitude,
            estimated_cost: loc.estimated_cost,
            estimated_duration_hours: loc.estimated_duration_hours,
            category: loc.category,
            custom_cost: loc.estimated_cost,
            custom_duration_hours: loc.estimated_duration_hours,
            custom_category: loc.category
        }))
    };
    
    sessionStorage.setItem("itineraryToCopy", JSON.stringify(dataToCopy));
    window.location.href = "create_itinerary.html";
}

// Báo cáo địa điểm
async function handleReportLocation(locationId) {
    const reason = prompt("Lý do báo cáo địa điểm này?");
    if (!reason || reason.length < 5) {
        alert("Lý do quá ngắn.");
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
            headers: {'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });
        if (res.ok) alert("Đã gửi báo cáo.");
        else throw new Error((await res.json()).detail);
    } catch (e) { alert(e.message); }
} 