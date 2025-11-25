"""
Cartesia voice ID mapping utilities.
Maps target language ISO codes and speaker gender to Cartesia voice configurations.
"""

CARTESIA_VOICE_CONFIG = {
    # Format: ISO_code -> {gender -> {voice_id, model_id, emotion, speed, volume, description}}
    
    # ========================================
    # CARTESIA SUPPORTED LANGUAGES (Tier 1)
    # ========================================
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
            "voice_id": "228fca29-3a0a-435c-8728-5cb483251068",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Kiefer Assured Male Voice"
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
    "de": {
        "female": {
            "voice_id": "b9de4a89-2257-424b-94c2-db18ba68c81a",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Vicktoria German Female Voice"
        },
        "male": {
            "voice_id": "e00dd3df-19e7-4cd4-827a-7ff6687b6954",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Lukas German Male Voice"
        }
    },
    "es": {
        "female": {
            "voice_id": "c0c374aa-09be-42d9-9828-4d2d7df86962",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Isabel Spanish Female Voice"
        },
        "male": {
            "voice_id": "79743797-2087-422f-8dc7-86f9efca85f1",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Fran Spanish Male Voice"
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
            "description": "Antoine French Male Voice"
        }
    },
    "ja": {
        "female": {
            "voice_id": "59d4fd2f-f5eb-4410-8105-58db7661144f",
            "model_id": "sonic-3",
            "emotion": "calm",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Yuki Japanese Female Voice"
        },
        "male": {
            "voice_id": "6b92f628-be90-497c-8f4c-3b035002df71",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Kenji Japanese Male Voice"
        }
    },
    "pt": {
        "female": {
            "voice_id": "d4b44b9a-82bc-4b65-b456-763fce4c52f9",  # Using English voice as fallback
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Beatriz Portuguese Female Voice"
        },
        "male": {
            "voice_id": "5063f45b-d9e0-4095-b056-8f3ee055d411",  # Using English voice as fallback
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Camilo Portuguese Male Voice"
        }
    },
    "hi": {
        "female": {
            "voice_id": "faf0731e-dfb9-4cfc-8119-259a79b27e12",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Riya Hindi Female Voice"
        },
        "male": {
            "voice_id": "9b953e7b-86a8-42f0-b625-1434fb15392b",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Neeraj Hindi Male Voice"
        }
    },
    "ko": {
        "female": {
            "voice_id": "304fdbd8-65e6-40d6-ab78-f9d18b9efdf9",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Jinyun Korean Female Voice"
        },
        "male": {
            "voice_id": "537a82ae-4926-4bfb-9aec-aff0b80a12a5",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Minho Korean Male Voice"
        }
    },
    "it": {
        "female": {
            "voice_id": "d609f27f-f1a4-410f-85bb-10037b4fba99",  # Using English voice as fallback
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Francesca Elegant Italian Female Voice"
        },
        "male": {
            "voice_id": "408daed0-c597-4c27-aae8-fa0497d644bf",
            "model_id": "sonic-3",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Matteo Narrator Italian Male Voice"
        }
    },
    
    # ========================================
    # CARTESIA SUPPORTED LANGUAGES (Tier 2)
    # ========================================
    "ru": {"female": {"voice_id": "064b17af-d36b-4bfb-b003-be07dba1b649", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Russian Female"}, "male": {"voice_id": "888b7df4-e165-4852-bfec-0ab2b96aaa46", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Dmitri Gentle Russian Male"}},
    "tr": {"female": {"voice_id": "fa7bfcdc-603c-4bf1-a600-a371400d2f8c", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Turkish Female"}, "male": {"voice_id": "39f753ef-b0eb-41cd-aa53-2f3c284f948f", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Turkish Male"}},
    "pl": {"female": {"voice_id": "dcf62f33-7cff-4f20-85b2-2efaa68cbc32", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Polish Female"}, "male": {"voice_id": "82a7fc13-2927-4e42-9b8a-bb1f9e506521", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Polish Male"}},
    "nl": {"female": {"voice_id": "0eb213fe-4658-45bc-9442-33a48b24b133", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Dutch Female"}, "male": {"voice_id": "9e8db62d-056f-47f3-b3b6-1b05767f9176", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Dutch Male"}},
    "ar": {"female": {"voice_id": "9825cf5f-6aff-412a-80c5-bc58a8d55bc4", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Arabic Female"}, "male": {"voice_id": "b0aa4612-81d2-4df3-9730-3fc064754b1f", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Arabic Male"}},
    "sv": {"female": {"voice_id": "f852eb8d-a177-48cd-bf63-7e4dcab61a36", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Swedish Female"}, "male": {"voice_id": "38a146c3-69d7-40ad-aada-76d5a2621758", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Swedish Male"}},
    "id": {"female": {"voice_id": "b441c4fd-4910-4c55-ae56-f0291057e2cc", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Indonesian Female"}, "male": {"voice_id": "a053f6bc-7df4-40de-96d4-de026bc47ce8", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Indonesian Male"}},
    "fi": {"female": {"voice_id": "65c34eec-42c9-4a75-a8bd-b676fb847b72", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Finnish Female"}, "male": {"voice_id": "ae1a833b-0d95-4b7f-8d05-d6418c6f8049", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Finnish Male"}},
    "vi": {"female": {"voice_id": "935a9060-373c-49e4-b078-f4ea6326987a", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Vietnamese Female"}, "male": {"voice_id": "0e58d60a-2f1a-4252-81bd-3db6af45fb41", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Vietnamese Male"}},
    "he": {"female": {"voice_id": "1daba551-67af-465e-a189-f91495aa2347", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Hebrew Female"}, "male": {"voice_id": "3e32f3c5-9ac0-4192-9994-87fdb277120f", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Hebrew Male"}},
    "uk": {"female": {"voice_id": "05ffab9c-d380-4909-8375-cd12f59238c3", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Ukrainian Female"}, "male": {"voice_id": "05ffab9c-d380-4909-8375-cd12f59238c3", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Ukrainian Male"}},
    "el": {"female": {"voice_id": "50849023-76e9-46c7-af52-9ec39888a165", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Greek Female"}, "male": {"voice_id": "b45eba5b-2215-4da7-9c7c-121c95ed7b81", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Greek Male"}},
    "ms": {"female": {"voice_id": "83604597-55fa-4ccc-8357-730b313f353f", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Malay Female"}, "male": {"voice_id": "8281db18-6ac5-47bb-91a8-ce23a1f1d951", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Malay Male"}},
    "cs": {"female": {"voice_id": "bdc4a3ce-2e22-4398-8cd6-76b7160d2298", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Czech Female"}, "male": {"voice_id": "89266bab-6e15-455d-8654-e18c440b0656", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Czech Male"}},
    "ro": {"female": {"voice_id": "34acfaee-c556-41ee-a5f6-c687fb20357c", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Romanian Female"}, "male": {"voice_id": "3f64ef99-d87b-4b51-b217-df7351f7886a", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Romanian Male"}},
    "da": {"female": {"voice_id": "c323c793-41f9-47b8-99dc-9b44b0440b84", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Danish Female"}, "male": {"voice_id": "926e0766-f380-4d77-aeb0-9aa4ebb16b38", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Danish Male"}},`
    "hu": {"female": {"voice_id": "e97c3b37-1aa5-46af-afb7-9545086aaa92", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Hungarian Female"}, "male": {"voice_id": "36e0c00b-1bfd-4ad7-a0e8-928d4cadca00", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Hungarian Male"}},
    "ta": {"female": {"voice_id": "25d2c432-139c-4035-bfd6-9baaabcdd006", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tamil Female"}, "male": {"voice_id": "d2870b91-1b4c-47ab-81a8-3718d8e9c222", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tamil Male"}},
    "no": {"female": {"voice_id": "d6dca1b6-cdd8-4e9c-823c-e03979261740", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Norwegian Female"}, "male": {"voice_id": "d6dca1b6-cdd8-4e9c-823c-e03979261740", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Norwegian Male"}},
    "th": {"female": {"voice_id": "ccc7bb22-dcd0-42e4-822e-0731b950972f", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Thai Female"}, "male": {"voice_id": "5de076e9-7b28-4442-b279-e7d80d573505", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Thai Male"}},
    "bn": {"female": {"voice_id": "59ba7dee-8f9a-432f-a6c0-ffb33666b654", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Bengali Female"}, "male": {"voice_id": "2ba861ea-7cdc-43d1-8608-4045b5a41de5", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Bengali Male"}},
    "ka": {"female": {"voice_id": "0bfbea6c-2f8f-4f86-b411-aa2316561e36", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Georgian Female"}, "male": {"voice_id": "dbebd077-80cb-4bcf-b43b-4552f96341bb", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Georgian Male"}},
    "te": {"female": {"voice_id": "330c4fa0-1da3-4c55-8e97-951bfd724e20", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Telugu Female"}, "male": {"voice_id": "ebecd063-10f4-422e-a8ff-556ce5c4d4e4", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Telugu Male"}},
    "gu": {"female": {"voice_id": "4590a461-bc68-4a50-8d14-ac04f5923d22", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Gujarati Female"}, "male": {"voice_id": "91925fe5-42ee-4ebe-96c1-c84b12a85a32", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Gujarati Male"}},
    "kn": {"female": {"voice_id": "7c6219d2-e8d2-462c-89d8-7ecba7c75d65", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Kannada Female"}, "male": {"voice_id": "6baae46d-1226-45b5-a976-c7f9b797aae2", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Kannada Male"}},
    "ml": {"female": {"voice_id": "b426013c-002b-4e89-8874-8cd20b68373a", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Malayalam Female"}, "male": {"voice_id": "f227bc18-3704-47fe-b759-8c78a450fdfa", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Malayalam Male"}},
    "mr": {"female": {"voice_id": "5c32dce6-936a-4892-b131-bafe474afe5f", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Marathi Female"}, "male": {"voice_id": "f227bc18-3704-47fe-b759-8c78a450fdfa", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Marathi Male"}},
    "pa": {"female": {"voice_id": "8bacd442-a107-4ec1-b6f1-2fcb3f6f4d56", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Punjabi Female"}, "male": {"voice_id": "8bacd442-a107-4ec1-b6f1-2fcb3f6f4d56", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Punjabi Male"}},
    "hr": {"female": {"voice_id": "2a2624ad-bd06-4563-81fd-0519742e25d2", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Croatian Female"}, "male": {"voice_id": "a1a16724-b1f3-4b27-9e47-8a175115e93c", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Croatian Male"}},
    "sk": {"female": {"voice_id": "abf68668-6549-462c-8426-1fa7b466b91d", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Slovak Female"}, "male": {"voice_id": "ca590fdc-df56-4d2e-94a4-ef5b423c7ddf", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Slovak Male"}},
    "bg": {"female": {"voice_id": "fcbecbcc-0cef-4615-8b5a-712fe1b39dd0", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Bulgarian Female"}, "male": {"voice_id": "d132064c-b931-4a80-bf0d-02a331ec4572", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Bulgarian Male"}},
    "tl": {"female": {"voice_id": "c4cbcb7d-d9fa-4eac-b547-46831718ef58", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tagalog Female"}, "male": {"voice_id": "c4cbcb7d-d9fa-4eac-b547-46831718ef58", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tagalog Male"}},
    
    # ========================================
    # ADDITIONAL LANGUAGES (Using fallback voices)
    # Note: These languages may not have dedicated Cartesia voices yet
    # They use English voices with language parameter for best effort synthesis
    # ========================================
    "ca": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Catalan Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Catalan Male"}},
    "ur": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Urdu Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Urdu Male"}},
    "lt": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Lithuanian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Lithuanian Male"}},
    "mi": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Maori Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Maori Male"}},
    "cy": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Welsh Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Welsh Male"}},
    "fa": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Persian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Persian Male"}},
    "lv": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Latvian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Latvian Male"}},
    "sr": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Serbian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Serbian Male"}},
    "az": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Azerbaijani Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Azerbaijani Male"}},
    "sl": {"female": {"voice_id": "abf68668-6549-462c-8426-1fa7b466b91d", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Slovenian Female"}, "male": {"voice_id": "ca590fdc-df56-4d2e-94a4-ef5b423c7ddf", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Slovenian Male"}},
    "et": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Estonian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Estonian Male"}},
    "mk": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Macedonian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Macedonian Male"}},
    "eu": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Basque Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Basque Male"}},
    "is": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Icelandic Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Icelandic Male"}},
    "hy": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Armenian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Armenian Male"}},
    "ne": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Nepali Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Nepali Male"}},
    "mn": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Mongolian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Mongolian Male"}},
    "bs": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Bosnian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Bosnian Male"}},
    "kk": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Kazakh Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Kazakh Male"}},
    "sq": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Albanian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Albanian Male"}},
    "sw": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Swahili Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Swahili Male"}},
    "gl": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Galician Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Galician Male"}},
    "si": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Sinhala Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Sinhala Male"}},
    "km": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Khmer Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Khmer Male"}},
    "sn": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Shona Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Shona Male"}},
    "yo": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Yoruba Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Yoruba Male"}},
    "so": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Somali Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Somali Male"}},
    "af": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Afrikaans Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Afrikaans Male"}},
    "oc": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Occitan Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Occitan Male"}},
    "be": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Belarusian Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Belarusian Male"}},
    "tg": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tajik Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tajik Male"}},
    "sd": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Sindhi Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Sindhi Male"}},
    "am": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Amharic Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Amharic Male"}},
    "yi": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Yiddish Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Yiddish Male"}},
    "lo": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Lao Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Lao Male"}},
    "uz": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Uzbek Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Uzbek Male"}},
    "fo": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Faroese Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Faroese Male"}},
    "ht": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Haitian Creole Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Haitian Creole Male"}},
    "ps": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Pashto Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Pashto Male"}},
    "tk": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Turkmen Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Turkmen Male"}},
    "nn": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Norwegian Nynorsk Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Norwegian Nynorsk Male"}},
    "mt": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Maltese Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Maltese Male"}},
    "sa": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Sanskrit Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Sanskrit Male"}},
    "lb": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Luxembourgish Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Luxembourgish Male"}},
    "my": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Burmese Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Burmese Male"}},
    "bo": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tibetan Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tibetan Male"}},
    "mg": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Malagasy Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Malagasy Male"}},
    "as": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Assamese Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Assamese Male"}},
    "tt": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tatar Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Tatar Male"}},
    "ln": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Lingala Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Lingala Male"}},
    "ha": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Hausa Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Hausa Male"}},
    "ba": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Bashkir Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Bashkir Male"}},
    "jw": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Javanese Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Javanese Male"}},
    "su": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Sundanese Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Sundanese Male"}},
    "yue": {"female": {"voice_id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Cantonese Female"}, "male": {"voice_id": "228fca29-3a0a-435c-8728-5cb483251068", "model_id": "sonic-3", "emotion": "neutral", "speed": 1.0, "volume": 1.0, "description": "Cantonese Male"}},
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

