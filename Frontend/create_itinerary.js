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
let searchTimeout;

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

    // (MỚI) Gọi initMap() thủ công
    // vì chúng ta đã xóa 'callback' khỏi thẻ script

    // 3. Gắn sự kiện cho các thành phần của trang
    const searchInput = document.getElementById("location-search-input");
    const saveButton = document.getElementById("save-itinerary-btn");
    searchInput.addEventListener("input", () => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            // (SỬA) Gọi trực tiếp autosuggest thay vì triggerSearch
            handleAutoSuggest(searchInput.value);
        }, 500);
    });

    saveButton.addEventListener("click", handleSaveItinerary);

    // (THÊM VÀO BÊN TRONG DOMContentLoaded)

    // --- Logic cho Report Modal (UC11) ---
    const reportModal = document.getElementById("report-modal");
    const closeReportBtn = document.getElementById("close-report-modal");
    const reportForm = document.getElementById("report-form");

    closeReportBtn.onclick = () => { reportModal.style.display = "none"; }

    // (Đóng modal khi nhấp ra ngoài)
    window.addEventListener("click", (event) => {
        if (event.target == reportModal) {
            reportModal.style.display = "none";
        }
    });

    reportForm.addEventListener("submit", async (e) => {
        e.preventDefault();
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
    // --- Kết thúc logic Report Modal ---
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
// === KẾT THÚC HÀM NAV ===
// (MỚI) Hàm 1: Gọi API AutoSuggest
async function handleAutoSuggest(query) {
    const resultsContainer = document.getElementById("search-results");
    const formData = new FormData();
    formData.append("query", query);

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/autosuggest", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            const suggestions = await res.json();
            console.log("API Response:", suggestions); // Debug
            
            // API trả về trực tiếp mảng, không có wrapper 'result'
            renderSuggestions(suggestions);
        } else {
            resultsContainer.innerHTML = '<div class="suggestion-item" style="color: #888;">Lỗi khi tải gợi ý.</div>';
            resultsContainer.style.display = "block";
        }
    } catch (error) {
        console.error("Lỗi autosuggest:", error);
        resultsContainer.innerHTML = '<div class="suggestion-item" style="color: #888;">Lỗi kết nối.</div>';
        resultsContainer.style.display = "block";
    }
}

function renderSuggestions(suggestions) {
    const resultsContainer = document.getElementById("search-results");

    console.log("Rendering suggestions:", suggestions); // Debug

    // Kiểm tra trực tiếp mảng suggestions
    if (!suggestions || !Array.isArray(suggestions) || suggestions.length === 0) {
        resultsContainer.innerHTML = '<div class="suggestion-item" style="color: #888;">Không tìm thấy gợi ý.</div>';
        resultsContainer.style.display = "block";
        return;
    }

    resultsContainer.innerHTML = ""; // Xóa gợi ý cũ
    
    suggestions.forEach(sug => {
        const item = document.createElement("div");
        item.className = "suggestion-item";
        
        // Tạo HTML structure cho mỗi suggestion
        item.innerHTML = `
            <div style="font-weight: bold; margin-bottom: 2px;">${escapeHtml(sug.name)}</div>
            <div style="color: #666; font-size: 0.9em; margin-bottom: 2px;">
                ${sug.types && sug.types.length > 0 ? formatTypes(sug.types) : 'Không có loại'}
            </div>
            <div style="color: #888; font-size: 0.85em;">${escapeHtml(sug.address || 'Không có địa chỉ')}</div>
        `;

        // Gắn sự kiện click
        item.onclick = () => {
            handleSuggestionClick(sug);
        };
        
        resultsContainer.appendChild(item);
    });
    resultsContainer.style.display = "block"; // Hiển thị dropdown
}

// Helper function để format types cho đẹp hơn
function formatTypes(types) {
    if (!types || !Array.isArray(types)) return '';
    
    return types.map(type => {
        // Chuyển đổi từ admin_level_3 thành tên dễ đọc
        switch(type) {
            case 'admin_level_3':
                return 'Quận/Huyện';
            case 'admin_level_4':
                return 'Phường/Xã';
            default:
                return type;
        }
    }).join(', ');
}

// Helper function để tránh XSS
function escapeHtml(unsafe) {
    if (unsafe === null || unsafe === undefined) return '';
    return unsafe
        .toString()
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function handleSuggestionClick(suggestion) {
    console.log("Selected suggestion:", suggestion);
    
    // Điền vào ô tìm kiếm
    const searchInput = document.getElementById("search-input");
    searchInput.value = suggestion.name;
    
    // Ẩn dropdown
    const resultsContainer = document.getElementById("search-results");
    resultsContainer.style.display = "none";
    
    // Có thể thêm xử lý khác như hiển thị trên bản đồ
    // suggestion.location.lat, suggestion.location.lng
    if (suggestion.location) {
        console.log(`Vị trí: ${suggestion.location.lat}, ${suggestion.location.lng}`);
        // Thêm code để di chuyển bản đồ đến vị trí này nếu cần
    }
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
    if (timelineLocations.find(loc => loc.id === location.id)) {
        alert("Địa điểm này đã có trong lộ trình!");
        return;
    }

    timelineLocations.push(location);
    renderTimeline();
}

// (THAY THẾ) hàm renderTimeline
function renderTimeline() {
    const timelineContainer = document.getElementById("timeline-locations");
    if (timelineLocations.length === 0) {
        timelineContainer.innerHTML = '<p class="placeholder">Các địa điểm bạn thêm vào sẽ hiện ở đây...</p>';
    } else {
        timelineContainer.innerHTML = "";
        timelineLocations.forEach((loc, index) => {
            container.innerHTML += `
                <div class="location-item">
                    <div>
                        <p class="location-name">(${index + 1}) ${loc.name}</p>
                        <p class="location-category">${formatCurrency(loc.estimated_cost)} - ${loc.estimated_duration_hours} giờ</p>
                    </div>
                    
                    <div class="action-btn-group">
                        <button class="report-btn" data-id="${loc.id}" title="Báo cáo">
                            <i class="fas fa-flag"></i>
                        </button>
                        <button class="remove-btn" data-id="${loc.id}">Xóa</button>
                    </div>
                </div>
            `;
        });
    }

    // (SỬA) Gắn sự kiện cho cả 2 nút
    timelineContainer.querySelectorAll(".remove-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const locationId = parseInt(e.currentTarget.dataset.id); // Dùng currentTarget
            removeLocationFromTimeline(locationId);
        });
    });

    // (MỚI) Gắn sự kiện cho nút báo cáo trong timeline
    timelineContainer.querySelectorAll(".report-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const locationId = parseInt(e.currentTarget.dataset.id);
            handleReportLocation(locationId); // Gọi hàm modal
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

// (THAY THẾ) Hàm handleReportLocation cũ
// (THAY THẾ) hàm handleReportLocation
function handleReportLocation(locationId) {
    const modal = document.getElementById("report-modal");

    // (SỬA) Chỉ tìm trong timelineLocations
    const location = timelineLocations.find(loc => loc.id === locationId);

    if (!location) {
        alert("Lỗi: Không tìm thấy thông tin địa điểm.");
        return;
    }

    // Điền thông tin vào modal
    document.getElementById("report-location-name").textContent = location.name;
    document.getElementById("report-location-id").value = location.id;
    document.getElementById("report-reason").value = "";
    document.getElementById("report-msg").textContent = "";

    modal.style.display = "block";
}