document.getElementById("forgot-form").addEventListener("submit", async function(event) {
    event.preventDefault();

    const msgElement = document.getElementById("msg");
    const forgotButton = document.getElementById("forgot-button");
    const formData = new FormData(this);
    const email = formData.get("email"); // Lấy email để truyền qua trang sau

    msgElement.textContent = ""; 
    forgotButton.disabled = true;
    forgotButton.textContent = "Đang gửi OTP...";

    try {
        const res = await fetch("http://127.0.0.1:8000/bff/forgot-password", {
            method: "POST",
            body: formData 
        });

        const data = await res.json();

        if (res.ok) { 
            msgElement.style.color = "green";
            msgElement.textContent = "Đã gửi mã OTP! Đang chuyển hướng...";
            
            // CHUYỂN HƯỚNG SANG TRANG NHẬP OTP (kèm email trên URL)
            setTimeout(() => {
                window.location.href = `reset_password.html?email=${encodeURIComponent(email)}`;
            }, 1500);

        } else {
            msgElement.style.color = "red";
            msgElement.textContent = data.detail || "Có lỗi xảy ra.";
            forgotButton.disabled = false;
            forgotButton.textContent = "Gửi mã OTP";
        }

    } catch (error) {
        console.error("Error:", error);
        msgElement.style.color = "red";
        msgElement.textContent = "Không thể kết nối đến máy chủ.";
        forgotButton.disabled = false;
        forgotButton.textContent = "Gửi mã OTP";
    }
});