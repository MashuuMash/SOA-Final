let token = localStorage.getItem("access_token");
let loggedInUser = null; // (MỚI)

// (SỬA) Cập nhật DOMContentLoaded
document.addEventListener("DOMContentLoaded", () => {
    if (!token) { window.location.href = "login.html"; return; }
    
    const userInfoString = localStorage.getItem("user_info");
    if (!userInfoString) {
        localStorage.clear();
        window.location.href = "login.html";
        return;
    }
    
    try {
        loggedInUser = JSON.parse(userInfoString);
        updateNavAvatar(loggedInUser.avatar_url);
        setupAvatarDropdown(loggedInUser.role);
    } catch (e) {
        localStorage.clear();
        window.location.href = "login.html";
        return;
    }
    
    loadGroupDetails();
});

// === (MỚI) CHUẨN HÓA CÁC HÀM NAV ===
function updateNavAvatar(avatarUrl) {
    const avatarImg = document.getElementById("nav-avatar");
    if (avatarImg) {
        avatarImg.src = avatarUrl || "images/default-avatar.png";
    }
}

function setupAvatarDropdown(role) {
    // (SỬA) Phải tìm đúng dropdown menu (file my_group.html chưa có)
    // -> Cần sửa my_group.html
    const dropdownMenu = document.createElement("div"); // Tạo tạm
    dropdownMenu.id = "nav-dropdown-menu";
    dropdownMenu.className = "nav-dropdown";
    document.getElementById("user-menu-container").appendChild(dropdownMenu);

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
// === KẾT THÚC HÀM NAV ===


async function loadGroupDetails() {
    const container = document.getElementById("group-content");
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/my-group-details", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (!res.ok) {
            window.location.href = "groups.html"; 
            return;
        }

        const data = await res.json();
        renderMyGroup(data, container);

    } catch (error) {
        container.innerHTML = `<p>Lỗi: ${error.message}</p>`;
    }
}

function renderMyGroup(data, container) {
    const group = data.group;
    const members = data.members;
    const isOwner = (group.my_role === 'owner');

    let statusBadge = `<span class="group-status-badge status-${group.status}">
        ${group.status === 'waiting' ? 'Đang chờ thành viên' : 'Đã bắt đầu'}
    </span>`;

    let membersHtml = members.map(mem => `
        <li class="member-item">
            <div class="member-info">
                <img src="${mem.avatar_url || 'images/default-avatar.png'}" class="member-avatar">
                <div>
                    <strong>${mem.fullname}</strong> <br>
                    <span class="role-badge ${mem.role === 'owner' ? 'role-owner' : ''}">
                        ${mem.role === 'owner' ? 'Chủ nhóm' : 'Thành viên'}
                    </span>
                </div>
            </div>
        </li>
    `).join('');

    let actionButton = '';
    if (isOwner) {
        actionButton = `<button class="cta-button btn-leave" onclick="alert('Chức năng hủy nhóm đang phát triển')">Hủy nhóm</button>`;
    } else {
        actionButton = `<button class="cta-button btn-leave" onclick="handleLeaveGroup()">Rời nhóm</button>`;
    }

    container.innerHTML = `
        <div class="group-header">
            <h2>${group.group_name}</h2>
            ${statusBadge}
            <p>${group.description || ''}</p>
        </div>
        
        <h3>Thành viên (${members.length})</h3>
        <ul class="member-list">
            ${membersHtml}
        </ul>

        <div class="action-bar">
            ${actionButton}
        </div>
    `;
}

async function handleLeaveGroup() {
    if(!confirm("Bạn chắc chắn muốn rời nhóm?")) return;
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/leave", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if(res.ok) {
            alert("Đã rời nhóm.");
            window.location.href = "groups.html";
        } else {
            alert("Lỗi: " + (await res.json()).detail);
        }
    } catch(e) { alert(e.message); }
}