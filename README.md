<div align="center">

# TEAM AXIOM

### AI4INDUSTRY CHALLENGE 2026

**Hệ thống hỏi đáp mạng truyền thông công nghiệp bằng RAG ngoại tuyến · bản GPU**

Qwen3-4B · BM25 · NVIDIA CUDA · Docker Compose

[Triển khai nhanh](#trien-khai) · [Kiến trúc](#kien-truc) · [Kết quả](#ket-qua) · [compose.yaml](compose.yaml) · [Docker Hub](https://hub.docker.com/r/dangrangtoo/axiom-ai4industry-2026/tags)

</div>

> [!IMPORTANT]
> **Bản nộp BTC:** `dangrangtoo/axiom-ai4industry-2026:v2-gpu`, digest `sha256:e7a0466d…3f22`.
> Mã nguồn trong repo khớp từng byte với 27 tệp ứng dụng trong image. Chỉ chạy một bản mỗi lần trên cổng 9006.

## 01 — Bản nộp

| | GPU — bản nộp | CPU — dự phòng |
|---|---|---|
| Image | `dangrangtoo/axiom-ai4industry-2026:v2-gpu` | `dinhhuy04/axiom-ai4industry-2026` (cpu6-16b) |
| Digest | `sha256:e7a0466d0cf903e2161ce2fb4eb42f623c6aa0580f44dca79f2fcc08f3963f22` | `sha256:cc8a4a378b163903fece38e03c2012be438b75fe71f743c5e3dd4965952341f8` |
| Cấu hình | [compose.yaml](compose.yaml) | compose CPU đã nộp trước đó |
| Câu mẫu BTC | **10/10** · 8,2 s/câu | 9/10 · ~25 s/câu |

- **Model:** Qwen3-4B Q4_K_M (4B tham số, Apache-2.0), kiểm tra SHA-256 khi nạp. Model và kho tri thức giữ nguyên từ bản CPU.
- **Suy luận:** llama-cpp-python 0.3.18 biên dịch với CUDA 12.6, toàn bộ layer chạy trên GPU. Chạy hoàn toàn cục bộ, tiến trình trả lời bị chặn mọi kết nối mạng.
- **Hai lượt trả lời:** lượt nhanh chọn đáp án chỉ từ bằng chứng; lượt suy luận Qwen3 (tối đa 30 s) kiểm tra lại. Cả hai nằm trong hạn 60 s mỗi câu, dưới giới hạn 90 s của BTC.
- **Không bỏ trống:** suy luận từ chối thì dùng đáp án nhanh; cả hai từ chối thì mô hình vẫn chọn phương án hợp lý nhất, vì bỏ trống cũng mất lượt như trả lời sai.

<a id="trien-khai"></a>

## 02 — Triển khai nhanh cho BTC

**Chỉ pull, không build lại, không tải thêm model hay kho tri thức.** Yêu cầu: Linux amd64, Docker Engine và Compose v2, NVIDIA driver cùng Container Toolkit tương thích CUDA 12.6, GPU Ampere, Ada (L40S) hoặc Hopper. BTC cấp mạng ngoài `tunnel-net` và `GPU_ID` (mặc định 0); cổng 9006 phải trống.

```bash
git clone https://github.com/HaiDang193/axiom-ai4industry-2026-gpu.git
cd axiom-ai4industry-2026-gpu
docker network inspect tunnel-net
docker compose config -q
docker compose pull
docker compose up -d --no-build
docker compose ps
curl -fsS http://127.0.0.1:9006/health
```

| Thông số triển khai | Giá trị |
|---|---|
| Service | `axiom` |
| Container / alias | `axiom-ai4i-9006` |
| Port host : container | `9006:8000` |
| Mạng ngoài | `tunnel-net` |
| Thiết bị | NVIDIA, `GPU_ID` do BTC cấp |
| Giao diện | `/` |
| Health check | `/health` (sẵn sàng sau khoảng 1 phút) |
| Hỏi đáp | `POST /answer`, header `X-Axiom: 1`, thân là câu hỏi định dạng BTC |

<details>
<summary><b>Ví dụ gọi API</b></summary>

```bash
curl -s -X POST http://127.0.0.1:9006/answer \
  -H 'X-Axiom: 1' -H 'Content-Type: text/plain; charset=utf-8' \
  --data-binary @eval/mau01.txt
```

Hỗ trợ ba dạng câu hỏi: `Câu hỏi:` (một đáp án), `Câu hỏi (có nhiều đáp án đúng):` và `Câu hỏi (đúng hay sai?):`. Mỗi phương án A–D nằm trên một dòng riêng sau dòng `Đáp án:`.

Kết quả là JSON gồm `answer`, `sources` (đoạn giáo trình đã dùng), `elapsed_ms` và `thinking`. Mỗi lần xử lý một câu; gửi chồng nhận `409 BUSY`.

</details>

<a id="kien-truc"></a>

## 03 — Kiến trúc hệ thống

```mermaid
flowchart TD
    A["Câu hỏi từ giao diện / API"] --> B["Đọc định dạng BTC"]
    B --> C["BM25 retrieval<br/>đề bài + đề bài kèm phương án"]
    K[("KB giáo trình đã OCR")] --> C
    C --> D["7 đoạn bằng chứng tốt nhất"]
    D --> E["Lượt nhanh<br/>Qwen3-4B trên GPU"]
    D --> T["Lượt suy luận Qwen3<br/>tối đa 30 s"]
    T -->|"có đáp án"| G["Kết quả + bằng chứng"]
    T -->|"từ chối"| E
    E -->|"có đáp án"| G
    E -->|"từ chối"| F["Bắt buộc chọn<br/>phương án hợp lý nhất"]
    F --> G
```

| Thành phần | Vị trí |
|---|---|
| Web UI / HTTP | [index.html](index.html), [web.py](web.py) |
| Đọc câu hỏi BTC | [btc.py](btc.py) |
| Điều phối RAG / deadline / dự phòng | [src/core/](src/core/) |
| Retrieval BM25 / context | [src/retrieval/](src/retrieval/) |
| LLM / kiểm tra đáp án | [src/inference/](src/inference/) |
| Xử lý KB | [src/data/](src/data/) |
| Bộ câu hỏi kiểm thử | [eval/](eval/) |
| Thông tin model | [model.json](model.json) |
| Dựng image | [Dockerfile.gpu](Dockerfile.gpu), [Dockerfile](Dockerfile) |

KB và tệp GGUF nằm trong image, không đưa lên GitHub. `Dockerfile.gpu` lấy image CPU đã nộp làm nền và chỉ thay 4 tệp (`src/core/rag.py`, `src/inference/local_llm.py`, `web.py`, `index.html`); dùng để tái dựng, không cần build trên máy BTC.

<a id="ket-qua"></a>

## 04 — Kết quả kiểm thử

Đo trên RTX 4060 laptop (8 GB); L40S của BTC mạnh hơn nên dự kiến nhanh hơn.

| Bộ câu hỏi | Thư mục | Đúng | Trung bình / câu |
|---|---|---|---|
| Câu mẫu BTC | [eval/](eval/) | **10/10** | 8,2 s |
| Câu của đội | [eval/team/](eval/team/) | **37/40** | 11,2 s |
| Câu từ giáo trình | [eval/book20/](eval/book20/) | **17/20** | 14,5 s |
| Câu tính toán | [eval/calc/](eval/calc/) | **4/4** | 9,5 s |
| **Tổng** | | **68/74 (≈92%)** | |

| So sánh trên 40 câu của đội | Đúng | Bỏ trống |
|---|---|---|
| Chỉ lượt suy luận | 31/40 | 7 |
| Suy luận + dự phòng (bản nộp) | **37/40** | **0** |

Đáp án các bộ ngoài câu mẫu BTC do đội tự soạn. Chạy lại một bộ trên máy chủ đang chạy:

```bash
cd eval
python run_set.py <nhan> http://localhost:9006
```

<details>
<summary><b>Biến môi trường có thể chỉnh</b></summary>

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `AXIOM_GPU_LAYERS` | `-1` | Số layer đưa lên GPU; `-1` là toàn bộ, `0` là chạy CPU |
| `AXIOM_THINK` | `all` | `all`: suy luận mọi câu; `calc`: chỉ câu tính toán; `off`: tắt |
| `AXIOM_THINK_SECONDS` | `30` | Thời gian tối đa cho lượt suy luận |
| `AXIOM_TOP_K` | `7` | Số đoạn bằng chứng đưa vào mô hình |
| `AXIOM_FLASH_ATTN` | `0` | Bật flash attention (`1`) |

</details>

## 05 — Nhóm thực hiện

**Team AXIOM:** Huy (trưởng nhóm), Bình, Đăng, Hùng, Tùng.  
**Giảng viên hướng dẫn:** Thầy Kiên.

---

<div align="center">

[compose.yaml](compose.yaml) · [Docker Hub](https://hub.docker.com/r/dangrangtoo/axiom-ai4industry-2026/tags) · [Repo nhóm](https://github.com/dinhhuy410/axiom-ai4industry-2026)

</div>
