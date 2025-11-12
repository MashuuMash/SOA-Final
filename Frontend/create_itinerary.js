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
    window.location.href = "login.html"; //
}

// === BIẾN TOÀN CỤC CHO TRANG NÀY ===
let token = null;
let timelineLocations = []; // Mảng lưu các địa điểm đã thêm vào timeline (UC05)
let searchResults = [];     // Mảng lưu kết quả tìm kiếm
let map;                    // (MỚI) Biến cho bản đồ
let mapMarkers = [];          // (MỚI) Mảng lưu các ghim (marker)

// === (MỚI) KHỞI TẠO BẢN ĐỒ ===
// (Hàm này được gọi bởi thẻ <script> của Google)
async function initMap() {
    // Tọa độ mặc định (TP. Hồ Chí Minh)
    const position = { lat: 10.7769, lng: 106.6954 }; 
    
    // Import thư viện
    const { Map } = await google.maps.importLibrary("maps");
    
    map = new Map(document.getElementById("map"), {
        zoom: 14,
        center: position,
        mapId: "POCKET_TRIP_MAP_ID"
    });
}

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

    // --- ĐOẠN CODE MỚI (NÂNG CẤP AVATAR) ---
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
            window.location.href = "login.html"; //
        });
    }
    // 3. Gắn sự kiện cho các thành phần của trang
    const searchInput = document.getElementById("location-search-input");
    const saveButton = document.getElementById("save-itinerary-btn");

    // Gõ tìm kiếm (debounce - chờ 500ms sau khi gõ)
    let searchTimeout;
    searchInput.addEventListener("input", () => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            handleLocationSearch(searchInput.value);
        }, 500);
    });

    // Nhấn nút Lưu lộ trình
    saveButton.addEventListener("click", handleSaveItinerary);
});

// === HÀM XỬ LÝ LOGIC ===

// 1. Xử lý tìm kiếm địa điểm (SỬA LẠI API ENDPOINT)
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
        // (SỬA) Gọi endpoint /bff/find-location mới
        const res = await fetch("http://127.0.0.1:8000/bff/find-location", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            searchResults = await res.json();
            renderSearchResults(); // "Vẽ" danh sách
            updateMapMarkers(searchResults, true); // (MỚI) "Vẽ" ghim lên bản đồ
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

// 2. "Vẽ" kết quả tìm kiếm ra (Không đổi)
function renderSearchResults() {
    const resultsContainer = document.getElementById("search-results");
    if (searchResults.length === 0) {
        resultsContainer.innerHTML = '<p class="placeholder">Không tìm thấy địa điểm nào.</p>';
        return;
    }

    resultsContainer.innerHTML = ""; // Xóa kết quả cũ
    searchResults.forEach((loc, index) => {
        resultsContainer.innerHTML += `
            <div class="location-item">
                <div>
                    <p class="location-name">${loc.name}</p>
                    <p class="location-category">(${formatCategory(loc.category)})</p>
                </div>
                <button class="add-btn" data-index="${index}">Thêm</button>
            </div>
        `;
    });

    // Gắn sự kiện cho các nút "Thêm"
    resultsContainer.querySelectorAll(".add-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const index = e.target.dataset.index;
            addLocationToTimeline(searchResults[index]);
        });
    });
}

// 3. (MỚI) Cập nhật ghim (marker) trên bản đồ
async function updateMapMarkers(locations, fitBounds = false) {
    if (!map) return; // Chờ map load xong
    
    const { AdvancedMarkerView } = await google.maps.importLibrary("marker");

    // 3.1. Xóa tất cả marker cũ
    mapMarkers.forEach(marker => marker.map = null);
    mapMarkers = [];
    
    if (locations.length === 0) return;

    const bounds = new google.maps.LatLngBounds();

    // 3.2. Thêm marker mới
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

    // 3.3. Tự động zoom
    if (fitBounds && locations.length > 0) {
        map.fitBounds(bounds);
        // Nếu chỉ có 1 điểm, zoom gần lại
        if (locations.length === 1) {
            map.setZoom(15);
        }
    }
}

// 4. Thêm địa điểm vào Timeline (UC05 - Thêm)
function addLocationToTimeline(location) {
    if (timelineLocations.find(loc => loc.id === location.id)) {
        alert("Địa điểm này đã có trong lộ trình!");
        return;
    }
    
    timelineLocations.push(location);
    renderTimeline();
}

// 5. "Vẽ" lại Timeline (UC05) - (CẬP NHẬT)
function renderTimeline() {
    const timelineContainer = document.getElementById("timeline-locations");
    if (timelineLocations.length === 0) {
        timelineContainer.innerHTML = '<p class="placeholder">Các địa điểm bạn thêm vào sẽ hiện ở đây...</p>';
    } else {
        timelineContainer.innerHTML = ""; // Xóa cũ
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

    // Gắn sự kiện cho các nút "Xóa"
    timelineContainer.querySelectorAll(".remove-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const locationId = parseInt(e.target.dataset.id);
            removeLocationFromTimeline(locationId);
        });
    });
    
    // (MỚI) Cập nhật bản đồ để chỉ hiển thị các điểm trong timeline
    updateMapMarkers(timelineLocations, true);
}

// 6. Xóa địa điểm khỏi Timeline (UC05 - Xóa)
function removeLocationFromTimeline(locationId) {
    timelineLocations = timelineLocations.filter(loc => loc.id !== locationId);
    renderTimeline(); // Tự động vẽ lại timeline và bản đồ
}

// 7. Xử lý LƯU LỘ TRÌNH (UC06) - (Không đổi)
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
            order_index: index //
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
                window.location.href = "index.html"; //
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