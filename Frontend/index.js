// Tệp: SOA-Final/Frontend/main.js
// (NỘI DUNG THAY THẾ HOÀN TOÀN)

// --- Helper functions (Hàm hỗ trợ) ---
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

// === BIẾN TOÀN CỤC ===
let token = null;
let loggedInUser = null;
// (MỚI) Biến lưu trạng thái tìm kiếm/lọc
let currentPage = 1;
let currentQuery = null; // (SỬA) Bắt đầu bằng null
let currentDuration = null;
let currentBudget = null;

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
        loggedInUser = JSON.parse(userInfoString);
        updateNavAvatar(loggedInUser.avatar_url);
    } catch (e) {
        handleAutoLogout();
        return;
    }

    setupAvatarDropdown(loggedInUser.role);

    // Lấy form
    const filterForm = document.getElementById("filter-form");

    // Tải dữ liệu ban đầu
    loadPublicItineraries();
    loadSavedItinerariesWidget();
    loadCompanionWidget();

    // Gắn sự kiện cho form
    filterForm.addEventListener("submit", (event) => {
        event.preventDefault();
        console.log("Form submitted - applying filters");

        // Lấy giá trị từ form
        const queryValue = document.getElementById("search-query-input").value;
        const durationSelect = document.getElementById("duration");
        const durationValue = durationSelect.value; // Đây là string
        const budgetInput = document.getElementById("budget");
        const budgetValue = budgetInput.value;

        // Reset về trang 1
        currentPage = 1;

        // Xử lý giá trị rỗng - QUAN TRỌNG: Xử lý string rỗng
        currentQuery = queryValue.trim() || null;

        // durationValue là string, cần xử lý string rỗng
        currentDuration = (durationValue && durationValue !== "") ? parseFloat(durationValue) : null;

        // budgetValue có thể là string rỗng
        currentBudget = (budgetValue && budgetValue !== "") ? parseFloat(budgetValue) : null;

        console.log("Filters after processing:", {
            currentQuery,
            currentDuration,
            currentBudget,
            durationValue: durationValue, // Debug giá trị gốc
            budgetValue: budgetValue      // Debug giá trị gốc
        });

        // Gọi hàm load với bộ lọc
        loadPublicItineraries();
    });
});

// === CHUẨN HÓA CÁC HÀM NAV (Giữ nguyên) ===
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
    avatar.addEventListener("click", (e) => { e.stopPropagation(); dropdownMenu.classList.toggle("open"); });
    window.addEventListener("click", () => { if (dropdownMenu.classList.contains("open")) dropdownMenu.classList.remove("open"); });
    document.getElementById("logout-btn").addEventListener("click", () => {
        localStorage.clear();
        alert("Đăng xuất thành công!");
        window.location.href = "login.html";
    });
}
// === KẾT THÚC HÀM NAV ===


// === HÀM LOGIC GỌI API (SỬA LẠI) ===

async function loadPublicItineraries() {
    const container = document.querySelector(".main-content");
    container.innerHTML = '<h3><i class="fas fa-spinner fa-spin"></i> Đang tải lộ trình...</h3>';

    const formData = new FormData();

    // (SỬA) Kiểm tra 'is not null'
    if (currentQuery) {
        formData.append("query", currentQuery);
    }
    if (currentDuration !== null) {
        formData.append("duration", currentDuration);
    }
    if (currentBudget !== null) {
        formData.append("budget", currentBudget);
    }

    formData.append("page", currentPage);

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/get-public-itineraries", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (res.ok) {
            const data = await res.json();
            let title = "Khám phá lộ trình từ cộng đồng";
            if (currentQuery) {
                title = `Kết quả tìm kiếm cho: "${currentQuery}"`;
            } else if (currentBudget !== null || currentDuration !== null) { // (SỬA) Kiểm tra not null
                title = "Kết quả lọc";
            }

            renderItineraryList(data.itineraries, container, title);
            renderPagination(data.total_pages, data.current_page, container);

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

// (SỬA LẠI) HÀM "Vẽ" DANH SÁCH LỘ TRÌNH
function renderItineraryList(itineraries, container, title) {
    let htmlContent = `<h3>${title}</h3>`;

    if (!itineraries || itineraries.length === 0) {
        container.innerHTML = `<h3>${title}</h3><p class="error-msg" style="color: #555; font-style: italic;">Không tìm thấy lộ trình nào phù hợp.</p>`;
        return;
    }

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
                    <span><i class="fas fa-dollar-sign"></i> ${formatCurrency(itinerary.total_budget || 0)}</span>
                    <span><i class="fas fa-clock"></i> ${(itinerary.total_duration_hours || 0)} giờ</span>
                </div>
            </article>
        `;
    });

    container.innerHTML = htmlContent;
}

// (MỚI) HÀM VẼ PHÂN TRANG
function renderPagination(totalPages, page, container) {
    if (totalPages <= 1) return;

    let paginationHtml = '<div style="margin-top: 20px; text-align: center;">';

    paginationHtml += `
        <button class="cta-button" 
                onclick="changePage(${page - 1})" 
                ${page <= 1 ? 'disabled' : ''}>
            &laquo; Trước
        </button>
    `;
    paginationHtml += `
        <span style="margin: 0 15px;">
            Trang <strong>${page}</strong> / <strong>${totalPages}</strong>
        </span>
    `;
    paginationHtml += `
        <button class="cta-button" 
                onclick="changePage(${page + 1})" 
                ${page >= totalPages ? 'disabled' : ''}>
            Tiếp &raquo;
        </button>
    `;

    paginationHtml += '</div>';
    container.innerHTML += paginationHtml;
}

// (MỚI) Hàm đổi trang
function changePage(page) {
    currentPage = page;
    loadPublicItineraries(); // Tải lại dữ liệu với trang mới
}

// --- CÁC HÀM WIDGET (Giữ nguyên, không thay đổi) ---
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
            handleAutoLogout(); // (SỬA) Gọi logout nếu 401
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        container.innerHTML = `<li>Lỗi tải.</li>`;
        console.error("Lỗi widget saved:", error.message);
    }
}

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
            handleAutoLogout(); // (SỬA) Gọi logout nếu 401
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        container.innerHTML = `<li>Lỗi tải.</li>`;
        console.error("Lỗi widget companion:", error.message);
    }
}