// === BIẾN TOÀN CỤC ===
let token = null;
let adminUser = null;

document.addEventListener("DOMContentLoaded", () => {
    token = localStorage.getItem("access_token");
    const userInfoString = localStorage.getItem("user_info");

    // 1. KIỂM TRA ĐĂNG NHẬP VÀ PHÂN QUYỀN
    if (!token || !userInfoString) {
        alert("Vui lòng đăng nhập.");
        window.location.href = "login.html";
        return;
    }
    
    try {
        adminUser = JSON.parse(userInfoString);
        if (adminUser.role !== 'Moderator') {
            alert("Bạn không có quyền truy cập trang Moderator.");
            window.location.href = "index.html";
            return;
        }
    } catch (e) {
        localStorage.clear();
        window.location.href = "login.html";
        return;
    }

    // 2. Chạy ứng dụng Moderator
    document.getElementById("admin-username").textContent = `Chào, ${adminUser.username}`;
    document.getElementById("logout-btn").addEventListener("click", () => {
        localStorage.clear();
        alert("Đã đăng xuất.");
        window.location.href = "login.html";
    });

    // 3. Logic chuyển Tab
    setupTabs();
});

// HÀM XỬ LÝ CHUYỂN TAB
function setupTabs() {
    const urlParams = new URLSearchParams(window.location.search);
    const page = urlParams.get('page') || 'all-reports'; // Mặc định là 'all-reports'

    // Lấy các container
    const allReportsContent = document.getElementById("content-all-reports");
    const groupsContent = document.getElementById("content-groups");
    const itineraryReportsContent = document.getElementById("content-itinerary-reports");
    const commentsContent = document.getElementById("content-comments");
    const locationReportsContent = document.getElementById("content-location-reports");
    
    // Lấy các nút nav
    const allReportsNav = document.getElementById("nav-all-reports");
    const groupsNav = document.getElementById("nav-groups");
    const itineraryReportsNav = document.getElementById("nav-itinerary-reports");
    const commentsNav = document.getElementById("nav-comments");
    const locationReportsNav = document.getElementById("nav-location-reports");

    // Ẩn tất cả
    allReportsContent.style.display = "none";
    groupsContent.style.display = "none";
    itineraryReportsContent.style.display = "none";
    commentsContent.style.display = "none";
    locationReportsContent.style.display = "none";
    
    allReportsNav.classList.remove("active");
    groupsNav.classList.remove("active");
    itineraryReportsNav.classList.remove("active");
    commentsNav.classList.remove("active");
    locationReportsNav.classList.remove("active");

    // Hiển thị tab được chọn
    if (page === 'groups') {
        groupsContent.style.display = "block";
        groupsNav.classList.add("active");
        loadPendingGroupReports();
    } else if (page === 'itinerary-reports') {
        itineraryReportsContent.style.display = "block";
        itineraryReportsNav.classList.add("active");
        loadPendingItineraryReports();
    } else if (page === 'comments') {
        commentsContent.style.display = "block";
        commentsNav.classList.add("active");
        loadPendingCommentReports();
    } else if (page === 'location-reports') {
        locationReportsContent.style.display = "block";
        locationReportsNav.classList.add("active");
        loadPendingLocationReports();
    } else {
        // Mặc định là tab 'all-reports'
        allReportsContent.style.display = "block";
        allReportsNav.classList.add("active");
        loadAllPendingReports();
    }
}

