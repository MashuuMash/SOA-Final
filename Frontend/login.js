// Thay thế toàn bộ nội dung file SOA-Final/Frontend/login.js bằng code này

document.getElementById("login-form").addEventListener("submit", async function(event) {
    event.preventDefault(); // Ngăn trang tải lại

    const formData = new FormData(this);
    const msgElement = document.getElementById("msg");
    const loginButton = this.querySelector('button[type="submit"]');

    msgElement.textContent = ""; // Xóa thông báo cũ
    loginButton.disabled = true;
    loginButton.textContent = "Đang đăng nhập...";

    try {
        // --- Code của ông bắt đầu từ đây ---
        const res = await fetch("http://127.0.0.1:8000/bff/login", {
            method: "POST",
            body: formData
        });
        
        const data = await res.json();
        // --- Code của ông kết thúc ở đây ---

        if (res.ok && data.status === "success") {
            // Đăng nhập thành công
            localStorage.setItem("access_token", data.access_token);
            localStorage.setItem("user_info", JSON.stringify(data.user));
            
            // (MỚI) Kiểm tra quyền để chuyển hướng đúng trang
            if (data.user.role === 'Moderator') {
                // Nếu là Admin -> Vào Dashboard
                window.location.href = "admin.html";
            } else {
                // Nếu là Traveler hoặc Contributor -> Vào Trang chủ
                window.location.href = "index.html";
            }

        } else {
            // Hiển thị lỗi từ server
            msgElement.textContent = data.detail || data.message || "Đăng nhập thất bại.";
            loginButton.disabled = false;
            loginButton.textContent = "Login";
        }

    } catch (error) {
        // Lỗi mạng hoặc server không chạy
        console.error("Lỗi khi đăng nhập:", error);
        msgElement.textContent = "Không thể kết nối đến máy chủ. Vui lòng thử lại sau.";
        loginButton.disabled = false;
        loginButton.textContent = "Login";
    }
});