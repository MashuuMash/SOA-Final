// === HÀM HỖ TRỢ (Copy từ main.js) ===
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn. Vui lòng đăng nhập lại.");
    window.location.href = "login.html";
}

// === BIẾN TOÀN CỤC ===
let token = null;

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
            window.location.href = "login.html";
        });
    }
    // 3. Tải dữ liệu Profile
    loadUserProfile();
    loadSavedItineraries();

    // 4. Gắn sự kiện cho form
    document.getElementById("profile-form").addEventListener("submit", handleUpdateProfile);
});

// 1. Tải thông tin chi tiết của user (UC02)
async function loadUserProfile() {
    /* LƯU Ý: Endpoint '/bff/profile' NÀY ĐÃ TỒN TẠI */
    try {
        // ---- KẾT THÚC GIẢ LẬP ----

        // CODE KHI CÓ API THẬT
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
// Hàm mới để đổ dữ liệu vào form
function renderForm(profile) {
    document.getElementById("fullname").value = profile.fullname || "";
    document.getElementById("username").value = profile.username || "";
    document.getElementById("email").value = profile.email || "";
    document.getElementById("phone").value = profile.phone || ""; // MỚI
    document.getElementById("about_me").value = profile.about_me || "";
    document.getElementById("avatar_url").value = profile.avatar_url || "";
    document.getElementById("is_email_visible").checked = profile.is_email_visible;
    document.getElementById("is_phone_visible").checked = profile.is_phone_visible; // MỚI
}


// 2. Cập nhật Profile (UC02)
async function handleUpdateProfile(event) {
    event.preventDefault();
    const msgElement = document.getElementById("profile-msg");
    const updateButton = document.getElementById("update-profile-btn");
    
    updateButton.disabled = true;
    updateButton.textContent = "Đang cập nhật...";
    msgElement.textContent = "";

    // Lấy dữ liệu từ form
    const payload = {
        fullname: document.getElementById("fullname").value,
        email: document.getElementById("email").value,
        phone: document.getElementById("phone").value, // MỚI
        about_me: document.getElementById("about_me").value,
        avatar_url: document.getElementById("avatar_url").value,
        is_email_visible: document.getElementById("is_email_visible").checked,
        is_phone_visible: document.getElementById("is_phone_visible").checked // MỚI
    };

    /*
    LƯU Ý: Endpoint POST '/bff/profile' NÀY CHƯA TỒN TẠI TRONG gateway.py.
    Bạn cần thêm nó để nhận payload JSON này và cập nhật CSDL.
    */
    try {
        // ---- GIẢ LẬP (VÌ CHƯA CÓ API) ----
        await new Promise(res => setTimeout(res, 1000)); // Giả lập gọi API
        // Cập nhật lại localStorage
        const oldUser = JSON.parse(localStorage.getItem("user_info"));
        const updatedUser = { ...oldUser, ...payload };
        localStorage.setItem("user_info", JSON.stringify(updatedUser));
        
        msgElement.style.color = "green";
        msgElement.textContent = "Cập nhật hồ sơ thành công! (Giả lập)";
        
        // CẬP NHẬT NGAY LẬP TỨC AVATAR TRÊN THANH NAV
        const avatarImg = document.getElementById("nav-avatar");
        if (avatarImg) {
            if (updatedUser.avatar_url) {
                avatarImg.src = updatedUser.avatar_url;
            } else {
                avatarImg.src = "images/default-avatar.png";
            }
        }
        // ---- KẾT THÚC GIẢ LẬP ----

        /*
        // CODE KHI CÓ API THẬT
        const res = await fetch("http://127.0.0.1:8000/bff/profile", {
            method: "POST", // Dùng POST (hoặc PUT/PATCH) để cập nhật
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        
        const data = await res.json(); // Nhận về data mới

        if (res.ok) {
            msgElement.style.color = "green";
            msgElement.textContent = "Cập nhật hồ sơ thành công!";
            
            // CẬP NHẬT LẠI localStorage
            const updatedUser = data.user; // Giả sử backend trả về user mới
            localStorage.setItem("user_info", JSON.stringify(updatedUser));
            
            // (MỚI) CẬP NHẬT NGAY LẬP TỨC AVATAR TRÊN THANH NAV
            const avatarImg = document.getElementById("nav-avatar");
            if (avatarImg) {
                if (updatedUser.avatar_url) {
                    avatarImg.src = updatedUser.avatar_url;
                } else {
                    avatarImg.src = "images/default-avatar.png";
                }
            }

        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error(data.detail || "Lỗi không xác định");
        }
        */
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    } finally {
        updateButton.disabled = false;
        updateButton.textContent = "Cập nhật hồ sơ";
    }
}

// 3. Tải danh sách lộ trình đã lưu (UC07)
async function loadSavedItineraries() {
    const container = document.getElementById("saved-list-container");
    container.innerHTML = "<p>Đang tải...</p>";
    
    /* LƯU Ý: Endpoint '/bff/get-saved-itineraries' NÀY ĐÃ TỒN TẠI */
    try {
        // ---- KẾT THÚC GIẢ LẬP ----

        // CODE KHI CÓ API THẬT
        const res = await fetch("http://127.0.0.1:8000/bff/get-saved-itineraries", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const itineraries = await res.json();
            if (itineraries.length === 0) {
                container.innerHTML = "<p>Bạn chưa lưu lộ trình nào.</p>";
                return;
            }
            
            // Tái sử dụng class .itinerary-card từ main.js
            container.innerHTML = "";
            itineraries.forEach(itinerary => {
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
                                <i class="fas fa-user"></i> 
                                Tác giả: <strong>${itinerary.author_name}</strong>
                            </span>
                        </div>
                    </article>
                `;
            });

        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        container.innerHTML = `<p class="error-msg">Lỗi tải lộ trình đã lưu: ${error.message}</p>`;
    }
}