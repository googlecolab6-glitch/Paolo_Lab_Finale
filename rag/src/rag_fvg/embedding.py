"""Embedding (denso + sparso) e reranking: interfacce, versioni finte per i test, bge-m3 e bge-reranker-v2-m3.

Scelte (spec §12): fp32 su CPU, vettore denso normalizzato (il prodotto scalare e' il coseno), vettore sparso come
`{id_token: peso}` con chiavi intere (il formato che Qdrant accetta). I modelli veri si caricano da una cartella
locale (`RAG_CARTELLA_MODELLI`): se mancano si scaricano li' solo i file necessari (niente ONNX, niente immagini).
"""
import hashlib
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np


@dataclass
class Vettori:
    dense: list[float]
    sparse: dict[int, float] | None


class Embedder(Protocol):
    nome: str
    dim: int
    max_token: int
    ha_sparse: bool
    ha_colbert: bool

    def codifica_documenti(self, testi: list[str]) -> list[Vettori]: ...
    def codifica_query(self, testo: str) -> Vettori: ...
    def codifica_colbert(self, testi: list[str]) -> list[np.ndarray]:
        """Una matrice float32 (n_token, dim) per testo, righe normalizzate."""
        ...
    def codifica_colbert_query(self, testo: str) -> np.ndarray: ...
    def conta_token(self, testo: str) -> int: ...


class Reranker(Protocol):
    def punteggi(self, query: str, testi: list[str]) -> list[float]:
        """Un punteggio in [0, 1] per ogni testo, nello stesso ordine."""
        ...


def maxsim(q: np.ndarray, d: np.ndarray) -> float:
    """ColBERT: media sui token della query del massimo prodotto scalare coi token del documento (in [-1, 1]).
    Query o documento senza token => 0.0."""
    if q.shape[0] == 0 or d.shape[0] == 0:
        return 0.0
    return float((q @ d.T).max(axis=1).mean())


def _normalizza_righe(m: np.ndarray) -> np.ndarray:
    m = np.asarray(m, dtype=np.float32)
    n = np.linalg.norm(m, axis=1, keepdims=True)
    return m / np.where(n > 0, n, 1.0)


def coseno(a: list[float], b: list[float]) -> float:
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0


# ---------------------------------------------------------------- versioni finte (test veloci)

_PAROLE = re.compile(r"\w+", re.UNICODE)


def _h(parola: str) -> bytes:
    return hashlib.sha256(parola.lower().encode("utf-8")).digest()


class EmbedderFinto:
    """Deterministico, senza modelli: denso = somma normalizzata di vettori pseudo-casuali per parola; sparso =
    conteggio delle parole hashate. Parole in comune => vettori piu' vicini."""
    nome = "finto"
    max_token = 512
    ha_sparse = True
    ha_colbert = True

    def __init__(self, dim: int = 16):
        self.dim = dim

    def conta_token(self, testo: str) -> int:
        return len(testo.split())

    def _vettori(self, testo: str) -> Vettori:
        dense = [0.0] * self.dim
        sparse: dict[int, float] = {}
        for p in _PAROLE.findall(testo):
            d = _h(p)
            for i in range(self.dim):
                dense[i] += d[i % len(d)] / 255.0 - 0.5
            k = int.from_bytes(d[:4], "big") % 1000
            sparse[k] = sparse.get(k, 0.0) + 1.0
        n = math.sqrt(sum(x * x for x in dense))
        if n:
            dense = [x / n for x in dense]
        return Vettori(dense, sparse)

    def codifica_documenti(self, testi: list[str]) -> list[Vettori]:
        return [self._vettori(t) for t in testi]

    def codifica_query(self, testo: str) -> Vettori:
        return self._vettori(testo)

    def _riga(self, parola: str) -> np.ndarray:
        d = _h(parola)
        r = np.array([d[i % len(d)] / 255.0 - 0.5 for i in range(self.dim)], dtype=np.float32)
        n = np.linalg.norm(r)
        return r / n if n else r

    def _matrice(self, testo: str) -> np.ndarray:
        righe = [self._riga(p) for p in _PAROLE.findall(testo)]
        return np.array(righe, dtype=np.float32).reshape(len(righe), self.dim)

    def codifica_colbert(self, testi: list[str]) -> list[np.ndarray]:
        return [self._matrice(t) for t in testi]

    def codifica_colbert_query(self, testo: str) -> np.ndarray:
        return self._matrice(testo)


