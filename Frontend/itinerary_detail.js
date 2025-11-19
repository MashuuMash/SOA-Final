// Tệp: SOA-Final/Frontend/itinerary_detail.js
// (PHIÊN BẢN ĐÃ FIX LỖI NULL VÀ CẬP NHẬT RATING)

// === HÀM HỖ TRỢ ===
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
let currentItineraryId = null;
let currentItineraryData = null;
let allReviewsData = []; // Lưu toàn bộ review tải về
let currentReviewPage = 1;
const REVIEWS_PER_PAGE = 3;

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

    // Lấy ID từ URL
    const urlParams = new URLSearchParams(window.location.search);
    currentItineraryId = urlParams.get('id');

    if (!currentItineraryId) {
        alert("Không tìm thấy ID lộ trình.");
        window.location.href = "index.html";
        return;
    }

    // Tải dữ liệu chi tiết
    loadItineraryDetails(currentItineraryId);

    // Gắn sự kiện
    document.getElementById("save-favorite-btn").addEventListener("click", handleSaveItinerary);
    document.getElementById("review-form").addEventListener("submit", handlePostReview); // Form review
    document.getElementById("copy-itinerary-btn").addEventListener("click", handleCopyItinerary);

    setupModalListeners();
});

// === CÁC HÀM NAV ===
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
        <a href="profile.html" class="dropdown-item"><i class="fas fa-user"></i> Trang cá nhân</a>
    `;

    if (role === 'Contributor' || role === 'Moderator') {
        menuHtml += `<a href="add_destination.html" class="dropdown-item"><i class="fas fa-map-marker-alt"></i> Đóng góp Địa điểm</a>`;
    }

    menuHtml += `<button id="logout-btn" class="dropdown-item"><i class="fas fa-sign-out-alt"></i> Đăng xuất</button>`;
    dropdownMenu.innerHTML = menuHtml;

    const avatar = document.getElementById("nav-avatar");
    // Reset listener cũ bằng cloneNode
    const newAvatar = avatar.cloneNode(true);
    avatar.parentNode.replaceChild(newAvatar, avatar);

    newAvatar.addEventListener("click", (e) => {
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

// === HÀM TẢI DỮ LIỆU ===
async function loadItineraryDetails(id) {
    try {
        const res = await fetch(`http://127.0.0.1:8000/bff/itinerary-details/${id}`, {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (res.ok) {
            const data = await res.json();
            currentItineraryData = data;

            // Render các phần
            renderDetails(data.info);
            renderTimeline(data.locations);
            renderReviews(data.comments); // (SỬA) Gọi hàm renderReviews mới

        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail || "Không thể tải chi tiết lộ trình.");
        }
    } catch (error) {
        document.querySelector(".detail-container").innerHTML = `<p class="error-msg">Lỗi: ${error.message}</p>`;
    }
}

// === CÁC HÀM RENDER ===

// 1. Render Thông tin chung & Rating trung bình
function renderDetails(info) {
    document.getElementById("itinerary-name").textContent = info.name;

    const authorUsername = info.author_username || "";
    const authorEl = document.getElementById("itinerary-author");

    authorEl.innerHTML = `
        Tác giả: 
        <a href="profile.html?username=${authorUsername}" class="profile-link">
            <strong>${info.author_name}</strong>
        </a>
    `;

    // (SỬA LỖI KHỞI TẠO) Khai báo ratingHtml trước khi dùng
    const ratingHtml = `
        <div class="rating-container" style="margin: 10px 0;">
            <span style="font-size: 1.5rem; font-weight:bold; color:#333;">${parseFloat(info.avg_rating).toFixed(1)}</span>
            ${generateStars(Math.round(info.avg_rating))}
            <span style="color:#666; font-size: 0.9rem;">(${info.review_count} đánh giá)</span>
        </div>
    `;

    // Xóa rating cũ nếu có để tránh trùng lặp
    if (authorEl.nextElementSibling && authorEl.nextElementSibling.classList.contains('rating-container')) {
        authorEl.nextElementSibling.remove();
    }
    authorEl.insertAdjacentHTML('afterend', ratingHtml);

    document.getElementById("itinerary-description").textContent = info.description || "Chưa có mô tả.";

    const saveBtn = document.getElementById("save-favorite-btn");
    if (info.is_saved_by_user) {
        saveBtn.textContent = "Đã lưu vào yêu thích";
        saveBtn.disabled = true;
        saveBtn.classList.add("saved");
    }
}

