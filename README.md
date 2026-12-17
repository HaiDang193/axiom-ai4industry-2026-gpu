# AXIOM · AI4Industry 2026

Hệ thống hỏi đáp trắc nghiệm về **mạng truyền thông công nghiệp** của đội AXIOM. Mỗi câu hỏi được trả lời bằng cách tìm đoạn liên quan trong kho tri thức (giáo trình) rồi để mô hình ngôn ngữ chạy cục bộ chọn đáp án dựa trên bằng chứng đó. Toàn bộ chạy offline trong một container, không gọi API bên ngoài.

**Image nộp BTC (bản GPU):**

```
docker.io/dangrangtoo/axiom-ai4industry-2026:v2-gpu@sha256:e7a0466d0cf903e2161ce2fb4eb42f623c6aa0580f44dca79f2fcc08f3963f22
```

Mã nguồn trong repo này khớp từng byte với 27 tệp ứng dụng trong image trên.

## Chạy

```
docker compose -f compose.yaml up -d
```

- Cổng `9006` trên máy chủ → `8000` trong container
- Chọn GPU bằng biến `GPU_ID` (mặc định `0`), ví dụ `GPU_ID=1 docker compose up -d`
- Cần mạng ngoài `tunnel-net` có sẵn trên máy chủ BTC
- Cần NVIDIA driver và NVIDIA Container Toolkit; đã dựng mã cho Ampere, Ada (L40S) và Hopper

Sau khoảng 1 phút khởi động: giao diện web tại `http://<máy>:9006/`, kiểm tra sẵn sàng tại `/health`.

## Gọi API

```
POST /answer
Header: X-Axiom: 1
Body (text/plain, UTF-8): một câu hỏi đúng định dạng BTC
```

Ví dụ thân yêu cầu:

```
Câu hỏi: Trong mô hình phân cấp chức năng của một công ty sản xuất công nghiệp, thứ tự các cấp mạng đi từ dưới lên trên là gì?
Đáp án:
A. Bus trường → Bus hệ thống → Mạng xí nghiệp → Mạng công ty
B. Mạng công ty → Mạng xí nghiệp → Bus hệ thống → Bus trường
C. Bus hệ thống → Bus trường → Mạng công ty → Mạng xí nghiệp
D. ...
```

Hỗ trợ ba dạng: `Câu hỏi:` (một đáp án), `Câu hỏi (có nhiều đáp án đúng):` và `Câu hỏi (đúng hay sai?):`. Kết quả trả về JSON gồm `answer`, `sources` (đoạn giáo trình đã dùng), `elapsed_ms` và `thinking` (thông tin lượt suy luận). Mỗi lần xử lý một câu; gửi chồng sẽ nhận `409 BUSY`.

## Cách hệ thống trả lời

1. **Đọc câu hỏi** (`btc.py`): tách đề và các phương án A–D theo định dạng BTC.
2. **Tìm bằng chứng** (`src/retrieval/`): BM25 trên kho tri thức đã chia đoạn, truy vấn bằng đề bài và đề bài kèm phương án; lấy 7 đoạn tốt nhất.
3. **Trả lời nhanh** (`src/inference/grounded_mcq.py`): Qwen3-4B (GGUF Q4_K_M, llama.cpp) chọn đáp án chỉ từ bằng chứng; được phép trả `INSUFFICIENT_EVIDENCE` khi bằng chứng không đủ.
4. **Suy luận** (`src/core/rag.py`): mỗi câu có thêm một lượt suy luận của Qwen3, tối đa 30 giây.
5. **Dự phòng**: suy luận từ chối thì dùng đáp án nhanh; cả hai cùng từ chối thì vẫn bắt buộc chọn phương án hợp lý nhất, vì bỏ trống cũng mất lượt như trả lời sai.

Mỗi câu có hạn 60 giây trong máy chủ, dưới giới hạn 90 giây của BTC. Tiến trình trả lời bị chặn mọi kết nối mạng.

**Mô hình:** [Qwen/Qwen3-4B-GGUF](https://huggingface.co/Qwen/Qwen3-4B-GGUF), tệp `Qwen3-4B-Q4_K_M.gguf`, 4 tỷ tham số, giấy phép Apache-2.0. Mã băm và phiên bản ghi trong `model.json`; mô hình được kiểm tra mã băm khi nạp.

## Kết quả kiểm thử

Chạy trên RTX 4060 laptop:

| Bộ câu hỏi | Thư mục | Đúng | Trung bình / câu |
|---|---|---|---|
| Câu mẫu BTC | `eval/` | 10/10 | 8,2 s |
| Câu của đội | `eval/team/` | 37/40 | 11,2 s |
| Câu từ giáo trình | `eval/book20/` | 17/20 | 14,5 s |
| Câu tính toán | `eval/calc/` | 4/4 | 9,5 s |

Bản CPU trước đó đạt 9/10 câu mẫu, khoảng 25 giây mỗi câu. Đáp án của các bộ ngoài câu mẫu BTC do đội tự soạn.

Chạy lại một bộ trên máy chủ đang chạy:

```
cd eval
python run_set.py <nhan> http://localhost:9006
```

Kết quả ghi vào `results-<nhan>.csv` cạnh script.

## Cấu trúc repo

| Đường dẫn | Nội dung |
|---|---|
| `compose.yaml` | Tệp compose nộp BTC |
| `Dockerfile.gpu` | Dựng image GPU trên nền image CPU |
| `Dockerfile` | Dựng image CPU gốc (cần model và kho tri thức) |
| `web.py`, `index.html` | Máy chủ HTTP và giao diện web |
| `btc.py` | Đọc câu hỏi theo định dạng BTC |
| `src/core/` | Ghép các bước, giới hạn thời gian, chạy theo lô |
| `src/retrieval/` | BM25, tạo truy vấn, đóng gói bằng chứng |
| `src/inference/` | Gọi Qwen3 qua llama.cpp, kiểm tra định dạng đáp án |
| `src/data/kb_candidate/` | Chia đoạn và đóng gói kho tri thức |
| `eval/` | Bộ câu hỏi kiểm thử và kết quả |
| `model.json` | Thông tin và mã băm mô hình |

Repo không chứa trọng số mô hình và kho tri thức; chúng nằm sẵn trong image.

## Dựng lại image (không bắt buộc)

```
docker build -f Dockerfile.gpu -t axiom:v2-gpu .
docker run -d --gpus all -p 9006:8000 axiom:v2-gpu
```

`Dockerfile.gpu` lấy image CPU đã nộp (`dinhhuy04/axiom-ai4industry-2026@sha256:cc8a4a37…`, có sẵn mô hình và kho tri thức) làm nền, biên dịch lại llama-cpp-python 0.3.18 với CUDA 12.6 và thay 4 tệp: `src/core/rag.py`, `src/inference/local_llm.py`, `web.py`, `index.html`. Lần đầu mất khoảng 20–40 phút.

Biến môi trường có thể chỉnh:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `AXIOM_GPU_LAYERS` | `-1` | Số layer đưa lên GPU; `-1` là toàn bộ, `0` là chạy CPU |
| `AXIOM_THINK` | `all` | `all`: suy luận mọi câu; `calc`: chỉ câu tính toán; `off`: tắt |
| `AXIOM_THINK_SECONDS` | `30` | Thời gian tối đa cho lượt suy luận |
| `AXIOM_TOP_K` | `7` | Số đoạn bằng chứng đưa vào mô hình |
| `AXIOM_FLASH_ATTN` | `0` | Bật flash attention (`1`) |

## Đội AXIOM

AI4Industry 2026.
