# Lõi Rattle

`nguyen_tac/` là tầng sâu nhất: năm giới, lục hoà, và phiếu của Ban quản trị.

**Tình trạng 31/12/2026: đã viết, CHƯA dịch và CHƯA chứng minh lần nào**, vì máy dựng Rattle chưa có. Việc đầu tiên khi có máy:

    cd loi && bazel run //nguyen_tac:nguyen_tac.dev

Còn mục tiêu nào mở thì viết chứng minh trong `proofs/`. Không được nới lỏng `ensures`, bỏ `giu`, hay thêm `proved = False`. Nghi nhất là phép `take` trên chuỗi dài khoảng 1.700 byte: có thể cần một bổ đề `take (length a) (a ++ b) ≡ a`.
