"""
Dataset builder — đọc 10 KB .md files và sinh training data cho:
1. Tokenizer training (raw text corpus)
2. Encoder training (query, passage) pairs  
3. Generator training (prompt, answer) pairs

Chạy: python -m ai.training.dataset
"""
import re
import json
import random
from pathlib import Path
from typing import List, Dict, Tuple

# ── Đọc KB Documents ──────────────────────────────────────────────────────────

KB_DIR = Path(__file__).parent.parent.parent / "knowledge_base" / "documents"

CATEGORY_NAMES = {
    "y_te":       "Y tế & Dược phẩm",
    "dien_tu":    "Điện tử & Công nghệ",
    "thoi_trang": "Thời trang & Trang sức",
    "do_choi":    "Đồ chơi & Trẻ em",
    "nha_cua":    "Nhà cửa & Nội thất",
    "the_thao":   "Thể thao & Outdoor",
    "sach":       "Sách & Văn phòng phẩm",
    "lam_dep":    "Làm đẹp & Skincare",
    "thuc_pham":  "Thực phẩm & Đồ uống",
    "o_to":       "Ô tô & Xe máy",
}


def load_all_documents() -> Dict[str, List[Dict]]:
    """Load tất cả .md files từ 10 category folders."""
    all_docs = {}
    for cat_id in CATEGORY_NAMES:
        cat_dir = KB_DIR / cat_id
        if not cat_dir.exists():
            print(f"  ⚠️  Không tìm thấy {cat_dir}")
            continue
        docs = []
        for md_file in sorted(cat_dir.glob("*.md")):
            content = md_file.read_text(encoding="utf-8")
            docs.append({
                "category": cat_id,
                "filename": md_file.name,
                "content": content,
            })
        all_docs[cat_id] = docs
        total_chars = sum(len(d["content"]) for d in docs)
        print(f"  📄 [{cat_id}] {len(docs)} files — {total_chars:,} chars")
    return all_docs


def extract_sections(md_content: str) -> List[Dict]:
    """
    Chia markdown thành các sections dựa theo ## headings.
    Đồng thời trích xuất các thuộc tính dạng Key: Value.
    """
    sections = []
    current_heading = "Giới thiệu"
    current_lines = []

    for line in md_content.split("\n"):
        if line.startswith("## "):
            # Lưu section trước
            if current_lines:
                text = "\n".join(current_lines).strip()
                if len(text) > 30:
                    attrs = extract_attributes(text)
                    sections.append({"heading": current_heading, "content": text, "attributes": attrs})
            current_heading = line.strip("# ").strip()
            current_lines = []
        else:
            current_lines.append(line)

    # Lưu section cuối
    if current_lines:
        text = "\n".join(current_lines).strip()
        if len(text) > 30:
            attrs = extract_attributes(text)
            sections.append({"heading": current_heading, "content": text, "attributes": attrs})

    return sections


def extract_attributes(text: str) -> Dict[str, str]:
    """Trích xuất các dòng dạng '- **Key**: Value' hoặc 'Key: Value'."""
    attrs = {}
    lines = text.split("\n")
    for line in lines:
        # Match '- **Key**: Value' hoặc '- Key: Value'
        match = re.search(r"-\s+\**([\w\s]+)\**:\s+(.*)", line)
        if match:
            key = match.group(1).strip()
            val = match.group(2).strip()
            attrs[key] = val
    return attrs


def chunk_text(text: str, chunk_size: int = 350, overlap: int = 70) -> List[str]:
    """Chia text thành các chunks overlap nhau."""
    # Ưu tiên tách tại dấu chấm hoặc xuống dòng
    sentences = re.split(r"(?<=[.!?])\s+|\n{2,}", text)
    chunks = []
    current = []
    current_len = 0

    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if current_len + len(sent) > chunk_size and current:
            chunks.append(" ".join(current))
            # Overlap: giữ lại sentences cuối
            overlap_sents = []
            ol = 0
            for s in reversed(current):
                if ol + len(s) > overlap:
                    break
                overlap_sents.insert(0, s)
                ol += len(s)
            current = overlap_sents
            current_len = sum(len(s) for s in current)
        current.append(sent)
        current_len += len(sent)

    if current:
        chunks.append(" ".join(current))

    return [c for c in chunks if len(c) > 30]


