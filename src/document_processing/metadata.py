from dataclasses import dataclass, field
from pathlib import Path

@dataclass
class NormalizedDocument:
    content: str
    metadata: dict = field(default_factory=dict)

def build_file_metadata(file_path: str | Path) -> dict:
    file_path = Path(file_path)

    return {
        'source_file': file_path.name,
        'source_path': str(file_path),
        'file_extension': file_path.suffix.lower(),
        'language': 'vi',
    }

def merge_metadata(*metadata_parts: dict) -> dict:
    merged = {}

    for metadata in metadata_parts:
        merged.update(metadata)

    return merged

