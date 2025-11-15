// === BIẾN TOÀN CỤC ===
let token = null;
let adminUser = null;

document.addEventListener("DOMContentLoaded", () => {
    token = localStorage.getItem("access_token");
    const userInfoString = localStorage.getItem("user_info");

    // 1. KIỂM TRA ĐĂNG NHẬP VÀ PHÂN QUYỀN (RẤT QUAN TRỌNG)
    if (!token || !userInfoString) {
        alert("Vui lòng đăng nhập.");
        window.location.href = "login.html";
        return;
    }
    
    try {
        adminUser = JSON.parse(userInfoString);
        if (adminUser.role !== 'Moderator') {
            alert("Bạn không có quyền truy cập trang Admin.");
            window.location.href = "index.html";
            return;
        }
    } catch (e) {
        localStorage.clear();
        window.location.href = "login.html";
        return;
    }

    // 2. Chạy ứng dụng Admin
    document.getElementById("admin-username").textContent = `Chào, ${adminUser.username}`;
    document.getElementById("logout-btn").addEventListener("click", () => {
        localStorage.clear();
        alert("Đã đăng xuất.");
        window.location.href = "login.html";
    });

    // 3. (MỚI) Logic chuyển Tab
    setupTabs();
});

// (SỬA) HÀM XỬ LÝ CHUYỂN TAB
function setupTabs() {
    const urlParams = new URLSearchParams(window.location.search);
    const page = urlParams.get('page') || 'locations'; // Mặc định là 'locations'

    // Lấy các container
    const locationsContent = document.getElementById("content-locations");
    const commentsContent = document.getElementById("content-comments");
    const groupsContent = document.getElementById("content-groups");
    const locationReportsContent = document.getElementById("content-location-reports");
    const editSuggestionsContent = document.getElementById("content-edit-suggestions");
    const rolesContent = document.getElementById("content-roles"); // (MỚI)
    
    // Lấy các nút nav
    const locationsNav = document.getElementById("nav-locations");
    const commentsNav = document.getElementById("nav-comments");
    const groupsNav = document.getElementById("nav-groups");
    const locationReportsNav = document.getElementById("nav-location-reports");
    const editSuggestionsNav = document.getElementById("nav-edit-suggestions");
    const rolesNav = document.getElementById("nav-roles"); // (MỚI)

    // Ẩn tất cả
    locationsContent.style.display = "none";
    commentsContent.style.display = "none";
    groupsContent.style.display = "none";
    locationReportsContent.style.display = "none";
    editSuggestionsContent.style.display = "none";
    rolesContent.style.display = "none"; // (MỚI)
    locationsNav.classList.remove("active");
    commentsNav.classList.remove("active");
    groupsNav.classList.remove("active");
    locationReportsNav.classList.remove("active");
    editSuggestionsNav.classList.remove("active");
    rolesNav.classList.remove("active"); // (MỚI)

    // Hiển thị tab được chọn
    if (page === 'comments') {
        commentsContent.style.display = "block";
        commentsNav.classList.add("active");
        loadPendingCommentReports();
    } else if (page === 'groups') {
        groupsContent.style.display = "block";
        groupsNav.classList.add("active");
        loadPendingGroupReports();
    } else if (page === 'location-reports') {
        locationReportsContent.style.display = "block";
        locationReportsNav.classList.add("active");
        loadPendingLocationReports();
    } else if (page === 'edit-suggestions') { 
        editSuggestionsContent.style.display = "block";
        editSuggestionsNav.classList.add("active");
        loadPendingEditSuggestions(); 
    } else if (page === 'roles') { // (MỚI)
        rolesContent.style.display = "block";
        rolesNav.classList.add("active");
        loadSuggestedContributors(); // Tải dữ liệu UC15
    } else {
        // Mặc định là tab 'locations'
        locationsContent.style.display = "block";
        locationsNav.classList.add("active");
        loadPendingLocations();
    }
}

