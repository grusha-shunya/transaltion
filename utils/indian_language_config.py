"""
Indian language configuration for the translate-text endpoint.

Defines supported languages (native NLLB + fine-tuned) and proxy mappings
for unsupported languages that get routed to their closest supported relative.
"""

from typing import Dict, List, Optional, Tuple


# =============================================================================
# SUPPORTED LANGUAGES — directly available in the NLLB model
# =============================================================================

NATIVE_NLLB_LANGUAGES: Dict[str, dict] = {
    "hi":  {"name": "Hindi",               "nllb_code": "hin_Deva",  "family": "Indo-Aryan"},
    "bn":  {"name": "Bengali",             "nllb_code": "ben_Beng",  "family": "Indo-Aryan"},
    "mr":  {"name": "Marathi",             "nllb_code": "mar_Deva",  "family": "Indo-Aryan"},
    "gu":  {"name": "Gujarati",            "nllb_code": "guj_Gujr",  "family": "Indo-Aryan"},
    "ur":  {"name": "Urdu",                "nllb_code": "urd_Arab",  "family": "Indo-Aryan"},
    "or":  {"name": "Odia",                "nllb_code": "ory_Orya",  "family": "Indo-Aryan"},
    "pa":  {"name": "Punjabi",             "nllb_code": "pan_Guru",  "family": "Indo-Aryan"},
    "as":  {"name": "Assamese",            "nllb_code": "asm_Beng",  "family": "Indo-Aryan"},
    "mai": {"name": "Maithili",            "nllb_code": "mai_Deva",  "family": "Indo-Aryan"},
    "kas": {"name": "Kashmiri",            "nllb_code": "kas_Arab",  "family": "Indo-Aryan"},
    "ne":  {"name": "Nepali",              "nllb_code": "npi_Deva",  "family": "Indo-Aryan"},
    "sd":  {"name": "Sindhi",              "nllb_code": "snd_Arab",  "family": "Indo-Aryan"},
    "bho": {"name": "Bhojpuri",            "nllb_code": "bho_Deva",  "family": "Indo-Aryan"},
    "mag": {"name": "Magahi",              "nllb_code": "mag_Deva",  "family": "Indo-Aryan"},
    "awa": {"name": "Awadhi",              "nllb_code": "awa_Deva",  "family": "Indo-Aryan"},
    "hne": {"name": "Chhattisgarhi",       "nllb_code": "hne_Deva",  "family": "Indo-Aryan"},
    "te":  {"name": "Telugu",              "nllb_code": "tel_Telu",  "family": "Dravidian"},
    "ta":  {"name": "Tamil",               "nllb_code": "tam_Taml",  "family": "Dravidian"},
    "kn":  {"name": "Kannada",             "nllb_code": "kan_Knda",  "family": "Dravidian"},
    "ml":  {"name": "Malayalam",           "nllb_code": "mal_Mlym",  "family": "Dravidian"},
    "sat": {"name": "Santali",             "nllb_code": "sat_Beng",  "family": "Austroasiatic"},
    "mni": {"name": "Meitei (Manipuri)",   "nllb_code": "mni_Beng",  "family": "Sino-Tibetan"},
    "sa":  {"name": "Sanskrit",            "nllb_code": "san_Deva",  "family": "Indo-Aryan"},
    "en":  {"name": "English",             "nllb_code": "eng_Latn",  "family": "Germanic"},
}

# =============================================================================
# FINE-TUNED LANGUAGES — added via fine-tuning
# =============================================================================

FINE_TUNED_LANGUAGES: Dict[str, dict] = {
    "brj": {"name": "Brajbhasha",  "nllb_code": "brj_Deva",  "family": "Indo-Aryan"},
    "kfa": {"name": "Kodava",      "nllb_code": "kfa_Knda",  "family": "Dravidian"},
    "kht": {"name": "Khamti",      "nllb_code": "kht_Mymr",  "family": "Tai"},
    "kok": {"name": "Konkani",     "nllb_code": "kok_Deva",  "family": "Indo-Aryan"},
    "kru": {"name": "Kurukh",      "nllb_code": "kru_Deva",  "family": "Dravidian"},
    "lmn": {"name": "Lambadi",     "nllb_code": "lmn_Deva",  "family": "Indo-Aryan"},
    "phr": {"name": "Pahari",      "nllb_code": "phr_Deva",  "family": "Indo-Aryan"},
    "tcy": {"name": "Tulu",        "nllb_code": "tcy_Knda",  "family": "Dravidian"},
}

# =============================================================================
# UNSUPPORTED LANGUAGES — proxied to their closest supported relative
# Each entry: code → {"name": ..., "proxy_code": ..., "proxy_name": ..., "reason": ...}
# =============================================================================

