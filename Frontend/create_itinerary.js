// === HÀM HỖ TRỢ (Copy từ main.js) ===
function formatCurrency(number) {
    if (typeof number !== 'number') number = 0;
    return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(number);
}
function formatCategory(category) {
    switch(category) {
        case 'food': return 'Ẩm thực';
        case 'sightseeing': return 'Tham quan';
        case 'hotel': return 'Nghỉ ngơi';
        default: return 'Khác';
    }
}
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn. Vui lòng đăng nhập lại.");
    window.location.href = "login.html"; 
}

// === BIẾN TOÀN CỤC CHO TRANG NÀY ===
let token = null;
let loggedInUser = null; // (MỚI)
let timelineLocations = []; 
let searchResults = [];     
let map;                    
let mapMarkers = [];          

async function initMap() {
    const position = { lat: 10.7769, lng: 106.6954 }; 
    const { Map } = await google.maps.importLibrary("maps");
    map = new Map(document.getElementById("map"), {
        zoom: 14,
        center: position,
        mapId: "POCKET_TRIP_MAP_ID"
    });
}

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
        loggedInUser = JSON.parse(userInfoString); // (SỬA)
        updateNavAvatar(loggedInUser.avatar_url); // (SỬA)
    } catch (e) {
        handleAutoLogout();
        return;
    }
    
    // (SỬA) Gọi hàm mới với 'role'
    setupAvatarDropdown(loggedInUser.role);
    
    // 3. Gắn sự kiện cho các thành phần của trang
    const searchInput = document.getElementById("location-search-input");
    const saveButton = document.getElementById("save-itinerary-btn");

    let searchTimeout;
    searchInput.addEventListener("input", () => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            handleLocationSearch(searchInput.value);
        }, 500);
    });

    saveButton.addEventListener("click", handleSaveItinerary);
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


// === HÀM XỬ LÝ LOGIC (Giữ nguyên) ===

async function handleLocationSearch(query) {
    const resultsContainer = document.getElementById("search-results");
    if (query.length < 3) {
        resultsContainer.innerHTML = '<p class="placeholder">Gõ ít nhất 3 ký tự...</p>';
        return;
    }

    resultsContainer.innerHTML = '<p class="placeholder"><i class="fas fa-spinner fa-spin"></i> Đang tìm...</p>';
    
    const formData = new FormData();
    formData.append("query", query);

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/find-location", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            searchResults = await res.json();
            renderSearchResults(); 
            updateMapMarkers(searchResults, true); 
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            resultsContainer.innerHTML = `<p class="error-msg">${err.detail || "Không tìm thấy"}</p>`;
        }
    } catch (error) {
        console.error("Lỗi tìm kiếm:", error);
        resultsContainer.innerHTML = `<p class="error-msg">Lỗi kết nối: ${error.message}</p>`;
    }
}

function renderSearchResults() {
    const resultsContainer = document.getElementById("search-results");
    if (searchResults.length === 0) {
        resultsContainer.innerHTML = '<p class="placeholder">Không tìm thấy địa điểm nào.</p>';
        return;
    }

    resultsContainer.innerHTML = ""; // Xóa kết quả cũ
    const userRole = loggedInUser.role; // Lấy role
    
    searchResults.forEach((loc, index) => {
        
        // (MỚI) Logic nút Edit (UC10)
        let editButton = '';
        if (userRole === 'Contributor' || userRole === 'Moderator') {
            editButton = `
                <a href="edit_destination.html?id=${loc.id}" target="_blank" class="edit-btn" title="Đề xuất chỉnh sửa">
                    <i class="fas fa-edit"></i>
                </a>
            `;
        }

        resultsContainer.innerHTML += `
            <div class="location-item">
                <div style="flex: 1;">
                    <p class="location-name">${loc.name}</p>
                    <p class="location-category">(${formatCategory(loc.category)})</p>
                </div>
                
                <div class="action-btn-group">
                    ${editButton}
                    <button class="report-btn" data-id="${loc.id}" title="Báo cáo">
                        <i class="fas fa-flag"></i>
                    </button>
                    <button class="add-btn" data-index="${index}">Thêm</button>
                </div>
            </div>
        `;
    });

    // Gắn sự kiện (Giữ nguyên)
    resultsContainer.querySelectorAll(".add-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const index = e.target.dataset.index;
            addLocationToTimeline(searchResults[index]);
        });
    });
    resultsContainer.querySelectorAll(".report-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const locationId = parseInt(e.currentTarget.dataset.id);
            handleReportLocation(locationId);
        });
    });
}