// === UC12: DUYỆT ĐỊA ĐIỂM (Không đổi) ===
async function loadPendingLocations() {
    const container = document.getElementById("pending-locations-list");
    const msgElement = document.getElementById("admin-msg");
    container.innerHTML = '<tr><td colspan="6" style="text-align: center;">Đang tải...</td></tr>';
    msgElement.textContent = "";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/admin/pending-locations", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const locations = await res.json();
            renderPendingList(locations);
        } else if (res.status === 401 || res.status === 403) {
            alert("Phiên đăng nhập hết hạn hoặc bạn không có quyền.");
            window.location.href = "login.html";
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải danh sách: ${error.message}`;
    }
}

function renderPendingList(locations) {
    const container = document.getElementById("pending-locations-list");
    if (locations.length === 0) {
        container.innerHTML = '<tr><td colspan="6" style="text-align: center;">Không có địa điểm nào chờ duyệt.</td></tr>';
        return;
    }

    container.innerHTML = "";
    locations.forEach(loc => {
        const row = document.createElement("tr");
        row.id = `location-row-${loc.id}`;
        row.innerHTML = `
            <td>${loc.id}</td>
            <td>${loc.name}</td>
            <td>${loc.address || 'Chưa có'}</td>
            <td>${loc.category}</td>
            <td>${loc.contributor_username}</td>
            <td>
                <i class="fas fa-check-circle btn-approve" title="Duyệt" 
                   onclick="handleReviewLocation(${loc.id}, 'approve')"></i>
                &nbsp;&nbsp;
                <i class="fas fa-times-circle btn-reject" title="Từ chối" 
                   onclick="handleReviewLocation(${loc.id}, 'reject')"></i>
            </td>
        `;
        container.appendChild(row);
    });
}

async function handleReviewLocation(locationId, action) {
    const msgElement = document.getElementById("admin-msg");
    const actionText = (action === 'approve') ? 'Duyệt' : 'Từ chối';
    
    if (!confirm(`Bạn có chắc muốn ${actionText} địa điểm (ID: ${locationId}) này không?`)) {
        return;
    }
    // ... (Giữ nguyên logic của hàm này) ...
    try {
        const payload = { location_id: locationId, action: action };
        const res = await fetch("http://127.0.0.1:8000/bff/admin/review-location", {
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
            document.getElementById(`location-row-${locationId}`).remove();
        } else {
            throw new Error(data.detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    }
}
// === KẾT THÚC UC12 ===


// === (MỚI) UC13: DUYỆT BÁO CÁO BÌNH LUẬN ===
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
            // Xóa hàng đã xử lý
            document.getElementById(`report-row-${reportId}`).remove();
        } else {
            throw new Error(data.detail);
        }

    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    }
}
// === (MỚI) UC14: DUYỆT BÁO CÁO NHÓM ===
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

// === (MỚI) UC11: DUYỆT BÁO CÁO ĐỊA ĐIỂM ===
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

// === (MỚI) UC10: DUYỆT ĐỀ XUẤT CHỈNH SỬA ===
async function loadPendingEditSuggestions() {
    const container = document.getElementById("pending-edit-suggestions-list");
    const msgElement = document.getElementById("admin-msg");
    container.innerHTML = '<tr><td colspan="5" style="text-align: center;">Đang tải...</td></tr>';
    msgElement.textContent = "";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/admin/pending-edit-suggestions", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const suggestions = await res.json();
            renderPendingEditSuggestionList(suggestions);
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải đề xuất: ${error.message}`;
    }
}