class RerankerFinto:
    """Quota delle parole della query presenti nel testo (0-1)."""

    def punteggi(self, query: str, testi: list[str]) -> list[float]:
        q = {p.lower() for p in _PAROLE.findall(query)}
        if not q:
            return [0.0 for _ in testi]
        return [len(q & {p.lower() for p in _PAROLE.findall(t)}) / len(q) for t in testi]


# ---------------------------------------------------------------- modelli veri

def percorso_modello(cartella_modelli: Path, repo: str, file_necessari: list[str]) -> Path:
    """Cartella locale del modello `repo`; se manca scarica solo `file_necessari` (una volta sola)."""
    destinazione = Path(cartella_modelli) / repo.split("/")[-1]
    if all((destinazione / f).exists() for f in file_necessari):
        return destinazione
    from huggingface_hub import snapshot_download
    snapshot_download(repo, local_dir=str(destinazione), allow_patterns=file_necessari)
    return destinazione


FILE_BGE_M3 = ["config.json", "pytorch_model.bin", "sparse_linear.pt", "colbert_linear.pt", "sentencepiece.bpe.model",
               "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json"]
FILE_RERANKER = ["config.json", "model.safetensors", "sentencepiece.bpe.model", "special_tokens_map.json",
                 "tokenizer.json", "tokenizer_config.json"]


class BgeM3:
    """BAAI/bge-m3 via FlagEmbedding: denso 1024 (normalizzato) + sparso, fp32 su CPU, contesto 8192 token.
    `conta_token` usa il tokenizer del modello, con i token speciali (come il limite di 8192)."""
    nome = "bge-m3"
    dim = 1024
    max_token = 8192
    ha_sparse = True
    ha_colbert = True

    def __init__(self, cartella_modelli: Path, batch: int = 12):
        from FlagEmbedding import BGEM3FlagModel
        self.batch = batch
        percorso = percorso_modello(cartella_modelli, "BAAI/bge-m3", FILE_BGE_M3)
        self._modello = BGEM3FlagModel(str(percorso), use_fp16=False, normalize_embeddings=True,
                                       cache_dir=str(cartella_modelli))
        self._tok = self._modello.tokenizer

    def conta_token(self, testo: str) -> int:
        return len(self._tok.encode(testo))

    def _codifica(self, testi: list[str]) -> list[Vettori]:
        if not testi:
            return []
        r = self._modello.encode(testi, batch_size=self.batch, max_length=self.max_token,
                                 return_dense=True, return_sparse=True, return_colbert_vecs=False)
        return [Vettori([float(x) for x in d], {int(k): float(v) for k, v in s.items()})
                for d, s in zip(r["dense_vecs"], r["lexical_weights"])]

    def codifica_documenti(self, testi: list[str]) -> list[Vettori]:
        return self._codifica(testi)

    def codifica_query(self, testo: str) -> Vettori:
        return self._codifica([testo])[0]

    def codifica_colbert(self, testi: list[str]) -> list[np.ndarray]:
        """Vettori ColBERT (un vettore per token, senza il token di classe): solo qui si chiede `return_colbert_vecs`,
        cosi' la codifica densa/sparsa resta quella di prima. Le righe si rinormalizzano per sicurezza."""
        if not testi:
            return []
        r = self._modello.encode(testi, batch_size=self.batch, max_length=self.max_token,
                                 return_dense=False, return_sparse=False, return_colbert_vecs=True)
        return [_normalizza_righe(np.asarray(m, dtype=np.float32).reshape(-1, self.dim)) for m in r["colbert_vecs"]]

    def codifica_colbert_query(self, testo: str) -> np.ndarray:
        return self.codifica_colbert([testo])[0]


