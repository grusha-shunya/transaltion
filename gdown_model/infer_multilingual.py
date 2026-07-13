#!/usr/bin/env python3
"""
Advanced Multilingual Whisper Large-v3 Turbo Inference Script with LoRA Support
Supports: 
- Loading base model with optional LoRA adapter
- Switching between adapter (custom languages) and base model (99 languages)
- 128-channel mel spectrogram for v3-turbo
"""

import torch
import librosa
import argparse
from pathlib import Path
from transformers import WhisperForConditionalGeneration, WhisperProcessor
from peft import PeftModel

def load_model(base_model_path="openai/whisper-large-v3-turbo", 
               adapter_path=None, 
               device="cuda"):
    """
    Load Whisper Large-v3 Turbo model with optional LoRA adapter
    
    Args:
        base_model_path: Path to base model (default: openai/whisper-large-v3-turbo)
        adapter_path: Path to LoRA adapter (optional)
        device: Device to run on (cuda/cpu)
    
    Returns:
        model: Loaded model (with adapter if specified)
        processor: Whisper processor
        has_adapter: Boolean indicating if adapter is loaded
    """
    print(f"Loading base model from: {base_model_path}")
    print(f"Device: {device}")
    
    # Load processor
    # If adapter path exists and has processor, use it; otherwise use base
    if adapter_path and Path(adapter_path).exists():
        try:
            processor = WhisperProcessor.from_pretrained(adapter_path)
            print(f"Loaded processor from adapter path: {adapter_path}")
        except:
            processor = WhisperProcessor.from_pretrained(base_model_path)
            print(f"Loaded processor from base model: {base_model_path}")
    else:
        processor = WhisperProcessor.from_pretrained(base_model_path)
    
    # Ensure processor uses 128-channel mel spectrogram for v3-turbo
    if hasattr(processor.feature_extractor, 'feature_size'):
        processor.feature_extractor.feature_size = 128
        processor.feature_extractor.n_mels = 128
    
    # Load base model in float16
    print("Loading base model in float16 precision...")
    model = WhisperForConditionalGeneration.from_pretrained(
        base_model_path,
        torch_dtype=torch.float16,
        device_map="auto" if device == "cuda" else None,
        low_cpu_mem_usage=True
    )
    
    if device == "cpu":
        model = model.to(device)
    
    has_adapter = False
    
    # Load LoRA adapter if specified
    if adapter_path and Path(adapter_path).exists():
        print(f"\nLoading LoRA adapter from: {adapter_path}")
        try:
            model = PeftModel.from_pretrained(model, adapter_path)
            has_adapter = True
            print("✓ LoRA adapter loaded successfully")
            print("  You can switch between adapter and base model using use_adapter parameter")
        except Exception as e:
            print(f"Warning: Could not load adapter: {e}")
            print("Continuing with base model only")
    else:
        print("\nNo adapter specified - using base model only")
    
    model.eval()
    print(f"\nModel ready on {device}")
    print(f"Adapter loaded: {has_adapter}")

    return model, processor, has_adapter