function renderPendingEditSuggestionList(suggestions) {
    const container = document.getElementById("pending-edit-suggestions-list");
    if (suggestions.length === 0) {
        container.innerHTML = '<tr><td colspan="5" style="text-align: center;">Không có đề xuất chỉnh sửa nào.</td></tr>';
        return;
    }

    container.innerHTML = "";
    suggestions.forEach(sug => {
        const row = document.createElement("tr");
        row.id = `suggestion-row-${sug.suggestion_id}`;
        
        row.innerHTML = `
            <td>${sug.suggestion_id}</td>
            <td>${sug.original_name} (ID: ${sug.location_id})</td>
            <td style="max-width: 300px; word-wrap: break-word;">${sug.changes_summary}</td>
            <td>${sug.suggester_username}</td>
            <td>
                <button class="cta-button" style="padding: 5px 10px; background-color: #28a745;"
                   onclick="handleReviewEditSuggestion(${sug.suggestion_id}, ${sug.location_id}, 'approve')">
                   Duyệt
                </button>
                <button class="cta-button btn-leave" style="padding: 5px 10px;"
                   onclick="handleReviewEditSuggestion(${sug.suggestion_id}, ${sug.location_id}, 'reject')">
                   Từ chối
                </button>
            </td>
        `;
        container.appendChild(row);
    });
}

async function handleReviewEditSuggestion(suggestionId, locationId, action) {
    const msgElement = document.getElementById("admin-msg");
    const actionText = (action === 'approve') ? 'Duyệt' : 'Từ chối';

    if (!confirm(`Bạn có chắc muốn ${actionText} đề xuất (ID: ${suggestionId}) này không?`)) {
        return;
    }

    try {
        const payload = {
            suggestion_id: suggestionId,
            location_id: locationId,
            action: action
        };
        
        const res = await fetch("http://127.0.0.1:8000/bff/admin/review-edit-suggestion", {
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
            document.getElementById(`suggestion-row-${suggestionId}`).remove();
        } else {
            throw new Error(data.detail);
        }

    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    }
}

// === (MỚI) UC15: QUẢN LÝ PHÂN QUYỀN ===
async function loadSuggestedContributors() {
    const container = document.getElementById("suggested-contributors-list");
    const msgElement = document.getElementById("admin-msg");
    container.innerHTML = '<tr><td colspan="5" style="text-align: center;">Đang tải...</td></tr>';
    msgElement.textContent = "";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/admin/suggested-contributors", {
            method: "GET",
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (res.ok) {
            const users = await res.json();
            renderSuggestedContributorList(users);
        } else {
            throw new Error((await res.json()).detail);
        }
    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi tải danh sách gợi ý: ${error.message}`;
    }
}

function renderSuggestedContributorList(users) {
    const container = document.getElementById("suggested-contributors-list");
    if (users.length === 0) {
        container.innerHTML = "<tr><td colspan='5' style='text-align: center;'>Không có 'Traveler' nào đủ điểm.</td></tr>";
        return;
    }

    container.innerHTML = "";
    users.forEach(user => {
        const row = document.createElement("tr");
        row.id = `user-row-${user.id}`;
        
        row.innerHTML = `
            <td>${user.id}</td>
            <td>${user.username}</td>
            <td>${user.email}</td>
            <td>${user.contribution_points}</td>
            <td>
                <button class.cta-button" style="padding: 5px 10px; background-color: #28a745;"
                   onclick="handleUpdateRole(${user.id}, 'Contributor')">
                   Thăng cấp Contributor
                </button>
            </td>
        `;
        container.appendChild(row);
    });
}

async function handleUpdateRole(userId, newRole) {
    const msgElement = document.getElementById("admin-msg");
    const actionText = (newRole === 'Contributor') ? 'Thăng cấp' : 'Giáng cấp';

    if (!confirm(`Bạn có chắc muốn ${actionText} cho user (ID: ${userId}) này không?`)) {
        return;
    }

    try {
        const payload = {
            user_id: userId,
            new_role: newRole
        };
        
        const res = await fetch("http://127.0.0.1:8000/bff/admin/update-role", {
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
            document.getElementById(`user-row-${userId}`).remove();
        } else {
            throw new Error(data.detail);
        }

    } catch (error) {
        msgElement.style.color = "red";
        msgElement.textContent = `Lỗi: ${error.message}`;
    }
}
// === KẾT THÚC UC15 ===