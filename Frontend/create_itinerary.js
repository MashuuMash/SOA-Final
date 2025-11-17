// (NỘI DUNG MỚI HOÀN TOÀN CHO: SOA-Final/Frontend/create_itinerary.js)

// === HÀM HỖ TRỢ (Copy từ main.js) ===
function formatCurrency(number) {
    if (typeof number !== 'number') number = 0;
    return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(number);
}
function formatCategory(category) {
    switch (category) {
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
let loggedInUser = null;
let timelineLocations = [];
let searchResults = [];
let map; // (SỬA) Biến bản đồ (giờ là của Map4D)
let mapMarkers = [];


// (MỚI) KHAI BÁO KEY CỦA BẠN TẠI ĐÂY
// Lấy Access Key từ https://map4d.vn/
const MAP4D_KEY = "a3f28e37be60c896be742406dd02ec56";

// === (SỬA) HÀM KHỞI TẠO BẢN ĐỒ MAP4D ===
// (SỬA) HÀM KHỞI TẠO BẢN ĐỒ MAP4D (v2.0)
async function initMap() {
    if (!MAP4D_KEY) {
        console.error("Vui lòng cung cấp Map4D API Key trong create_itinerary.js");
        document.getElementById("map").innerHTML = "Lỗi: Map4D API Key chưa được cấu hình.";
        return;
    }

    const position = { lat: 10.7769, lng: 106.6954 }; // Trung tâm TP.HCM

    // (SỬA) Khởi tạo map4d.Map với 'key'
    map = new map4d.Map(document.getElementById("map"), {
        key: MAP4D_KEY, // Thư viện v2.0 cần key ở đây
        center: position,
        zoom: 14,
        geolocate: true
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
        loggedInUser = JSON.parse(userInfoString);
        updateNavAvatar(loggedInUser.avatar_url);
    } catch (e) {
        handleAutoLogout();
        return;
    }

    setupAvatarDropdown(loggedInUser.role);

    // (MỚI) Listener cho nút "Tìm" (Tìm trong CSDL)
    document.getElementById("search-db-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const query = document.getElementById("search-query-input").value;
        if (query.length < 2) return;

        // Hiển thị loading
        document.getElementById("search-results").innerHTML = '<p class="placeholder">Đang tìm trong CSDL...</p>';
        document.getElementById("deep-search-link").style.display = "none";

        // Gọi API tìm CSDL
        const results = await performSearch(query, "db");
        renderSearchResults(results, "db"); // Hàm render mới

        // Hiển thị link "tìm kiếm sâu"
        document.getElementById("deep-search-link").style.display = "block";
    });

    // (MỚI) Listener cho "Tìm kiếm sâu" (Tìm trên API)
    document.getElementById("deep-search-link").addEventListener("click", async (e) => {
        e.preventDefault();
        const query = document.getElementById("search-query-input").value;
        if (query.length < 2) return;

        // Hiển thị loading
        document.getElementById("search-results").innerHTML = '<p class="placeholder">Đang tìm kiếm sâu (Map4D)...</p>';
        document.getElementById("deep-search-link").style.display = "none";

        // Gọi API tìm Map4D/Google
        const results = await performSearch(query, "api");
        renderSearchResults(results, "api");
    });


    // (GIỮ NGUYÊN) Listener cho nút Save
    document.getElementById("save-itinerary-btn").addEventListener("click", handleSaveItinerary);


    reportForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        // ... (Giữ nguyên logic submit của reportForm) ...
        const msgElement = document.getElementById("report-msg");
        const submitButton = document.getElementById("submit-report-btn");

        const locationId = document.getElementById("report-location-id").value;
        const reason = document.getElementById("report-reason").value;

        if (reason.length < 5) {
            msgElement.style.color = "red";
            msgElement.textContent = "Lý do báo cáo phải có ít nhất 5 ký tự.";
            return;
        }

        submitButton.disabled = true;
        msgElement.textContent = "Đang gửi...";

        try {
            const payload = {
                report_type: 'location',
                location_id: parseInt(locationId),
                reason: reason,
                group_id: null,
                reported_user_id: null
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
                msgElement.style.color = "green";
                msgElement.textContent = "Báo cáo đã được gửi. Cảm ơn bạn!";
                setTimeout(() => {
                    reportModal.style.display = "none";
                }, 2000);
            } else if (res.status === 401) {
                handleAutoLogout();
            } else {
                throw new Error((await res.json()).detail);
            }
        } catch (error) {
            msgElement.style.color = "red";
            msgElement.textContent = `Lỗi: ${error.message}`;
        } finally {
            submitButton.disabled = false;
        }
    });

    // --- (MỚI) Logic cho Details Modal (UC4) ---
    const detailsModal = document.getElementById("details-modal");
    document.getElementById("close-details-modal").onclick = () => {
        detailsModal.style.display = "none";
    }
    window.addEventListener("click", (event) => {
        if (event.target == detailsModal) {
            detailsModal.style.display = "none";
        }
    });

    // === (MỚI) LOGIC CHO EDIT ITEM MODAL (Yêu cầu 5) ===
    const editItemModal = document.getElementById("edit-item-modal");
    const editItemForm = document.getElementById("edit-item-form");

    // 1. Logic nút Close (X)
    document.getElementById("close-edit-modal").onclick = () => {
        editItemModal.style.display = "none";
    }
    
    // 2. Logic đóng khi bấm ra ngoài
    window.addEventListener("click", (event) => {
        if (event.target == editItemModal) {
            editItemModal.style.display = "none";
        }
    });

    // 3. Logic LƯU THAY ĐỔI
    editItemForm.addEventListener("submit", (e) => {
        e.preventDefault();
        
        // Lấy index của item đang sửa
        const index = parseInt(document.getElementById("edit-item-index").value);
        
        // Lấy giá trị mới
        const newCost = parseFloat(document.getElementById("edit-cost").value);
        const newDuration = parseFloat(document.getElementById("edit-duration").value);

        // Cập nhật mảng toàn cục
        timelineLocations[index].custom_cost = newCost;
        timelineLocations[index].custom_duration_hours = newDuration;

        // Vẽ lại timeline
        renderTimeline();

        // Ẩn modal
        editItemModal.style.display = "none";
    });

});