# ── Query Templates ───────────────────────────────────────────────────────────

QUERY_TEMPLATES = {
    "y_te": [
        "{heading} là gì?",
        "Cách sử dụng {heading} như thế nào?",
        "Tôi cần biết gì về {keyword}?",
        "{keyword} có tác dụng phụ không?",
        "Liều dùng {keyword} là bao nhiêu?",
        "Sự khác biệt giữa các loại {heading}?",
        "Nên chọn {heading} nào cho người cao tuổi?",
        "{heading} có chống chỉ định gì?",
        "Mua {keyword} ở đâu uy tín?",
        "{heading} dành cho trẻ em có khác không?",
        "Cần lưu ý gì khi dùng {keyword}?",
        "{keyword} bảo quản như thế nào?",
    ],
    "dien_tu": [
        "{heading} loại nào tốt nhất hiện nay?",
        "So sánh {heading} tầm giá 10-20 triệu?",
        "{keyword} có phù hợp để làm việc văn phòng không?",
        "Cấu hình {heading} nào phù hợp với sinh viên?",
        "Nên mua {heading} hãng nào?",
        "{heading} tốt nhất trong tầm giá dưới 15 triệu?",
        "Sự khác biệt giữa {keyword} và các model khác?",
        "{heading} pin trâu nhất là cái nào?",
        "Mua {heading} cũ có nên không?",
        "{keyword} warranty bao lâu?",
        "Nên chọn {heading} màn hình bao nhiêu inch?",
        "{heading} gaming tầm trung nào tốt?",
    ],
    "thoi_trang": [
        "Phong cách {heading} phù hợp với dịp nào?",
        "Cách phối đồ {heading}?",
        "{keyword} chất liệu gì tốt nhất?",
        "Xu hướng {heading} mùa này?",
        "Size {keyword} tương ứng với cân nặng bao nhiêu?",
        "Cách bảo quản {heading}?",
        "{heading} mặc đi làm có phù hợp không?",
        "Nên chọn màu {keyword} nào cho người da ngăm?",
        "{heading} giá bao nhiêu là hợp lý?",
        "Thương hiệu {keyword} nào tốt nhất?",
    ],
    "do_choi": [
        "{heading} phù hợp với bé mấy tuổi?",
        "Đồ chơi {keyword} có an toàn không?",
        "Nên chọn {heading} gì cho bé học tốt hơn?",
        "{keyword} có chứng chỉ an toàn nào?",
        "So sánh các loại {heading} cho trẻ em?",
        "{heading} STEM tốt nhất cho bé 6-10 tuổi?",
        "Đồ chơi {keyword} có kích thích sáng tạo không?",
        "Tặng {heading} cho bé gái 5 tuổi nên chọn gì?",
    ],
    "nha_cua": [
        "{heading} loại nào bền nhất?",
        "Cách chọn {keyword} cho phòng nhỏ?",
        "{heading} nên mua ở đâu?",
        "Giá {heading} tầm bao nhiêu là hợp lý?",
        "Cách bảo quản {heading}?",
        "So sánh {keyword} các thương hiệu?",
        "{heading} nào tiết kiệm điện nhất?",
        "Lắp đặt {keyword} có khó không?",
        "Bảo hành {heading} bao lâu?",
        "{heading} phù hợp phòng bao nhiêu m2?",
    ],
    "the_thao": [
        "{heading} phù hợp cho người mới bắt đầu?",
        "Cách chọn {keyword} đúng size?",
        "{heading} nào tốt cho việc chạy bộ?",
        "Thiết bị {heading} cần thiết cho gym?",
        "So sánh {keyword} các dòng sản phẩm?",
        "{heading} tập luyện hàng ngày có ok không?",
        "Nên mua {heading} của hãng nào?",
        "{keyword} chống nước không?",
        "Bảo quản {heading} như thế nào?",
    ],
    "sach": [
        "{heading} nào nên đọc đầu tiên?",
        "Sách {keyword} phù hợp với người mới?",
        "Top sách {heading} hay nhất?",
        "{keyword} có phiên bản tiếng Việt không?",
        "Nên mua {heading} ở dạng nào?",
        "Sách {keyword} của tác giả nào tốt nhất?",
        "{heading} nên đọc theo thứ tự nào?",
        "Mua {keyword} ebook hay sách giấy?",
    ],
    "lam_dep": [
        "{heading} phù hợp với da dầu không?",
        "Cách dùng {keyword} đúng cách?",
        "{heading} nào an toàn cho da nhạy cảm?",
        "Thứ tự dùng {keyword} trong skincare routine?",
        "So sánh {heading} các thương hiệu?",
        "{keyword} có tác dụng phụ không?",
        "{heading} cho da mụn nên chọn loại nào?",
        "Dùng {keyword} bao lâu thì thấy hiệu quả?",
        "Mua {heading} chính hãng ở đâu?",
        "{keyword} có SPF không?",
    ],
    "thuc_pham": [
        "{heading} có lợi gì cho sức khỏe?",
        "Cách bảo quản {keyword} đúng cách?",
        "{heading} nên ăn bao nhiêu mỗi ngày?",
        "Sự khác biệt {keyword} organic và thường?",
        "{heading} phù hợp cho người ăn kiêng không?",
        "{heading} có phù hợp cho người tiểu đường không?",
        "Mua {keyword} sạch ở đâu?",
        "{heading} làm từ nguyên liệu gì?",
        "Hạn sử dụng {keyword} là bao lâu?",
    ],
    "o_to": [
        "{heading} nào phù hợp cho xe tôi?",
        "Cách chọn {keyword} đúng thông số?",
        "{heading} nên thay bao lâu một lần?",
        "Dấu hiệu {keyword} cần thay mới?",
        "So sánh {heading} các thương hiệu?",
    ],
}