// 2. Render Timeline
function renderTimeline(locations) {
    const container = document.getElementById("timeline-locations");
    if (!locations || locations.length === 0) {
        container.innerHTML = "<h4>Lộ trình này chưa có địa điểm nào.</h4>";
        return;
    }

    container.innerHTML = "<h3>Timeline Lộ trình</h3>";
    locations.forEach(loc => {
        // Nút báo cáo địa điểm
        let reportButton = `
            <span class="comment-actions">
                <a href="#" class="comment-report-btn" 
                   onclick="event.preventDefault(); handleReportLocation(${loc.id});">
                   <i class="fas fa-flag"></i> Báo cáo địa điểm
                </a>
            </span>
        `;

        container.innerHTML += `
            <div class="location-item">
                <div class="location-item-order">${loc.order_index + 1}</div>
                <div style="flex: 1;"> 
                    <p class="location-name">${loc.name}</p>
                    <p class="location-category">
                        (${formatCategory(loc.category)}) - 
                        ${formatCurrency(loc.estimated_cost)} - 
                        ${loc.estimated_duration_hours} giờ
                    </p>
                </div>
                ${reportButton} 
            </div>
        `;
    });
}

// 3. Render Reviews (Thay thế renderComments cũ)
function renderReviews(reviews) {
    const countElement = document.getElementById("review-count");
    const container = document.getElementById("reviews-list");
    const controls = document.getElementById("review-pagination-controls");

    if (countElement) countElement.textContent = reviews.length;

    // 1. Lưu dữ liệu và reset
    allReviewsData = reviews;
    currentReviewPage = 1;
    container.innerHTML = "";

    if (!reviews || reviews.length === 0) {
        container.innerHTML = "<p style='color: #777; font-style: italic; width: 100%;'>Chưa có đánh giá nào. Hãy là người đầu tiên đánh giá!</p>";
        controls.style.display = "none";
        return;
    }

    // 2. Thiết lập điều khiển nếu có nhiều hơn 3 review
    if (reviews.length > REVIEWS_PER_PAGE) {
        controls.style.display = "flex";
    } else {
        controls.style.display = "none";
    }

    // 3. Vẽ trang đầu tiên
    displayReviewsForPage(currentReviewPage);
}
function displayReviewsForPage(page) {
    const container = document.getElementById("reviews-list");
    container.innerHTML = "";

    // Tính toán slice
    const start = (page - 1) * REVIEWS_PER_PAGE;
    const end = start + REVIEWS_PER_PAGE;

    const reviewsToDisplay = allReviewsData.slice(start, end);

    reviewsToDisplay.forEach(rev => {
        const authorUsername = rev.author_username || "";

        let reportButton = '';
        if (loggedInUser && loggedInUser.username !== authorUsername) {
            reportButton = `
                <a href="#" class="comment-report-btn" 
                   onclick="event.preventDefault(); handleReportReview(${rev.id});">
                   <i class="fas fa-flag"></i>
                </a>
            `;
        }

        // --- Cấu trúc HTML Card mới (sử dụng class CSS mới) ---
        container.innerHTML += `
    <div class="comment-card" onclick="openReviewDetailModal(${rev.id})"> 
        <div class="comment-header">
            <img src="${rev.author_avatar || 'images/default-avatar.png'}" 
                 style="width: 40px; height: 40px; border-radius: 50%; margin-right: 10px; object-fit: cover;">
            
            <div style="flex-grow: 1;">
                <p class="comment-author" style="margin: 0; font-weight: bold; color: #0056b3;">
                    <a href="profile.html?username=${authorUsername}" class="profile-link" style="text-decoration: none; color: inherit;">
                        ${rev.author_name}
                    </a>
                </p>
                <div style="line-height: 1;">${generateStars(rev.rating)}</div>
            </div>
            ${reportButton}
        </div>
        
        <p class="comment-body" title="${rev.content}">${rev.content}</p>
        
        <p class="comment-date-time">
            ${new Date(rev.created_at).toLocaleString('vi-VN')}
        </p>
    </div>
`;
    });

    // Cập nhật nút điều hướng sau khi render
    updatePaginationButtons();
}

