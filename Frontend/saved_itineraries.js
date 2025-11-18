// Tệp: SOA-Final/Frontend/saved_itineraries.js
// (NỘI DUNG THAY THẾ HOÀN TOÀN)

// === HÀM HỖ TRỢ ===
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn. Vui lòng đăng nhập lại.");
    window.location.href = "login.html";
}

// === BIẾN TOÀN CỤC ===
let token = null;
let loggedInUser = null; 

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

    // (SỬA) Gọi 2 hàm
    loadMyCreatedItineraries();
    loadAllSavedItineraries();
});

// === (GIỮ NGUYÊN) CHUẨN HÓA CÁC HÀM NAV ===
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
    avatar.addEventListener("click", (e) => { e.stopPropagation(); dropdownMenu.classList.toggle("open"); });
    window.addEventListener("click", () => { if (dropdownMenu.classList.contains("open")) dropdownMenu.classList.remove("open"); });
    document.getElementById("logout-btn").addEventListener("click", () => {
        localStorage.clear(); 
        alert("Đăng xuất thành công!");
        window.location.href = "login.html";
    });
}
// === KẾT THÚC HÀM NAV ===

// --- (MỚI) HÀM TẢI LỘ TRÌNH CỦA TÔI ---
async function loadMyCreatedItineraries() {
    const container = document.getElementById("my-itineraries-list");
    container.innerHTML = "<p>Đang tải...</p>";
    
    try {
        // API này đã tồn tại trong gateway.py
        const res = await fetch(`http://127.0.0.1:8000/bff/user-created-itineraries/${loggedInUser.username}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const itineraries = await res.json();
            renderItineraryList(itineraries, container, "Bạn chưa tạo lộ trình nào.");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        container.innerHTML = `<p class="error-msg">Lỗi tải lộ trình của bạn: ${error.message}</p>`;
    }
}

// --- (SỬA) HÀM TẢI LỘ TRÌNH ĐÃ LƯU ---
async function loadAllSavedItineraries() {
    const container = document.getElementById("saved-list-container");
    container.innerHTML = "<p>Đang tải...</p>";
    
    try {
        // API này đã tồn tại
        const res = await fetch("http://127.0.0.1:8000/bff/get-saved-itineraries", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const itineraries = await res.json();
            renderItineraryList(itineraries, container, "Bạn chưa lưu lộ trình nào.");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        container.innerHTML = `<p class="error-msg">Lỗi tải lộ trình đã lưu: ${error.message}</p>`;
    }
}

// (SỬA) TÁCH HÀM RENDER CHUNG
function renderItineraryList(itineraries, container, emptyMessage) {
     if (itineraries.length === 0) {
        container.innerHTML = `<p>${emptyMessage}</p>`;
        return;
    }
    
    container.innerHTML = "";
    itineraries.forEach(itinerary => {
        const authorUsername = itinerary.author_username || "";
        const authorName = itinerary.author_name || null;
        
        // (MỚI) Hiển thị icon public/private cho lộ trình của tôi
        let statusIcon = '';
        if (authorName === null) { // Đây là lộ trình của tôi
            statusIcon = itinerary.is_public 
                ? '<i class="fas fa-globe-asia" title="Công khai"></i>' 
                : '<i class="fas fa-lock" title="Riêng tư"></i>';
        }

        container.innerHTML += `
            <article class="itinerary-card">
                <h4>
                    <a href="itinerary_detail.html?id=${itinerary.id}" class="itinerary-link">
                        ${statusIcon} ${itinerary.name}
                    </a>
                </h4>
                <p>${itinerary.description || "Chưa có mô tả."}</p>
                
                ${authorName ? // Chỉ hiển thị tác giả cho lộ trình đã lưu
                `
                <div class="card-footer">
                    <span>
                        <i class="fas fa-user"></i> 
                        Tác giả: 
                        <a href="profile.html?username=${authorUsername}" class="profile-link">
                            <strong>${authorName}</strong>
                        </a>
                    </span>
                </div>
                ` : ''}
            </article>
        `;
    });
}