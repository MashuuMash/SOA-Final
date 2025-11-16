// (SỬA) Thay thế toàn bộ nội dung file my_group.js

// === BIẾN TOÀN CỤC ===
let token = localStorage.getItem("access_token");
let loggedInUser = null; 
let currentGroup = null; // (MỚI) Lưu data nhóm
let map = null; // (MỚI) Biến cho bản đồ
let directionsService = null; // (MỚI)
let directionsRenderer = null; // (MỚI)

// === HÀM CHÍNH KHI TẢI TRANG ===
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

// === HÀM NAV CHUẨN HÓA (Giữ nguyên) ===
function handleAutoLogout() { /* ... (giữ nguyên) ... */ }
function updateNavAvatar(avatarUrl) { /* ... (giữ nguyên) ... */ }
function setupAvatarDropdown(role) { /* ... (giữ nguyên) ... */ }

// === HÀM TẢI DỮ LIỆU ===
async function loadGroupDetails() {
    const container = document.getElementById("group-content-container");
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/my-group-details", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (!res.ok) {
            // (SỬA) Nếu 404 (không ở trong nhóm), chuyển về trang groups.html
            window.location.href = "groups.html"; 
            return;
        }

        const data = await res.json();
        currentGroup = data; // (MỚI) Lưu dữ liệu vào biến toàn cục
        
        renderMyGroup(data.group, data.members);
        renderItineraryLocations(data.locations); // (MỚI)
        initGroupMap(data.locations); // (MỚI)

    } catch (error) {
        container.innerHTML = `<p>Lỗi: ${error.message}</p>`;
    }
}

// === HÀM RENDER (VẼ GIAO DIỆN) ===

