#!/usr/bin/env python3
"""
Gradio Interface for Multilingual Whisper Inference with LoRA Adapter Support
"""

import torch
import librosa
import gradio as gr
import time
from pathlib import Path
from transformers import WhisperForConditionalGeneration, WhisperProcessor
from peft import PeftModel

# Global variables
MODEL = None
PROCESSOR = None
DEVICE = None
HAS_ADAPTER = False

def load_model_once():
    """Load model once at startup with LoRA adapter support"""
    global MODEL, PROCESSOR, DEVICE, HAS_ADAPTER
    
    if MODEL is not None:
        return MODEL, PROCESSOR, DEVICE, HAS_ADAPTER
    
    # Configuration
    # Use merged multilingual model directly (not as adapter)
    MODEL_PATH = "/home/uwcuser/multilingual rakuten/output_multilingual/merged_model_15000"  # NEW multilingual model (checkpoint-15000)
    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
    
    print("="*80)
    print(f"Loading Multilingual Whisper Model (Merged)")
    print("="*80)
    print(f"Model Path: {MODEL_PATH}")
    print(f"Device: {DEVICE}")
    print("="*80)
    
    # Load processor
    PROCESSOR = WhisperProcessor.from_pretrained(MODEL_PATH)
    print(f"✓ Loaded processor from: {MODEL_PATH}")
    
    # Ensure 128-channel mel spectrogram for v3-turbo
    if hasattr(PROCESSOR.feature_extractor, 'feature_size'):
        PROCESSOR.feature_extractor.feature_size = 128
        PROCESSOR.feature_extractor.n_mels = 128
    
    # Load merged model directly in float16
    print("Loading merged model in float16 precision...")
    MODEL = WhisperForConditionalGeneration.from_pretrained(
        MODEL_PATH,
        torch_dtype=torch.float16,
        device_map="auto" if DEVICE == "cuda" else None,
        low_cpu_mem_usage=True
    )
    
    if DEVICE == "cpu":
        MODEL = MODEL.to(DEVICE)
    
    HAS_ADAPTER = False  # This is a merged model, not using PEFT adapter
    
    MODEL.eval()
    print(f"\n✓ Model ready on {DEVICE}")
    print(f"Adapter loaded: {HAS_ADAPTER}")
    print("="*80)
    
    return MODEL, PROCESSOR, DEVICE, HAS_ADAPTER

def transcribe_audio(audio_file, language, use_adapter):
    """Transcribe audio file with optional adapter control"""
    if audio_file is None:
        return "Please upload an audio file", ""
    
    try:
        # Load model
        model, processor, device, has_adapter = load_model_once()
        
        # Get audio path
        if isinstance(audio_file, str):
            audio_path = audio_file
        else:
            audio_path = audio_file.name if hasattr(audio_file, 'name') else audio_file
        
        # Manage adapter state
        mode_info = ""
        if has_adapter:
            if use_adapter:
                mode_info = "🔧 Using LoRA Adapter (Custom Fine-tuned)"
                if hasattr(model, 'enable_adapter'):
                    model.enable_adapter()
            else:
                mode_info = "🌍 Using Base Model (99 Languages)"
                if hasattr(model, 'disable_adapter'):
                    model.disable_adapter()
        else:
            mode_info = "Base Model Only (No Adapter Loaded)"
        
        # Load audio
        start_time = time.time()
        audio, sr = librosa.load(audio_path, sr=16000, mono=True)
        audio_duration = len(audio) / sr
        
        # Process audio - handles 128-channel mel spectrogram
        inputs = processor(audio, sampling_rate=16000, return_tensors="pt")
        
        # Move to device and convert to float16
        input_features = inputs.input_features.to(device).to(torch.float16)
        
        # Prepare generation arguments
        gen_kwargs = {
            "max_length": 448,
            "num_beams": 5,
            "temperature": 0.0,
        }
        
        # Set language if specified
        language_code = None
        if language and language != "Auto-detect":
            language_map = {
                "Japanese": "japanese",
                "English": "english",
                "Korean": "korean",
                "Chinese": "chinese",
                "Hindi": "hindi",
                "Italian": "italian",
                "Spanish": "spanish",
                "French": "french",
                "German": "german",
                "Russian": "russian",
                "Portuguese": "portuguese",
                "Turkish": "turkish",
                "Polish": "polish",
                "Dutch": "dutch",
                "Arabic": "arabic",
                "Swedish": "swedish",
                "Indonesian": "indonesian",
                "Finnish": "finnish",
                "Vietnamese": "vietnamese",
                "Hebrew": "hebrew",
                "Ukrainian": "ukrainian",
                "Greek": "greek",
                "Malay": "malay",
                "Czech": "czech",
                "Tamil": "tamil",
                "Norwegian": "norwegian",
                "Thai": "thai",
                "Croatian": "croatian",
                "Bulgarian": "bulgarian",
                "Telugu": "telugu",
                "Bengali": "bengali",
                "Kannada": "kannada",
            }
            lang_name = language_map.get(language, language.lower())
            language_code = lang_name
            forced_decoder_ids = processor.get_decoder_prompt_ids(
                language=lang_name,
                task="transcribe"
            )
            gen_kwargs["forced_decoder_ids"] = forced_decoder_ids
        
        # Generate transcription
        with torch.no_grad():
            predicted_ids = model.generate(input_features=input_features, **gen_kwargs)
        
        # Decode
        transcription = processor.batch_decode(
            predicted_ids,
            skip_special_tokens=True
        )[0]
        
        # Calculate stats
        inference_time = time.time() - start_time
        rtf = inference_time / audio_duration
        
        # Format info
        info = f"""
{mode_info}

Audio Duration: {audio_duration:.2f} seconds
Inference Time: {inference_time:.2f} seconds
Real-time Factor: {rtf:.3f}x
Speed: {1/rtf:.1f}x realtime
Device: {device.upper()}
Language: {language if language != "Auto-detect" else "Auto-detected"}
Adapter Available: {'Yes' if has_adapter else 'No'}
Using Adapter: {'Yes' if (use_adapter and has_adapter) else 'No'}
"""
        
        return transcription, info.strip()
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        return f"Error: {str(e)}", f"Error Details:\n{error_details}"

