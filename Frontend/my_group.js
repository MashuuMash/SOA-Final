// (SỬA) Thay thế toàn bộ nội dung file my_group.js

// === BIẾN TOÀN CỤC ===
let token = localStorage.getItem("access_token");
let loggedInUser = null; 
let currentGroup = null;
let map = null;

// (MỚI) Hardcode Map4D API key - THAY THẾ BẰNG KEY THẬT CỦA BẠN
const MAP4D_API_KEY = "a3f28e37be60c896be742406dd02ec56";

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
        loadGroupDetails();
    } catch (e) {
        localStorage.clear();
        window.location.href = "login.html";
        return;
    }
});

// === HÀM NAV CHUẨN HÓA (Giữ nguyên) ===
function handleAutoLogout() {
    localStorage.clear();
    window.location.href = "login.html";
}

function updateNavAvatar(avatarUrl) {
    const navAvatar = document.getElementById("nav-avatar");
    if (avatarUrl && avatarUrl.trim() !== "") {
        navAvatar.src = avatarUrl;
    } else {
        navAvatar.src = "images/default-avatar.png";
    }
}

function setupAvatarDropdown(role) {
    const dropdownMenu = document.getElementById("nav-dropdown-menu");
    let dropdownContent = `
        <a href="profile.html"><i class="fas fa-user"></i> Trang cá nhân</a>
        <a href="#" onclick="handleLogout()"><i class="fas fa-sign-out-alt"></i> Đăng xuất</a>
    `;
    
    if (role === 'admin') {
        dropdownContent = `
            <a href="admin_dashboard.html"><i class="fas fa-cog"></i> Quản trị</a>
            ${dropdownContent}
        `;
    }
    
    dropdownMenu.innerHTML = dropdownContent;
}

function handleLogout() {
    localStorage.clear();
    window.location.href = "login.html";
}

// === HÀM TẢI DỮ LIỆU ===
async function loadGroupDetails() {
    const container = document.getElementById("group-content-container");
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
        currentGroup = data;
        
        renderMyGroup(data.group, data.members);
        renderItineraryLocations(data.locations);
        initGroupMap(data.locations);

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

    // 2. Render Danh sách thành viên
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

    // 3. Render Nút hành động
    let actionBar = document.getElementById("action-bar");
    actionBar.innerHTML = "";

    if (isOwner) {
        if (group.status === 'waiting') {
            actionBar.innerHTML += `<button class="cta-button btn-start" onclick="handleStartGroup()">Bắt đầu hành trình</button>`;
            actionBar.innerHTML += `<button class="cta-button btn-leave" onclick="handleDeleteGroup()">Hủy nhóm</button>`;
        } else if (group.status === 'started') {
            actionBar.innerHTML += `<button class="cta-button btn-close" onclick="handleCloseGroup()">Kết thúc hành trình</button>`;
        }
    } else {
        if (group.status !== 'closed') {
            actionBar.innerHTML = `<button class="cta-button btn-leave" onclick="handleLeaveGroup()">Rời nhóm</button>`;
        }
    }
initGroupChat();
}

// Render danh sách địa điểm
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

// === (MỚI) HÀM XỬ LÝ BẢN ĐỒ VỚI MAP4D ===
async function initGroupMap(locations) {
    const mapElement = document.getElementById("map");
    
    if (!locations || locations.length === 0) {
        mapElement.innerHTML = `
            <div style="width:100%; height:100%; display:flex; align-items:center; justify-content:center; background:#f5f5f5;">
                <p style="color:#666;">Nhóm này không có lộ trình cụ thể</p>
            </div>
        `;
        return;
    }
    
    try {
        // Khởi tạo bản đồ Map4D
        map = new map4d.Map(mapElement, {
            center: [106.6954, 10.7769], // [lng, lat]
            zoom: 12,
            controls: true,
            tilt: 0,
            minZoom: 3,
            maxZoom: 20
        });

        // Thêm marker cho các địa điểm
        addLocationMarkers(locations);
        
        // Vẽ đường đi nếu có từ 2 điểm trở lên
        if (locations.length >= 2) {
            await drawMap4DRoute(locations);
        } else {
            // Nếu chỉ có 1 điểm, tập trung vào điểm đó
            const singleLocation = locations[0];
            map.setCenter([parseFloat(singleLocation.longitude), parseFloat(singleLocation.latitude)]);
            map.setZoom(14);
        }
        
    } catch (error) {
        console.error("Lỗi khởi tạo bản đồ Map4D:", error);
        mapElement.innerHTML = `
            <div style="width:100%; height:100%; display:flex; align-items:center; justify-content:center; background:#f5f5f5;">
                <p style="color:#666;">Không thể tải bản đồ</p>
            </div>
        `;
    }
}

