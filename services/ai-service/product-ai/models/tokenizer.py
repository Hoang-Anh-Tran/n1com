"""
Custom BPE Tokenizer — tự build từ đầu, không dùng HuggingFace.
Hỗ trợ tiếng Việt và ký tự đặc biệt e-commerce.

Flow:
  1. train(corpus) → học BPE merges từ corpus tiếng Việt
  2. encode(text) → List[int]
  3. decode(ids) → str
"""
import re
import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from ai.models.config import TOKENIZER_CONFIG, PAD_ID, UNK_ID, BOS_ID, EOS_ID, SEP_ID, MASK_ID, CLS_ID


class BPETokenizer:
    """
    Byte-Pair Encoding Tokenizer tự xây từ đầu.
    Characters → byte-level pre-tokenization → BPE merges.
    """

    SPECIAL_IDS = {
        "[PAD]": PAD_ID,
        "[UNK]": UNK_ID,
        "[BOS]": BOS_ID,
        "[EOS]": EOS_ID,
        "[SEP]": SEP_ID,
        "[MASK]": MASK_ID,
        "[CLS]": CLS_ID,
    }

    def __init__(self, vocab_size: int = None):
        self.vocab_size = vocab_size or TOKENIZER_CONFIG["vocab_size"]
        self.max_length = TOKENIZER_CONFIG["max_length"]

        # Maps
        self.token2id: Dict[str, int] = {}
        self.id2token: Dict[int, str] = {}
        self.merges: List[Tuple[str, str]] = []   # BPE merge rules (ordered)
        self.merge_set: Dict[Tuple[str, str], int] = {}  # for fast lookup

        self._is_trained = False

    # ── Pre-tokenization ──────────────────────────────────────────────────────

    def _normalize(self, text: str) -> str:
        """Unicode NFC normalization + lowercase."""
        text = unicodedata.normalize("NFC", text)
        text = text.lower()
        return text

    def _pretokenize(self, text: str) -> List[str]:
        """
        Split text thành các 'words' trước khi BPE.
        Giữ dấu tiếng Việt, xử lý số, ký tự đặc biệt.
        """
        text = self._normalize(text)
        # Tách whitespace và ký tự đặc biệt, giữ lại ký tự tiếng Việt
        pattern = r"""[\w\u00C0-\u024F\u1E00-\u1EFF]+|[^\w\s]"""
        tokens = re.findall(pattern, text, re.UNICODE)
        return tokens

    def _word_to_chars(self, word: str) -> List[str]:
        """Convert word thành list of chars với end-of-word marker."""
        chars = list(word)
        if chars:
            chars[-1] = chars[-1] + "▁"  # End-of-word marker
        return chars

    # ── Training ──────────────────────────────────────────────────────────────

    def _get_vocab_from_corpus(self, corpus: List[str]) -> Dict[Tuple[str, ...], int]:
        """Build initial word vocabulary: word → frequency."""
        word_freq: Counter = Counter()
        for text in corpus:
            for word in self._pretokenize(text):
                if word:
                    word_freq[word] += 1
        # Convert words to tuple of chars
        vocab = {
            tuple(self._word_to_chars(word)): freq
            for word, freq in word_freq.items()
            if freq >= TOKENIZER_CONFIG["min_freq"]
        }
        return vocab

    def _get_pair_stats(self, vocab: Dict[Tuple, int]) -> Counter:
        """Count frequency of all adjacent pairs across all words."""
        pairs = Counter()
        for word, freq in vocab.items():
            for i in range(len(word) - 1):
                pairs[(word[i], word[i + 1])] += freq
        return pairs

    def _merge_pair(self, pair: Tuple[str, str], vocab: Dict[Tuple, int]) -> Dict[Tuple, int]:
        """Merge a pair in all words of the vocabulary."""
        merged = pair[0] + pair[1]
        new_vocab = {}
        bigram = pair
        for word, freq in vocab.items():
            new_word = []
            i = 0
            while i < len(word):
                if i < len(word) - 1 and (word[i], word[i + 1]) == bigram:
                    new_word.append(merged)
                    i += 2
                else:
                    new_word.append(word[i])
                    i += 1
            new_vocab[tuple(new_word)] = freq
        return new_vocab

    def train(self, corpus: List[str], verbose: bool = True) -> None:
        """
        Train BPE tokenizer trên corpus.
        Args:
            corpus: List of strings (text documents)
        """
        if verbose:
            print(f"[BPETokenizer] Training on {len(corpus)} documents...")

        # Init vocab map: token → id
        # Reserved: special tokens first
        self.token2id = dict(self.SPECIAL_IDS)
        self.id2token = {v: k for k, v in self.token2id.items()}

        # Build character-level vocab từ corpus
        vocab = self._get_vocab_from_corpus(corpus)
        if verbose:
            print(f"[BPETokenizer] Initial word types: {len(vocab)}")

        # Collect all unique characters và add to vocab
        all_chars: set = set()
        for word in vocab:
            all_chars.update(word)

        next_id = len(self.token2id)
        for char in sorted(all_chars):
            if char not in self.token2id:
                self.token2id[char] = next_id
                self.id2token[next_id] = char
                next_id += 1

        # BPE merges until vocab_size
        target_merges = self.vocab_size - len(self.token2id)
        self.merges = []

        for step in range(target_merges):
            pairs = self._get_pair_stats(vocab)
            if not pairs:
                break

            # Pick best (most frequent) pair
            best_pair = max(pairs, key=lambda p: pairs[p])
            if pairs[best_pair] < 2:
                break

            # Merge
            vocab = self._merge_pair(best_pair, vocab)
            self.merges.append(best_pair)
            self.merge_set[best_pair] = step

            # Add merged token to vocab
            merged_token = best_pair[0] + best_pair[1]
            if merged_token not in self.token2id:
                self.token2id[merged_token] = next_id
                self.id2token[next_id] = merged_token
                next_id += 1

            if verbose and step % 500 == 0:
                print(f"  Step {step}/{target_merges} — vocab size: {len(self.token2id)} — best pair freq: {pairs[best_pair]}")

        self._is_trained = True
        if verbose:
            print(f"[BPETokenizer] Training done. Vocab size: {len(self.token2id)}")

    # ── Encoding ──────────────────────────────────────────────────────────────

    def _apply_bpe(self, word: str) -> List[str]:
        """Apply BPE merge rules to a single word."""
        chars = list(self._word_to_chars(word))

        # Apply merges in order
        for merge_a, merge_b in self.merges:
            i = 0
            new_chars = []
            while i < len(chars):
                if i < len(chars) - 1 and chars[i] == merge_a and chars[i + 1] == merge_b:
                    new_chars.append(merge_a + merge_b)
                    i += 2
                else:
                    new_chars.append(chars[i])
                    i += 1
            chars = new_chars

        return chars

    def encode(
        self,
        text: str,
        add_special_tokens: bool = True,
        max_length: Optional[int] = None,
        padding: bool = False,
        truncation: bool = True,
    ) -> List[int]:
        """
        Encode text → List[int].
        Args:
            text: Input string
            add_special_tokens: Thêm [CLS] đầu và [SEP] cuối
            max_length: Truncate nếu dài hơn
            padding: Pad đến max_length
            truncation: Cắt nếu dài hơn max_length
        """
        assert self._is_trained, "Tokenizer chưa được train! Gọi train() hoặc load() trước."

        max_len = max_length or self.max_length
        words = self._pretokenize(text)

        token_ids = []
        if add_special_tokens:
            token_ids.append(CLS_ID)

        for word in words:
            bpe_tokens = self._apply_bpe(word)
            for tok in bpe_tokens:
                token_ids.append(self.token2id.get(tok, UNK_ID))

        if add_special_tokens:
            token_ids.append(SEP_ID)

        # Truncate
        if truncation and len(token_ids) > max_len:
            if add_special_tokens:
                token_ids = token_ids[:max_len - 1] + [SEP_ID]
            else:
                token_ids = token_ids[:max_len]

        # Padding
        if padding and len(token_ids) < max_len:
            token_ids = token_ids + [PAD_ID] * (max_len - len(token_ids))

        return token_ids

    def encode_batch(
        self,
        texts: List[str],
        max_length: Optional[int] = None,
        padding: bool = True,
        truncation: bool = True,
    ) -> Tuple[List[List[int]], List[List[int]]]:
        """
        Encode a batch of texts.
        Returns: (input_ids, attention_masks)
        """
        max_len = max_length or self.max_length
        encoded = [
            self.encode(t, max_length=max_len, padding=False, truncation=truncation)
            for t in texts
        ]

        if padding:
            max_batch_len = max(len(e) for e in encoded)
            attention_masks = []
            padded = []
            for e in encoded:
                mask = [1] * len(e) + [0] * (max_batch_len - len(e))
                padded_e = e + [PAD_ID] * (max_batch_len - len(e))
                padded.append(padded_e)
                attention_masks.append(mask)
            return padded, attention_masks

        return encoded, [[1] * len(e) for e in encoded]

    def decode(self, ids: List[int], skip_special_tokens: bool = True) -> str:
        """Decode List[int] → str."""
        tokens = []
        special_ids = set(self.SPECIAL_IDS.values())
        for id_ in ids:
            if skip_special_tokens and id_ in special_ids:
                continue
            tok = self.id2token.get(id_, "[UNK]")
            tokens.append(tok)

        # Join and clean up the end-of-word marker
        text = "".join(tokens).replace("▁", " ").strip()
        return text

    # ── Save / Load ───────────────────────────────────────────────────────────

    def save(self, path: str) -> None:
        """Save tokenizer to JSON file."""
        data = {
            "vocab_size": self.vocab_size,
            "token2id": self.token2id,
            "merges": [[a, b] for a, b in self.merges],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"[BPETokenizer] Saved to {path}")

    @classmethod
    def load(cls, path: str) -> "BPETokenizer":
        """Load tokenizer from JSON file."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        tok = cls(vocab_size=data["vocab_size"])
        tok.token2id = data["token2id"]
        tok.id2token = {int(v): k for k, v in tok.token2id.items()}
        tok.merges = [tuple(pair) for pair in data["merges"]]
        tok.merge_set = {tuple(pair): i for i, pair in enumerate(tok.merges)}
        tok._is_trained = True
        print(f"[BPETokenizer] Loaded from {path}. Vocab size: {len(tok.token2id)}")
        return tok

    def __len__(self) -> int:
        return len(self.token2id)

    @property
    def vocab_size_actual(self) -> int:
        return len(self.token2id)


# ── Singleton helper ──────────────────────────────────────────────────────────

_tokenizer: Optional[BPETokenizer] = None


def get_tokenizer(vocab_path: str = None) -> BPETokenizer:
    """Load tokenizer singleton. Train nếu chưa có vocab."""
    global _tokenizer
    if _tokenizer is not None:
        return _tokenizer

    from ai.models.config import TOKENIZER_VOCAB
    path = vocab_path or str(TOKENIZER_VOCAB)

    if Path(path).exists():
        _tokenizer = BPETokenizer.load(path)
    else:
        raise FileNotFoundError(
            f"Tokenizer vocab not found at {path}. "
            "Run: python -m ai.training.train_encoder first."
        )
    return _tokenizer
