let token = localStorage.getItem("access_token");
let loggedInUser = null; 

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

// === HÀM NAV CHUẨN HÓA ===
function handleAutoLogout() {
    localStorage.clear();
    alert("Phiên đăng nhập hết hạn.");
    window.location.href = "login.html";
}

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
        renderMyGroup(data);

    } catch (error) {
        container.innerHTML = `<p>Lỗi: ${error.message}</p>`;
    }
}

// (SỬA) Hàm renderMyGroup đã được cập nhật
function renderMyGroup(data) {
    const group = data.group;
    const members = data.members;
    const isOwner = (group.my_role === 'owner');

    // 1. Render Header
    document.getElementById("group-name").textContent = group.group_name;
    document.getElementById("group-description").textContent = group.description || '';
    
    const statusBadge = document.getElementById("group-status-badge");
    statusBadge.className = `group-status-badge status-${group.status}`;
    statusBadge.textContent = group.status === 'waiting' ? 'Đang chờ thành viên' : 'Đã bắt đầu';

    // Nút báo cáo nhóm (chỉ hiện khi không phải chủ nhóm)
    if (!isOwner) {
        document.getElementById("group-header").innerHTML += `
            <a href="#" class="btn-report" 
               onclick="event.preventDefault(); handleReport('group', ${group.id});">
               <i class="fas fa-flag"></i> Báo cáo nhóm
            </a>
        `;
    }

    // 2. Render Danh sách thành viên
    document.getElementById("member-count").textContent = members.length;
    const memberListContainer = document.getElementById("member-list");
    memberListContainer.innerHTML = ""; // Xóa
    
    members.forEach(mem => {
        // (SỬA) Backend đã trả về mem.user_id
        let memberHtml = `
            <li class="member-item">
                <div class="member-info">
                    <img src="${mem.avatar_url || 'images/default-avatar.png'}" class="member-avatar">
                    <div>
                        <strong>${mem.fullname}</strong> (@${mem.username}) <br>
                        <span class="role-badge ${mem.role === 'owner' ? 'role-owner' : ''}">
                            ${mem.role === 'owner' ? 'Chủ nhóm' : 'Thành viên'}
                        </span>
                    </div>
                </div>
        `;
        
        // (MỚI) Thêm nút báo cáo (nếu không phải là chính mình)
        if (mem.user_id !== loggedInUser.id) {
            memberHtml += `
                <a href="#" class="btn-report" 
                   onclick="event.preventDefault(); handleReport('user', ${group.id}, ${mem.user_id});">
                   <i class="fas fa-flag"></i> Báo cáo
                </a>
            `;
        }
        
        memberHtml += `</li>`;
        memberListContainer.innerHTML += memberHtml;
    });

    // 3. Render Nút hành động (Rời/Hủy)
    let actionButton = '';
    if (isOwner) {
        actionButton = `<button class="cta-button btn-leave" onclick="alert('Chức năng hủy nhóm đang phát triển')">Hủy nhóm</button>`;
    } else {
        actionButton = `<button class="cta-button btn-leave" onclick="handleLeaveGroup()">Rời nhóm</button>`;
    }
    document.getElementById("action-bar").innerHTML = actionButton;
}

// (MỚI) HÀM XỬ LÝ BÁO CÁO (UC14)
async function handleReport(reportType, groupId, reportedUserId = null) {
    const reasonPrefix = (reportType === 'group') 
        ? 'Vui lòng nhập lý do báo cáo nhóm này:'
        : 'Vui lòng nhập lý do báo cáo thành viên này:';
        
    const reason = prompt(reasonPrefix);
    if (!reason || reason.length < 5) {
        alert("Lý do báo cáo phải có ít nhất 5 ký tự.");
        return;
    }

    try {
        const payload = {
            report_type: reportType,
            group_id: groupId,
            reported_user_id: reportedUserId,
            reason: reason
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
            alert("Báo cáo của bạn đã được gửi. Cảm ơn bạn!");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        alert(`Lỗi: ${error.message}`);
    }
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