# Templates chung (dùng cho mọi category)
GENERIC_TEMPLATES = [
    "Cho tôi biết về {heading}?",
    "{heading} là gì và có những loại nào?",
    "Tôi nên chú ý gì khi mua {keyword}?",
    "Thông tin chi tiết về {heading}?",
    "{keyword} có ưu điểm gì?",
]

# ── Augmentation variations ─────────────────────────────────────────────

QUERY_PREFIXES = [
    "", "Xin cho biết ", "Tư vấn giúp tôi ", "Bạn có thể giải thích ",
    "Tôi muốn hỏi về ", "Cho tôi hỏi ", "Có thể cho tôi biết ",
    "Hỏi về ", "Cần biết về ",
]
QUERY_SUFFIXES = [
    "", " không?", " được không?", " nhỉ?", " ạ?", " với ạ?",
]


def augment_query(query: str) -> List[str]:
    """Sinh thêm biến thể của một câu hỏi để tăng data."""
    variants = [query]
    for prefix in random.sample(QUERY_PREFIXES[1:], min(3, len(QUERY_PREFIXES)-1)):
        new_q = prefix + query[0].lower() + query[1:]
        variants.append(new_q)
    for suffix in random.sample(QUERY_SUFFIXES[1:], 2):
        base = query.rstrip("?!. ")
        variants.append(base + suffix)
    return list(set(v for v in variants if v.strip()))[:5]


    # Lấy keyword từ content (từ đầu tiên của heading hoặc từ nội dung)
    keyword = heading.split()[0] if heading else "sản phẩm"
    # Lấy một số keywords từ heading
    words = heading.split()
    keyword = " ".join(words[:min(3, len(words))])

    templates = QUERY_TEMPLATES.get(category, []) + GENERIC_TEMPLATES
    template = random.choice(templates)
    query = template.format(heading=heading, keyword=keyword)
    return query


# ── Sinh Training Data ────────────────────────────────────────────────────────

def build_corpus(all_docs: Dict[str, List[Dict]]) -> List[str]:
    """Corpus thô để train tokenizer — toàn bộ text."""
    corpus = []
    for cat_id, docs in all_docs.items():
        for doc in docs:
            corpus.append(doc["content"])
    # Thêm câu hỏi mẫu vào corpus để tokenizer biết query patterns
    for cat_id in CATEGORY_NAMES:
        templates = QUERY_TEMPLATES.get(cat_id, []) + GENERIC_TEMPLATES
        corpus.extend(templates)
    return corpus


