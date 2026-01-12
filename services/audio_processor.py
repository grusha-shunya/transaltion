"""
Audio Processing Module.
Handles audio format conversion, validation, and preprocessing.
"""

import numpy as np
import librosa
import io
import logging
import gc
import wave
import struct
from typing import Iterator
from pydub import AudioSegment

logger = logging.getLogger(__name__)


class AudioProcessor:
    """Audio processing utilities."""
    
    @staticmethod
    def pcm_to_wav(pcm_bytes: bytes, sample_rate: int = 24000, channels: int = 1, sample_width: int = 4) -> bytes:
        """
        Convert raw PCM float32 data to WAV format with int16 samples.
        
        This converts float32 PCM (which is what Cartesia TTS returns) to int16 PCM
        (which is the standard for WAV files and has better audio player compatibility).
        
        Args:
            pcm_bytes: Raw PCM audio bytes (float32 little endian)
            sample_rate: Sample rate in Hz (default: 24000)
            channels: Number of audio channels (default: 1 for mono)
            sample_width: Input sample width in bytes (default: 4 for float32)
        
        Returns:
            WAV formatted audio bytes with int16 samples
        """
        # Convert float32 PCM to numpy array
        audio_float32 = np.frombuffer(pcm_bytes, dtype=np.float32)
        
        # Convert float32 (-1.0 to 1.0) to int16 (-32768 to 32767)
        # Clip to avoid overflow and scale to int16 range
        audio_int16 = np.int16(np.clip(audio_float32 * 32767, -32768, 32767))
        
        # Create WAV file in memory
        wav_buffer = io.BytesIO()
        
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(channels)
            wav_file.setsampwidth(2)  # 2 bytes for int16
            wav_file.setframerate(sample_rate)
            
            # Write the int16 PCM data
            wav_file.writeframes(audio_int16.tobytes())
        
        # Get the WAV bytes
        wav_bytes = wav_buffer.getvalue()
        wav_buffer.close()
        
        return wav_bytes
    
    def validate_audio(self, audio_bytes: bytes, max_duration: int = 300) -> bool:
        """
        Validate audio file.
        
        Args:
            audio_bytes: Audio file bytes
            max_duration: Maximum duration in seconds
        
        Returns:
            True if valid, raises ValueError if invalid
        """
        audio_buffer = None
        try:
            # Try loading with pydub first (supports more formats including webm)
            try:
                audio_buffer = io.BytesIO(audio_bytes)
                audio_segment = AudioSegment.from_file(audio_buffer)
                duration = len(audio_segment) / 1000.0  # pydub returns milliseconds
                sr = audio_segment.frame_rate
                channels = audio_segment.channels
                
                # Explicitly free AudioSegment
                del audio_segment
                
            except Exception as pydub_error:
                # Close and recreate buffer for librosa
                if audio_buffer:
                    audio_buffer.close()
                
                # Fallback to librosa
                logger.debug("pydub_failed_trying_librosa", extra={
                    "pydub_error": str(pydub_error)
                })
                
                audio_buffer = io.BytesIO(audio_bytes)
                audio_array, sr = librosa.load(audio_buffer, sr=None)
                duration = len(audio_array) / sr
                channels = 1 if len(audio_array.shape) == 1 else audio_array.shape[1]
                
                # Free array
                del audio_array
            
            logger.debug("audio_validation", extra={
                "duration_seconds": duration,
                "max_duration_allowed": max_duration,
                "sample_rate": sr,
                "channels": channels
            })
            
            if duration > max_duration:
                raise ValueError(f"Audio duration ({duration:.2f}s) exceeds maximum ({max_duration}s)")
            
            if duration <= 0:
                raise ValueError("Audio duration must be greater than 0")
            
            return True
        except ValueError:
            # Re-raise validation errors
            raise
        except Exception as e:
            logger.error("audio_validation_failed", extra={
                "error": str(e)
            }, exc_info=True)
            raise ValueError(f"Invalid audio file: {str(e)}")
        finally:
            # Always close buffer
            if audio_buffer:
                audio_buffer.close()
    
    def file_to_numpy(self, audio_bytes: bytes, target_sr: int = 16000) -> np.ndarray:
        """
        Convert audio file bytes to numpy array format for ASR.
        Supports: wav, mp3, m4a, flac, webm, ogg, and more via pydub.
        
        Args:
            audio_bytes: Audio file bytes (any format supported by ffmpeg)
            target_sr: Target sample rate (default: 16000 for Whisper)
        
        Returns:
            numpy array (float32, normalized to [-1, 1], mono, target_sr)
        """
        logger.debug("audio_conversion_start", extra={
            "target_sample_rate": target_sr,
            "target_channels": "mono",
            "audio_size_bytes": len(audio_bytes)
        })
        
        audio_buffer = None
        samples = None
        
        try:
            # Try pydub first (handles more formats including webm)
            try:
                audio_buffer = io.BytesIO(audio_bytes)
                audio_segment = AudioSegment.from_file(audio_buffer)
                
                # Convert to mono
                if audio_segment.channels > 1:
                    audio_segment = audio_segment.set_channels(1)
                
                # Convert to target sample rate
                if audio_segment.frame_rate != target_sr:
                    audio_segment = audio_segment.set_frame_rate(target_sr)
                
                # Convert to numpy array
                # pydub stores audio as 16-bit integers
                samples = np.array(audio_segment.get_array_of_samples(), dtype=np.float32)
                
                # Normalize to [-1, 1]
                samples = samples / 32768.0  # 16-bit max value
                
                # Free AudioSegment immediately
                del audio_segment
                
                logger.debug("audio_conversion_pydub_success", extra={
                    "method": "pydub",
                    "final_sample_rate": target_sr,
                    "array_shape": samples.shape,
                    "duration_seconds": len(samples) / target_sr
                })
                
            except Exception as pydub_error:
                # Close buffer before retry
                if audio_buffer:
                    audio_buffer.close()
                
                # Fallback to librosa
                logger.debug("pydub_conversion_failed_using_librosa", extra={
                    "pydub_error": str(pydub_error)
                })
                
                audio_buffer = io.BytesIO(audio_bytes)
                samples, sr = librosa.load(
                    audio_buffer,
                    sr=target_sr,
                    mono=True
                )
                
                logger.debug("audio_conversion_librosa_success", extra={
                    "method": "librosa",
                    "final_sample_rate": target_sr,
                    "array_shape": samples.shape,
                    "duration_seconds": len(samples) / target_sr
                })
            
            # Ensure float32 and normalized
            audio_array = samples.astype(np.float32)
            samples = None  # Free original samples
            
            if audio_array.max() > 1.0 or audio_array.min() < -1.0:
                audio_array = librosa.util.normalize(audio_array)
            
            logger.debug("audio_conversion_complete", extra={
                "final_sample_rate": target_sr,
                "array_shape": audio_array.shape,
                "array_dtype": str(audio_array.dtype),
                "duration_seconds": len(audio_array) / target_sr,
                "min_value": float(audio_array.min()),
                "max_value": float(audio_array.max())
            })
            
            return audio_array
            
        except Exception as e:
            logger.error("audio_conversion_failed", extra={
                "error": str(e),
                "error_type": type(e).__name__
            }, exc_info=True)
            raise ValueError(f"Failed to convert audio: {str(e)}")
        finally:
            # Always close buffer
            if audio_buffer:
                audio_buffer.close()
            # Force garbage collection for large objects
            gc.collect()
    
    def normalize_audio(self, audio_array: np.ndarray) -> np.ndarray:
        """
        Normalize audio array to [-1, 1] range.
        
        Args:
            audio_array: Audio numpy array
        
        Returns:
            Normalized audio array
        """
        return librosa.util.normalize(audio_array)
    
    def chunk_audio(self, audio_bytes: bytes, chunk_size: int = 8192) -> Iterator[bytes]:
        """
        Chunk audio bytes for streaming.
        
        Args:
            audio_bytes: Audio bytes
            chunk_size: Chunk size in bytes
        
        Yields:
            Audio chunks
        """
        for i in range(0, len(audio_bytes), chunk_size):
            yield audio_bytes[i:i + chunk_size]

