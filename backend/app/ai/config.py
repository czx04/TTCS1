import argparse
import hashlib
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import chromadb
import fitz
from docx import Document as DocxReader
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import ChatOllama


CHROMA_DIR = "./chroma_db"
OUTPUT_REPORT_PATH = "./output/report.json"
COLLECTION_PREFIX = "legal_articles"
EMBEDDING_MODEL = "bkai-foundation-models/vietnamese-bi-encoder"
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.6"))
SIMILARITY_THRESHOLD_LARGE = float(os.getenv("SIMILARITY_THRESHOLD_LARGE", "0.55"))
EMBED_DEVICE = os.getenv("EMBED_DEVICE", "cpu")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "64"))
EMBED_MAX_CHARS = int(os.getenv("EMBED_MAX_CHARS", "4000"))
QUERY_MAX_CHARS = int(os.getenv("QUERY_MAX_CHARS", "800"))
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "3"))
LARGE_CHAR_THRESHOLD = int(os.getenv("LARGE_CHAR_THRESHOLD", "500000"))
LARGE_UNIT_THRESHOLD = int(os.getenv("LARGE_UNIT_THRESHOLD", "200"))