// Hàm thêm marker cho các địa điểm
function addLocationMarkers(locations) {
    locations.forEach((location, index) => {
        const marker = new map4d.Marker({
            position: [parseFloat(location.longitude), parseFloat(location.latitude)],
            map: map,
            label: {
                text: (index + 1).toString(),
                color: "#FFFFFF",
                fontSize: 12
            },
            title: location.name
        });
        
        // Thêm info window khi click vào marker
        marker.addListener('click', () => {
            const infoWindow = new map4d.InfoWindow({
                content: `
                    <div style="padding: 8px; max-width: 200px;">
                        <strong>${location.name}</strong><br/>
                        <span style="color: #666; font-size: 12px;">
                            ${location.address || 'Không có địa chỉ'}
                        </span>
                    </div>
                `
            });
            infoWindow.open(map, marker);
        });
    });
}

// Hàm vẽ đường đi bằng Map4D Route API
async function drawMap4DRoute(locations) {
    try {
        // Chuẩn bị danh sách tọa độ cho route
        const coordinates = locations.map(loc => 
            `${parseFloat(loc.latitude)},${parseFloat(loc.longitude)}`
        ).join(';');

        // Gọi Map4D Route API với key thực tế
        const response = await fetch(`https://api.map4d.vn/sdk/route/matrix?key=${MAP4D_API_KEY}&origins=${coordinates}&destinations=${coordinates}&mode=motorcycle&language=vi&weighting=1`);
        
        if (!response.ok) {
            throw new Error('Lỗi khi gọi Map4D Route API');
        }

        const data = await response.json();
        
        if (data.code !== "ok") {
            throw new Error(data.message || 'Lỗi từ Map4D API');
        }

        // Hiển thị thông tin khoảng cách và thời gian
        displayRouteInfo(data.result, locations);
        
        // Vẽ đường đi trên bản đồ
        drawRoutePolyline(locations);
        
    } catch (error) {
        console.error("Lỗi khi vẽ đường đi:", error);
        // Fallback: vẽ đường thẳng nối các điểm
        drawStraightLineRoute(locations);
    }
}

// Hàm hiển thị thông tin khoảng cách và thời gian
function displayRouteInfo(routeData, locations) {
    const routeInfoContainer = document.getElementById("route-info");
    if (!routeInfoContainer) return;

    let totalDistance = 0;
    let totalDuration = 0;

    // Tính tổng khoảng cách và thời gian từ ma trận
    if (routeData && routeData.routeRows) {
        for (let i = 0; i < locations.length - 1; i++) {
            const element = routeData.routeRows[i]?.elements[i + 1];
            if (element && element.status === "ok") {
                totalDistance += element.distance.value; // mét
                totalDuration += element.duration.value; // giây
            }
        }
    }

    const distanceKm = (totalDistance / 1000).toFixed(1);
    const durationHours = Math.floor(totalDuration / 3600);
    const durationMinutes = Math.floor((totalDuration % 3600) / 60);

    let durationText = "";
    if (durationHours > 0) {
        durationText += `${durationHours} giờ `;
    }
    durationText += `${durationMinutes} phút`;

    // Tạo container nếu chưa có
    if (!document.getElementById("route-info")) {
        const routeInfoDiv = document.createElement("div");
        routeInfoDiv.id = "route-info";
        routeInfoDiv.className = "route-summary";
        document.getElementById("itinerary-content").insertBefore(routeInfoDiv, document.getElementById("map"));
    }

    document.getElementById("route-info").innerHTML = `
        <h4>Thông tin lộ trình</h4>
        <div class="route-stats">
            <div class="route-stat">
                <i class="fas fa-route"></i>
                <span>${distanceKm} km</span>
            </div>
            <div class="route-stat">
                <i class="fas fa-clock"></i>
                <span>${durationText}</span>
            </div>
            <div class="route-stat">
                <i class="fas fa-map-marker-alt"></i>
                <span>${locations.length} điểm</span>
            </div>
        </div>
    `;
}

// Hàm vẽ đường đi bằng Polyline
function drawRoutePolyline(locations) {
    const path = locations.map(loc => 
        new map4d.LatLng(parseFloat(loc.latitude), parseFloat(loc.longitude))
    );

    const polyline = new map4d.Polyline({
        path: path,
        strokeColor: "#4285F4",
        strokeOpacity: 0.8,
        strokeWidth: 4,
        map: map
    });

    // Fit bounds để hiển thị toàn bộ lộ trình
    const bounds = new map4d.LatLngBounds();
    path.forEach(latLng => bounds.extend(latLng));
    map.fitBounds(bounds, { padding: 50 });
}

// Hàm dự phòng: vẽ đường thẳng nếu API bị lỗi
function drawStraightLineRoute(locations) {
    const path = locations.map(loc => 
        new map4d.LatLng(parseFloat(loc.latitude), parseFloat(loc.longitude))
    );

    const polyline = new map4d.Polyline({
        path: path,
        strokeColor: "#FF6B6B",
        strokeOpacity: 0.6,
        strokeWidth: 3,
        strokeStyle: "dashed",
        map: map
    });

    // Fit bounds
    const bounds = new map4d.LatLngBounds();
    path.forEach(latLng => bounds.extend(latLng));
    map.fitBounds(bounds, { padding: 50 });

    // Hiển thị thông báo
    if (!document.getElementById("route-info")) {
        const routeInfoDiv = document.createElement("div");
        routeInfoDiv.id = "route-info";
        routeInfoDiv.className = "route-summary";
        document.getElementById("itinerary-content").insertBefore(routeInfoDiv, document.getElementById("map"));
    }

    document.getElementById("route-info").innerHTML = `
        <h4>Thông tin lộ trình (ước tính)</h4>
        <p style="color: #666; font-size: 14px;">
            <i class="fas fa-info-circle"></i>
            Đang hiển thị đường thẳng nối các điểm
        </p>
    `;
}