// === (SỬA) CÁC HÀM NAV (Giữ nguyên) ===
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
// === (MỚI) CÁC HÀM TÌM KIẾM MỚI ===

// (MỚI) Hàm gọi API search
async function performSearch(query, source) {
    const resultsContainer = document.getElementById("search-results");

    const formData = new FormData();
    formData.append("query", query);

    // (Tùy chọn) Lấy các giá trị lọc nếu bạn muốn
    // formData.append("category", document.getElementById("filter-category").value);

    // Chọn endpoint dựa trên 'source'
    const url = (source === "db")
        ? "http://127.0.0.1:8000/bff/find-location-db"
        : "http://127.0.0.1:8000/bff/find-location-api"; // (Yêu cầu 3)

    try {
        const res = await fetch(url, {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            return await res.json();
        } else {
            // Nếu lỗi
            const err = await res.json();
            resultsContainer.innerHTML = `<p class="placeholder" style="color: red;">Lỗi: ${err.detail || 'Không rõ'}</p>`;
            return [];
        }

    } catch (e) {
        console.error("Lỗi search:", e);
        resultsContainer.innerHTML = `<p class="placeholder" style="color: red;">Lỗi kết nối server.</p>`;
        return [];
    }
}

// (MỚI) Hàm render kết quả tìm kiếm
function renderSearchResults(locations, source) {
    const container = document.getElementById("search-results");
    if (!locations || locations.length === 0) {
        const msg = (source === "db")
            ? "Không tìm thấy kết quả nào trong CSDL."
            : "Không tìm thấy kết quả nào từ Map4D.";
        container.innerHTML = `<p class="placeholder">${msg}</p>`;
        return;
    }

    container.innerHTML = "";
    locations.forEach(loc => {
        const item = document.createElement('div');
        item.className = 'location-item';
        item.dataset.locationId = loc.id; // Lưu ID vào data-set để click modal
        item.style.cursor = 'pointer';

        item.innerHTML = `
            <div style="flex: 1;">
                <p class="location-name">${loc.name}</p>
                <p class="location-category">(${formatCategory(loc.category)}) ${(loc.description || '').substring(0, 50)}...</p>
            </div>
            <button class="add-btn" data-location-id="${loc.id}" style="padding: 5px 10px; font-size: 0.9rem;">Thêm</button>
        `;
        container.appendChild(item);
    });

    // Gắn sự kiện cho các nút "Thêm"
    container.querySelectorAll('.add-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation(); // Ngăn modal (Yêu cầu 4) kích hoạt
            const locId = parseInt(e.currentTarget.dataset.locationId);
            // Lấy data từ mảng `locations` đã fetch
            const locToAdd = locations.find(l => l.id === locId);

            // Kiểm tra trùng lặp trong timeline
            if (timelineLocations.find(l => l.id === locToAdd.id)) {
                alert("Địa điểm này đã có trong lộ trình!");
            } else {
                addLocationToTimeline(locToAdd); // Hàm này đã có sẵn
            }
        });
    });

    // Gắn sự kiện cho modal (Yêu cầu 4)
    container.querySelectorAll('.location-item').forEach(item => {
        item.addEventListener('click', (e) => {
            const locId = parseInt(e.currentTarget.dataset.locationId);
            const locData = locations.find(l => l.id === locId);
            openDetailsModal(locData);
        });
    });
}

