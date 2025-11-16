// === HÀM HỖ TRỢ ===
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn. Vui lòng đăng nhập lại.");
    window.location.href = "login.html";
}

let token = null;
let loggedInUser = null;
let myPublicItineraries = []; // Lưu lộ trình của user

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

    // (SỬA) Gọi hàm setupAvatarDropdown với 'role'
    setupAvatarDropdown(loggedInUser.role);

    // 1. KIỂM TRA TRẠNG THÁI NGƯỜI DÙNG TRƯỚC
    checkUserGroupStatus();
});

// --- LOGIC CHÍNH: KIỂM TRA TRẠNG THÁI NHÓM ---

async function checkUserGroupStatus() {
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/my-status", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!res.ok) {
            loadAllGroups(); // (SỬA) Bỏ tham số
            loadMyPublicItineraries();
            setupModalEvents();
            return;
        }

        const data = await res.json();

        if (data.in_group) {
            window.location.href = "my_group.html";
        } else {
            loadAllGroups(); // (SỬA) Bỏ tham số
            loadMyPublicItineraries();
            setupModalEvents();
        }
    } catch (error) {
        console.error("Lỗi kiểm tra status:", error);
        loadAllGroups(); // (SỬA) Bỏ tham số
        loadMyPublicItineraries();
        setupModalEvents();
    }
}

// --- LOGIC HIỂN THỊ DANH SÁCH NHÓM ---

// (SỬA) Hàm loadAllGroups đã hoàn thiện
async function loadAllGroups(filterGender = 'any') { // Mặc định là 'any'
    const container = document.getElementById("groups-list-container");
    container.innerHTML = "<p>Đang tải...</p>";

    try {
        // (SỬA) Phần này của bạn đã LÀM ĐÚNG
        let url = "http://127.0.0.1:8000/bff/groups";
        if (filterGender && filterGender !== 'any') {
            url += `?filter_gender=${filterGender}`;
        }
        const res = await fetch(url, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        // (BỔ SUNG) Phần logic xử lý response bị thiếu
        if (res.ok) {
            const groups = await res.json();
            
            // Sắp xếp (logic này đã có trong file groups.js gốc)
            groups.sort((a, b) => {
                if (a.owner_username === loggedInUser.username) return -1;
                if (b.owner_username === loggedInUser.username) return 1;
                return 0;
            });

            renderGroupsList(groups, container); // Gọi hàm render
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
             throw new Error((await res.json()).detail);
        }
        // (Kết thúc phần bổ sung)

    } catch (error) {
        container.innerHTML = `<p class="error-msg">Lỗi tải danh sách: ${error.message}</p>`;
    }
}

function renderGroupsList(groups, container) {
    if (groups.length === 0) {
        container.innerHTML = "<p>Hiện chưa có nhóm nào mở. Hãy tạo nhóm mới!</p>";
        return;
    }

    container.innerHTML = "";
    groups.forEach(group => {
        let statusClass = group.status === 'waiting' ? 'status-waiting' : 'status-started';
        let statusText = group.status === 'waiting' ? 'Đang chờ' : 'Đã bắt đầu';

        let joinButton = `
            <button class="cta-button btn-join" onclick="handleJoinGroup(${group.id})">
                Tham gia ngay
            </button>
        `;

        // (SỬA) Thêm hiển thị lộ trình (nếu có)
        let itineraryText = group.itinerary_name
            ? `<a href="itinerary_detail.html?id=${group.itinerary_id}" class="itinerary-link">${group.itinerary_name}</a>`
            : "Chưa có lộ trình cụ thể";

        container.innerHTML += `
            <article class="group-card">
                <span class="group-status ${statusClass}">${statusText}</span>
                <h4>${group.group_name}</h4>
                <p>${group.description || "Không có mô tả."}</p>
                <div class="group-meta">
                    <span class="group-meta-item"><i class="fas fa-route"></i> ${itineraryText}</span>
                </div>
                <div class="group-meta" style="border-top: none; padding-top: 5px;">
                    <span class="group-meta-item"><i class="fas fa-users"></i> ${group.participant_count} thành viên</span>
                    <span class="group-meta-item">Chủ nhóm: <strong>${group.owner_name}</strong></span>
                </div>
                <div style="margin-top: 15px; text-align: right;">
                    ${joinButton}
                </div>
            </article>
        `;
    });
}

async function handleJoinGroup(groupId) {
    if (!confirm("Bạn muốn tham gia nhóm này?")) return;

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/join", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ group_id: groupId })
        });

        if (res.ok) {
            alert("Tham gia thành công!");
            window.location.href = "my_group.html";
        } else {
            const err = await res.json();
            alert(err.detail);
        }
    } catch (error) {
        alert("Lỗi kết nối: " + error.message);
    }
}

// --- LOGIC MODAL TẠO NHÓM ---

function setupModalEvents() {
    const modal = document.getElementById("create-group-modal");
    const openBtn = document.getElementById("open-create-group-modal");
    const closeBtn = document.getElementById("close-modal-btn");

    if (openBtn) {
        openBtn.onclick = () => { modal.style.display = "block"; }
    }
    if (closeBtn) {
        closeBtn.onclick = () => { modal.style.display = "none"; }
    }

    window.onclick = (event) => {
        if (event.target == modal) {
            modal.style.display = "none";
        }
    }

    document.getElementById("create-group-form").addEventListener("submit", handleCreateGroup);
    document.getElementById("filter-apply-btn").addEventListener("click", () => {
        const genderFilter = document.getElementById("filter-gender").value;
        loadAllGroups(genderFilter); // Gọi lại hàm load với bộ lọc
    });
}

// (SỬA) HÀM NÀY ĐÃ CÓ CODE
async function loadMyPublicItineraries() {
    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/user-created-itineraries/${loggedInUser.username}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
            const itineraries = await res.json();
            myPublicItineraries = itineraries.filter(it => it.is_public);

            const selectBox = document.getElementById("group-itinerary-id");
            selectBox.innerHTML = '<option value="">Không dùng (Tự do)</option>';
            myPublicItineraries.forEach(it => {
                selectBox.innerHTML += `<option value="${it.id}">${it.name}</option>`;
            });
        }
    } catch (error) {
        console.error("Lỗi tải lộ trình của tôi:", error);
    }
}

async function handleCreateGroup(event) {
    event.preventDefault();
    const msgElement = document.getElementById("modal-msg");
    const submitButton = document.getElementById("create-group-btn");

    const itineraryIdValue = document.getElementById("group-itinerary-id").value;

    const payload = {
        group_name: document.getElementById("group-name").value,
        description: document.getElementById("group-description").value,
        itinerary_id: itineraryIdValue ? parseInt(itineraryIdValue) : null,
        filter_gender: document.getElementById("group-gender").value
    };

    if (payload.group_name.length < 5) {
        msgElement.style.color = "red";
        msgElement.textContent = "Tên nhóm phải có ít nhất 5 ký tự.";
        return;
    }

    submitButton.disabled = true;
    msgElement.textContent = "Đang tạo nhóm...";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/create", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            alert("Tạo nhóm thành công!");
            window.location.href = "my_group.html";
        } else {
            const err = await res.json();
            throw new Error(err.detail);
        }
    } catch (e) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${e.message}`;
    } finally {
        submitButton.disabled = false;
    }
}

// --- CÁC HÀM NAV/AVATAR ---

function updateNavAvatar(avatarUrl) {
    const avatarImg = document.getElementById("nav-avatar");
    if (avatarImg) {
        avatarImg.src = avatarUrl || "images/default-avatar.png";
    }
}

// (SỬA) HÀM NÀY ĐÃ CÓ CODE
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