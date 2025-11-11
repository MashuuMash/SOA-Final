// === HÀM HỖ TRỢ (Copy từ main.js) ===
function formatCurrency(number) {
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
let timelineLocations = []; // Mảng lưu các địa điểm đã thêm vào timeline (UC05)
let searchResults = [];     // Mảng lưu kết quả tìm kiếm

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

    try {
        const user = JSON.parse(userInfoString);
        document.getElementById("user-fullname").textContent = user.fullname;
    } catch (e) {
        handleAutoLogout();
        return;
    }

    // 2. Gắn sự kiện Đăng xuất
    document.getElementById("logout-btn").addEventListener("click", () => {
        localStorage.removeItem("access_token");
        localStorage.removeItem("user_info");
        alert("Đăng xuất thành công!");
        window.location.href = "login.html";
    });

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

// 1. Xử lý tìm kiếm địa điểm (Tái sử dụng UC03)
async function handleLocationSearch(query) {
    if (query.length < 3) {
        document.getElementById("search-results").innerHTML = '<p class="placeholder">Gõ ít nhất 3 ký tự...</p>';
        return;
    }

    const formData = new FormData();
    formData.append("query", query);

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/search-destination", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            searchResults = await res.json();
            renderSearchResults();
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            document.getElementById("search-results").innerHTML = `<p class="error-msg">${err.detail || "Không tìm thấy"}</p>`;
        }
    } catch (error) {
        console.error("Lỗi tìm kiếm:", error);
    }
}

// 2. "Vẽ" kết quả tìm kiếm ra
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

// 3. Thêm địa điểm vào Timeline (UC05 - Thêm)
function addLocationToTimeline(location) {
    // Kiểm tra trùng lặp
    if (timelineLocations.find(loc => loc.id === location.id)) {
        alert("Địa điểm này đã có trong lộ trình!");
        return;
    }
    
    timelineLocations.push(location);
    renderTimeline();
}

// 4. "Vẽ" lại Timeline (UC05)
function renderTimeline() {
    const timelineContainer = document.getElementById("timeline-locations");
    if (timelineLocations.length === 0) {
        timelineContainer.innerHTML = '<p class="placeholder">Các địa điểm bạn thêm vào sẽ hiện ở đây...</p>';
        return;
    }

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

    // Gắn sự kiện cho các nút "Xóa" (UC05 - Xóa)
    timelineContainer.querySelectorAll(".remove-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const locationId = parseInt(e.target.dataset.id);
            removeLocationFromTimeline(locationId);
        });
    });
}

// 5. Xóa địa điểm khỏi Timeline (UC05 - Xóa)
function removeLocationFromTimeline(locationId) {
    timelineLocations = timelineLocations.filter(loc => loc.id !== locationId);
    renderTimeline();
}

// 6. Xử lý LƯU LỘ TRÌNH (UC06)
async function handleSaveItinerary() {
    const name = document.getElementById("itinerary-name").value;
    const description = document.getElementById("itinerary-description").value;
    const isPublic = document.getElementById("itinerary-public").checked;
    const msgElement = document.getElementById("create-msg");

    // 6.1. Kiểm tra dữ liệu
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

    // 6.2. Chuẩn bị payload (dạng JSON)
    const payload = {
        name: name,
        description: description,
        is_public: isPublic,
        // Tạo mảng địa điểm với thứ tự (UC05)
        locations: timelineLocations.map((loc, index) => ({
            location_id: loc.id,
            order_index: index //
        }))
    };

    // 6.3. Gọi Gateway
    document.getElementById("save-itinerary-btn").disabled = true;
    msgElement.textContent = "Đang lưu...";
    
    try {
        const res = await fetch("http://127.0.0.1:8000/bff/create-itinerary", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json' // QUAN TRỌNG: Gửi JSON, không phải Form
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