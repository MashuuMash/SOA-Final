// --- Helper functions (Hàm hỗ trợ) ---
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

// === BIẾN TOÀN CỤC ===
let token = null;

// === HÀM CHÍNH KHI TẢI TRANG ===
document.addEventListener("DOMContentLoaded", () => {
    
    // --- 1. Lấy thông tin đăng nhập ---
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

    // Lấy container nội dung chính
    const mainContent = document.querySelector(".main-content"); //

    // --- 2. LOGIC CHO UC04: Form gợi ý lộ trình (Không đổi) ---
    const suggestionForm = document.getElementById("suggestion-form"); //
    
    if (suggestionForm && mainContent) {
        suggestionForm.addEventListener("submit", (event) => {
            event.preventDefault(); 
            // Khi form này submit, nó sẽ gọi API và vẽ lại .main-content
            handleSuggestItinerary(suggestionForm, mainContent); 
        });
    }

    // --- 3. (LOGIC MỚI) TẢI DANH SÁCH LỘ TRÌNH CÔNG KHAI (UC03) ---
    // (Đây là logic tìm kiếm mới của bạn)
    const searchForm = document.getElementById("search-form"); //
    
    if (searchForm && mainContent) {
        // 3.1. Tải danh sách ban đầu khi mới vào trang
        loadPublicItineraries(null, mainContent); 
        
        // 3.2. Gắn sự kiện submit cho thanh tìm kiếm
        searchForm.addEventListener("submit", (event) => {
            event.preventDefault();
            const searchInput = document.getElementById("search-query-input");
            loadPublicItineraries(searchInput.value, mainContent); // Gọi lại với query
        });
    }
});

// === HÀM LOGIC GỌI API ===

// (MỚI) HÀM 3: Tải và Lọc danh sách Lộ trình (UC03)
async function loadPublicItineraries(query, container) {
    container.innerHTML = '<h3><i class="fas fa-spinner fa-spin"></i> Đang tải lộ trình...</h3>';
    
    const formData = new FormData();
    if (query) {
        formData.append("query", query);
    }

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/get-public-itineraries", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            const itineraries = await res.json();
            const title = query ? `Kết quả tìm kiếm cho: "${query}"` : "Khám phá lộ trình từ cộng đồng (UC06)";
            renderItineraryList(itineraries, container, title); // "Vẽ" danh sách
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail);
        }
    } catch (error) {
        container.innerHTML = `<p class="error-msg">Lỗi tải lộ trình: ${error.message}</p>`;
    }
}

// (MỚI) HÀM 4: "Vẽ" DANH SÁCH LỘ TRÌNH (List View)
function renderItineraryList(itineraries, container, title) {
    if (!itineraries || itineraries.length === 0) {
        container.innerHTML = `<h3>${title}</h3><p class="error-msg">Không tìm thấy lộ trình nào.</p>`;
        return;
    }

    let htmlContent = `<h3>${title}</h3>`;

    // Tạo HTML cho từng thẻ (card) của LỘ TRÌNH
    itineraries.forEach(itinerary => {
        htmlContent += `
            <article class="itinerary-card">
                <h4>
                    <a href="itinerary_detail.html?id=${itinerary.id}" class="itinerary-link">
                        ${itinerary.name}
                    </a>
                </h4>
                <p>${itinerary.description || "Chưa có mô tả."}</p>
                <div class="card-footer">
                    <span>
                        <i class="fas fa-user"></i> 
                        Tác giả: <strong>${itinerary.author_name}</strong>
                    </span>
                    </div>
            </article>
        `;
    });

    container.innerHTML = htmlContent;
}

// (CŨ) HÀM 2: Gợi ý lộ trình (UC04)
async function handleSuggestItinerary(form, container) {
    const submitButton = form.querySelector(".cta-button");
    submitButton.disabled = true;
    submitButton.textContent = "Đang tìm...";
    
    // Xóa kết quả (danh sách lộ trình) cũ
    container.innerHTML = '<h3>Kết quả gợi ý cho bạn</h3>';

    const duration = document.getElementById("duration").value;
    const budget = document.getElementById("budget").value;

    const formData = new FormData();
    const durationValue = parseFloat(duration.replace('h', ''));
    
    formData.append("duration", durationValue);
    formData.append("budget", parseFloat(budget));

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/suggest-itinerary", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            const locations = await res.json();
            // "Vẽ" chi tiết các ĐỊA ĐIỂM (Detail View)
            renderSuggestedLocations(locations, container, "Lộ trình gợi ý dành cho bạn:");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail);
        }
    } catch (error) {
        container.innerHTML = `<p class="error-msg">Lỗi: ${error.message || "Không thể lấy gợi ý."}</p>`;
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Gợi ý cho tôi!";
    }
}

// (CŨ - Đổi tên) HÀM "Vẽ" CHI TIẾT CÁC ĐỊA ĐIỂM (Detail View)
// (Đổi tên từ renderItineraryResults -> renderSuggestedLocations)
function renderSuggestedLocations(locations, container, title) {
    if (!locations || locations.length === 0) {
        container.innerHTML = `<h3>${title}</h3><p class="error-msg">Không tìm thấy địa điểm nào phù hợp.</p>`;
        return;
    }

    let totalCost = 0;
    let totalDuration = 0;
    let htmlContent = `<h3>${title}</h3>`;

    locations.forEach(loc => {
        totalCost += (loc.estimated_cost || 0);
        totalDuration += (loc.estimated_duration_hours || 0);
        
        htmlContent += `
            <article class="itinerary-card">
                <h4>(${formatCategory(loc.category)}) ${loc.name}</h4>
                <p>${loc.description || "Chưa có mô tả."}</p>
                <div class="card-footer">
                    <span>
                        <i class="fas fa-dollar-sign"></i> 
                        ${formatCurrency(loc.estimated_cost || 0)}
                    </span>
                    <span>
                        <i class="fas fa-clock"></i> 
                        ${(loc.estimated_duration_hours || 0)} giờ
                    </span>
                </div>
            </article>
        `;
    });
    
    htmlContent += `
        <article class="itinerary-card summary-card">
            <h4>TỔNG KẾT LỘ TRÌNH</h4>
            <div class="card-footer">
                <span>
                    <i class="fas fa-dollar-sign"></i> 
                    <strong>Tổng chi phí: ${formatCurrency(totalCost)}</strong>
                </span>
                <span>
                    <i class="fas fa-clock"></i> 
                    <strong>Tổng thời gian: ${totalDuration.toFixed(1)} giờ</strong>
                </span>
            </div>
        </article>
    `;

    container.innerHTML = htmlContent;
    
    if (!document.getElementById('custom-card-styles')) {
        const style = document.createElement('style');
        style.id = 'custom-card-styles';
        style.innerHTML = `
            .summary-card { background-color: #e6f7ff; border: 1px solid #007bff; }
            .error-msg { color: red; font-weight: bold; }
        `;
        document.head.appendChild(style);
    }
}