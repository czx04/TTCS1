from app.ai.config import *

def build_vector_db(
    aligned_pairs: List[Dict[str, Any]],
    collection_name: str,
    reindex: bool,
) -> Chroma:
    """Step 5: Build or load Chroma vector DB with Vietnamese embeddings."""
    model_kwargs = {"device": EMBED_DEVICE}
    if EMBED_OFFLINE:
        model_kwargs["local_files_only"] = True

    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        cache_folder=EMBED_CACHE_FOLDER,
        model_kwargs=model_kwargs,
        encode_kwargs={"normalize_embeddings": True},
    )

    vector_db = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR,
    )

    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    existing_collections = {c.name for c in client.list_collections()}

    if collection_name in existing_collections and reindex:
        client.delete_collection(collection_name)
        vector_db = Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            persist_directory=CHROMA_DIR,
        )
        existing_collections.discard(collection_name)
        print(f"[Step 5] Reindex enabled. Rebuilt collection '{collection_name}'.")

    if collection_name in existing_collections:
        print(f"[Step 5] Collection '{collection_name}' already exists. Skip re-embedding.")
        return vector_db

    unique_chunks: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for pair in aligned_pairs:
        for side_key in ("chunk_a", "chunk_b"):
            chunk = pair.get(side_key)
            if not chunk:
                continue
            key = (chunk["file_key"], chunk["article"])
            unique_chunks[key] = chunk

    documents: List[Document] = []
    ids: List[str] = []
    text_cache: Dict[str, str] = {}
    for (_file_key, article), chunk in unique_chunks.items():
        split_parts = _split_text_for_embedding(chunk["text"], EMBED_MAX_CHARS)
        for part_idx, part_text in enumerate(split_parts, start=1):
            checksum = hashlib.sha1(
                f"{_file_key}|{article}|{part_idx}|{part_text}".encode("utf-8")
            ).hexdigest()
            if checksum in text_cache:
                continue
            text_cache[checksum] = part_text
            documents.append(
                Document(
                    page_content=part_text,
                    metadata={
                        "file": chunk["file"],
                        "file_key": chunk["file_key"],
                        "article": article,
                        "position_type": (chunk.get("position") or {}).get("unit_type", ""),
                        "position_index": int((chunk.get("position") or {}).get("unit_index") or 0),
                        "part_idx": part_idx,
                    },
                )
            )
            ids.append(f"{_file_key}:{article}:{part_idx}")

    if documents:
        total = len(documents)
        for i in range(0, total, BATCH_SIZE):
            batch_docs = documents[i : i + BATCH_SIZE]
            batch_ids = ids[i : i + BATCH_SIZE]
            vector_db.add_documents(documents=batch_docs, ids=batch_ids)
            done = min(i + BATCH_SIZE, total)
            print(f"[Step 5] Embedded {done}/{total} chunks...")
        print(f"[Step 5] Embedded and stored {total} chunks to ChromaDB.")
    else:
        print("[Step 5] No chunks available for embedding.")

    return vector_db

def _split_text_for_embedding(text: str, max_chars: int) -> List[str]:
    if len(text) <= max_chars:
        return [text]

    parts: List[str] = []
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    current: List[str] = []
    current_len = 0

    for p in paragraphs:
        if len(p) > max_chars:
            if current:
                parts.append("\n\n".join(current))
                current = []
                current_len = 0
            for i in range(0, len(p), max_chars):
                parts.append(p[i : i + max_chars])
            continue

        projected = current_len + len(p) + (2 if current else 0)
        if projected > max_chars and current:
            parts.append("\n\n".join(current))
            current = [p]
            current_len = len(p)
        else:
            current.append(p)
            current_len = projected

    if current:
        parts.append("\n\n".join(current))

    return parts if parts else [text[:max_chars]]
