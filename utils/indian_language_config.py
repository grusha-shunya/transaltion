"""
Multilingual language configuration for the translate-text endpoint.

Defines the 17 supported languages for the NLLB v4 multilingual model:
English, Chinese (Simplified), French, Portuguese, Korean, Vietnamese, Hindi,
Thai, Indonesian, Tamil, Urdu, Nepali, Uzbek, Mongolian, Sinhalese, Burmese, Japanese.
"""

from typing import Dict, Optional, Tuple


# =============================================================================
# SUPPORTED LANGUAGES — available in the NLLB v4 multilingual model
# =============================================================================

NATIVE_NLLB_LANGUAGES: Dict[str, dict] = {
    "en":  {"name": "English",              "nllb_code": "eng_Latn",  "family": "Germanic"},
    "zh":  {"name": "Chinese (Simplified)", "nllb_code": "zho_Hans",  "family": "Sino-Tibetan"},
    "fr":  {"name": "French",              "nllb_code": "fra_Latn",  "family": "Romance"},
    "pt":  {"name": "Portuguese",          "nllb_code": "por_Latn",  "family": "Romance"},
    "ko":  {"name": "Korean",              "nllb_code": "kor_Hang",  "family": "Koreanic"},
    "vi":  {"name": "Vietnamese",          "nllb_code": "vie_Latn",  "family": "Austroasiatic"},
    "hi":  {"name": "Hindi",               "nllb_code": "hin_Deva",  "family": "Indo-Aryan"},
    "th":  {"name": "Thai",                "nllb_code": "tha_Thai",  "family": "Kra-Dai"},
    "id":  {"name": "Indonesian",          "nllb_code": "ind_Latn",  "family": "Austronesian"},
    "ta":  {"name": "Tamil",               "nllb_code": "tam_Taml",  "family": "Dravidian"},
    "ur":  {"name": "Urdu",                "nllb_code": "urd_Arab",  "family": "Indo-Aryan"},
    "ne":  {"name": "Nepali",              "nllb_code": "npi_Deva",  "family": "Indo-Aryan"},
    "uz":  {"name": "Uzbek",               "nllb_code": "uzn_Latn",  "family": "Turkic"},
    "mn":  {"name": "Mongolian",           "nllb_code": "khk_Cyrl",  "family": "Mongolic"},
    "si":  {"name": "Sinhalese",           "nllb_code": "sin_Sinh",  "family": "Indo-Aryan"},
    "my":  {"name": "Burmese",             "nllb_code": "mya_Mymr",  "family": "Sino-Tibetan"},
    "ja":  {"name": "Japanese",            "nllb_code": "jpn_Jpan",  "family": "Japonic"},
}

# =============================================================================
# FINE-TUNED LANGUAGES — none for v4 multilingual model
# =============================================================================

FINE_TUNED_LANGUAGES: Dict[str, dict] = {}

# =============================================================================
# UNSUPPORTED LANGUAGES — none for v4 multilingual model
# =============================================================================

UNSUPPORTED_LANGUAGES: Dict[str, dict] = {}


# =============================================================================
# COMBINED VIEW — all languages the API accepts
# =============================================================================

ALL_SUPPORTED_CODES = set(NATIVE_NLLB_LANGUAGES.keys()) | set(FINE_TUNED_LANGUAGES.keys())
ALL_ACCEPTED_CODES = ALL_SUPPORTED_CODES | set(UNSUPPORTED_LANGUAGES.keys())


def resolve_language(code: str) -> Tuple[str, str, Optional[str]]:
    """
    Resolve a language code to its NLLB code.

    Args:
        code: Language code (ISO 639-1/639-3)

    Returns:
        Tuple of (nllb_code, resolved_code, proxy_info)
        - nllb_code: The NLLB token to use for translation
        - resolved_code: The actual language code used
        - proxy_info: None (no proxy routing in v4 multilingual model)

    Raises:
        ValueError: If language code is not recognized
    """
    code = code.lower().strip()

    if code in NATIVE_NLLB_LANGUAGES:
        return NATIVE_NLLB_LANGUAGES[code]["nllb_code"], code, None

    if code in FINE_TUNED_LANGUAGES:
        return FINE_TUNED_LANGUAGES[code]["nllb_code"], code, None

    if code in UNSUPPORTED_LANGUAGES:
        entry = UNSUPPORTED_LANGUAGES[code]
        proxy_code = entry["proxy_code"]
        if proxy_code in NATIVE_NLLB_LANGUAGES:
            nllb_code = NATIVE_NLLB_LANGUAGES[proxy_code]["nllb_code"]
        elif proxy_code in FINE_TUNED_LANGUAGES:
            nllb_code = FINE_TUNED_LANGUAGES[proxy_code]["nllb_code"]
        else:
            raise ValueError(f"Proxy language '{proxy_code}' not found for '{code}'")
        proxy_info = (
            f"{entry['name']} is not directly supported; "
            f"using {entry['proxy_name']} ({proxy_code}) as proxy — {entry['reason']}"
        )
        return nllb_code, proxy_code, proxy_info

    raise ValueError(
        f"Language code '{code}' is not recognized. "
        f"Supported languages: {', '.join(sorted(ALL_ACCEPTED_CODES))}. "
        f"Use GET /api/v1/supported-languages to see available languages."
    )


def get_all_languages_info() -> dict:
    """
    Return structured info about all languages for the API response.

    Returns:
        Dict with 'supported', 'fine_tuned', and 'proxied' categories.
    """
    supported = []
    for code, info in sorted(NATIVE_NLLB_LANGUAGES.items()):
        supported.append({
            "code": code,
            "name": info["name"],
            "nllb_code": info["nllb_code"],
            "family": info["family"],
            "type": "native",
        })

    fine_tuned = []
    for code, info in sorted(FINE_TUNED_LANGUAGES.items()):
        fine_tuned.append({
            "code": code,
            "name": info["name"],
            "nllb_code": info["nllb_code"],
            "family": info["family"],
            "type": "fine_tuned",
        })

    proxied = []
    for code, info in sorted(UNSUPPORTED_LANGUAGES.items()):
        proxied.append({
            "code": code,
            "name": info["name"],
            "proxy_code": info["proxy_code"],
            "proxy_name": info["proxy_name"],
            "reason": info["reason"],
            "type": "proxied",
        })

    return {
        "supported": supported,
        "fine_tuned": fine_tuned,
        "proxied": proxied,
        "total_supported": len(supported) + len(fine_tuned),
        "total_proxied": len(proxied),
        "total_accepted": len(supported) + len(fine_tuned) + len(proxied),
    }