class BgeReranker:
    """BAAI/bge-reranker-v2-m3 (cross-encoder), punteggi in [0, 1] (sigmoide del logit), fp32 su CPU.

    Il calcolo e' fatto a mano (non con `FlagReranker.compute_score`, che e' ~6x piu' lento sui nostri candidati: usa
    batch da 16 e un forward di prova sul primo batch). Tokenizzazione come FlagReranker: query troncata a
    `max_length*3//4` token, passaggio a `max_length`, poi la coppia con `only_second` e `max_length`. Le coppie
    si ordinano per lunghezza decrescente, si elaborano in batch piccoli (padding solo dentro il batch) sotto
    `torch.inference_mode()` e i punteggi tornano nell'ordine di input. Misure: `valutazione/diagnosi_reranker.py`.
    I punteggi coincidono con quelli di FlagReranker (`normalize=True`) entro 1e-4 (test lento)."""

    def __init__(self, cartella_modelli: Path, max_length: int = 1024, batch: int = 4):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.max_length, self.batch = max_length, batch
        percorso = str(percorso_modello(cartella_modelli, "BAAI/bge-reranker-v2-m3", FILE_RERANKER))
        self._tok = AutoTokenizer.from_pretrained(percorso)
        self._modello = AutoModelForSequenceClassification.from_pretrained(percorso, dtype=torch.float32).eval()

    def _coppie(self, query: str, testi: list[str]) -> list[dict]:
        q = self._tok(query, add_special_tokens=False, truncation=True,
                      max_length=self.max_length * 3 // 4)["input_ids"]
        d = self._tok(testi, add_special_tokens=False, truncation=True, max_length=self.max_length)["input_ids"]
        def dec(ids: list[int]) -> str:
            return self._tok.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)

        qs = dec(q)
        return [self._tok(qs, dec(ids), truncation="only_second", max_length=self.max_length) for ids in d]

    def _logit(self, lotto: list[dict]) -> list[float]:
        x = self._tok.pad(lotto, return_tensors="pt")
        return self._modello(**x, return_dict=True).logits.view(-1).float().tolist()

    def punteggi(self, query: str, testi: list[str]) -> list[float]:
        if not testi:
            return []
        import torch
        coppie = self._coppie(query, testi)
        ordine = sorted(range(len(coppie)), key=lambda i: -len(coppie[i]["input_ids"]))
        logit = [0.0] * len(coppie)
        with torch.inference_mode():
            for i in range(0, len(ordine), self.batch):
                sel = ordine[i:i + self.batch]
                for j, v in zip(sel, self._logit([coppie[j] for j in sel])):
                    logit[j] = v
        return [1.0 / (1.0 + math.exp(-v)) if v > -700 else 0.0 for v in logit]


def crea_embedder(nome: str, cartella_modelli: Path) -> Embedder:
    if nome == "finto":
        return EmbedderFinto()
    if nome == "bge-m3":
        return BgeM3(cartella_modelli)
    raise ValueError(f"embedder sconosciuto: {nome!r} (accettati: 'finto', 'bge-m3')")


# ---------------------------------------------------------------- cache dei vettori dei chunk

def hash_testo(testo: str) -> str:
    return hashlib.sha256(testo.encode("utf-8")).hexdigest()[:16]


def _leggi_cache(percorso: Path) -> dict[str, tuple[str, Vettori]]:
    if not percorso.exists():
        return {}
    with np.load(percorso, allow_pickle=False) as z:
        ids, hs, dense, off, chiavi, pesi = (z["ids"], z["hash"], z["dense"], z["sp_off"], z["sp_k"], z["sp_v"])
        return {str(i): (str(h), Vettori(dense[n].tolist(),
                                         {int(k): float(v) for k, v in zip(chiavi[off[n]:off[n + 1]],
                                                                           pesi[off[n]:off[n + 1]])}))
                for n, (i, h) in enumerate(zip(ids, hs))}


def _scrivi_cache(percorso: Path, voci: dict[str, tuple[str, Vettori]], dim: int) -> None:
    ids = list(voci)
    off, chiavi, pesi = [0], [], []
    for i in ids:
        s = voci[i][1].sparse or {}
        chiavi += list(s.keys())
        pesi += list(s.values())
        off.append(len(chiavi))
    percorso.parent.mkdir(parents=True, exist_ok=True)
    tmp = percorso.with_suffix(".tmp.npz")
    np.savez(tmp, ids=np.array(ids, dtype=str), hash=np.array([voci[i][0] for i in ids], dtype=str),
             dense=np.array([voci[i][1].dense for i in ids], dtype=np.float64).reshape(len(ids), dim),
             sp_off=np.array(off, dtype=np.int64), sp_k=np.array(chiavi, dtype=np.int64),
             sp_v=np.array(pesi, dtype=np.float64))
    tmp.replace(percorso)


