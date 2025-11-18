// Tệp: SOA-Final/Frontend/my_group.js
// (NỘI DUNG THAY THẾ HOÀN TOÀN)

var polyline = {};
/**
 * Decodes to a [latitude, longitude] coordinates array.
 * This is adapted from the implementation in Project-OSRM.
 *
 * @param {String} str
 * @param {Number} precision
 * @returns {Array}
 *
 */
polyline.decode = function(str, precision) {
    var index = 0,
        lat = 0,
        lng = 0,
        coordinates = [],
        shift = 0,
        result = 0,
        byte = null,
        latitude_change,
        longitude_change,
        factor = Math.pow(10, Number.isInteger(precision) ? precision : 5);
    while (index < str.length) {
        byte = null;
        shift = 0;
        result = 0;
        do {
            byte = str.charCodeAt(index++) - 63;
            result |= (byte & 0x1f) << shift;
            shift += 5;
        } while (byte >= 0x20);
        latitude_change = ((result & 1) ? ~(result >> 1) : (result >> 1));
        shift = result = 0;

        do {
            byte = str.charCodeAt(index++) - 63;
            result |= (byte & 0x1f) << shift;
            shift += 5;
        } while (byte >= 0x20);

        longitude_change = ((result & 1) ? ~(result >> 1) : (result >> 1));
        lat += latitude_change;
        lng += longitude_change;
        coordinates.push([lat / factor, lng / factor]);
    }
    return coordinates;
};
// === BIẾN TOÀN CỤC ===
let token = localStorage.getItem("access_token");
let loggedInUser = null; 
let currentGroup = null;
let map = null; // Biến global cho bản đồ

// (MỚI) Hardcode Map4D API key (Lấy từ key.env)
const MAP4D_API_KEY = "a3f28e37be60c896be742406dd02ec56";

// === (MỚI) HÀM KHỞI TẠO BẢN ĐỒ (CALLBACK TỪ HTML) ===
// Hàm này được gọi bởi script trong my_group.html (dòng 12)
async function initMap() {
    try {
        const position = { lat: 10.7769, lng: 106.6954 }; // Trung tâm TP.HCM
        
        // (SỬA) Khởi tạo map4d.Map
        map = new map4d.Map(document.getElementById("map"), {
            key: MAP4D_API_KEY, // Key phải được khai báo ở đây
            center: position,
            zoom: 12,
            controls: true
        });
        console.log("Map4D khởi tạo thành công.");
    } catch (error) {
        console.error("Lỗi khởi tạo Map4D:", error);
        document.getElementById("map").innerHTML = "Lỗi tải bản đồ. Vui lòng tải lại trang.";
    }
}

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
        
        // (SỬA) Chỉ gọi loadGroupDetails
        // (Hàm initMap sẽ được gọi tự động bởi <script> trong HTML)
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

// (SỬA) Sửa lại hàm setupDropdown (lỗi logic)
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
    
    // Gắn sự kiện (phải gắn lại sau khi innerHTML)
    const avatar = document.getElementById("nav-avatar");
    avatar.addEventListener("click", (e) => { e.stopPropagation(); dropdownMenu.classList.toggle("open"); });
    window.addEventListener("click", () => { if (dropdownMenu.classList.contains("open")) dropdownMenu.classList.remove("open"); });
    
    // Sửa nút logout
    document.getElementById("logout-btn").addEventListener("click", () => {
        localStorage.clear();
        alert("Đăng xuất thành công!");
        window.location.href = "login.html";
    });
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
        
        // (SỬA) Gọi hàm vẽ (thay vì init)
        drawRouteOnMap(data.locations);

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
    
    // (SỬA) Đặt initGroupChat ở đây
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
        // (SỬA) Sử dụng custom_cost và custom_duration_hours (nếu có), nếu không thì dùng estimated
        const cost = loc.custom_cost !== null ? loc.custom_cost : loc.estimated_cost;
        const duration = loc.custom_duration_hours !== null ? loc.custom_duration_hours : loc.estimated_duration_hours;
        
        container.innerHTML += `
            <div class="location-item-simple">
                <div class="location-order">${loc.order_index + 1}</div>
                <div class="location-details">
                    <p class="location-name">${loc.name}</p>
                    <p class="location-meta">${duration} giờ - ${new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(cost)}</p>
                </div>
            </div>
        `;
    });
}