// Hàm xử lý chuyển trang (Gắn vào nút onclick trong HTML)
function changeReviewPage(direction) {
    const totalPages = Math.ceil(allReviewsData.length / REVIEWS_PER_PAGE);
    const newPage = currentReviewPage + direction;

    if (newPage >= 1 && newPage <= totalPages) {
        currentReviewPage = newPage;
        displayReviewsForPage(currentReviewPage);
    }
}

// Hàm cập nhật trạng thái nút (disabled, số trang)
function updatePaginationButtons() {
    const totalPages = Math.ceil(allReviewsData.length / REVIEWS_PER_PAGE);

    document.getElementById("review-page-indicator").textContent = `${currentReviewPage}/${totalPages}`;

    document.getElementById("btn-prev-review").disabled = (currentReviewPage === 1);
    document.getElementById("btn-next-review").disabled = (currentReviewPage === totalPages);
}
// Hàm tạo sao (cho cả renderDetails và renderReviews)
function generateStars(rating) {
    let html = '<span class="stars-display" style="color: #ffc107; font-size: 0.9rem;">';
    for (let i = 1; i <= 5; i++) {
        if (i <= rating) {
            html += '<i class="fas fa-star"></i>';
        } else {
            html += '<i class="far fa-star" style="color: #ccc;"></i>';
        }
    }
    html += '</span>';
    return html;
}

async function handlePostReview(event) {
    event.preventDefault();

    const contentInput = document.getElementById("review-content");
    const content = contentInput.value.trim();
    const msgElement = document.getElementById("detail-msg");

    // Lấy giá trị sao
    const ratingInput = document.querySelector('input[name="rating"]:checked');

    if (!ratingInput) {
        alert("Vui lòng chọn số sao đánh giá!");
        return;
    }

    const rating = parseInt(ratingInput.value);
    const submitBtn = event.target.querySelector('button[type="submit"]');

    submitBtn.disabled = true;
    submitBtn.textContent = "Đang gửi...";

    // --- SỬA ĐỔI: Sử dụng FormData thay vì JSON ---
    const formData = new FormData();
    formData.append("itinerary_id", currentItineraryId);
    formData.append("content", content);
    formData.append("rating", rating);

    // Lấy file từ input (nếu có)
    const imageInput = document.getElementById("review-images");
    if (imageInput && imageInput.files.length > 0) {
        for (let i = 0; i < imageInput.files.length; i++) {
            formData.append("images", imageInput.files[i]);
        }
    }

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/post-review", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`
                // QUAN TRỌNG: Không được set 'Content-Type': 'application/json'
                // Để trình duyệt tự động set multipart/form-data kèm boundary
            },
            body: formData
        });

        if (res.ok) {
            msgElement.textContent = "Đánh giá thành công!";
            msgElement.style.color = "green";

            contentInput.value = "";
            document.getElementById("star5").checked = true;
            if (imageInput) imageInput.value = ""; // Reset input file
            document.getElementById("image-preview-container").innerHTML = ""; // Xóa preview ảnh

            // Tải lại trang để thấy review mới
            loadItineraryDetails(currentItineraryId);

        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            // Xử lý hiển thị lỗi đẹp hơn nếu server trả về object
            let errorMsg = err.detail;
            if (typeof errorMsg === 'object') {
                errorMsg = "Dữ liệu không hợp lệ (Vui lòng kiểm tra lại thông tin).";
                console.error("Validation Error:", err.detail);
            }
            throw new Error(errorMsg || "Lỗi khi gửi đánh giá.");
        }
    } catch (e) {
        msgElement.textContent = `Lỗi: ${e.message}`;
        msgElement.style.color = "red";
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Gửi Đánh giá";
    }
}

async function handleReportReview(reviewId) {
    const reason = prompt("Vui lòng nhập lý do báo cáo đánh giá này:");
    if (!reason || reason.length < 5) {
        alert("Lý do báo cáo phải có ít nhất 5 ký tự.");
        return;
    }

    try {
        const payload = {
            review_id: reviewId, // Backend mong đợi review_id
            reason: reason
        };

        // Gọi API báo cáo review (đã sửa trong backend)
        const res = await fetch("http://127.0.0.1:8000/bff/reports/review", { // URL endpoint mới nếu có, hoặc dùng chung
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            alert("Báo cáo đã được gửi. Cảm ơn bạn!");
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        alert(`Lỗi: ${error.message}`);
    }
}

async function handleSaveItinerary() {
    const saveBtn = document.getElementById("save-favorite-btn");
    saveBtn.disabled = true;

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/save-favorite", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ itinerary_id: currentItineraryId })
        });

        if (res.ok) {
            saveBtn.textContent = "Đã lưu thành công!";
            saveBtn.classList.add("saved");
        } else if (res.status === 401) {
            handleAutoLogout();
        } else {
            const err = await res.json();
            throw new Error(err.detail);
        }
    } catch (error) {
        alert(`Lỗi: ${error.message}`);
        saveBtn.disabled = false;
    }
}

