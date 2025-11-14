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
let viewedUsername = null;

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

    // (SỬA) Gọi hàm mới với 'role'
    setupAvatarDropdown(loggedInUser.role);

    // 3. Lấy username từ URL
    const urlParams = new URLSearchParams(window.location.search);
    viewedUsername = urlParams.get('username');

    if (!viewedUsername) {
        viewedUsername = loggedInUser.username;
        history.replaceState(null, '', `profile.html?username=${viewedUsername}`);
    }

    const isViewingSelf = (loggedInUser.username === viewedUsername);
    if (isViewingSelf) {
        document.getElementById("edit-profile-btn").style.display = "block";
    }

    // 5. Tải dữ liệu
    loadViewProfile(viewedUsername); 
    loadCreatedItineraries(viewedUsername, isViewingSelf);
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


// --- CÁC HÀM TẢI DỮ LIỆU (Giữ nguyên) ---

async function loadViewProfile(username) {
    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/user-profile/${username}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (res.ok) {
            const profile = await res.json();
            renderProfile(profile);
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        document.getElementById("profile-fullname").textContent = "Lỗi";
        document.getElementById("profile-about-me").textContent = `Lỗi tải hồ sơ: ${error.message}`;
    }
}

function renderProfile(profile) {
    document.getElementById("profile-fullname").textContent = profile.fullname;
    document.getElementById("profile-username").textContent = `(@${profile.username})`;
    
    if (profile.avatar_url) {
        document.getElementById("profile-avatar").style.backgroundImage = `url('${profile.avatar_url}')`;
    }
    
    if (profile.about_me) {
        document.getElementById("profile-about-me").textContent = profile.about_me;
    }

    const contactList = document.getElementById("contact-list");
    let contactHtml = "";
    
    if (profile.email) {
        contactHtml += `<li><i class="fas fa-envelope"></i> ${profile.email}</li>`;
    }
    if (profile.phone) {
        contactHtml += `<li><i class="fas fa-phone"></i> ${profile.phone}</li>`;
    }
    
    if (contactHtml === "") {
        contactList.innerHTML = `<li class="placeholder">Không có thông tin liên hệ công khai.</li>`;
    } else {
        contactList.innerHTML = contactHtml;
    }
}

async function loadCreatedItineraries(username, isViewingSelf) {
    const container = document.getElementById("created-itineraries-list");
    container.innerHTML = "<p>Đang tải...</p>";

    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/user-created-itineraries/${username}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const itineraries = await res.json();
            renderItineraryList(itineraries, container, isViewingSelf);
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
        
    } catch (error) {
        container.innerHTML = `<p class="error-msg">Lỗi tải lộ trình đã tạo: ${error.message}</p>`;
    }
}

// (SỬA) Đây là hàm renderItineraryList đã xóa logic nhóm
function renderItineraryList(itineraries, container, isViewingSelf) {
    if (itineraries.length === 0) {
        container.innerHTML = "<p>Người dùng này chưa tạo lộ trình nào.</p>";
        if (isViewingSelf) {
             container.innerHTML = "<p>Bạn chưa tạo lộ trình nào. Hãy qua trang 'Tạo lộ trình'!</p>";
        }
        return;
    }
    
    container.innerHTML = "";
    itineraries.forEach(itinerary => {
        let visibilityIcon = itinerary.is_public 
            ? '<i class="fas fa-globe-asia" title="Công khai"></i>' 
            : '<i class="fas fa-lock" title="Riêng tư"></i>';

        container.innerHTML += `
            <article class="itinerary-card">
                <h4>
                    <a href="itinerary_detail.html?id=${itinerary.id}" class="itinerary-link">
                        ${itinerary.name}
                    </a>
                </h4>
                <p>${itinerary.description || "Chưa có mô tả."}</p>
                <div class="card-footer">
                    <span>
                        ${visibilityIcon} 
                        ${itinerary.is_public ? 'Công khai' : 'Riêng tư'}
                    </span>
                </div>
            </article>
        `;
    });
}