async function updateMapMarkers(locations, fitBounds = false) {
    if (!map) return; 
    
    const { AdvancedMarkerView } = await google.maps.importLibrary("marker");

    mapMarkers.forEach(marker => marker.map = null);
    mapMarkers = [];
    
    if (locations.length === 0) return;

    const bounds = new google.maps.LatLngBounds();

    locations.forEach(loc => {
        const position = { lat: parseFloat(loc.latitude), lng: parseFloat(loc.longitude) };
        const marker = new AdvancedMarkerView({
            map: map,
            position: position,
            title: loc.name,
        });
        mapMarkers.push(marker);
        bounds.extend(position);
    });

    if (fitBounds && locations.length > 0) {
        map.fitBounds(bounds);
        if (locations.length === 1) {
            map.setZoom(15);
        }
    }
}

function addLocationToTimeline(location) {
    if (timelineLocations.find(loc => loc.id === location.id)) {
        alert("Địa điểm này đã có trong lộ trình!");
        return;
    }
    
    timelineLocations.push(location);
    renderTimeline();
}

function renderTimeline() {
    const timelineContainer = document.getElementById("timeline-locations");
    if (timelineLocations.length === 0) {
        timelineContainer.innerHTML = '<p class="placeholder">Các địa điểm bạn thêm vào sẽ hiện ở đây...</p>';
    } else {
        timelineContainer.innerHTML = ""; 
        timelineLocations.forEach((loc, index) => {
            timelineContainer.innerHTML += `
                <div class="location-item">
                    <div>
                        <p class="location-name">(${index + 1}) ${loc.name}</p>
                        <p class="location-category">${formatCurrency(loc.estimated_cost)} - ${loc.estimated_duration_hours} giờ</p>
                    </div>
                    <button class="remove-btn" data-id="${loc.id}">Xóa</button>
                </div>
            `;
        });
    }

    timelineContainer.querySelectorAll(".remove-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const locationId = parseInt(e.target.dataset.id);
            removeLocationFromTimeline(locationId);
        });
    });
    
    updateMapMarkers(timelineLocations, true);
}

function removeLocationFromTimeline(locationId) {
    timelineLocations = timelineLocations.filter(loc => loc.id !== locationId);
    renderTimeline(); 
}

async function handleSaveItinerary() {
    const name = document.getElementById("itinerary-name").value;
    const description = document.getElementById("itinerary-description").value;
    const isPublic = document.getElementById("itinerary-public").checked;
    const msgElement = document.getElementById("create-msg");

    if (name.length < 5) {
        msgElement.textContent = "Lỗi: Tên lộ trình phải có ít nhất 5 ký tự.";
        msgElement.style.color = "red";
        return;
    }
    if (timelineLocations.length < 2) {
        msgElement.textContent = "Lỗi: Lộ trình phải có ít nhất 2 địa điểm.";
        msgElement.style.color = "red";
        return;
    }

    const payload = {
        name: name,
        description: description,
        is_public: isPublic,
        locations: timelineLocations.map((loc, index) => ({
            location_id: loc.id,
            order_index: index 
        }))
    };

    document.getElementById("save-itinerary-btn").disabled = true;
    msgElement.textContent = "Đang lưu...";
    
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/create-itinerary", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            msgElement.style.color = "green";
            msgElement.textContent = "Lưu lộ trình thành công! Đang chuyển về trang chủ...";
            setTimeout(() => {
                window.location.href = "index.html"; 
            }, 2000);
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail || "Lỗi không xác định");
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
        document.getElementById("save-itinerary-btn").disabled = false;
    }
}

// (MỚI) HÀM XỬ LÝ BÁO CÁO ĐỊA ĐIỂM (UC11)
async function handleReportLocation(locationId) {
    const reason = prompt("Vui lòng nhập lý do báo cáo địa điểm này (ví dụ: đóng cửa, sai thông tin):");
    if (!reason || reason.length < 5) {
        alert("Lý do báo cáo phải có ít nhất 5 ký tự.");
        return;
    }

    try {
        const payload = {
            report_type: 'location', // Đúng theo CSDL
            location_id: locationId,
            reason: reason,
            group_id: null,
            reported_user_id: null
        };

        // Dùng chung API báo cáo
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