function renderMyGroup(group, members) {
    const isOwner = (group.my_role === 'owner');

    // 1. Render Header
    document.getElementById("group-name").textContent = group.group_name;
    document.getElementById("group-description").textContent = group.description || '';
    
    const statusBadge = document.getElementById("group-status-badge");
    statusBadge.className = `group-status-badge status-${group.status}`;
    
    // (SỬA) Cập nhật text của status
    let statusText = 'Đang chờ';
    if (group.status === 'started') statusText = 'Đã bắt đầu';
    if (group.status === 'closed') statusText = 'Đã kết thúc';
    statusBadge.textContent = statusText;

    // Nút báo cáo nhóm (chỉ hiện khi không phải chủ nhóm)
    if (!isOwner) {
        document.getElementById("group-header").innerHTML += `
            <a href="#" class="btn-report" 
               onclick="event.preventDefault(); handleReport('group', ${group.id});">
               <i class="fas fa-flag"></i> Báo cáo nhóm
            </a>
        `;
    }

    // 2. Render Danh sách thành viên (Giữ nguyên logic báo cáo)
    document.getElementById("member-count").textContent = members.length;
    const memberListContainer = document.getElementById("member-list");
    memberListContainer.innerHTML = ""; 
    
    members.forEach(mem => {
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

    // 3. (SỬA) Render Nút hành động (Logic mới)
    let actionBar = document.getElementById("action-bar");
    actionBar.innerHTML = ""; // Xóa nút cũ

    if (isOwner) {
        if (group.status === 'waiting') {
            actionBar.innerHTML += `<button class="cta-button btn-start" onclick="handleStartGroup()">Bắt đầu hành trình</button>`;
            actionBar.innerHTML += `<button class="cta-button btn-leave" onclick="handleDeleteGroup()">Hủy nhóm</button>`;
        } else if (group.status === 'started') {
            actionBar.innerHTML += `<button class="cta-button btn-close" onclick="handleCloseGroup()">Kết thúc hành trình</button>`;
        }
    } else {
        // Chỉ hiện nút Rời nhóm nếu chưa kết thúc
        if (group.status !== 'closed') {
            actionBar.innerHTML = `<button class="cta-button btn-leave" onclick="handleLeaveGroup()">Rời nhóm</button>`;
        }
    }
}

// (MỚI) Render danh sách địa điểm
function renderItineraryLocations(locations) {
    const container = document.getElementById("itinerary-locations-list");
    if (!locations || locations.length === 0) {
        container.innerHTML = "<h3>Lộ trình</h3><p>Nhóm này không có lộ trình cụ thể (chuyến đi tự do).</p>";
        return;
    }

    container.innerHTML = "<h3>Lộ trình của nhóm</h3>";
    locations.forEach(loc => {
        container.innerHTML += `
            <div class="location-item-simple">
                <div class="location-order">${loc.order_index + 1}</div>
                <div class="location-details">
                    <p class="location-name">${loc.name}</p>
                    <p class="location-meta">${loc.estimated_duration_hours} giờ - ${new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(loc.estimated_cost)}</p>
                </div>
            </div>
        `;
    });
}

// === (MỚI) HÀM XỬ LÝ BẢN ĐỒ ===

// Hàm khởi tạo bản đồ
async function initGroupMap(locations) {
    if (!locations || locations.length === 0) {
        // Nếu không có lộ trình, chỉ hiển thị bản đồ TPHCM
        const position = { lat: 10.7769, lng: 106.6954 }; 
        const { Map } = await google.maps.importLibrary("maps");
        map = new Map(document.getElementById("map"), {
            zoom: 12,
            center: position,
            mapId: "POCKET_TRIP_GROUP_MAP"
        });
        return;
    }
    
    // Nếu có lộ trình
    const { Map } = await google.maps.importLibrary("maps");
    directionsService = new google.maps.DirectionsService();
    directionsRenderer = new google.maps.DirectionsRenderer();
    
    const firstLocation = locations[0];
    const center = { lat: parseFloat(firstLocation.latitude), lng: parseFloat(firstLocation.longitude) };

    map = new Map(document.getElementById("map"), {
        zoom: 14,
        center: center,
        mapId: "POCKET_TRIP_GROUP_MAP"
    });
    
    directionsRenderer.setMap(map);
    drawDirectionsRoute(locations);
}

// Hàm vẽ đường đi
function drawDirectionsRoute(locations) {
    if (locations.length < 2) return; // Cần ít nhất 2 điểm

    const origin = locations[0];
    const destination = locations[locations.length - 1];
    
    const waypoints = locations.slice(1, -1).map(loc => ({
        location: { lat: parseFloat(loc.latitude), lng: parseFloat(loc.longitude) },
        stopover: true
    }));

    const request = {
        origin: { lat: parseFloat(origin.latitude), lng: parseFloat(origin.longitude) },
        destination: { lat: parseFloat(destination.latitude), lng: parseFloat(destination.longitude) },
        waypoints: waypoints,
        optimizeWaypoints: false, // Giữ nguyên thứ tự
        travelMode: 'DRIVING' // Giả định là lái xe
    };

    directionsService.route(request, (result, status) => {
        if (status == 'OK') {
            directionsRenderer.setDirections(result);
        } else {
            console.error('Lỗi vẽ đường đi: ' + status);
            alert('Không thể vẽ đường đi cho lộ trình này.');
        }
    });
}


// === HÀM XỬ LÝ SỰ KIỆN (Event Handlers) ===

// (MỚI) Bắt đầu hành trình
async function handleStartGroup() {
    if(!confirm("Bạn chắc chắn muốn bắt đầu hành trình? Trạng thái nhóm sẽ chuyển thành 'Đã bắt đầu'.")) return;
    
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/start", {
            method: "POST",
            headers: {'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json'},
            body: JSON.stringify({ group_id: currentGroup.group.id })
        });
        if(res.ok) {
            alert("Đã bắt đầu hành trình!");
            loadGroupDetails(); // Tải lại trang
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch(e) { alert(e.message); }
}

// (MỚI) Kết thúc hành trình
async function handleCloseGroup() {
    if(!confirm("Bạn chắc chắn muốn kết thúc hành trình? Nhóm sẽ bị đóng.")) return;
    
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/close", {
            method: "POST",
            headers: {'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json'},
            body: JSON.stringify({ group_id: currentGroup.group.id })
        });
        if(res.ok) {
            alert("Đã kết thúc hành trình!");
            loadGroupDetails(); // Tải lại trang
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch(e) { alert(e.message); }
}

// (MỚI) Hủy nhóm
async function handleDeleteGroup() {
    if(!confirm("BẠN CÓ CHẮC MUỐN HỦY NHÓM NÀY?\nToàn bộ thành viên sẽ bị xóa khỏi nhóm. Hành động này không thể hoàn tác.")) return;
    
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/delete", {
            method: "POST",
            headers: {'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json'},
            body: JSON.stringify({ group_id: currentGroup.group.id })
        });
        if(res.ok) {
            alert("Đã hủy nhóm thành công.");
            window.location.href = "groups.html"; // Quay về trang danh sách
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch(e) { alert(e.message); }
}

// (SỬA) Rời nhóm (dùng group_id từ biến toàn cục)
async function handleLeaveGroup() {
    if(!confirm("Bạn chắc chắn muốn rời nhóm?")) return;
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups/leave", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` }
            // Không cần body, API sẽ tự tìm user_id
        });
        if(res.ok) {
            alert("Đã rời nhóm.");
            window.location.href = "groups.html";
        } else {
            alert("Lỗi: " + (await res.json()).detail);
        }
    } catch(e) { alert(e.message); }
}

// (Giữ nguyên) Hàm báo cáo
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
            reason: reason,
            location_id: null // (MỚI) Thêm vào để khớp model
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