// === TẤT CẢ BÁO CÁO ===
async function loadAllPendingReports() {
    const container = document.getElementById("all-reports-list");
    const msgElement = document.getElementById("admin-msg");
    container.innerHTML = '<tr><td colspan="7" style="text-align: center;">Đang tải...</td></tr>';
    msgElement.textContent = "";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/admin/all-reports", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const reports = await res.json();
            renderAllReportsList(reports);
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải danh sách báo cáo: ${error.message}`;
    }
}

function renderAllReportsList(reports) {
    const container = document.getElementById("all-reports-list");
    if (reports.length === 0) {
        container.innerHTML = '<tr><td colspan="7" style="text-align: center;">Không có báo cáo nào đang chờ.</td></tr>';
        return;
    }

    container.innerHTML = "";
    reports.forEach(r => {
        const row = document.createElement("tr");
        row.id = `report-row-${r.report_id}`;
        
        // Xác định loại và class CSS
        let typeClass = '';
        let typeText = '';
        switch(r.report_type) {
            case 'location':
                typeClass = 'type-location';
                typeText = 'Địa điểm';
                break;
            case 'comment':
                typeClass = 'type-comment';
                typeText = 'Bình luận';
                break;
            case 'group':
                typeClass = 'type-group';
                typeText = 'Nhóm';
                break;
            case 'user':
                typeClass = 'type-user';
                typeText = 'Thành viên';
                break;
            case 'itinerary':
                typeClass = 'type-itinerary';
                typeText = 'Lộ trình';
                break;
            default:
                typeClass = 'type-location';
                typeText = r.report_type;
        }

        const reportDate = new Date(r.created_at).toLocaleDateString('vi-VN');
        
        row.innerHTML = `
            <td><span class="report-type-badge ${typeClass}">${typeText}</span></td>
            <td>${r.report_id}</td>
            <td style="max-width: 200px; word-wrap: break-word;">${r.target_name || 'N/A'}</td>
            <td style="max-width: 300px; word-wrap: break-word;">${r.reason}</td>
            <td>${r.reporter_username}</td>
            <td>${reportDate}</td>
            <td>
                <button class="cta-button" style="padding: 5px 10px; background-color: #dc3545;"
                   onclick="handleQuickAction('${r.report_type}', ${r.report_id})">
                   Xử lý
                </button>
            </td>
        `;
        container.appendChild(row);
    });
}

function handleQuickAction(reportType, reportId) {
    // Chuyển đến tab tương ứng
    window.location.href = `admin.html?page=${reportType}-reports`;
}

// === VI PHẠM NHÓM ===
async function loadPendingGroupReports() {
    const container = document.getElementById("pending-groups-list");
    const msgElement = document.getElementById("admin-msg");
    container.innerHTML = '<tr><td colspan="7" style="text-align: center;">Đang tải...</td></tr>';
    msgElement.textContent = "";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/admin/pending-group-reports", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const reports = await res.json();
            renderPendingGroupList(reports);
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải báo cáo nhóm: ${error.message}`;
    }
}

function renderPendingGroupList(reports) {
    const container = document.getElementById("pending-groups-list");
    if (reports.length === 0) {
        container.innerHTML = '<tr><td colspan="7" style="text-align: center;">Không có báo cáo vi phạm nhóm nào.</td></tr>';
        return;
    }

    container.innerHTML = "";
    reports.forEach(r => {
        const row = document.createElement("tr");
        row.id = `report-row-${r.report_id}`;
        
        let reportType = (r.report_type === 'group') ? 'Báo cáo Nhóm' : 'Báo cáo Thành viên';
        let reportedUser = (r.report_type === 'user') ? (r.reported_username || 'N/A') : 'N/A';

        row.innerHTML = `
            <td>${r.report_id}</td>
            <td>${reportType}</td>
            <td>${r.group_name} (ID: ${r.group_id})</td>
            <td>${reportedUser}</td>
            <td style="max-width: 200px; word-wrap: break-word;">${r.reason}</td>
            <td>${r.reporter_username}</td>
            <td>
                <button class="cta-button" style="padding: 5px 10px; background-color: #ffc107; color: #333;"
                   onclick="handleReviewGroupReport(${r.report_id}, ${r.group_id}, 'suspend')">
                   Treo Nhóm
                </button>
                <button class="cta-button" style="padding: 5px 10px; background-color: #6c757d;"
                   onclick="handleReviewGroupReport(${r.report_id}, ${r.group_id}, 'dismiss')">
                   Bỏ qua
                </button>
            </td>
        `;
        container.appendChild(row);
    });
}