function handleCopyItinerary() {
    if (!currentItineraryData) {
        alert("Lỗi: Dữ liệu chưa tải xong.");
        return;
    }

    // [MỚI] Gọi API để báo cáo hành động Copy (Cộng điểm cho tác giả)
    // Chúng ta gọi ngầm (không cần await để chặn UI) hoặc await nhanh
    try {
        fetch("http://127.0.0.1:8000/bff/track-copy", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ itinerary_id: currentItineraryId })
        }).then(res => console.log("Đã ghi nhận copy point"));
    } catch (e) {
        console.log("Lỗi track copy", e);
    }
    
    const dataToCopy = {
        name: currentItineraryData.info.name + " (Bản sao)",
        description: currentItineraryData.info.description,
        locations: currentItineraryData.locations.map(loc => ({
            id: loc.id,
            name: loc.name,
            description: loc.description,
            image_url: loc.image_url,
            latitude: loc.latitude,
            longitude: loc.longitude,
            estimated_cost: loc.estimated_cost,
            estimated_duration_hours: loc.estimated_duration_hours,
            category: loc.category,
            custom_cost: loc.estimated_cost,
            custom_duration_hours: loc.estimated_duration_hours,
            custom_category: loc.category
        }))
    };

    sessionStorage.setItem("itineraryToCopy", JSON.stringify(dataToCopy));
    window.location.href = "create_itinerary.html";
}

// Báo cáo địa điểm
async function handleReportLocation(locationId) {
    const reason = prompt("Lý do báo cáo địa điểm này?");
    if (!reason || reason.length < 5) {
        alert("Lý do quá ngắn.");
        return;
    }
    try {
        const payload = {
            report_type: 'location',
            location_id: locationId,
            reason: reason
        };
        const res = await fetch("http://127.0.0.1:8000/bff/reports/create", {
            method: "POST",
            headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (res.ok) alert("Đã gửi báo cáo.");
        else throw new Error((await res.json()).detail);
    } catch (e) { alert(e.message); }
}

// Tệp: itinerary_detail.js

// === THÊM HÀM MỚI: XỬ LÝ MODAL CHI TIẾT REVIEW ===

function openReviewDetailModal(reviewId) {
    // Tìm review từ dữ liệu toàn cục đã lưu
    const review = allReviewsData.find(r => r.id === reviewId);
    if (!review) return;

    const modal = document.getElementById("review-detail-modal");
    const modalAvatar = document.getElementById("modal-author-avatar");
    const modalName = document.getElementById("modal-author-name");
    const modalRating = document.getElementById("modal-rating-stars");
    const modalContent = document.getElementById("modal-review-content");
    const modalImages = document.getElementById("modal-review-images");

    // 1. Điền thông tin tác giả và rating
    modalAvatar.src = review.author_avatar || 'images/default-avatar.png';
    modalName.textContent = review.author_name;
    modalRating.innerHTML = generateStars(review.rating); // Tái sử dụng hàm vẽ sao

    // 2. Điền nội dung review
    modalContent.textContent = review.content;

    // 3. Điền ảnh (Lưu ý: review.images là một mảng được xử lý ở backend)
    modalImages.innerHTML = "";
    if (review.images && review.images.length > 0) {
        review.images.forEach(imgUrl => {
            modalImages.innerHTML += `<img src="${imgUrl}" class="review-full-img" alt="Review Image">`;
        });
    } else {
        modalImages.innerHTML = "<p style='color:#777; font-style:italic;'>Không có ảnh đính kèm.</p>";
    }

    // 4. Hiển thị Modal
    modal.style.display = 'block';
}

function setupModalListeners() {
    const modal = document.getElementById("review-detail-modal");
    const closeModalBtn = document.getElementById("close-review-modal");

    if (closeModalBtn) {
        closeModalBtn.onclick = () => { modal.style.display = 'none'; };
    }

    // Đóng khi click ra ngoài vùng modal
    window.addEventListener('click', (event) => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
}