UNSUPPORTED_LANGUAGES: Dict[str, dict] = {
    "doi":     {"name": "Dogri",          "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Closely related to Hindi, Western Pahari branch"},
    "raj":     {"name": "Rajasthani",     "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Western Hindi dialect group"},
    "bgc":     {"name": "Haryanvi",       "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Western Hindi dialect, mutually intelligible"},
    "khr":     {"name": "Khortha",        "proxy_code": "mag", "proxy_name": "Magahi",        "reason": "Bihari group, closely related to Magahi"},
    "mwr":     {"name": "Marwari",        "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Rajasthani dialect group"},
    "bns":     {"name": "Bundeli",        "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Central Indo-Aryan, Hindi belt"},
    "mtr":     {"name": "Mewari",         "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Rajasthani group"},
    "wbr":     {"name": "Wagdi",          "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Rajasthani-Bhili transitional"},
    "bhb":     {"name": "Bhili",          "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Central Indo-Aryan, Bhil languages"},
    "hoj":     {"name": "Harauti",        "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Rajasthani group"},
    "bfy":     {"name": "Bagheli",        "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Eastern Hindi dialect"},
    "spv":     {"name": "Sambalpuri",     "proxy_code": "or",  "proxy_name": "Odia",          "reason": "Western Odia dialect"},
    "gbm":     {"name": "Garhwali",       "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Central Pahari, Hindi is closest major language"},
    "noe":     {"name": "Nimadi",         "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Central Indo-Aryan, Rajasthani-Hindi transitional"},
    "kfy":     {"name": "Kumauni",        "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Central Pahari, Hindi is closest major language"},
    "sgj":     {"name": "Surgujia",       "proxy_code": "hne", "proxy_name": "Chhattisgarhi", "reason": "Closely related to Chhattisgarhi"},
    "bgq":     {"name": "Bagri",          "proxy_code": "hi",  "proxy_name": "Hindi",         "reason": "Rajasthani group"},
    "ahr":     {"name": "Ahirani",        "proxy_code": "mr",  "proxy_name": "Marathi",       "reason": "Khandeshi group, close to Marathi"},
    "bns_lmn": {"name": "Banjari",        "proxy_code": "lmn", "proxy_name": "Lambadi",       "reason": "Same language family as Lambadi/Banjara"},
    "xnr":     {"name": "Kangri",         "proxy_code": "phr", "proxy_name": "Pahari",        "reason": "Western Pahari, closely related to Pahari"},
    "mby":     {"name": "Mahasi Pahari",  "proxy_code": "phr", "proxy_name": "Pahari",        "reason": "Pahari dialect"},
    "kfr":     {"name": "Kachchhi",       "proxy_code": "gu",  "proxy_name": "Gujarati",      "reason": "Close to Gujarati, spoken in Gujarat"},
    "dcc":     {"name": "Dakini",         "proxy_code": "ur",  "proxy_name": "Urdu",          "reason": "Dakhini is a Deccan dialect of Urdu"},
    "brx":     {"name": "Bodo",           "proxy_code": "as",  "proxy_name": "Assamese",      "reason": "Tibeto-Burman; Assamese is closest Indic lingua franca"},
    "grt":     {"name": "Garo",           "proxy_code": "bn",  "proxy_name": "Bengali",       "reason": "Tibeto-Burman; Bengali is closest Indic lingua franca"},
}


# =============================================================================
# COMBINED VIEW — all languages the API accepts
# =============================================================================

ALL_SUPPORTED_CODES = set(NATIVE_NLLB_LANGUAGES.keys()) | set(FINE_TUNED_LANGUAGES.keys())
ALL_ACCEPTED_CODES = ALL_SUPPORTED_CODES | set(UNSUPPORTED_LANGUAGES.keys())


def resolve_language(code: str) -> Tuple[str, str, Optional[str]]:
    """
    Resolve a language code to its NLLB code, handling proxy routing.

    Args:
        code: Language code (ISO 639-1/639-3)

    Returns:
        Tuple of (nllb_code, resolved_code, proxy_info)
        - nllb_code: The NLLB token to use for translation
        - resolved_code: The actual language code used (same or proxy)
        - proxy_info: None if native/fine-tuned, or a description string if proxied

    Raises:
        ValueError: If language code is not recognized
    """
    code = code.lower().strip()

    # Check native NLLB languages
    if code in NATIVE_NLLB_LANGUAGES:
        return NATIVE_NLLB_LANGUAGES[code]["nllb_code"], code, None

    # Check fine-tuned languages
    if code in FINE_TUNED_LANGUAGES:
        return FINE_TUNED_LANGUAGES[code]["nllb_code"], code, None

    # Check unsupported languages → proxy
    if code in UNSUPPORTED_LANGUAGES:
        entry = UNSUPPORTED_LANGUAGES[code]
        proxy_code = entry["proxy_code"]
        # Resolve the proxy's NLLB code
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
