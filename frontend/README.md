# TTCS1 Frontend (React + Vite)

Frontend mock cứng cho luồng:

1. Đăng nhập
2. Upload và quản lý tài liệu
3. Chọn 2 tài liệu để so sánh
4. Màn kết quả hiển thị khác biệt + 2 khung nội dung, click khác biệt để nhảy vị trí tương ứng

## Run local

```bash
cd frontend
npm install
npm run dev
```

## Build

```bash
cd frontend
npm run build
npm run preview
```

## Notes

- Dữ liệu đang hard-code trong `src/data/mockData.js`, mô phỏng format `report.json` từ backend `main.py`.
- Backend có thể thay bằng API thật sau, FE đã chia màn sẵn để nối endpoint.
