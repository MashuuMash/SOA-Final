// === HÀM HỖ TRỢ (Copy từ main.js) ===
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn. Vui lòng đăng nhập lại.");
    window.location.href = "login.html"; 
}

// === BIẾN TOÀN CỤC ===
let token = null;
let loggedInUser = null; // (MỚI)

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
    
    // 3. Tải dữ liệu Profile
    loadUserProfile();

    // 4. Gắn sự kiện cho form
    document.getElementById("profile-form").addEventListener("submit", handleUpdateProfile);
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


// 1. Tải thông tin chi tiết của user (UC02)
async function loadUserProfile() {
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/profile", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (res.ok) {
            const profile = await res.json();
            renderForm(profile);
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        document.getElementById("profile-msg").textContent = `Lỗi tải profile: ${error.message}`;
    }
}
function renderForm(profile) {
    document.getElementById("fullname").value = profile.fullname || "";
    document.getElementById("username").value = profile.username || "";
    document.getElementById("email").value = profile.email || "";
    document.getElementById("phone").value = profile.phone || ""; 
    document.getElementById("about_me").value = profile.about_me || "";
    document.getElementById("avatar_url").value = profile.avatar_url || "";
    document.getElementById("is_email_visible").checked = profile.is_email_visible;
    document.getElementById("is_phone_visible").checked = profile.is_phone_visible; 
}


// 2. Cập nhật Profile (UC02)
async function handleUpdateProfile(event) {
    event.preventDefault();
    const msgElement = document.getElementById("profile-msg");
    const updateButton = document.getElementById("update-profile-btn");
    
    updateButton.disabled = true;
    updateButton.textContent = "Đang cập nhật...";
    msgElement.textContent = "";

    const payload = {
        fullname: document.getElementById("fullname").value,
        email: document.getElementById("email").value,
        phone: document.getElementById("phone").value, 
        about_me: document.getElementById("about_me").value,
        avatar_url: document.getElementById("avatar_url").value,
        is_email_visible: document.getElementById("is_email_visible").checked,
        is_phone_visible: document.getElementById("is_phone_visible").checked 
    };

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/profile", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        
        const data = await res.json(); 

        if (res.ok) {
            msgElement.style.color = "green";
            msgElement.textContent = "Cập nhật hồ sơ thành công!";
            
            const updatedUser = data.user; 
            localStorage.setItem("user_info", JSON.stringify(updatedUser));
            
            updateNavAvatar(updatedUser.avatar_url); // (SỬA) Gọi hàm
            
            setTimeout(() => {
                window.location.href = "profile.html";
            }, 2000);

        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error(data.detail || "Lỗi không xác định");
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    } finally {
        updateButton.disabled = false;
        updateButton.textContent = "Cập nhật hồ sơ";
    }
}