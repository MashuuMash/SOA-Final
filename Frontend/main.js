document.addEventListener("DOMContentLoaded", () => {
    // Lấy token và thông tin user từ localStorage
    const token = localStorage.getItem("access_token");
    const userInfoString = localStorage.getItem("user_info");

    // 1. Kiểm tra đăng nhập
    if (!token || !userInfoString) {
        // Nếu không có token, đá về trang đăng nhập
        alert("Vui lòng đăng nhập để tiếp tục.");
        window.location.href = "login.html";
        return;
    }

    // 2. Hiển thị thông tin người dùng
    try {
        const user = JSON.parse(userInfoString);
        const fullnameSpan = document.getElementById("user-fullname");
        if (fullnameSpan && user.fullname) {
            fullnameSpan.textContent = user.fullname;
        }
    } catch (e) {
        console.error("Lỗi parse thông tin user:", e);
        // Nếu thông tin user lỗi, cũng đá về
        localStorage.clear();
        window.location.href = "login.html";
        return;
    }

    // 3. Xử lý nút Đăng xuất
    const logoutBtn = document.getElementById("logout-btn");
    if (logoutBtn) {
        logoutBtn.addEventListener("click", () => {
            // Xóa thông tin đăng nhập
            localStorage.removeItem("access_token");
            localStorage.removeItem("user_info");
            
            // Chuyển về trang login
            alert("Đăng xuất thành công!");
            window.location.href = "login.html";
        });
    }
});