def generate_query(heading: str, content: str, category: str) -> str:
    """Sinh câu hỏi tự nhiên từ heading và content."""
    words = heading.split()
    keyword = " ".join(words[:min(3, len(words))]) if words else "sản phẩm"
    templates = QUERY_TEMPLATES.get(category, []) + GENERIC_TEMPLATES
    template = random.choice(templates)
    return template.format(heading=heading, keyword=keyword)


def generate_all_queries(heading: str, content: str, category: str, n: int = 6) -> List[str]:
    """Sinh n câu hỏi đa dạng (không trùng) từ heading."""
    words = heading.split()
    keyword = " ".join(words[:min(3, len(words))]) if words else "sản phẩm"
    templates = QUERY_TEMPLATES.get(category, []) + GENERIC_TEMPLATES
    random.shuffle(templates)
    queries = set()
    for tmpl in templates:
        q = tmpl.format(heading=heading, keyword=keyword)
        queries.add(q)
        for variant in augment_query(q):
            queries.add(variant)
        if len(queries) >= n:
            break
    return list(queries)[:n]


# ── Sinh Training Data ────────────────────────────────────────────────────────

def build_corpus(all_docs: Dict[str, List[Dict]]) -> List[str]:
    """Corpus thô để train tokenizer — toàn bộ text."""
    corpus = []
    for cat_id, docs in all_docs.items():
        for doc in docs:
            corpus.append(doc["content"])
    for cat_id in CATEGORY_NAMES:
        templates = QUERY_TEMPLATES.get(cat_id, []) + GENERIC_TEMPLATES
        corpus.extend(templates)
    return corpus


def build_encoder_pairs(all_docs: Dict[str, List[Dict]], queries_per_section: int = 8) -> List[Dict]:
    """
    Sinh (query, positive_passage) pairs — augmented để có 2000+ pairs.
    - Mỗi section → queries_per_section câu hỏi khác nhau
    - Mỗi chunk của section đều được dùng làm positive
    - Augment query variants để tăng đa dạng
    """
    pairs = []
    for cat_id, docs in all_docs.items():
        for doc in docs:
            sections = extract_sections(doc["content"])
            for section in sections:
                chunks = chunk_text(section["content"])
                if not chunks:
                    continue

                # Sinh nhiều queries từ heading
                queries = generate_all_queries(
                    section["heading"], section["content"], cat_id, n=queries_per_section
                )

                # Pair mỗi query với TẤT CẢ chunks của section
                for query in queries:
                    for chunk in chunks:
                        pairs.append({
                            "query": query,
                            "positive": chunk,
                            "category": cat_id,
                            "section": section["heading"],
                        })
                        # Thêm heading riêng như một query variant
                        pairs.append({
                            "query": section["heading"],
                            "positive": chunk,
                            "category": cat_id,
                            "section": section["heading"],
                        })

    random.shuffle(pairs)
    print(f"  📊 Total encoder pairs generated: {len(pairs)}")
    return pairs


