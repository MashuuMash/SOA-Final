document.getElementById("forgot-form").addEventListener("submit", async function(event) {
    event.preventDefault(); // Ngăn trang tải lại

    const msgElement = document.getElementById("msg");
    const forgotButton = document.getElementById("forgot-button");
    const formData = new FormData(this);
    const email = formData.get("email");

    msgElement.textContent = ""; 
    forgotButton.disabled = true;
    forgotButton.textContent = "Đang xử lý...";

    // --- GHI CHÚ QUAN TRỌNG ---
    // Backend cho chức năng này (ví dụ: /bff/forgot-password)
    // chưa được định nghĩa trong gateway.py hay auth_service.py.
    // Đoạn code 'try...catch' dưới đây là code MẪU GIẢ LẬP
    // Bạn sẽ cần triển khai endpoint này ở backend để nó hoạt động thật.
    
    try {
        /*
        // Code mẫu khi bạn đã có API:
        const res = await fetch("http://127.0.0.1:8000/bff/forgot-password", {
            method: "POST",
            body: formData 
        });
        const data = await res.json();
        */

        // --- BẮT ĐẦU GIẢ LẬP (Vì chưa có API) ---
        // Chúng ta giả lập là đang gọi API mất 1.5 giây
        await new Promise(resolve => setTimeout(resolve, 1500)); 
        const res = { ok: true }; // Giả lập thành công
        // --- KẾT THÚC GIẢ LẬP ---


        if (res.ok) { 
            // Vì lý do bảo mật, chúng ta không nên báo "Email không tồn tại"
            // Luôn hiển thị thông báo này để tránh bị dò email.
            msgElement.style.color = "green";
            msgElement.textContent = "Nếu email này tồn tại trong hệ thống, bạn sẽ nhận được một liên kết khôi phục trong vài phút.";
            forgotButton.textContent = "Đã gửi!";
            
            // Cho phép người dùng gửi lại sau 10 giây
            setTimeout(() => {
                 forgotButton.disabled = false;
                 forgotButton.textContent = "Gửi lại liên kết";
            }, 10000); 

        } else {
            // Dù API có lỗi, ta cũng nên hiển thị thông báo chung
            msgElement.style.color = "red";
            msgElement.textContent = "Đã xảy ra lỗi. Vui lòng thử lại sau.";
            forgotButton.disabled = false;
            forgotButton.textContent = "Gửi liên kết khôi phục";
        }

    } catch (error) {
        // Lỗi mạng
        console.error("Error:", error);
        msgElement.style.color = "red";
        msgElement.textContent = "Không thể kết nối đến máy chủ.";
        forgotButton.disabled = false;
        forgotButton.textContent = "Gửi liên kết khôi phục";
    }
});