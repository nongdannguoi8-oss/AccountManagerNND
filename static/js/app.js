document.addEventListener("DOMContentLoaded", function() {
    
    // ===========================================
    // --- TÍNH NĂNG 1 & 2: MENU VÀ CHUYỂN VIEW ---
    // (Không thay đổi)
    // ===========================================
    const settingsToggle = document.getElementById("settings-toggle");
    const settingsSubmenu = document.getElementById("settings-submenu");
    
    if (settingsToggle) {
        settingsToggle.addEventListener("click", function(e) {
            e.preventDefault();
            const isHidden = settingsSubmenu.style.display === "none";
            settingsSubmenu.style.display = isHidden ? "block" : "none";
        });
    }

    const menuButtons = document.querySelectorAll(".menu-button");
    const viewContainers = document.querySelectorAll(".view-container");

    menuButtons.forEach(button => {
        button.addEventListener("click", function(e) {
            e.preventDefault();
            const targetViewId = this.getAttribute("data-view");
            if (!targetViewId) return; 
            const targetView = document.getElementById(targetViewId);
            if (!targetView) return; 

            viewContainers.forEach(view => {
                view.style.display = "none";
                view.classList.remove("active");
            });
            menuButtons.forEach(btn => btn.classList.remove("active"));

            targetView.style.display = "flex";
            targetView.classList.add("active");
            this.classList.add("active");
            
            if (this.closest('.submenu')) {
                settingsToggle.classList.add("active");
            } else {
                settingsSubmenu.style.display = "none";
            }
        });
    });

    // ====================================================
    // --- TÍNH NĂNG 3: ẨN/HIỆN CỘT (LOGIC MỚI VỚI API) ---
    // ====================================================

    // Lấy các elements
    const columnToggles = document.querySelectorAll("#view-settings-display .settings-grid input[type='checkbox']");
    const allTableCells = document.querySelectorAll('th[class^="col-"], td[class^="col-"]');
    const toast = document.getElementById('toast-notification');
    
    // Lấy các nút bấm
    const btnSaveSettings = document.getElementById('btn-save-settings');
    const btnPresetOptimal = document.getElementById('btn-preset-optimal');
    const btnPresetDefault = document.getElementById('btn-preset-default');

    // --- CÁC HÀM XỬ LÝ (FUNCTION) ---

    function showToast(message, isError = false) {
        toast.textContent = message;
        // Đổi màu nếu là lỗi
        toast.style.backgroundColor = isError ? '#dc3545' : '#4CAF50';
        toast.classList.add("show");
        setTimeout(function(){ 
            toast.classList.remove("show"); 
        }, 3000);
    }

    function updateColumnVisibility() {
        allTableCells.forEach(cell => { cell.style.display = 'none'; });
        document.querySelectorAll('.col-id, .col-uid').forEach(cell => { cell.style.display = ''; });

        columnToggles.forEach(checkbox => {
            if (checkbox.checked) {
                const colName = checkbox.name.replace('col_', '');
                document.querySelectorAll('.col-' + colName).forEach(cell => {
                    cell.style.display = '';
                });
            }
        });
    }

    /**
     * LƯU CÀI ĐẶT (MỚI): Gửi cài đặt lên server
     */
    async function saveColumnSettings() {
        // 1. Tạo một object (dict) từ các checkbox
        const settingsMap = {};
        columnToggles.forEach(checkbox => {
            // settingsMap['col_pass'] = true;
            settingsMap[checkbox.name] = checkbox.checked;
        });

        // 2. Gửi (POST) object này lên server
        try {
            const response = await fetch('/save_settings', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(settingsMap)
            });
            
            const result = await response.json();
            
            if (response.ok && result.status === 'success') {
                showToast('Đã lưu cài đặt vào tài khoản!');
            } else {
                throw new Error(result.message || 'Lỗi không xác định');
            }
        } catch (error) {
            console.error('Lỗi khi lưu cài đặt:', error);
            showToast(`Lỗi: ${error.message}`, true);
        }
    }

    /**
     * TẢI CÀI ĐẶT (MỚI): Tải cài đặt từ server
     */
    async function loadColumnSettings() {
        try {
            // 1. Gọi API /load_settings
            const response = await fetch('/load_settings');
            if (!response.ok) {
                throw new Error('Không thể tải cài đặt từ server.');
            }
            
            // settingsMap = {'col_pass': 'true', 'col_fa2': 'false', ...}
            const settingsMap = await response.json();

            // 2. Nếu server trả về cài đặt (không rỗng)
            if (Object.keys(settingsMap).length > 0) {
                columnToggles.forEach(checkbox => {
                    const setting = settingsMap[checkbox.name];
                    if (setting !== undefined) {
                        // Áp dụng cài đặt từ server
                        checkbox.checked = (setting === 'true');
                    }
                    // Nếu không có cài đặt (undefined), giữ nguyên mặc định
                });
            }
            // Nếu server không trả về gì (user mới), giữ nguyên mặc định từ HTML
            
        } catch (error) {
            console.error('Lỗi khi tải cài đặt:', error);
            showToast(error.message, true);
        } finally {
            // 3. Luôn cập nhật bảng sau khi tải xong (hoặc lỗi)
            updateColumnVisibility();
        }
    }
    
    function applyPreset(presetList) {
        columnToggles.forEach(checkbox => {
            const colName = checkbox.name.replace('col_', '');
            checkbox.checked = presetList.includes(colName);
        });
        updateColumnVisibility();
        showToast('Đã áp dụng preset. Hãy bấm "Lưu" để giữ lại.');
    }

    // --- GẮN SỰ KIỆN (EVENT LISTENERS) ---

    // 1. Click checkbox -> Chỉ cập nhật bảng (Không lưu)
    columnToggles.forEach(checkbox => {
        checkbox.addEventListener('change', () => {
            updateColumnVisibility();
        });
    });

    // 2. Click nút "Lưu cài đặt" -> Gọi hàm save mới
    if (btnSaveSettings) {
        btnSaveSettings.addEventListener('click', () => {
            saveColumnSettings();
        });
    }

    // 3. Click nút "Hiển thị tối ưu" (Không đổi)
    if (btnPresetOptimal) {
        const optimalPreset = ['pass', 'fa2']; 
        btnPresetOptimal.addEventListener('click', () => {
            applyPreset(optimalPreset);
        });
    }

    // 4. Click nút "Khôi phục mặc định" (Không đổi)
    if (btnPresetDefault) {
        const defaultPreset = [
            'pass', 'fa2', 'token', 'cookie', 'email', 'passmail', 'mailrecovery',
            'name', 'friends', 'groups', 'gender', 'proxy', 'interactEnd',
            'status', 'idfile', 'ghiChu'
        ];
        btnPresetDefault.addEventListener('click', () => {
            applyPreset(defaultPreset);
        });
    }

    // Tải cài đặt của người dùng khi mở trang (Bây giờ sẽ gọi API)
    loadColumnSettings();
});