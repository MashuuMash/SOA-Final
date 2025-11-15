// === HÀM HỖ TRỢ ===
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn.");
    window.location.href = "login.html";
}

let token = null;
let loggedInUser = null;
let currentLocationId = null;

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
    
    setupAvatarDropdown(loggedInUser.role);

    // Kiểm tra quyền
    if (loggedInUser.role !== 'Contributor' && loggedInUser.role !== 'Moderator') {
        document.querySelector(".main-container").innerHTML = 
            "<h2>Lỗi truy cập</h2><p>Bạn không có quyền Contributor để xem trang này.</p>";
        return;
    }

    // Lấy ID địa điểm từ URL
    const urlParams = new URLSearchParams(window.location.search);
    currentLocationId = urlParams.get('id');
    if (!currentLocationId) {
        alert("Không tìm thấy ID địa điểm.");
        window.location.href = "index.html";
        return;
    }
    
    document.getElementById("location-id").value = currentLocationId;

    // Tải dữ liệu cũ của địa điểm
    loadLocationData(currentLocationId);

    // Gắn sự kiện cho form
    document.getElementById("edit-destination-form").addEventListener("submit", handleSubmit);
    document.getElementById("geocode-btn").addEventListener("click", handleGeocode);
});

// (Các hàm setupAvatarDropdown và updateNavAvatar giống hệt các file khác)
function setupAvatarDropdown(role) {
    const dropdownMenu = document.getElementById("nav-dropdown-menu");
    if (!dropdownMenu) return;
    let menuHtml = `<a href="profile.html" class="dropdown-item"><i class="fas fa-user"></i> Trang cá nhân</a>`;
    if (role === 'Contributor' || role === 'Moderator') {
        menuHtml += `<a href="add_destination.html" class="dropdown-item"><i class="fas fa-map-marker-alt"></i> Đóng góp Địa điểm</a>`;
    }
    menuHtml += `<button id="logout-btn" class="dropdown-item"><i class="fas fa-sign-out-alt"></i> Đăng xuất</button>`;
    dropdownMenu.innerHTML = menuHtml;
    
    const avatar = document.getElementById("nav-avatar");
    avatar.addEventListener("click", (e) => { e.stopPropagation(); dropdownMenu.classList.toggle("open"); });
    window.addEventListener("click", () => { if (dropdownMenu.classList.contains("open")) dropdownMenu.classList.remove("open"); });
    document.getElementById("logout-btn").addEventListener("click", () => {
        localStorage.clear();
        alert("Đăng xuất thành công!");
        window.location.href = "login.html";
    });
}
function updateNavAvatar(avatarUrl) {
    const avatarImg = document.getElementById("nav-avatar");
    if (avatarImg) avatarImg.src = avatarUrl || "images/default-avatar.png";
}

// (MỚI) Tải dữ liệu địa điểm cũ vào form
async function loadLocationData(locationId) {
    const msgElement = document.getElementById("form-msg");
    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/locations/${locationId}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!res.ok) throw new Error((await res.json()).detail);

        const loc = await res.json();
        
        // Điền thông tin vào form
        document.getElementById("name").value = loc.name;
        document.getElementById("address").value = loc.address || "";
        document.getElementById("description").value = loc.description || "";
        document.getElementById("category").value = loc.category;
        document.getElementById("cost").value = loc.estimated_cost;
        document.getElementById("duration").value = loc.estimated_duration_hours;
        document.getElementById("latitude").value = loc.latitude;
        document.getElementById("longitude").value = loc.longitude;
        
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải dữ liệu: ${error.message}`;
    }
}

// (MỚI) Xử lý Geocode (giống add_destination.js)
async function handleGeocode() {
    const msgElement = document.getElementById("form-msg");
    const address = document.getElementById("address").value;
    if (address.length < 5) {
        msgElement.style.color = "red";
        msgElement.textContent = "Vui lòng nhập địa chỉ đầy đủ.";
        return;
    }
    msgElement.textContent = "Đang xác thực địa chỉ...";
    
    const formData = new FormData();
    formData.append("address", address);

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/geocode", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });
        const data = await res.json();
        if (res.ok && data.status === "success") {
            document.getElementById("latitude").value = data.location.lat;
            document.getElementById("longitude").value = data.location.lng;
            msgElement.style.color = "green";
            msgElement.textContent = `Đã xác thực tọa độ: ${data.location.lat}, ${data.location.lng}`;
        } else {
            throw new Error(data.detail || "Không tìm thấy địa chỉ.");
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi Geocode: ${error.message}`;
    }
}

// (MỚI) Xử lý Submit đề xuất
async function handleSubmit(event) {
    event.preventDefault();
    const msgElement = document.getElementById("form-msg");
    const submitButton = document.getElementById("submit-btn");

    msgElement.textContent = "Đang gửi đề xuất...";
    submitButton.disabled = true;
    
    try {
        const payload = {
            location_id: parseInt(currentLocationId),
            name: document.getElementById("name").value,
            address: document.getElementById("address").value,
            description: document.getElementById("description").value,
            category: document.getElementById("category").value,
            estimated_cost: parseFloat(document.getElementById("cost").value),
            estimated_duration_hours: parseFloat(document.getElementById("duration").value),
            latitude: parseFloat(document.getElementById("latitude").value),
            longitude: parseFloat(document.getElementById("longitude").value)
        };
        
        const res = await fetch("http://127.0.0.1:8000/bff/destinations/suggest-edit", {
            method: "POST",
            headers: {'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });

        const data = await res.json();
        if (res.ok) {
            msgElement.style.color = "green";
            msgElement.textContent = "Gửi đề xuất thành công! Đang chờ Moderator duyệt.";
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