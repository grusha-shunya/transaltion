"""
Cartesia voice ID mapping utilities.
Maps target language ISO codes and speaker gender to Cartesia voice configurations.
"""

CARTESIA_VOICE_CONFIG = {
    # Format: ISO_code -> {gender -> {voice_id, model_id, emotion, speed, volume, description}}
    "ja": {
        "female": {
            "voice_id": "59d4fd2f-f5eb-4410-8105-58db7661144f",
            "model_id": "sonic-3",
            "emotion": "calm",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Yuki Japanese Calm Female Voice"
        },
        "male": {
            "voice_id": "6b92f628-be90-497c-8f4c-3b035002df71",  # Update with actual male voice ID
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Kenji Japanese Calm Male Voice"
        }
    },
    "en": {
        "female": {
            "voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Tessa Kind Female Voice"
        },
        "male": {
            "voice_id": "228fca29-3a0a-435c-8728-5cb483251068",  # Update with actual male voice ID
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Kiefer Assured Male Voice"
        }
    },
    "hi": {
        "female": {
            "voice_id": "default_hindi_female_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Hindi Female Neutral"
        },
        "male": {
            "voice_id": "default_hindi_male_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Hindi Male Neutral"
        }
    },
    "ko": {
        "female": {
            "voice_id": "default_korean_female_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Korean Female Neutral"
        },
        "male": {
            "voice_id": "default_korean_male_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Korean Male Neutral"
        }
    },
    "fr": {
        "female": {
            "voice_id": "default_french_female_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "French Female Neutral"
        },
        "male": {
            "voice_id": "default_french_male_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "French Male Neutral"
        }
    },
    "de": {
        "female": {
            "voice_id": "default_german_female_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "German Female Neutral"
        },
        "male": {
            "voice_id": "default_german_male_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "German Male Neutral"
        }
    },
    "es": {
        "female": {
            "voice_id": "default_spanish_female_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Spanish Female Neutral"
        },
        "male": {
            "voice_id": "default_spanish_male_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Spanish Male Neutral"
        }
    },
    "zh": {
        "female": {
            "voice_id": "default_chinese_female_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Chinese Female Neutral"
        },
        "male": {
            "voice_id": "default_chinese_male_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Chinese Male Neutral"
        }
    },
    # Add more language mappings as needed
}


def get_voice_config(target_lang_iso: str, gender: str = "female") -> dict:
    """
    Get Cartesia voice configuration for target language and gender.
    
    Args:
        target_lang_iso: ISO language code (e.g., "ja", "en", "hi")
        gender: Speaker gender - "male" or "female" (default: "female")
    
    Returns:
        Dictionary with voice_id, model_id, emotion, speed, volume
    """
    target_lang_iso = target_lang_iso.lower().strip()
    gender = gender.lower().strip()
    
    # Validate gender
    if gender not in ["male", "female"]:
        gender = "female"  # Default to female
    
    # Check if language exists
    if target_lang_iso not in CARTESIA_VOICE_CONFIG:
        # Fallback to English
        target_lang_iso = "en"
    
    # Get language config
    lang_config = CARTESIA_VOICE_CONFIG[target_lang_iso]
    
    # Get gender-specific voice
    if gender in lang_config:
        return lang_config[gender]
    else:
        # Fallback to female if male not available
        return lang_config.get("female", {
            "voice_id": "default_voice_id",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Default Voice"
        })

