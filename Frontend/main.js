// --- Helper functions (Hàm hỗ trợ) ---

// Định dạng số (ví dụ: 50000 -> 50.000 VNĐ)
function formatCurrency(number) {
    return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(number);
}

// Định dạng category (ví dụ: 'food' -> 'Ẩm thực')
function formatCategory(category) {
    switch(category) {
        case 'food': return 'Ẩm thực';
        case 'sightseeing': return 'Tham quan';
        case 'hotel': return 'Nghỉ ngơi';
        default: return 'Khác';
    }
}

// === HÀM: Xử lý đăng xuất tự động ===
function handleAutoLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    alert("Phiên đăng nhập của bạn đã hết hạn. Vui lòng đăng nhập lại.");
    window.location.href = "login.html"; //
}

// === HÀM: "Vẽ" kết quả ra HTML (Dùng cho cả UC03 và UC04) ===
function renderItineraryResults(locations, container, title) {
    if (!locations || locations.length === 0) {
        container.innerHTML = `<h3>${title}</h3><p class="error-msg">Không tìm thấy địa điểm nào phù hợp.</p>`;
        return;
    }

    let totalCost = 0;
    let totalDuration = 0;
    let htmlContent = `<h3>${title}</h3>`;

    // Tạo HTML cho từng thẻ địa điểm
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
    
    // Chỉ hiển thị thẻ tổng kết nếu có nhiều hơn 1 địa điểm
    if (locations.length > 1) {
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
    }

    // Cập nhật nội dung trang
    container.innerHTML = htmlContent;
    
    // Thêm một chút CSS (Đảm bảo nó không bị lặp lại)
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


// === HÀM CHÍNH: Xử lý logic khi trang được tải ===
document.addEventListener("DOMContentLoaded", () => {
    
    // --- 1. Lấy thông tin đăng nhập ---
    const token = localStorage.getItem("access_token");
    const userInfoString = localStorage.getItem("user_info");

    if (!token || !userInfoString) {
        alert("Vui lòng đăng nhập để tiếp tục.");
        window.location.href = "login.html";
        return;
    }

    let user = null;
    try {
        user = JSON.parse(userInfoString);
        const fullnameSpan = document.getElementById("user-fullname");
        if (fullnameSpan && user.fullname) {
            fullnameSpan.textContent = user.fullname;
        }
    } catch (e) {
        localStorage.clear();
        window.location.href = "login.html";
        return;
    }

    // 1.3. Xử lý nút Đăng xuất
    const logoutBtn = document.getElementById("logout-btn");
    if (logoutBtn) {
        logoutBtn.addEventListener("click", () => {
            localStorage.removeItem("access_token");
            localStorage.removeItem("user_info");
            alert("Đăng xuất thành công!");
            window.location.href = "login.html";
        });
    }

    // Lấy container nội dung chính
    const mainContent = document.querySelector(".main-content"); //

    // --- 2. LOGIC CHO UC04: Form gợi ý lộ trình ---
    const suggestionForm = document.getElementById("suggestion-form"); //
    
    if (suggestionForm && mainContent) {
        suggestionForm.addEventListener("submit", async (event) => {
            event.preventDefault(); 
            
            const submitButton = suggestionForm.querySelector(".cta-button");
            submitButton.disabled = true;
            submitButton.textContent = "Đang tìm...";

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
                    const data = await res.json();
                    renderItineraryResults(data, mainContent, "Lộ trình gợi ý dành cho bạn:");
                } else if (res.status === 401) {
                    handleAutoLogout();
                } else {
                    const data = await res.json();
                    mainContent.innerHTML = `<p class="error-msg">Lỗi: ${data.detail || "Không thể lấy gợi ý."}</p>`;
                }
                
            } catch (error) {
                console.error("Lỗi gọi API gợi ý:", error);
                mainContent.innerHTML = `<p class="error-msg">Lỗi kết nối: Không thể gọi đến service (8000, 8004).</p>`;
            } finally {
                if(submitButton) { 
                    submitButton.disabled = false;
                    submitButton.textContent = "Gợi ý cho tôi!";
                }
            }
        });
    }

    // --- 3. (MỚI) LOGIC CHO UC03: Form tìm kiếm ---
    const searchForm = document.getElementById("search-form"); //
    
    if (searchForm && mainContent) {
        searchForm.addEventListener("submit", async (event) => {
            event.preventDefault(); // Ngăn form tải lại trang
            
            const searchButton = searchForm.querySelector("button");
            const searchInput = document.getElementById("search-query-input");
            
            searchButton.disabled = true;
            
            const formData = new FormData();
            formData.append("query", searchInput.value);

            try {
                const res = await fetch("http://127.0.0.1:8000/bff/search-destination", {
                    method: "POST",
                    headers: { 'Authorization': `Bearer ${token}` },
                    body: formData
                });

                if (res.ok) {
                    const data = await res.json();
                    renderItineraryResults(data, mainContent, `Kết quả tìm kiếm cho: "${searchInput.value}"`);
                } else if (res.status === 401) {
                    handleAutoLogout();
                } else {
                    const data = await res.json();
                    mainContent.innerHTML = `<p class="error-msg">Lỗi: ${data.detail || "Không thể tìm thấy địa điểm."}</p>`;
                }
                
            } catch (error) {
                console.error("Lỗi gọi API tìm kiếm:", error);
                mainContent.innerHTML = `<p class="error-msg">Lỗi kết nối: Không thể gọi đến service (8000, 8004).</p>`;
            } finally {
                searchButton.disabled = false;
            }
        });
    }
});