def create_interface():
    """Create Gradio interface"""
    
    # Define examples
    examples = [
        ["../japenese rakuten train/finetune1/+Rakuten Linkアプリ_0000.wav", "Japanese", True],
        ["../small asr/chinese/aishell_000000.wav", "Chinese", True],
        ["../onnx-whisper/English conversation - applying for job.mp3", "English", False],
    ]
    
    # Filter examples that exist
    valid_examples = []
    for ex in examples:
        if Path(ex[0]).exists():
            valid_examples.append(ex)
    
    # Create interface
    with gr.Blocks(title="Multilingual Whisper with LoRA") as demo:
        gr.Markdown("""
# 🎙️ Multilingual Whisper ASR with LoRA
**Whisper Large-v3 Turbo** with fine-tuned LoRA adapter for enhanced multilingual speech recognition.

Toggle between **custom fine-tuned languages** (adapter) and **original 99 languages** (base model).
        """)
        
        with gr.Row():
            with gr.Column():
                audio_input = gr.Audio(
                    sources=["upload", "microphone"],
                    type="filepath",
                    label="📁 Upload Audio or Record"
                )
                
                with gr.Row():
                    language_dropdown = gr.Dropdown(
                        choices=[
                            "Auto-detect",
                            "Japanese",
                            "English",
                            "Korean",
                            "Chinese",
                            "Hindi",
                            "Italian",
                            "Spanish",
                            "French",
                            "German",
                            "Russian",
                            "Portuguese",
                            "Turkish",
                            "Polish",
                            "Dutch",
                            "Arabic",
                            "Swedish",
                            "Indonesian",
                            "Finnish",
                            "Vietnamese",
                            "Hebrew",
                            "Ukrainian",
                            "Greek",
                            "Tamil",
                            "Telugu",
                            "Bengali",
                            "Kannada"
                        ],
                        value="Auto-detect",
                        label="🌍 Language"
                    )
                    
                    adapter_toggle = gr.Checkbox(
                        label="🔧 Use LoRA Adapter",
                        value=True,
                        info="Enable for custom fine-tuned languages"
                    )
                
                transcribe_btn = gr.Button("✨ Transcribe", variant="primary", size="lg")
            
            with gr.Column():
                transcription_output = gr.Textbox(
                    label="📝 Transcription",
                    lines=10,
                    placeholder="Transcription will appear here..."
                )
                
                info_output = gr.Textbox(
                    label="ℹ️ Information",
                    lines=8,
                    placeholder="Processing info will appear here..."
                )
        
        # Add examples if available
        if valid_examples:
            gr.Examples(
                examples=valid_examples,
                inputs=[audio_input, language_dropdown, adapter_toggle],
                outputs=[transcription_output, info_output],
                fn=transcribe_audio,
                cache_examples=False,
                label="📋 Example Audio Files"
            )
        
        gr.Markdown("""
---
### 🎯 Features
- **LoRA Adapter**: Toggle between custom fine-tuned model and base model
- **128-Channel Mel Spectrogram**: Optimized for Whisper v3-turbo
- **Multi-language Support**: 99+ languages supported
- **Real-time Processing**: Fast inference with GPU acceleration

### 📚 Supported Languages
Japanese, English, Korean, Chinese, Hindi, Italian, Spanish, French, German, Russian, 
Portuguese, Turkish, Polish, Dutch, Arabic, Swedish, Indonesian, Finnish, Vietnamese, 
Hebrew, Ukrainian, Greek, Tamil, Telugu, Bengali, Kannada, and more.

### 🛠️ Model Information
- **Base Model**: OpenAI Whisper Large-v3 Turbo
- **Adapter**: LoRA fine-tuned on multilingual Rakuten data
- **Precision**: Float16 for optimal performance
        """)
        
        # Connect button
        transcribe_btn.click(
            fn=transcribe_audio,
            inputs=[audio_input, language_dropdown, adapter_toggle],
            outputs=[transcription_output, info_output]
        )
    
    return demo

if __name__ == "__main__":
    # Load model at startup
    print("Initializing model...")
    load_model_once()
    print("Model ready\n")
    
    # Create and launch interface
    demo = create_interface()
    demo.launch(
        server_name="0.0.0.0",
        server_port=7865,
        share=True,
        show_error=True
    )