// === (SỬA) HÀM XỬ LÝ BẢN ĐỒ VỚI MAP4D ===

// (SỬA) Hàm này chứa logic vẽ - ĐÃ THÊM LỌC DỮ LIỆU
async function drawRouteOnMap(locations) {
    // Chờ map load
    while (!map) {
        console.log("Đang chờ map API load...");
        await new Promise(resolve => setTimeout(resolve, 100)); 
    }

    // --- BƯỚC QUAN TRỌNG: LỌC BỎ ĐỊA ĐIỂM LỖI (NULL/NaN) ---
    const validLocations = locations.filter(loc => 
        loc.latitude != null && loc.longitude != null &&
        !isNaN(parseFloat(loc.latitude)) && 
        !isNaN(parseFloat(loc.longitude))
    );
    
    console.log("Tổng địa điểm:", locations.length, "| Hợp lệ:", validLocations.length);

    if (!validLocations || validLocations.length === 0) {
        map.setCenter({ lat: 10.7769, lng: 106.6954 });
        map.setZoom(12);
        return;
    }
    
    try {
        // Chỉ dùng validLocations để vẽ
        addLocationMarkers(validLocations);
        
        if (validLocations.length >= 2) {
            await drawMap4DRoute(validLocations);
        } else {
            const singleLocation = validLocations[0];
            map.setCenter({ 
                lat: parseFloat(singleLocation.latitude), 
                lng: parseFloat(singleLocation.longitude) 
            });
            map.setZoom(14);
        }
        
    } catch (error) {
        console.error("Lỗi khi vẽ lộ trình:", error);
    }
}

// Biến theo dõi InfoWindow đang mở (để đóng cái cũ khi mở cái mới)
let currentInfoWindow = null;

// Hàm thêm marker cho các địa điểm (PHIÊN BẢN FIX CHO SDK 2.4)
function addLocationMarkers(locations) {
    locations.forEach((location, index) => {
        // 1. Tạo đối tượng tọa độ Map4D chuẩn
        let lat = parseFloat(location.latitude);
        let lng = parseFloat(location.longitude);
        let position = new map4d.LatLng(lat, lng);

        // 2. Tạo Marker
        const marker = new map4d.Marker({
            position: position,
            title: location.name,
            label: new map4d.MarkerLabel({ text: (index + 1).toString() }) // Label chuẩn v2.4
        });

        // 3. Gắn marker vào bản đồ
        marker.setMap(map);

        // 4. Lưu dữ liệu để dùng cho sự kiện click (nếu cần)
        marker._data = {
            name: location.name,
            description: location.description
        };
    });
    
    console.log(`Đã vẽ ${locations.length} marker lên bản đồ.`);
}

// Hàm vẽ đường đi bằng Map4D Route API
async function drawMap4DRoute(locations) {
    try {
        // Chuẩn bị danh sách tọa độ cho route
        const coordinates = locations.map(loc => 
            `${parseFloat(loc.latitude)},${parseFloat(loc.longitude)}`
        ).join(';');

        // (SỬA) Gọi API Get Route (thay vì Matrix)
        // (Tham khảo: Map4d.pdf, trang 4)
        const origin = locations[0];
        const destination = locations[locations.length - 1];
        const points = locations.slice(1, -1).map(loc => 
            `${parseFloat(loc.latitude)},${parseFloat(loc.longitude)}`
        ).join(';');

        let url = `https://api.map4d.vn/sdk/route?key=${MAP4D_API_KEY}&origin=${origin.latitude},${origin.longitude}&destination=${destination.latitude},${destination.longitude}&mode=motorcycle&language=vi`;
        if (points) {
            url += `&points=${points}`;
        }
        
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error('Lỗi khi gọi Map4D Route API');
        }

        const data = await response.json();
        
        if (data.code !== "ok" || !data.result || !data.result.routes || data.result.routes.length === 0) {
            throw new Error(data.message || 'Lỗi từ Map4D API: Không tìm thấy đường đi');
        }

        const route = data.result.routes[0];

        // Hiển thị thông tin khoảng cách và thời gian
        displayRouteInfo(route, locations.length);
        
        // Vẽ đường đi trên bản đồ
        drawRoutePolyline(route.overviewPolyline);
        
    } catch (error) {
        console.error("Lỗi khi vẽ đường đi:", error);
        // Fallback: vẽ đường thẳng nối các điểm
        drawStraightLineRoute(locations);
    }
}

