import os
import zipfile
from typing import Tuple

ENCODING_CANDIDATES = [
    'gb18030',
    'gbk',
    'utf-8-sig',
    'utf-8',
    'big5',
    'utf-16-le',
    'utf-16-be',
    'utf-16',
]

def decode_bytes(raw_bytes: bytes) -> Tuple[str, str]:
    """
    Attempts to decode raw bytes using candidate Chinese and Unicode encodings.
    Returns (decoded_text, encoding_used).
    """
    for enc in ENCODING_CANDIDATES:
        try:
            text = raw_bytes.decode(enc)
            # Basic sanity check: check if null characters are excessive
            if text.count('\x00') < len(text) * 0.01:
                return text, enc
        except (UnicodeDecodeError, ValueError):
            continue
            
    # Fallback with error replacement
    return raw_bytes.decode('gb18030', errors='replace'), 'gb18030 (fallback)'

def extract_text_from_file(file_path: str) -> Tuple[str, str, str]:
    """
    Extracts text from a given file path (.zip or .txt).
    Returns (extracted_text, filename_or_entry_name, encoding_used).
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.zip':
        with zipfile.ZipFile(file_path, 'r') as zf:
            namelist = zf.namelist()
            # Look for txt files first
            txt_files = [f for f in namelist if f.lower().endswith('.txt') and not f.startswith('__MACOSX/')]
            if not txt_files:
                # pick largest file
                txt_files = [f for f in namelist if not zf.getinfo(f).is_dir()]
            
            if not txt_files:
                raise ValueError("No readable text files found in ZIP archive.")

            # Pick the largest text file in zip
            selected_file = max(txt_files, key=lambda f: zf.getinfo(f).file_size)
            raw_bytes = zf.read(selected_file)
            decoded_text, enc = decode_bytes(raw_bytes)
            return decoded_text, os.path.basename(selected_file), enc

    else:
        with open(file_path, 'rb') as f:
            raw_bytes = f.read()
        decoded_text, enc = decode_bytes(raw_bytes)
        return decoded_text, os.path.basename(file_path), enc
