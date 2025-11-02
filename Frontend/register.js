document.getElementById("register-form").addEventListener("submit", async function(event) {
    event.preventDefault(); 

    const msgElement = document.getElementById("msg");
    const registerButton = document.getElementById("register-button");
    msgElement.textContent = ""; 
    registerButton.disabled = true;
    registerButton.textContent = "Đang xử lý...";

    // Lấy dữ liệu từ form
    const formData = new FormData(this);
    const password = formData.get("password");
    const confirm_password = formData.get("confirm_password");

    // 1. Kiểm tra mật khẩu có trùng khớp không
    if (password !== confirm_password) {
        msgElement.style.color = "red";
        msgElement.textContent = "Mật khẩu xác nhận không trùng khớp!";
        registerButton.disabled = false;
        registerButton.textContent = "Đăng ký";
        return;
    }

    // 2. Gửi dữ liệu đến Gateway (chỉ gửi 4 trường)
    const registerData = new FormData();
    registerData.append("fullname", formData.get("fullname"));
    registerData.append("username", formData.get("username"));
    registerData.append("email", formData.get("email"));
    registerData.append("password", password);

    try {
        // Gọi đến endpoint /bff/register của Gateway
        const res = await fetch("http://127.0.0.1:8000/bff/register", {
            method: "POST",
            body: registerData 
        });

        const data = await res.json();

        if (res.ok) { 
            // Đăng ký thành công
            msgElement.style.color = "green";
            msgElement.textContent = "Đăng ký thành công! Đang chuyển hướng đến trang đăng nhập...";
            
            // Chờ 2 giây rồi chuyển hướng
            setTimeout(() => {
                window.location.href = "login.html";
            }, 2000);

        } else {
            // Hiển thị lỗi từ server (ví dụ: "Username đã tồn tại")
            msgElement.style.color = "red";
            msgElement.textContent = data.detail || "Đã xảy ra lỗi. Vui lòng thử lại.";
            registerButton.disabled = false;
            registerButton.textContent = "Đăng ký";
        }

    } catch (error) {
        console.error("Error:", error);
        msgElement.style.color = "red";
        msgElement.textContent = "Không thể kết nối đến máy chủ.";
        registerButton.disabled = false;
        registerButton.textContent = "Đăng ký";
    }
});