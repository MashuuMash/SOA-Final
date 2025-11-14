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
    window.location.href = "login.html"; 
}

// === BIẾN TOÀN CỤC ===
let token = null;
let loggedInUser = null; // (MỚI) Chuẩn hóa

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

    try {
        loggedInUser = JSON.parse(userInfoString); // (SỬA)
        updateNavAvatar(loggedInUser.avatar_url); // (SỬA)
    } catch (e) {
        handleAutoLogout();
        return;
    }
    
    // (SỬA) Gọi hàm mới với 'role'
    setupAvatarDropdown(loggedInUser.role);

    // Lấy container nội dung chính
    const mainContent = document.querySelector(".main-content"); 

    // --- 2. LOGIC CHO UC04: Form gợi ý lộ trình (Không đổi) ---
    const suggestionForm = document.getElementById("suggestion-form"); 
    
    if (suggestionForm && mainContent) {
        suggestionForm.addEventListener("submit", (event) => {
            event.preventDefault(); 
            handleSuggestItinerary(suggestionForm, mainContent); 
        });
    }

    // --- 3. TẢI DANH SÁCH LỘ TRÌNH CÔNG KHAI (UC03) ---
    const searchForm = document.getElementById("search-form"); 
    
    if (searchForm && mainContent) {
        // 3.1. Tải danh sách ban đầu khi mới vào trang
        loadPublicItineraries(null, mainContent); 
        loadSavedItinerariesWidget();
        loadCompanionWidget();
        
        // 3.2. Gắn sự kiện submit cho thanh tìm kiếm
        searchForm.addEventListener("submit", (event) => {
            event.preventDefault();
            const searchInput = document.getElementById("search-query-input");
            loadPublicItineraries(searchInput.value, mainContent); // Gọi lại với query
        });
    }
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
        localStorage.clear(); // (SỬA) Dùng clear() cho an toàn
        alert("Đăng xuất thành công!");
        window.location.href = "login.html";
    });
}
// === KẾT THÚC HÀM NAV ===


// === HÀM LOGIC GỌI API (Giữ nguyên) ===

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

   itineraries.forEach(itinerary => {
        const authorUsername = itinerary.author_username || ""; 
        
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
                        Tác giả: 
                        <a href="profile.html?username=${authorUsername}" class="profile-link">
                            <strong>${itinerary.author_name}</strong>
                        </a>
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
                    <span><i class="fas fa-dollar-sign"></i> ${formatCurrency(loc.estimated_cost || 0)}</span>
                    <span><i class="fas fa-clock"></i> ${(loc.estimated_duration_hours || 0)} giờ</span>
                </div>
            </article>
        `;
    });
    
    htmlContent += `
        <article class="itinerary-card summary-card">
            <h4>TỔNG KẾT LỘ TRÌNH</h4>
            <div class="card-footer">
                <span><i class="fas fa-dollar-sign"></i> <strong>Tổng chi phí: ${formatCurrency(totalCost)}</strong></span>
                <span><i class="fas fa-clock"></i> <strong>Tổng thời gian: ${totalDuration.toFixed(1)} giờ</strong></span>
            </div>
        </article>
    `;

    container.innerHTML = htmlContent;
}

// (MỚI) HÀM 5: Tải Widget Lộ trình đã lưu (UC07)
async function loadSavedItinerariesWidget() {
    const container = document.getElementById("saved-itineraries-widget-list");
    if (!container) return; 

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/get-saved-itineraries", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (res.ok) {
            const itineraries = await res.json();
            
            if (itineraries.length === 0) {
                container.innerHTML = "<li>Bạn chưa lưu lộ trình nào.</li>";
                return;
            }

            container.innerHTML = "";
            itineraries.slice(0, 5).forEach(itinerary => {
                container.innerHTML += `<li><a href="itinerary_detail.html?id=${itinerary.id}">${itinerary.name}</a></li>`;
            });

        } else if (res.status === 401) {
            container.innerHTML = "<li>Lỗi tải danh sách.</li>";
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        container.innerHTML = `<li>Lỗi: ${error.message}</li>`;
    }
}

// (MỚI) HÀM 6: Tải Widget Tìm bạn đồng hành (UC08)
async function loadCompanionWidget() {
    const container = document.getElementById("companion-widget-list");
    if (!container) return; 

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/groups", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (res.ok) {
            const groups = await res.json();
            
            if (groups.length === 0) {
                container.innerHTML = "<li>Chưa có nhóm nào đang mở.</li>";
                return;
            }

            container.innerHTML = "";
            groups.slice(0, 5).forEach(group => {
                const itineraryIcon = group.itinerary_id ? '<i class="fas fa-map-marked-alt" title="Có lộ trình"></i> ' : '';
                container.innerHTML += `
                    <li>
                        <a href="groups.html">${itineraryIcon}${group.group_name}</a>
                        <span class="group-meta">Chủ nhóm: ${group.owner_name}</span>
                        <span class="group-meta" style="font-size: 0.8rem; color: #28a745;">
                            ${group.status === 'waiting' ? 'Đang chờ' : 'Đã bắt đầu'}
                        </span>
                    </li>
                `;
            });

        } else if (res.status === 401) {
            container.innerHTML = "<li>Vui lòng đăng nhập để xem.</li>";
        } else {
            console.error("Lỗi widget nhóm:", (await res.json()).detail);
            container.innerHTML = "<li>Không thể tải danh sách nhóm.</li>";
        }
    } catch (error) {
        console.error("Lỗi kết nối widget:", error);
        container.innerHTML = `<li>Lỗi kết nối.</li>`;
    }
}