async function handleReviewGroupReport(reportId, groupId, action) {
    const msgElement = document.getElementById("admin-msg");
    const actionText = (action === 'suspend') ? 'Treo (Suspend) nhóm' : 'Bỏ qua báo cáo';

    if (!confirm(`Bạn có chắc muốn ${actionText} cho báo cáo (ID: ${reportId}) này không?`)) {
        return;
    }

    try {
        const payload = {
            report_id: reportId,
            group_id: groupId,
            action: action
        };
        
        const res = await fetch("http://127.0.0.1:8000/bff/admin/review-group-report", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        const data = await res.json();
        
        if (res.ok) {
            msgElement.style.color = "green";
            msgElement.textContent = data.message;
            document.getElementById(`report-row-${reportId}`).remove();
        } else {
            throw new Error(data.detail);
        }

    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    }
}

// === BÁO CÁO LỘ TRÌNH ===
async function loadPendingItineraryReports() {
    const container = document.getElementById("pending-itinerary-reports-list");
    const msgElement = document.getElementById("admin-msg");
    container.innerHTML = '<tr><td colspan="6" style="text-align: center;">Đang tải...</td></tr>';
    msgElement.textContent = "";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/admin/pending-itinerary-reports", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const reports = await res.json();
            renderPendingItineraryList(reports);
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải báo cáo lộ trình: ${error.message}`;
    }
}

function renderPendingItineraryList(reports) {
    const container = document.getElementById("pending-itinerary-reports-list");
    if (reports.length === 0) {
        container.innerHTML = '<tr><td colspan="6" style="text-align: center;">Không có báo cáo lộ trình nào.</td></tr>';
        return;
    }

    container.innerHTML = "";
    reports.forEach(r => {
        const row = document.createElement("tr");
        row.id = `report-row-${r.report_id}`;
        
        row.innerHTML = `
            <td>${r.report_id}</td>
            <td>${r.itinerary_name} (ID: ${r.itinerary_id})</td>
            <td>${r.owner_username}</td>
            <td style="max-width: 300px; word-wrap: break-word;">${r.reason}</td>
            <td>${r.reporter_username}</td>
            <td>
                <button class="cta-button btn-leave" style="padding: 5px 10px;"
                   onclick="handleReviewItineraryReport(${r.report_id}, ${r.itinerary_id}, 'hide')">
                   Ẩn Lộ trình
                </button>
                <button class="cta-button" style="padding: 5px 10px; background-color: #6c757d;"
                   onclick="handleReviewItineraryReport(${r.report_id}, ${r.itinerary_id}, 'dismiss')">
                   Bỏ qua
                </button>
            </td>
        `;
        container.appendChild(row);
    });
}

async function handleReviewItineraryReport(reportId, itineraryId, action) {
    const msgElement = document.getElementById("admin-msg");
    const actionText = (action === 'hide') ? 'Ẩn lộ trình' : 'Bỏ qua báo cáo';

    if (!confirm(`Bạn có chắc muốn ${actionText} cho báo cáo (ID: ${reportId}) này không?`)) {
        return;
    }

    try {
        const payload = {
            report_id: reportId,
            itinerary_id: itineraryId,
            action: action
        };
        
        const res = await fetch("http://127.0.0.1:8000/bff/admin/review-itinerary-report", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        const data = await res.json();
        
        if (res.ok) {
            msgElement.style.color = "green";
            msgElement.textContent = data.message;
            document.getElementById(`report-row-${reportId}`).remove();
        } else {
            throw new Error(data.detail);
        }

    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    }
}

// === BÌNH LUẬN BỊ BÁO CÁO ===
async function loadPendingCommentReports() {
    const container = document.getElementById("pending-comments-list");
    const msgElement = document.getElementById("admin-msg");
    container.innerHTML = '<tr><td colspan="5" style="text-align: center;">Đang tải...</td></tr>';
    msgElement.textContent = "";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/admin/pending-comments", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const reports = await res.json();
            renderPendingCommentList(reports);
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải báo cáo: ${error.message}`;
    }
}