def transcribe(audio_path, model, processor, has_adapter=False, use_adapter=True, 
               language=None, task="transcribe", device="cuda"):
    """
    Transcribe audio file with optional LoRA adapter control
    
    Args:
        audio_path: Path to audio file
        model: Loaded Whisper model (may have adapter)
        processor: Whisper processor
        has_adapter: Boolean indicating if model has adapter loaded
        use_adapter: If True and adapter is loaded, use adapter for custom languages.
                     If False, disable adapter to use base model's 99 languages
        language: Language code (e.g., 'ja', 'en', 'ko', 'zh') or None for auto-detect
        task: Task to perform ('transcribe' or 'translate')
        device: Device to run on
    
    Returns:
        transcription: Transcribed text
        info: Dictionary with processing information
    """
    print(f"\n{'='*80}")
    print(f"Transcribing: {audio_path}")
    print(f"{'='*80}")
    
    # Manage adapter state
    if has_adapter:
        if use_adapter:
            print("🔧 Mode: Using LoRA adapter (custom fine-tuned languages)")
            if hasattr(model, 'enable_adapter'):
                model.enable_adapter()
        else:
            print("🌍 Mode: Using base model (original 99 languages)")
            if hasattr(model, 'disable_adapter'):
                model.disable_adapter()
    else:
        print("Mode: Base model only (no adapter loaded)")
    
    # Load audio
    audio, sr = librosa.load(audio_path, sr=16000, mono=True)
    audio_duration = len(audio) / sr
    print(f"Audio: {audio_duration:.2f} seconds, {sr} Hz")
    
    # Process audio - handles 128-channel mel spectrogram for v3-turbo
    inputs = processor(
        audio,
        sampling_rate=16000,
        return_tensors="pt"
    )
    
    # Move to device and convert to float16
    input_features = inputs.input_features.to(device).to(torch.float16)
    
    # Prepare generation arguments
    gen_kwargs = {
        "max_length": 448,
        "num_beams": 5,
        "temperature": 0.0,
    }
    
    # Set language and task if specified
    if language:
        # Extended language mapping
        language_map = {
            "en": "english", "ja": "japanese", "ko": "korean", "zh": "chinese",
            "hi": "hindi", "it": "italian", "es": "spanish", "fr": "french",
            "de": "german", "ru": "russian", "pt": "portuguese", "tr": "turkish",
            "pl": "polish", "nl": "dutch", "ar": "arabic", "sv": "swedish",
            "id": "indonesian", "fi": "finnish", "vi": "vietnamese", "he": "hebrew",
            "uk": "ukrainian", "el": "greek", "ms": "malay", "cs": "czech",
            "ta": "tamil", "no": "norwegian", "th": "thai", "hr": "croatian",
            "bg": "bulgarian", "la": "latin", "ml": "malayalam", "sk": "slovak",
            "te": "telugu", "bn": "bengali", "sl": "slovenian", "kn": "kannada",
            "mr": "marathi", "pa": "punjabi", "gu": "gujarati", "ka": "georgian",
            "tl": "tagalog", "haw": "hawaiian"
        }
        lang_name = language_map.get(language.lower(), language)
        print(f"Language: {lang_name} | Task: {task}")
        
        # Get decoder prompt IDs to force language/task
        forced_decoder_ids = processor.get_decoder_prompt_ids(
            language=lang_name,
            task=task
        )
        gen_kwargs["forced_decoder_ids"] = forced_decoder_ids
    else:
        print(f"Language: auto-detect | Task: {task}")
    
    # Generate transcription
    print("Generating transcription...")
    import time
    start_time = time.time()
    
    with torch.no_grad():
        predicted_ids = model.generate(input_features=input_features, **gen_kwargs)
    
    inference_time = time.time() - start_time
    
    # Decode
    transcription = processor.batch_decode(
        predicted_ids,
        skip_special_tokens=True
    )[0]
    
    # Calculate metrics
    rtf = inference_time / audio_duration
    
    info = {
        "audio_duration": audio_duration,
        "inference_time": inference_time,
        "rtf": rtf,
        "using_adapter": use_adapter and has_adapter,
        "language": language,
        "task": task
    }
    
    print(f"\n✓ Transcription complete!")
    print(f"  Inference time: {inference_time:.2f}s")
    print(f"  Real-time factor: {rtf:.3f}x")
    print(f"  Speed: {1/rtf:.2f}x realtime")
    
    return transcription, info