// (MỚI) Hàm mở modal (cho Yêu cầu 4)
function openDetailsModal(location) {
    const detailsModal = document.getElementById("details-modal");
    document.getElementById("modal-location-name").textContent = location.name;
    document.getElementById("modal-location-desc").textContent = location.description || "Không có mô tả chi tiết.";

    const imgEl = document.getElementById("modal-location-image");
    if (location.image_url) { // (Sẽ dùng trong tương lai nếu bạn thêm cột image_url)
        imgEl.src = location.image_url;
        imgEl.style.display = "block";
    } else {
        imgEl.style.display = "none";
    }

    detailsModal.style.display = "block";
}
// (MỚI) Hàm 3: Xử lý khi người dùng nhấp vào một gợi ý
async function handleSuggestionClick(selectedText) {
    const searchInput = document.getElementById("location-search-input");
    const resultsContainer = document.getElementById("search-results");

    // 1. Cập nhật UI
    searchInput.value = ""; // Xóa ô tìm kiếm
    resultsContainer.innerHTML = "";
    resultsContainer.style.display = "none";

    // 2. (QUAN TRỌNG) Gọi API "Tìm kiếm đầy đủ" (find-location)
    // Đây chính là bước kích hoạt logic "Cache-Miss" và "Lưu vào CSDL" của bạn
    const formData = new FormData();
    formData.append("query", selectedText);

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/find-location", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            const locations = await res.json();
            if (locations.length > 0) {
                // (MỚI) Tự động thêm địa điểm đầu tiên vào timeline
                addLocationToTimeline(locations[0]);
            } else {
                alert("Không tìm thấy chi tiết cho địa điểm này.");
            }
        } else {
            alert("Lỗi khi lấy chi tiết địa điểm.");
        }
    } catch (error) {
        alert("Lỗi kết nối: " + error.message);
    }
}