def build_generator_data(all_docs: Dict[str, List[Dict]]) -> List[Dict]:
    """
    Sinh (prompt, response) pairs gồm cả Positive (câu trả lời) và Negative (từ chối chuyên môn).
    """
    qa_pairs = []
    
    # 1. Positive Samples (Câu trả lời đúng chuyên môn)
    for cat_id, docs in all_docs.items():
        cat_name = CATEGORY_NAMES[cat_id]
        for doc in docs:
            sections = extract_sections(doc["content"])
            for section in sections:
                chunks = chunk_text(section["content"])
                if not chunks: continue
                
                # Sinh câu hỏi từ heading hoặc thuộc tính
                queries = generate_all_queries(section["heading"], section["content"], cat_id, n=3)
                
                for query in queries:
                    chunk = random.choice(chunks)
                    prompt = (
                        f"Bạn là chuyên gia tư vấn {cat_name}. "
                        f"Dựa trên thông tin sau:\n\n{chunk}\n\n"
                        f"Câu hỏi: {query}\n"
                        f"Câu trả lời:"
                    )
                    qa_pairs.append({
                        "prompt": prompt,
                        "answer": chunk.strip(),
                        "category": cat_id,
                        "type": "positive"
                    })

    # 2. Negative Samples (Huấn luyện từ chối nếu sai ngữ cảnh/chuyên môn)
    # Chúng ta đưa câu hỏi của Category A vào Context của Category B -> Model phải từ chối.
    cat_ids = list(CATEGORY_NAMES.keys())
    for i in range(len(cat_ids)):
        cat_a = cat_ids[i]
        cat_b = cat_ids[(i + 1) % len(cat_ids)] # Lấy category khác
        
        # Lấy một số câu hỏi từ Category A
        queries_a = []
        for doc in all_docs.get(cat_a, []):
            sections = extract_sections(doc["content"])
            for s in sections[:5]:
                queries_a.extend(generate_all_queries(s["heading"], s["content"], cat_a, n=1))
        
        # Lấy một số context từ Category B
        contexts_b = []
        for doc in all_docs.get(cat_b, []):
            contexts_b.extend(chunk_text(doc["content"]))

        for query in queries_a[:20]: # Giới hạn 20 mẫu mỗi cặp cat
            if not contexts_b: break
            ctx = random.choice(contexts_b)
            cat_name_b = CATEGORY_NAMES[cat_b]
            
            prompt = (
                f"Bạn là chuyên gia tư vấn {cat_name_b}. "
                f"Dựa trên thông tin sau:\n\n{ctx}\n\n"
                f"Câu hỏi: {query}\n"
                f"Câu trả lời:"
            )
            # Answer: Lời từ chối chuyên nghiệp
            answer = f"Xin lỗi, tôi là chuyên gia về {cat_name_b}. Câu hỏi của bạn về '{query}' không thuộc lĩnh vực chuyên môn của tôi nên tôi không thể tư vấn chính xác được."
            
            qa_pairs.append({
                "prompt": prompt,
                "answer": answer,
                "category": cat_b,
                "type": "refusal"
            })

    random.shuffle(qa_pairs)
    return qa_pairs


def build_lm_corpus(all_docs: Dict[str, List[Dict]]) -> List[str]:
    """
    Corpus dạng plain text để train Language Modeling (Phase 1 generator).
    Mỗi item là một đoạn text dài.
    """
    texts = []
    for cat_id, docs in all_docs.items():
        for doc in docs:
            # Chunk toàn bộ document
            chunks = chunk_text(doc["content"], chunk_size=512, overlap=50)
            texts.extend(chunks)
    random.shuffle(texts)
    return texts


# ── Save / Load data ──────────────────────────────────────────────────────────

DATA_DIR = Path(__file__).parent / "data"


def save_dataset(data: list, name: str) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / f"{name}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  💾 Saved {len(data)} records → {path}")
    return path


def load_dataset(name: str) -> list:
    path = DATA_DIR / f"{name}.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ── PyTorch Datasets ──────────────────────────────────────────────────────────

import torch
from torch.utils.data import Dataset


class EncoderPairDataset(Dataset):
    """Dataset cho training Encoder với contrastive loss."""

    def __init__(self, pairs: List[Dict], tokenizer, max_length: int = 128):
        self.pairs = pairs
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.pairs)

    def __getitem__(self, idx):
        pair = self.pairs[idx]
        q_ids = self.tokenizer.encode(
            pair["query"], max_length=self.max_length, padding=True, truncation=True
        )
        p_ids = self.tokenizer.encode(
            pair["positive"], max_length=self.max_length, padding=True, truncation=True
        )
        return {
            "query_ids": torch.tensor(q_ids, dtype=torch.long),
            "positive_ids": torch.tensor(p_ids, dtype=torch.long),
        }


class GeneratorDataset(Dataset):
    """Dataset cho training Generator (causal LM)."""

    def __init__(self, qa_pairs: List[Dict], tokenizer, max_length: int = 512):
        self.pairs = qa_pairs
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.pairs)

    def __getitem__(self, idx):
        item = self.pairs[idx]
        # Full sequence: prompt + answer
        full_text = item["prompt"] + " " + item["answer"]
        ids = self.tokenizer.encode(
            full_text,
            add_special_tokens=True,
            max_length=self.max_length,
            padding=True,
            truncation=True,
        )
        input_ids = torch.tensor(ids, dtype=torch.long)
        return {
            "input_ids": input_ids,
            "labels": input_ids.clone(),
        }