def main():
    parser = argparse.ArgumentParser(
        description="Whisper Large-v3 Turbo Inference with LoRA Adapter Support",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Use base model only (99 languages)
  python infer_multilingual.py --audio sample.wav --language en
  
  # Load adapter and use it for custom languages
  python infer_multilingual.py --audio sample.wav --adapter ./output_multilingual/checkpoint-12500 --use_adapter
  
  # Load adapter but temporarily use base model for other languages
  python infer_multilingual.py --audio sample.wav --adapter ./output_multilingual/checkpoint-12500 --no_adapter --language ar
  
  # Run comparison test (both modes)
  python infer_multilingual.py --audio sample.wav --adapter ./output_multilingual/checkpoint-12500 --compare
        """
    )
    
    # Model arguments
    parser.add_argument(
        "--base_model",
        type=str,
        default="openai/whisper-large-v3-turbo",
        help="Base model path or HF model ID (default: openai/whisper-large-v3-turbo)"
    )
    parser.add_argument(
        "--adapter",
        type=str,
        default=None,
        help="Path to LoRA adapter checkpoint (optional)"
    )
    
    # Audio arguments
    parser.add_argument(
        "--audio",
        type=str,
        required=True,
        help="Path to audio file (wav, mp3, flac, etc.)"
    )
    
    # Inference arguments
    parser.add_argument(
        "--language",
        type=str,
        default=None,
        help="Language code (en, ja, ko, zh, etc.) or None for auto-detect"
    )
    parser.add_argument(
        "--task",
        type=str,
        default="transcribe",
        choices=["transcribe", "translate"],
        help="Task to perform (default: transcribe)"
    )
    
    # Adapter control
    parser.add_argument(
        "--use_adapter",
        action="store_true",
        default=False,
        help="Use LoRA adapter if loaded (for custom languages)"
    )
    parser.add_argument(
        "--no_adapter",
        action="store_true",
        default=False,
        help="Disable adapter and use base model (for original 99 languages)"
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        default=False,
        help="Run both with and without adapter for comparison"
    )
    
    # Device
    parser.add_argument(
        "--device",
        type=str,
        default="cuda" if torch.cuda.is_available() else "cpu",
        help="Device to use (cuda or cpu)"
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    if not Path(args.audio).exists():
        print(f"❌ Error: Audio file not found: {args.audio}")
        return
    
    # Determine adapter usage
    if args.no_adapter:
        use_adapter = False
    elif args.use_adapter:
        use_adapter = True
    else:
        # Default: use adapter if specified
        use_adapter = args.adapter is not None
    
    print("="*80)
    print("WHISPER LARGE-V3 TURBO INFERENCE WITH LORA")
    print("="*80)
    print(f"Base Model: {args.base_model}")
    print(f"Adapter: {args.adapter if args.adapter else 'None'}")
    print(f"Audio: {args.audio}")
    print(f"Device: {args.device}")
    print("="*80)
    
    # Load model
    model, processor, has_adapter = load_model(
        base_model_path=args.base_model,
        adapter_path=args.adapter,
        device=args.device
    )
    
    if args.compare and has_adapter:
        # Run comparison: with and without adapter
        print("\n" + "="*80)
        print("COMPARISON MODE: Testing both adapter and base model")
        print("="*80)
        
        # Test 1: With adapter (custom languages)
        print("\n[TEST 1: WITH ADAPTER - Custom Fine-tuned Languages]")
        transcription_with, info_with = transcribe(
            args.audio, model, processor, has_adapter, 
            use_adapter=True, language=args.language, 
            task=args.task, device=args.device
        )
        
        # Test 2: Without adapter (original 99 languages)
        print("\n[TEST 2: WITHOUT ADAPTER - Base Model 99 Languages]")
        transcription_without, info_without = transcribe(
            args.audio, model, processor, has_adapter, 
            use_adapter=False, language=args.language, 
            task=args.task, device=args.device
    )
    
        # Display comparison
        print("\n" + "="*80)
        print("COMPARISON RESULTS")
        print("="*80)
        print(f"\n📝 WITH ADAPTER (Custom Fine-tuned):")
        print(f"   {transcription_with}")
        print(f"   RTF: {info_with['rtf']:.3f}x | Time: {info_with['inference_time']:.2f}s")
        
        print(f"\n📝 WITHOUT ADAPTER (Base Model):")
        print(f"   {transcription_without}")
        print(f"   RTF: {info_without['rtf']:.3f}x | Time: {info_without['inference_time']:.2f}s")
        
        print("\n" + "="*80)
        
    else:
        # Single transcription
        transcription, info = transcribe(
            args.audio, model, processor, has_adapter,
            use_adapter=use_adapter, language=args.language,
            task=args.task, device=args.device
        )
        
        # Display results
    print("\n" + "="*80)
        print("TRANSCRIPTION RESULT")
    print("="*80)
    print(transcription)
    print("="*80)
        print(f"\nMode: {'Adapter' if info['using_adapter'] else 'Base Model'}")
        print(f"Language: {info['language'] if info['language'] else 'Auto-detect'}")
        print(f"Task: {info['task']}")
        print(f"Audio Duration: {info['audio_duration']:.2f}s")
        print(f"Inference Time: {info['inference_time']:.2f}s")
        print(f"Real-time Factor: {info['rtf']:.3f}x")
        print(f"Speed: {1/info['rtf']:.2f}x realtime")
        print("="*80)

if __name__ == "__main__":
    main()

