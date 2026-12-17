# AXIOM · AI4Industry 2026 · v2-gpu

Mã nguồn của image đội AXIOM nộp cho BTC (bản GPU):

```
docker.io/dangrangtoo/axiom-ai4industry-2026:v2-gpu@sha256:e7a0466d0cf903e2161ce2fb4eb42f623c6aa0580f44dca79f2fcc08f3963f22
```

Chạy bằng `compose.yaml` trong repo này (cổng 9006 → 8000, GPU chọn qua `GPU_ID`, mạng `tunnel-net`).

## Bản này thay đổi gì so với bản CPU đã nộp

Image GPU dựng tiếp trên image CPU `dinhhuy04/axiom-ai4industry-2026@sha256:cc8a4a37…` (đã có model Qwen3-4B và kho tri thức). Chỉ thay:

- `Dockerfile.gpu`: build lại llama-cpp-python 0.3.18 có CUDA (Ampere, Ada/L40S, Hopper), toàn bộ layer model chạy trên GPU
- `src/core/rag.py`: mỗi câu có một lượt suy luận Qwen3 (tối đa 30 s); suy luận từ chối thì dùng đáp án nhanh; cả hai từ chối thì vẫn bắt buộc chọn đáp án
- `src/inference/local_llm.py`: tuỳ chọn flash attention (`AXIOM_FLASH_ATTN=1`, mặc định tắt)
- `web.py`, `index.html`: giao diện hiện đáp án nhanh và đáp án sau suy luận

Repo không chứa trọng số model và kho tri thức; chúng nằm trong image nền.

## Kết quả kiểm thử (RTX 4060 laptop)

| Bộ câu hỏi | Đúng | Trung bình / câu |
|---|---|---|
| 10 câu mẫu BTC | 10/10 | 8,2 s |
| 40 câu của đội | 37/40 | 11,2 s |
| 20 câu từ giáo trình | 17/20 | 14,5 s |
| 4 câu tính toán | 4/4 | 9,5 s |

Câu hỏi và kết quả nằm trong `eval/`. Chạy lại: `cd eval && python run_set.py <tên> http://localhost:9006`.

## Build lại (không bắt buộc)

```
docker build -f Dockerfile.gpu -t axiom:v2-gpu .
docker run -d --gpus all -p 9006:8000 axiom:v2-gpu
```