// === HÀM XỬ LÝ SỰ KIỆN ===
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
            loadGroupDetails();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch(e) { alert(e.message); }
}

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
            loadGroupDetails();
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch(e) { alert(e.message); }
}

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
            window.location.href = "groups.html";
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch(e) { alert(e.message); }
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
            location_id: null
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

// Thêm CSS cho thông tin lộ trình
const routeStyles = `
    .route-summary {
        background: white;
        padding: 15px;
        border-radius: 8px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        margin-bottom: 15px;
    }
    .route-summary h4 {
        margin: 0 0 10px 0;
        color: #333;
        font-size: 16px;
    }
    .route-stats {
        display: flex;
        gap: 15px;
        flex-wrap: wrap;
    }
    .route-stat {
        display: flex;
        align-items: center;
        gap: 5px;
        color: #666;
        font-size: 14px;
    }
    .route-stat i {
        color: #4285F4;
    }
`;

// Thêm styles vào document
if (!document.getElementById('route-info-styles')) {
    const style = document.createElement('style');
    style.id = 'route-info-styles';
    style.textContent = routeStyles;
    document.head.appendChild(style);
}


// ==== BIẾN CHAT ====
let lastMessageId = 0;
let chatPollingInterval = null;

// ==== KHỞI ĐỘNG CHAT SAU KHI LOAD GROUP ====
function initGroupChat() {
    loadMessages();
    chatPollingInterval = setInterval(loadMessages, 6000); // polling mỗi 6s

    // Gửi tin nhắn bằng nút hoặc Enter
    document.getElementById("send-message-btn").addEventListener("click", sendMessage);
    document.getElementById("chat-input").addEventListener("keypress", (e) => {
        if (e.key === "Enter") sendMessage();
    });
}

// Load tin nhắn (có ?after= để chỉ lấy tin mới)
async function loadMessages() {
    if (!currentGroup) return;
    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/groups/${currentGroup.group.id}/messages?after=${lastMessageId}`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (!res.ok) {
            console.error("Lỗi load tin nhắn:", res.status);
            return;
        }

        const data = await res.json();
        
        // FIX: backend trả về { status: "success", messages: [...] }
        if (!data.messages || data.messages.length === 0) return;

        data.messages.forEach(msg => {
            // Chỉ thêm tin nhắn mới (tránh duplicate khi polling)
            if (msg.id > lastMessageId) {
                appendMessage(msg);
                lastMessageId = msg.id;
            }
        });

        scrollChatToBottom();
    } catch (e) {
        console.error("Lỗi mạng khi load tin nhắn:", e);
    }
}

// Thêm một tin nhắn vào giao diện
function appendMessage(msg) {
    // Tránh duplicate
    if (document.querySelector(`[data-msg-id="${msg.id}"]`)) return;

    const isOwn = msg.user_id === loggedInUser.id;
    const chatDiv = document.getElementById("chat-messages");
    
    // FIX: Dùng trực tiếp chuỗi backend trả về (đã format đẹp rồi)
    const time = msg.created_at || "Vừa xong";

    const msgHtml = `
        <div class="chat-message ${isOwn ? 'own' : 'other'}" data-msg-id="${msg.id}">
            ${!isOwn ? `<div class="sender">${msg.fullname || msg.username}</div>` : ''}
            <div class="message-text">${msg.message}</div>
            <div class="time">${time}</div>
        </div>
    `;
    chatDiv.insertAdjacentHTML('beforeend', msgHtml);
}

// Cuộn chat xuống cuối
function scrollChatToBottom() {
    const chat = document.getElementById("chat-messages");
    chat.scrollTop = chat.scrollHeight;
}

// Gửi tin nhắn
// Thay toàn bộ hàm sendMessage thành:
async function sendMessage() {
    const input = document.getElementById("chat-input");
    const btn = document.getElementById("send-message-btn");
    const text = input.value.trim();
    if (!text) return;

    btn.disabled = true;
    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/groups/${currentGroup.group.id}/messages`, {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message: text })
        });
        if (res.ok) {
            input.value = '';
            loadMessages(); // refresh ngay
        } else {
            const err = await res.json();
            alert("Lỗi: " + (err.detail || "Không thể gửi tin nhắn"));
        }
    } catch (e) {
        alert("Lỗi mạng!");
    } finally {
        btn.disabled = false;
        input.focus();
    }
}

