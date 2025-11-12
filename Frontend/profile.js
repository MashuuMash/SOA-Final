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
    
    // 1. Kiểm tra đăng nhập
    token = localStorage.getItem("access_token");
    const userInfoString = localStorage.getItem("user_info");

    if (!token || !userInfoString) {
        alert("Vui lòng đăng nhập để tiếp tục.");
        window.location.href = "login.html";
        return;
    }

    try {
        loggedInUser = JSON.parse(userInfoString);
        // Cập nhật avatar trên navbar
        updateNavAvatar(loggedInUser.avatar_url);
    } catch (e) {
        handleAutoLogout();
        return;
    }

    // 2. Xử lý Dropdown Avatar
    setupAvatarDropdown();

    // 3. Lấy username từ URL
    const urlParams = new URLSearchParams(window.location.search);
    viewedUsername = urlParams.get('username');

    // Nếu không có username trên URL, xem hồ sơ của chính mình
    if (!viewedUsername) {
        viewedUsername = loggedInUser.username;
        // Cập nhật URL mà không tải lại trang
        history.replaceState(null, '', `profile.html?username=${viewedUsername}`);
    }

    // 4. Kiểm tra xem có phải đang xem hồ sơ của chính mình không
    const isViewingSelf = (loggedInUser.username === viewedUsername);
    if (isViewingSelf) {
        document.getElementById("edit-profile-btn").style.display = "block";
    }

    // 5. Tải dữ liệu
    loadViewProfile(viewedUsername);
    loadCreatedItineraries(viewedUsername, isViewingSelf);
});

// --- CÁC HÀM XỬ LÝ GIAO DIỆN NAV ---

function updateNavAvatar(avatarUrl) {
    const avatarImg = document.getElementById("nav-avatar");
    if (avatarImg) {
        if (avatarUrl) {
            avatarImg.src = avatarUrl;
        } else {
            avatarImg.src = "images/default-avatar.png";
        }
    }
}

function setupAvatarDropdown() {
    const avatar = document.getElementById("nav-avatar");
    const dropdownMenu = document.getElementById("nav-dropdown-menu");
    
    if(avatar && dropdownMenu) {
        avatar.addEventListener("click", (event) => {
            event.stopPropagation();
            dropdownMenu.classList.toggle("open");
        });
    }

    window.addEventListener("click", () => {
        if (dropdownMenu && dropdownMenu.classList.contains("open")) {
            dropdownMenu.classList.remove("open");
        }
    });

    const logoutBtn = document.getElementById("logout-btn");
    if (logoutBtn) {
        logoutBtn.addEventListener("click", () => {
            localStorage.removeItem("access_token");
            localStorage.removeItem("user_info");
            alert("Đăng xuất thành công!");
            window.location.href = "login.html";
        });
    }
}

// --- CÁC HÀM TẢI DỮ LIỆU ---

// 1. Tải thông tin hồ sơ (Cần API mới)
async function loadViewProfile(username) {
    /* LƯU Ý: Endpoint '/bff/user-profile/${username}' NÀY CHƯA TỒN TẠI.
    Bạn cần thêm nó vào gateway.py và service.
    Service này nên trả về: fullname, username, avatar_url, about_me, 
    và *chỉ* email, phone nếu (is_email_visible=true, is_phone_visible=true).
    */
    try {
        // ---- GIẢ LẬP DỮ LIỆU (VÌ CHƯA CÓ API) ----
        // XÓA ĐOẠN NÀY KHI CÓ API THẬT
        if (username === loggedInUser.username) {
             const profile = {
                fullname: loggedInUser.fullname || "Người dùng",
                username: loggedInUser.username,
                avatar_url: loggedInUser.avatar_url,
                about_me: loggedInUser.about_me || "Chưa có giới thiệu.",
                email: loggedInUser.email,
                phone: null, // Giả sử chưa có
                is_email_visible: true, // Giả sử
                is_phone_visible: false // Giả sử
            };
            renderProfile(profile);
            return;
        }
        // ---- KẾT THÚC GIẢ LẬP ----

        // ĐOẠN CODE KHI CÓ API THẬT:
        /*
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
        */

        // Hiển thị lỗi nếu không phải là API giả lập
        throw new Error("Không thể tải hồ sơ người dùng khác (API chưa tồn tại).");

    } catch (error) {
        document.getElementById("profile-fullname").textContent = "Lỗi";
        document.getElementById("profile-about-me").textContent = `Lỗi tải hồ sơ: ${error.message}`;
    }
}

// 2. "Vẽ" thông tin hồ sơ lên giao diện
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
    
    if (profile.is_email_visible && profile.email) {
        contactHtml += `<li><i class="fas fa-envelope"></i> ${profile.email}</li>`;
    }
    if (profile.is_phone_visible && profile.phone) {
        contactHtml += `<li><i class="fas fa-phone"></i> ${profile.phone}</li>`;
    }
    
    if (contactHtml === "") {
        contactList.innerHTML = `<li class="placeholder">Không có thông tin liên hệ công khai.</li>`;
    } else {
        contactList.innerHTML = contactHtml;
    }
}

// 3. Tải danh sách lộ trình ĐÃ TẠO (Đã xóa code giả lập)
async function loadCreatedItineraries(username, isViewingSelf) {
    const container = document.getElementById("created-itineraries-list");
    container.innerHTML = "<p>Đang tải...</p>";

    /* LƯU Ý: Endpoint này đã tồn tại trong gateway.py */
    try {
        // ---- KẾT THÚC GIẢ LẬP ----

        // ĐOẠN CODE KHI CÓ API THẬT:
        const res = await fetch(`http://127.0.0.1:8000/bff/user-created-itineraries/${username}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const itineraries = await res.json();
            renderItineraryList(itineraries, container, isViewingSelf); // Truyền thêm isViewingSelf
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
        
    } catch (error) {
        container.innerHTML = `<p class="error-msg">Lỗi tải lộ trình đã tạo: ${error.message}</p>`;
    }
}

// 4. "Vẽ" danh sách lộ trình (Cập nhật)
function renderItineraryList(itineraries, container, isViewingSelf) {
    if (itineraries.length === 0) {
        container.innerHTML = "<p>Người dùng này chưa tạo lộ trình nào.</p>";
        // Nếu là chủ nhân xem thì thông báo khác
        if (isViewingSelf) {
             container.innerHTML = "<p>Bạn chưa tạo lộ trình nào. Hãy qua trang 'Tạo lộ trình'!</p>";
        }
        return;
    }
    
    container.innerHTML = "";
    itineraries.forEach(itinerary => {
        // (Kiểm tra xem lộ trình có public không nếu không phải chủ nhân)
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