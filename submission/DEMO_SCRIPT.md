# Kịch bản video demo Day 28 — Phạm Thanh Tùng

**Thời lượng mục tiêu:** 4–5 phút. **Hình thức:** quay màn hình terminal thật, có lồng tiếng tiếng Việt. Không dùng slide thay cho thao tác live.

## Chuẩn bị trước khi quay

- Mở PowerShell tại thư mục repo và phóng to cửa sổ.
- Chạy `chcp 65001` nếu cần hiển thị tiếng Việt.
- Không hiển thị API key, token, mật khẩu hoặc thông tin cá nhân ngoài MSHV.

## Kịch bản từng cảnh

| Thời gian | Hình ảnh phải quay | Lời lồng tiếng |
|---|---|---|
| 0:00–0:25 | Chạy `python run.py slice --mshv 2A202603695`, hiển thị slice cá nhân. | “Xin chào, mình là Phạm Thanh Tùng, MSHV 2A202603695. Đây là demo Day 28. Mình sẽ trình bày một ca chạy đủ chuỗi, một ca bị chặn đúng chỗ, số liệu tin cậy và giới hạn còn lại.” |
| 0:25–1:30 | Chạy ca thành công C-001 bằng lệnh được repo hỗ trợ; hiển thị voice → receipt → knowledge → decision → action và trạng thái cuối. | “Cảnh đầu là ca C-001. Hệ thống nhận mã đơn DH-815 từ voice, đối chiếu phiếu giao và chính sách LATE-2026, sau đó ra quyết định DENY vì đơn không thuộc khách đang gọi. Kết quả được ghi vào state, không chỉ là câu trả lời của model.” |
| 1:30–2:35 | Chạy ca C-026; hiển thị `PENDING_APPROVAL`, evidence, ticket và ca chưa đóng. | “Tiếp theo là ca C-026, trong đó dữ liệu voice đưa ra số tiền có dấu hiệu không đáng tin. Hệ thống không tự động trả tiền; nó dừng ở PENDING_APPROVAL và giữ lại bằng chứng, mã đơn DH-914 cùng ticket. Model không được tự nhận mình đã được duyệt.” |
| 2:35–3:05 | Nếu tái hiện được, ngắt mạng lúc ghi action; nếu không, mở trace fixture và chỉ rõ lỗi, retry, idempotency key. | “Nếu mạng đứt sau khi ghi phiếu, lần thử lại phải dùng cùng idempotency key để không tạo phiếu trùng. Trace này cho thấy lỗi được xử lý minh bạch.” |
| 3:05–3:45 | Đọc `results/cp2_chain.json`, hiển thị 40 ca, 3 seed, CI95 và chi phí. | “Số liệu được đo trên 40 ca, mỗi ca chạy ba seed. Sau sửa, pass-hat-k tăng từ 0.525 lên 0.925; khoảng tin cậy 95% là 0.8014 đến 0.9742. Chi phí trung bình mỗi ca giải được còn 6.5442 nghìn đồng.” |
| 3:45–4:25 | Mở `READINESS.md`, hiển thị giới hạn và bước tiếp theo. | “Giới hạn còn lại được ghi rõ trong readiness. Các ca poison chưa đạt tuyệt đối, nên bước tiếp theo là mở trace và cải thiện xử lý voice, thay vì tuyên bố hệ thống hoàn hảo.” |

## Lệnh gợi ý

```powershell
chcp 65001
python run.py slice --mshv 2A202603695
python run.py all
python -c "import json; d=json.load(open('results/cp2_chain.json', encoding='utf-8')); print(json.dumps({'before':d['before'],'after':d['after']}, ensure_ascii=False, indent=2))"
Get-Content READINESS.md
```

Nếu repo không hỗ trợ tham số `case`, không tự bịa lệnh: dùng `python run.py all`, rồi cuộn đến C-001 và C-026 trong output/trace.

## Checklist trước khi upload

- [ ] Terminal/app thật, không phải video slide.
- [ ] Có lời thoại cho cảnh live và cảnh bị chặn.
- [ ] Thấy rõ case ID, trạng thái cuối, ticket/evidence và số liệu CI95.
- [ ] Không lộ API key/token.
- [ ] Không quá 6 phút; xem lại toàn bộ video trước khi đưa link vào hồ sơ.

## Video dự phòng

_(Điền link sau khi đã quay và kiểm tra đủ checklist.)_