def codifica_con_cache(embedder: Embedder, elementi: list[tuple[str, str]], cartella: Path) -> list[Vettori]:
    """Vettori di `elementi` = [(id, testo)], nello stesso ordine, ricodificando solo gli id nuovi o col testo cambiato.

    Cache: `<cartella>/vettori_<nome embedder>.npz`, un file per modello, con per ogni id: hash del testo (sha256,
    16 caratteri), vettore denso (float64), vettore sparso (chiavi int64 + pesi float64, con indice degli offset).
    Le voci non piu' richieste restano nel file. I numeri tornano identici con e senza cache."""
    percorso = Path(cartella) / f"vettori_{embedder.nome}.npz"
    cache = _leggi_cache(percorso)
    da_fare = [(i, t) for i, t in elementi if i not in cache or cache[i][0] != hash_testo(t)]
    if da_fare:
        nuovi = embedder.codifica_documenti([t for _, t in da_fare])
        for (i, t), v in zip(da_fare, nuovi):
            cache[i] = (hash_testo(t), v)
        _scrivi_cache(percorso, cache, embedder.dim)
        cache = _leggi_cache(percorso)
    return [cache[i][1] for i, _ in elementi]


# ---------------------------------------------------------------- cache dei vettori ColBERT

def _leggi_cache_colbert(percorso: Path) -> dict[str, tuple[str, np.ndarray]]:
    if not percorso.exists():
        return {}
    with np.load(percorso, allow_pickle=False) as z:
        ids, hs, off, righe = z["ids"], z["hash"], z["off"], z["righe"]
        return {str(i): (str(h), righe[off[n]:off[n + 1]].astype(np.float32))
                for n, (i, h) in enumerate(zip(ids, hs))}


def _scrivi_cache_colbert(percorso: Path, voci: dict[str, tuple[str, np.ndarray]], dim: int) -> None:
    ids = list(voci)
    off = np.cumsum([0] + [voci[i][1].shape[0] for i in ids]).astype(np.int64)
    righe = (np.concatenate([voci[i][1] for i in ids]) if ids else np.zeros((0, dim))).astype(np.float16)
    percorso.parent.mkdir(parents=True, exist_ok=True)
    tmp = percorso.with_suffix(".tmp.npz")
    np.savez(tmp, ids=np.array(ids, dtype=str), hash=np.array([voci[i][0] for i in ids], dtype=str),
             off=off, righe=righe.reshape(-1, dim))
    tmp.replace(percorso)


def colbert_con_cache(embedder: Embedder, elementi: list[tuple[str, str]], cartella: Path) -> list[np.ndarray]:
    """Matrici ColBERT di `elementi` = [(id, testo)], nello stesso ordine, ricodificando solo id nuovi o a testo cambiato.

    Cache: `<cartella>/colbert_<nome embedder>.npz`: id, hash del testo (come `codifica_con_cache`), offset e tutte le
    righe impilate in float16 (per lo spazio, spec §13.4). Restituisce sempre float32, anche alla prima chiamata
    (le matrici passano dalla cache), cosi' i numeri non dipendono dal fatto che la cache esistesse."""
    percorso = Path(cartella) / f"colbert_{embedder.nome}.npz"
    cache = _leggi_cache_colbert(percorso)
    da_fare = [(i, t) for i, t in elementi if i not in cache or cache[i][0] != hash_testo(t)]
    if da_fare:
        nuove = embedder.codifica_colbert([t for _, t in da_fare])
        for (i, t), m in zip(da_fare, nuove):
            cache[i] = (hash_testo(t), np.asarray(m, dtype=np.float32))
        _scrivi_cache_colbert(percorso, cache, embedder.dim)
        cache = _leggi_cache_colbert(percorso)
    return [cache[i][1] for i, _ in elementi]
