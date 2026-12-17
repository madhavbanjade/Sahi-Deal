"""Whether two shops' product names are the same item, and what to search for to find it.

shortcut: brand + model-code + word rules tuned for electronics (model numbers are exact there);
names that share no code fall back to word containment, which can pair close variants (LG 65"
QNED80 and QNED85). Upgrade to a barcode or spec match if a shop ever publishes one.
"""

import re

# Brands the matcher recognises. A name with none of them never matches anything.
BRANDS = {
    "acer", "adidas", "amazfit", "anker", "apple", "asics", "caliber", "crocs", "fila",
    "goldstar", "nike", "puma", "reebok", "skechers", "asus", "baseus", "beko", "boat", "bosch",
    "canon",
    "cg", "colorful", "dell", "dji", "epson", "fantech", "garmin", "gigabyte", "google", "haier",
    "havit", "hisense", "honor", "hp", "huawei", "infinix", "itel", "jbl", "kent", "lenovo", "lg",
    "logitech", "marshall", "mi", "msi", "nikon", "nokia", "nothing", "oneplus", "oppo",
    "panasonic", "philips", "poco", "realme", "redmi", "samsung", "sansui", "sharp", "sony",
    "soundcore", "tcl", "tecno", "toshiba", "ugreen", "ultima", "vivo", "whirlpool", "xiaomi",
    "yamaha", "zebronics",
}  # fmt: skip
# Names a family, not a brand, but always means this brand.
_BRAND_ALIASES = {"iphone": "apple", "ipad": "apple", "macbook": "apple", "airpods": "apple"}
# Words that say nothing about which item it is.
_NOISE = {
    "and", "best", "for", "in", "inch", "inches", "nepal", "new", "of", "official", "original",
    "price", "the", "with", "warranty", "smart", "genuine", "latest",
}  # fmt: skip
# Storage and memory: two names with different values are different variants.
_STORAGE = re.compile(r"^\d+(gb|tb)$")
# Specs that carry digits but are not model codes.
_SPEC = re.compile(r"^\d+(gb|tb|mb|mah|w|hz|k|g|ml|l|kg|mm|cm|p|th)$")


def _tokens(name: str) -> list[str]:
    # "8|256GB" and "8/256GB" read as two storage sizes.
    text = re.sub(r"(\d+)\s*[|/]\s*(\d+)\s*(gb|tb)", r"\1\3 \2\3", name.lower())
    words = re.findall(r"[a-z0-9]+", text.replace("+", " plus "))
    return [w for w in words if w not in _NOISE]


def brand(name: str) -> str | None:
    """The first known brand among the name's first words."""
    for word in _tokens(name)[:5]:
        if word in BRANDS:
            return "xiaomi" if word in {"mi", "redmi", "poco"} else word
        if word in _BRAND_ALIASES:
            return _BRAND_ALIASES[word]
    return None


def _codes(words: list[str]) -> set[str]:
    """Model codes: words mixing letters and digits, such as a57, ji1409 or 65qned80asa."""
    return {
        w
        for w in words
        if re.search(r"\d", w) and re.search(r"[a-z]", w) and not _SPEC.match(w) and len(w) >= 3
    }


def same_item(a: str, b: str) -> bool:
    """Whether names `a` and `b` (from different shops) describe the same product."""
    brand_a = brand(a)
    if brand_a is None or brand_a != brand(b):
        return False
    words_a, words_b = _tokens(a), _tokens(b)
    storage_a = {w for w in words_a if _STORAGE.match(w)}
    storage_b = {w for w in words_b if _STORAGE.match(w)}
    if storage_a and storage_b and storage_a != storage_b:
        return False
    codes_a, codes_b = _codes(words_a), _codes(words_b)
    if codes_a and codes_b:
        return bool(codes_a & codes_b)
    # No code on one side: the shorter name's other words must all be in the longer one, and
    # include a number (a size or model) so "Samsung TV" does not match every Samsung TV.
    brand_words = BRANDS | set(_BRAND_ALIASES)
    core_a = set(words_a) - codes_a - brand_words
    core_b = set(words_b) - codes_b - brand_words
    short, long = sorted([core_a, core_b], key=len)
    return len(short) >= 2 and any(re.search(r"\d", w) for w in short) and short <= long


def search_queries(name: str) -> list[str]:
    """What to type into another shop's search box to find `name`, most precise first.

    Brand plus model code, then brand plus the first few words (shops that leave the code out of
    their names). Empty when the name has no recognisable brand.
    """
    found = brand(name)
    if found is None:
        return []
    words = [w for w in _tokens(name) if w != found and not _STORAGE.match(w)]
    codes = sorted(_codes(words), key=words.index)
    queries = [f"{found} {codes[0]}"] if codes else []
    if words:
        queries.append(f"{found} {' '.join(words[:3])}")
    return list(dict.fromkeys(queries))
