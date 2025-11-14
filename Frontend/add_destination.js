// === HÀM HỖ TRỢ ===
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn.");
    window.location.href = "login.html";
}

let token = null;
let loggedInUser = null;

document.addEventListener("DOMContentLoaded", () => {
    token = localStorage.getItem("access_token");
    const userInfoString = localStorage.getItem("user_info");

    if (!token || !userInfoString) {
        window.location.href = "login.html";
        return;
    }
    
    try {
        loggedInUser = JSON.parse(userInfoString);
        updateNavAvatar(loggedInUser.avatar_url);
    } catch (e) { handleAutoLogout(); return; }
    
    // (MỚI) Setup dropdown với logic phân quyền
    setupAvatarDropdown(loggedInUser.role);

    // Kiểm tra quyền truy cập trang
    if (loggedInUser.role !== 'Contributor' && loggedInUser.role !== 'Moderator') {
        document.querySelector(".main-container").innerHTML = 
            "<h2>Lỗi truy cập</h2><p>Bạn không có quyền Contributor để xem trang này.</p>";
        return;
    }

    // Gắn sự kiện cho form
    document.getElementById("add-destination-form").addEventListener("submit", handleSubmit);
});

// (MỚI) Cập nhật hàm setup dropdown
function setupAvatarDropdown(role) {
    const dropdownMenu = document.getElementById("nav-dropdown-menu");
    if (!dropdownMenu) return;

    let menuHtml = `
        <a href="profile.html" class="dropdown-item">
            <i class="fas fa-user"></i> Trang cá nhân
        </a>
    `;

    // CHỈ HIỂN THỊ NẾU LÀ CONTRIBUTOR HOẶC MODERATOR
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
        window.location.href = "login.html";
    });
}

function updateNavAvatar(avatarUrl) {
    const avatarImg = document.getElementById("nav-avatar");
    if (avatarImg) {
        avatarImg.src = avatarUrl || "images/default-avatar.png";
    }
}

// (MỚI) HÀM XỬ LÝ SUBMIT CHÍNH
async function handleSubmit(event) {
    event.preventDefault();
    const msgElement = document.getElementById("form-msg");
    const submitButton = document.getElementById("submit-btn");

    msgElement.textContent = "Đang xử lý...";
    submitButton.disabled = true;

    const address = document.getElementById("address").value;
    
    try {
        // --- Bước 1: Geocode địa chỉ để lấy Lat/Lng ---
        msgElement.textContent = "Đang xác thực địa chỉ...";
        const location = await geocodeAddress(address);

        // --- Bước 2: Gửi toàn bộ dữ liệu lên server ---
        msgElement.textContent = "Đang gửi địa điểm chờ duyệt...";
        
        const payload = {
            name: document.getElementById("name").value,
            address: address, // Lưu lại địa chỉ text
            description: document.getElementById("description").value,
            category: document.getElementById("category").value,
            estimated_cost: parseFloat(document.getElementById("cost").value),
            estimated_duration_hours: parseFloat(document.getElementById("duration").value),
            latitude: location.lat, // Lấy từ Bước 1
            longitude: location.lng  // Lấy từ Bước 1
        };

        const res = await fetch("http://127.0.0.1:8000/bff/destinations/add", {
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
            msgElement.textContent = "Gửi thành công! Địa điểm của bạn đang chờ duyệt.";
            document.getElementById("add-destination-form").reset();
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error(data.detail);
        }

    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    } finally {
        submitButton.disabled = false;
    }
}

// (MỚI) Hàm gọi API Geocode
async function geocodeAddress(address) {
    const formData = new FormData();
    formData.append("address", address);

    const res = await fetch("http://127.0.0.1:8000/bff/geocode", {
        method: "POST",
        headers: { 'Authorization': `Bearer ${token}` },
        body: formData
    });
    
    const data = await res.json();
    if (res.ok && data.status === "success") {
        return data.location; // Trả về {lat: ..., lng: ...}
    } else {
        throw new Error(data.detail || "Không thể tìm thấy địa chỉ này trên bản đồ.");
    }
}