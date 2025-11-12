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
    window.location.href = "login.html"; //
}

// === BIẾN TOÀN CỤC ===
let token = null;
let currentItineraryId = null;

// === HÀM CHÍNH KHI TẢI TRANG ===
document.addEventListener("DOMContentLoaded", () => {
    
    // 1. Kiểm tra đăng nhập
    token = localStorage.getItem("access_token");
    const userInfoString = localStorage.getItem("user_info");

    if (!token || !userInfoString) {
        alert("Vui lòng đăng nhập để tiếp tục.");
        window.location.href = "login.html";
        return;
    }

   // --- ĐOẠN CODE MỚI (NÂNG CẤP AVATAR) ---
// --- (ĐÃ NÂNG CẤP) Xử lý Avatar và Menu Dropdown ---
    let user = null; 
    try {
        user = JSON.parse(userInfoString);
        
        // Logic Avatar (UC02)
        const avatarImg = document.getElementById("nav-avatar");
        if (avatarImg) {
            if (user.avatar_url) {
                avatarImg.src = user.avatar_url; // Dùng ảnh của user
            } else {
                avatarImg.src = "images/default-avatar.png"; // Dùng ảnh mặc định
            }
        }

    } catch (e) {
        handleAutoLogout();
        return;
    }
    
    // (MỚI) Gắn sự kiện Click cho Avatar
    const avatar = document.getElementById("nav-avatar");
    const dropdownMenu = document.getElementById("nav-dropdown-menu");
    
    if(avatar && dropdownMenu) {
        avatar.addEventListener("click", (event) => {
            event.stopPropagation(); // Ngăn click lan ra window
            dropdownMenu.classList.toggle("open"); // Hiển thị/ẩn menu
        });
    }

    // (MỚI) Gắn sự kiện Click-outside (click ra ngoài)
    window.addEventListener("click", () => {
        if (dropdownMenu && dropdownMenu.classList.contains("open")) {
            dropdownMenu.classList.remove("open"); // Đóng menu
        }
    });

    // (MỚI) Gắn sự kiện Đăng xuất (nút giờ nằm trong dropdown)
    const logoutBtn = document.getElementById("logout-btn");
    if (logoutBtn) {
        logoutBtn.addEventListener("click", () => {
            localStorage.removeItem("access_token");
            localStorage.removeItem("user_info");
            alert("Đăng xuất thành công!");
            window.location.href = "login.html"; //
        });
    }

    // 3. Lấy ID từ URL
    const urlParams = new URLSearchParams(window.location.search);
    currentItineraryId = urlParams.get('id');

    if (!currentItineraryId) {
        alert("Không tìm thấy ID lộ trình.");
        window.location.href = "index.html"; //
        return;
    }

    // 4. Tải dữ liệu chi tiết
    loadItineraryDetails(currentItineraryId);

    // 5. Gắn sự kiện cho nút Lưu và Comment
    document.getElementById("save-favorite-btn").addEventListener("click", handleSaveItinerary);
    document.getElementById("comment-form").addEventListener("submit", handlePostComment);
});

// === HÀM TẢI DỮ LIỆU ===
async function loadItineraryDetails(id) {
    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/itinerary-details/${id}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (res.ok) {
            const data = await res.json();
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
    document.getElementById("itinerary-author").textContent = `Tác giả: ${info.author_name}`;
    document.getElementById("itinerary-description").textContent = info.description || "Chưa có mô tả.";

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
        container.innerHTML += `
            <div class="location-item">
                <div class="location-item-order">${loc.order_index + 1}</div>
                <div>
                    <p class="location-name">${loc.name}</p>
                    <p class="location-category">
                        (${formatCategory(loc.category)}) - 
                        ${formatCurrency(loc.estimated_cost)} - 
                        ${loc.estimated_duration_hours} giờ
                    </p>
                </div>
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
        container.innerHTML += `
            <div class="comment">
                <p class="comment-author">${comment.author_name}</p>
                <p class="comment-date">${new Date(comment.created_at).toLocaleString('vi-VN')}</p>
                <p class="comment-body">${comment.content}</p>
            </div>
        `;
    });
}

// === HÀM XỬ LÝ SỰ KIỆN ===

// 1. Xử lý Lưu vào yêu thích (UC07 - Save)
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

// 2. Xử lý Đăng bình luận (UC07 - Comment)
async function handlePostComment(event) {
    event.preventDefault();
    const commentInput = document.getElementById("comment-content");
    const content = commentInput.value;
    const msgElement = document.getElementById("detail-msg");

    if (content.length < 3) {
        msgElement.textContent = "Bình luận phải có ít nhất 3 ký tự.";
        msgElement.style.color = "red";
        return;
    }

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/post-comment", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                itinerary_id: currentItineraryId,
                content: content
            })
        });

        if (res.ok) {
            msgElement.textContent = "Đăng bình luận thành công!";
            msgElement.style.color = "green";
            commentInput.value = ""; // Xóa form
            loadItineraryDetails(currentItineraryId); // Tải lại toàn bộ
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail);
        }
    } catch (error) {
        msgElement.textContent = `Lỗi: ${error.message}`;
        msgElement.style.color = "red";
    }
}