from dataclasses import dataclass
from typing import Dict

@dataclass
class ParsedRow:
    file_name: str
    base_sku: str
    price: str
    name: str
    short_desc: str
    desc: str
    weight: str
    images: str
    sizes: Dict[str, str]  # size -> price
