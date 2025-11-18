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

            // (SỬA ĐỔI) Logic kiểm tra và gắn sự kiện cho nút Báo cáo
            const isViewingSelf = (loggedInUser.username === profile.username);
            const reportBtn = document.getElementById("report-user-btn");

            // Lấy ID của người bị xem (đã có sẵn trong response từ Auth Service)
            const reportedUserId = profile.id;

            if (!isViewingSelf) {
                // Nếu đang xem profile người khác -> Hiển thị nút Báo cáo
                reportBtn.style.display = "inline";
                // Gắn sự kiện để gọi hàm handleReportUser
                reportBtn.onclick = () => handleReportUser(reportedUserId);
            } else {
                reportBtn.style.display = "none";
            }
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

async function handleReportUser(reportedUserId) {
    const reason = prompt(`Vui lòng nhập lý do báo cáo người dùng @${viewedUsername}:`);
    if (!reason || reason.length < 5) {
        alert("Lý do báo cáo phải có ít nhất 5 ký tự.");
        return;
    }

    try {
        const payload = {
            report_type: 'user',
            reported_user_id: reportedUserId,
            reason: reason,
            // Các trường khác nên được gửi là null để Backend không bị lỗi validation
            group_id: null,
            location_id: null,
            itinerary_id: null,
            reported_review_id: null // SỬA: Đảm bảo tên trường này khớp với Model Pydantic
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
            alert(`Đã gửi báo cáo người dùng @${viewedUsername}. Cảm ơn bạn!`);
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        alert(`Lỗi khi gửi báo cáo: ${error.message}`);
    }
}