function renderPendingCommentList(reports) {
    const container = document.getElementById("pending-comments-list");
    if (reports.length === 0) {
        container.innerHTML = '<tr><td colspan="5" style="text-align: center;">Không có báo cáo nào.</td></tr>';
        return;
    }

    container.innerHTML = "";
    reports.forEach(r => {
        const row = document.createElement("tr");
        row.id = `report-row-${r.report_id}`;
        row.innerHTML = `
            <td>${r.report_id}</td>
            <td style="max-width: 300px; word-wrap: break-word;">${r.comment_content}</td>
            <td style="max-width: 200px; word-wrap: break-word;">${r.reason}</td>
            <td>${r.reporter_username}</td>
            <td>
                <button class="cta-button btn-leave" style="padding: 5px 10px;"
                   onclick="handleReviewComment(${r.report_id}, ${r.reported_comment_id}, 'hide')">
                   Ẩn Bình luận
                </button>
                <button class="cta-button" style="padding: 5px 10px; background-color: #6c757d;"
                   onclick="handleReviewComment(${r.report_id}, ${r.reported_comment_id}, 'dismiss')">
                   Bỏ qua
                </button>
            </td>
        `;
        container.appendChild(row);
    });
}

async function handleReviewComment(reportId, commentId, action) {
    const msgElement = document.getElementById("admin-msg");
    const actionText = (action === 'hide') ? 'Ẩn bình luận' : 'Bỏ qua báo cáo';

    if (!confirm(`Bạn có chắc muốn ${actionText} cho báo cáo (ID: ${reportId}) này không?`)) {
        return;
    }

    try {
        const payload = {
            report_id: reportId,
            comment_id: commentId,
            action: action
        };
        
        const res = await fetch("http://127.0.0.1:8000/bff/admin/review-comment", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        const data = await res.json();
        
        if (res.ok) {
            msgElement.style.color = "green";
            msgElement.textContent = data.message;
            document.getElementById(`report-row-${reportId}`).remove();
        } else {
            throw new Error(data.detail);
        }

    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    }
}

// === BÁO CÁO ĐỊA ĐIỂM ===
async function loadPendingLocationReports() {
    const container = document.getElementById("pending-location-reports-list");
    const msgElement = document.getElementById("admin-msg");
    container.innerHTML = '<tr><td colspan="5" style="text-align: center;">Đang tải...</td></tr>';
    msgElement.textContent = "";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/admin/pending-location-reports", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const reports = await res.json();
            renderPendingLocationReportList(reports);
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải báo cáo địa điểm: ${error.message}`;
    }
}

function renderPendingLocationReportList(reports) {
    const container = document.getElementById("pending-location-reports-list");
    if (reports.length === 0) {
        container.innerHTML = '<tr><td colspan="5" style="text-align: center;">Không có báo cáo địa điểm nào.</td></tr>';
        return;
    }

    container.innerHTML = "";
    reports.forEach(r => {
        const row = document.createElement("tr");
        row.id = `report-row-${r.report_id}`;
        
        row.innerHTML = `
            <td>${r.report_id}</td>
            <td>${r.location_name} (ID: ${r.location_id})</td>
            <td style="max-width: 300px; word-wrap: break-word;">${r.reason}</td>
            <td>${r.reporter_username}</td>
            <td>
                <button class="cta-button btn-leave" style="padding: 5px 10px;"
                   onclick="handleReviewLocationReport(${r.report_id}, ${r.location_id}, 'hide')">
                   Ẩn Địa điểm
                </button>
                <button class="cta-button" style="padding: 5px 10px; background-color: #6c757d;"
                   onclick="handleReviewLocationReport(${r.report_id}, ${r.location_id}, 'dismiss')">
                   Bỏ qua
                </button>
            </td>
        `;
        container.appendChild(row);
    });
}

async function handleReviewLocationReport(reportId, locationId, action) {
    const msgElement = document.getElementById("admin-msg");
    const actionText = (action === 'hide') ? 'Ẩn địa điểm' : 'Bỏ qua báo cáo';

    if (!confirm(`Bạn có chắc muốn ${actionText} cho báo cáo (ID: ${reportId}) này không?`)) {
        return;
    }

    try {
        const payload = {
            report_id: reportId,
            location_id: locationId,
            action: action
        };
        
        const res = await fetch("http://127.0.0.1:8000/bff/admin/review-location-report", {
            method: "POST",
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        const data = await res.json();
        
        if (res.ok) {
            msgElement.style.color = "green";
            msgElement.textContent = data.message;
            document.getElementById(`report-row-${reportId}`).remove();
        } else {
            throw new Error(data.detail);
        }

    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    }
}