// === (SỬA) HÀM UPDATE BẢN ĐỒ VỚI MARKER CỦA MAP4D ===
async function updateMapMarkers(locations, fitBounds = false) {
    if (!map) return;

    // Xóa marker cũ (Map4D)
    mapMarkers.forEach(marker => marker.setMap(null));
    mapMarkers = [];

    if (locations.length === 0) return;

    // (SỬA) Map4D bounds là một mảng các tọa độ [lat, lng]
    let bounds = [];

    locations.forEach(loc => {
        // Map4D dùng {lat, lng} giống Google
        const position = { lat: parseFloat(loc.latitude), lng: parseFloat(loc.longitude) };

        // (SỬA) Tạo một map4d.Marker
        const marker = new map4d.Marker({
            position: position,
            map: map,
            title: loc.name
            // Bạn có thể tùy chỉnh icon ở đây nếu muốn
            // icon: new map4d.Icon(32, 32, "link_den_icon.png") 
        });

        mapMarkers.push(marker);
        bounds.push(position); // Thêm vị trí vào mảng bounds
    });

    if (fitBounds && locations.length > 0) {
        // (SỬA) Gọi hàm fitBounds của Map4D
        // Tham số thứ 2 là padding (top, right, bottom, left)
        map.fitBounds(bounds, { top: 20, right: 20, bottom: 20, left: 20 });

        if (locations.length === 1) {
            map.setZoom(15);
        }
    }
}

// (Giữ nguyên) Các hàm logic của trang (Timeline, Save)
function addLocationToTimeline(location) {
    location.custom_cost = location.estimated_cost;
    location.custom_duration_hours = location.estimated_duration_hours;

    timelineLocations.push(location);
    renderTimeline();
}

// Tệp: create_itinerary.js

function renderTimeline() {
    const timelineContainer = document.getElementById("timeline-locations");

    if (timelineLocations.length === 0) {
        timelineContainer.innerHTML = '<p class="placeholder" id="itinerary-timeline">Các địa điểm bạn thêm vào sẽ hiện ở đây...</p>'; //
    } else {
        timelineContainer.innerHTML = "";
        timelineLocations.forEach((loc, index) => {

            // (GIỮ NGUYÊN) Luôn dùng giá trị custom
            const cost = loc.custom_cost;
            const duration = loc.custom_duration_hours;

            const itemHtml = `
                <div class="location-item" data-location-id="${loc.id}">
                    
                    <i class="fas fa-times-circle" 
                       data-id="${loc.id}" 
                       class="remove-btn"
                       style="cursor:pointer; color:#dc3545; margin-right: 15px; font-size: 1.1rem;"
                       title="Xóa"></i>
                    
                    <div style="flex: 1;">
                        <p class="location-name">(${index + 1}) ${loc.name}</p>
                        <p class="location-category">${formatCurrency(cost)} - ${duration} giờ</p>
                    </div>
                    
                    <div class="action-btn-group" style="margin-left: auto; display: flex; gap: 5px;">
                        <button class="cta-button edit-btn" data-index="${index}" style="background-color: #6c757d; padding: 5px 10px; font-size: 0.9rem;">Sửa</button>
                        
                        </div>
                </div>
            `;
            timelineContainer.innerHTML += itemHtml;
        });
    }

    // (GIỮ NGUYÊN) Gắn sự kiện cho nút "Xóa" (X)
    timelineContainer.querySelectorAll(".fa-times-circle").forEach(btn => {
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const locationId = parseInt(e.currentTarget.dataset.id);
            removeLocationFromTimeline(locationId);
        });
    });

    // (GIỮ NGUYÊN) Gắn sự kiện cho nút "Sửa"
    timelineContainer.querySelectorAll(".edit-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const index = parseInt(e.currentTarget.dataset.index);
            openEditItemModal(index);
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
            order_index: index,
            // (MỚI) Gửi đi dữ liệu custom
            custom_cost: loc.custom_cost,
            custom_duration_hours: loc.custom_duration_hours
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

// (MỚI) Hàm này MỞ modal và điền dữ liệu cũ vào
function openEditItemModal(index) {
    const loc = timelineLocations[index];
    if (!loc) return;

    // Điền dữ liệu hiện tại của item vào form
    document.getElementById("edit-cost").value = loc.custom_cost;
    document.getElementById("edit-duration").value = loc.custom_duration_hours;

    // Lưu lại index để biết đang sửa item nào
    document.getElementById("edit-item-index").value = index;

    // Xóa thông báo lỗi cũ (nếu có)
    document.getElementById("edit-item-msg").textContent = "";

    // Hiển thị modal
    document.getElementById("edit-item-modal").style.display = "block";
}