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
            "voice_id": "faf0731e-dfb9-4cfc-8119-259a79b27e12",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Riya College Roommate Hindi Female Voice"
        },
        "male": {
            "voice_id": "9b953e7b-86a8-42f0-b625-1434fb15392b",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Neeraj Tour Guide Hindi Male Voice"
        }
    },
    "ko": {
        "female": {
            "voice_id": "304fdbd8-65e6-40d6-ab78-f9d18b9efdf9",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Jinyun Female Anchorwoman Voice"
        },
        "male": {
            "voice_id": "537a82ae-4926-4bfb-9aec-aff0b80a12a5",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Minho Friendly Male Voice"
        }
    },
    "fr": {
        "female": {
            "voice_id": "8832a0b5-47b2-4751-bb22-6a8e2149303d",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "French Narrator Female Voice"
        },
        "male": {
            "voice_id": "0418348a-0ca2-4e90-9986-800fb8b3bbc0",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Antoine Stern Male Voice"
        }
    },
    "de": {
        "female": {
            "voice_id": "b9de4a89-2257-424b-94c2-db18ba68c81a",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Vicktoria Phone Conversationalist German Female Voice"
        },
        "male": {
            "voice_id": "e00dd3df-19e7-4cd4-827a-7ff6687b6954",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Lukas Professional German Male Voice"
        }
    },
    "es": {
        "female": {
            "voice_id": "c0c374aa-09be-42d9-9828-4d2d7df86962",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Isabel Teacher Spanish Female Voice"
        },
        "male": {
            "voice_id": "79743797-2087-422f-8dc7-86f9efca85f1",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Fran Confident Young Professional Male Voice"
        }
    },
    "zh": {
        "female": {
            "voice_id": "bf32f849-7bc9-4b91-8c62-954588efcc30",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Lan Instructor Chinese Female Voice"
        },
        "male": {
            "voice_id": "c59c247b-6aa9-4ab6-91f9-9eabea7dc69e",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Tao Lecturer Chinese Male Voice"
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