class LMDataset(Dataset):
    """Dataset cho Language Modeling phase (plain text)."""

    def __init__(self, texts: List[str], tokenizer, max_length: int = 256):
        self.texts = texts
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        ids = self.tokenizer.encode(
            self.texts[idx],
            add_special_tokens=True,
            max_length=self.max_length,
            padding=True,
            truncation=True,
        )
        input_ids = torch.tensor(ids, dtype=torch.long)
        return {"input_ids": input_ids, "labels": input_ids.clone()}


# ── Collate functions ─────────────────────────────────────────────────────────

def collate_encoder_pairs(batch: List[Dict]) -> Dict[str, torch.Tensor]:
    """Pad batch đến cùng độ dài."""
    from ai.models.config import PAD_ID
    max_q = max(b["query_ids"].size(0) for b in batch)
    max_p = max(b["positive_ids"].size(0) for b in batch)

    query_ids, pos_ids, q_masks, p_masks = [], [], [], []
    for b in batch:
        q = b["query_ids"]
        p = b["positive_ids"]
        q_pad = torch.cat([q, torch.full((max_q - q.size(0),), PAD_ID)])
        p_pad = torch.cat([p, torch.full((max_p - p.size(0),), PAD_ID)])
        query_ids.append(q_pad)
        pos_ids.append(p_pad)
        q_masks.append(torch.cat([torch.ones(q.size(0)), torch.zeros(max_q - q.size(0))]))
        p_masks.append(torch.cat([torch.ones(p.size(0)), torch.zeros(max_p - p.size(0))]))

    return {
        "query_ids": torch.stack(query_ids),
        "positive_ids": torch.stack(pos_ids),
        "query_mask": torch.stack(q_masks),
        "positive_mask": torch.stack(p_masks),
    }


def collate_lm(batch: List[Dict]) -> Dict[str, torch.Tensor]:
    """Pad batch cho LM training."""
    from ai.models.config import PAD_ID
    max_len = max(b["input_ids"].size(0) for b in batch)
    input_ids, labels, masks = [], [], []
    for b in batch:
        ids = b["input_ids"]
        pad_len = max_len - ids.size(0)
        padded = torch.cat([ids, torch.full((pad_len,), PAD_ID)])
        label = torch.cat([b["labels"], torch.full((pad_len,), -100)])  # -100 = ignore
        mask = torch.cat([torch.ones(ids.size(0)), torch.zeros(pad_len)])
        input_ids.append(padded)
        labels.append(label)
        masks.append(mask)
    return {
        "input_ids": torch.stack(input_ids),
        "labels": torch.stack(labels),
        "attention_mask": torch.stack(masks),
    }


# ── Main — Build all datasets ─────────────────────────────────────────────────

if __name__ == "__main__":
    random.seed(42)
    print("📦 Loading KB documents...")
    all_docs = load_all_documents()

    print("\n🔤 Building tokenizer corpus...")
    corpus = build_corpus(all_docs)
    save_dataset(corpus, "tokenizer_corpus")

    print("\n🔗 Building encoder pairs (augmented)...")
    pairs = build_encoder_pairs(all_docs, queries_per_section=8)
    save_dataset(pairs, "encoder_pairs")

    print("\n📝 Building LM corpus...")
    lm_corpus = build_lm_corpus(all_docs)
    save_dataset(lm_corpus, "lm_corpus")

    print("\n❓ Building QA pairs for generator fine-tuning...")
    qa_pairs = build_generator_data(all_docs)
    save_dataset(qa_pairs, "qa_pairs")

    print(f"\n✅ Done!")
    print(f"   Tokenizer corpus: {len(corpus)} documents")
    print(f"   Encoder pairs:    {len(pairs):,} (query, passage) pairs")
    print(f"   LM corpus:        {len(lm_corpus)} text chunks")
    print(f"   QA pairs:         {len(qa_pairs)} (prompt, answer) pairs")