// Hàm hiển thị thông tin khoảng cách và thời gian
function displayRouteInfo(routeData, locationCount) {
    const totalDistance = routeData.distance.value; // mét
    const totalDuration = routeData.duration.value; // giây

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
        routeInfoDiv.className = "route-summary"; // Dùng class CSS (đã thêm)
        document.getElementById("itinerary-content").insertBefore(routeInfoDiv, document.getElementById("map"));
    }

    document.getElementById("route-info").innerHTML = `
        <h4>Thông tin lộ trình (Ước tính)</h4>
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
                <span>${locationCount} điểm</span>
            </div>
        </div>
    `;
}

// Hàm vẽ đường đi bằng Polyline
// Hàm vẽ đường đi bằng Polyline (ĐÃ SỬA TÊN BIẾN ĐỂ TRÁNH XUNG ĐỘT)
// (SỬA) Hàm vẽ đường đi - Đã đổi tên biến để tránh xung đột
function drawRoutePolyline(encodedPolyline) {
    // 1. Giải mã chuỗi Polyline thành mảng tọa độ
    // 'polyline' ở đây là biến toàn cục (hàm decode) ở đầu file
    const decodedCoords = polyline.decode(encodedPolyline, 5); 

    // 2. Chuyển đổi sang mảng Map4D LatLng
    const path = decodedCoords.map(coord => {
        return new map4d.LatLng(coord[0], coord[1]);
    });

    // 3. Vẽ đường đi (Đặt tên biến là routeLine để không trùng)
    const routeLine = new map4d.Polyline({
        path: path,
        strokeColor: "#4285F4",
        strokeOpacity: 0.8,
        strokeWidth: 5,
        visible: true
    });
    
    // 4. Gắn vào bản đồ
    routeLine.setMap(map);

    // 5. Tự động căn chỉnh bản đồ để thấy toàn bộ lộ trình
    const bounds = new map4d.LatLngBounds();
    path.forEach(latLng => bounds.extend(latLng));
    map.fitBounds(bounds, { padding: 20 }); // Map4D v2 dùng 'padding' thay vì top/right/bottom/left
}

// Hàm dự phòng: vẽ đường thẳng nếu API bị lỗi
function drawStraightLineRoute(locations) {
    const path = locations.map(loc => 
        // (SỬA) Map4D dùng new map4d.LatLng(lat, lng)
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
    map.fitBounds(bounds, { top: 50, right: 50, bottom: 50, left: 50 });

    // Hiển thị thông báo
    if (!document.getElementById("route-info")) {
        const routeInfoDiv = document.createElement("div");
        routeInfoDiv.id = "route-info";
        routeInfoDiv.className = "route-summary";
        document.getElementById("itinerary-content").insertBefore(routeInfoDiv, document.getElementById("map"));
    }

    document.getElementById("route-info").innerHTML = `
        <h4>Thông tin lộ trình (Ước tính)</h4>
        <p style="color: #666; font-size: 14px;">
            <i class="fas fa-info-circle"></i>
            Đang hiển thị đường thẳng (lỗi API Route).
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
        // (SỬA) Cập nhật payload cho API mới
        const payload = {
            report_type: reportType,
            group_id: groupId,
            reported_user_id: reportedUserId,
            reason: reason,
            location_id: null,
            itinerary_id: null,
            reported_comment_id: null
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
    // (SỬA) Xóa polling cũ
    // chatPollingInterval = setInterval(loadMessages, 6000); 

    // Gửi tin nhắn bằng nút hoặc Enter
    document.getElementById("send-message-btn").addEventListener("click", sendMessage);
    document.getElementById("chat-input").addEventListener("keypress", (e) => {
        if (e.key === "Enter") {
            e.preventDefault(); // Ngăn xuống dòng
            sendMessage();
        }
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
        
        if (!data.messages || data.messages.length === 0) return;

        data.messages.forEach(msg => {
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
    if (document.querySelector(`[data-msg-id="${msg.id}"]`)) return;

    const isOwn = msg.user_id === loggedInUser.id;
    const chatDiv = document.getElementById("chat-messages");
    
    // (SỬA) Backend đã trả về format đẹp
    const time = msg.created_at; 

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
            loadMessages(); // (SỬA) Tải tin nhắn mới ngay lập tức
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