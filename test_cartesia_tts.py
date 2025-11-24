#!/usr/bin/env python3
"""
Test script for Cartesia TTS API endpoints.
Tests both /tts/bytes and /tts/sse endpoints.
"""

import asyncio
import json
import base64
import os
import sys
from pathlib import Path
from typing import Dict, Optional
import httpx
from utils.config import get_config
from utils.voice_mapper import get_voice_config
from utils.language_mapper import iso_to_cartesia


class CartesiaTTSTester:
    """Test Cartesia TTS API endpoints."""
    
    def __init__(self, api_key: Optional[str] = None, api_version: str = "2025-04-16"):
        """
        Initialize tester.
        
        Args:
            api_key: Cartesia API key (defaults to config or env var)
            api_version: Cartesia API version
        """
        config = get_config()
        self.api_key = api_key or config.get("tts.api_key") or os.getenv("CARTESIA_API_KEY")
        if not self.api_key:
            raise ValueError("Cartesia API key not provided. Set CARTESIA_API_KEY environment variable or config.")
        
        self.api_version = api_version
        self.api_base_url = "https://api.cartesia.ai"
        self.output_dir = Path("test_outputs")
        self.output_dir.mkdir(exist_ok=True)
    
    def prepare_payload(self, text: str, target_lang_iso: str = "en", 
                       sample_rate: int = 24000, use_sse: bool = False) -> Dict:
        """
        Prepare request payload for Cartesia API.
        
        Args:
            text: Text to convert to speech
            target_lang_iso: Target language ISO code
            sample_rate: Audio sample rate
            use_sse: Whether this is for SSE endpoint
        
        Returns:
            Request payload dictionary
        """
        voice_config = get_voice_config(target_lang_iso)
        cartesia_lang = iso_to_cartesia(target_lang_iso)
        
        payload = {
            "model_id": voice_config.get("model_id", "sonic-3"),
            "transcript": text,
            "voice": {
                "mode": "id",
                "id": voice_config.get("voice_id")
            },
            "language": cartesia_lang,
            "generation_config": {
                "volume": voice_config.get("volume", 1.0),
                "speed": voice_config.get("speed", 1.0),
                "emotion": voice_config.get("emotion", "neutral")
            },
            "output_format": {
                "container": "raw",
                "encoding": "pcm_f32le",
                "sample_rate": sample_rate
            }
        }
        
        # SSE endpoint has additional fields
        if use_sse:
            payload.update({
                "speed": "normal",
                "add_timestamps": False,
                "add_phoneme_timestamps": False,
                "use_normalized_timestamps": True
            })
        else:
            # Bytes endpoint has save field
            payload["save"] = False
        
        return payload
    
    async def test_bytes_endpoint(self, text: str, target_lang_iso: str = "en", 
                                  sample_rate: int = 24000) -> Dict:
        """
        Test Cartesia /tts/bytes endpoint.
        
        Args:
            text: Text to convert to speech
            target_lang_iso: Target language ISO code
            sample_rate: Audio sample rate
        
        Returns:
            Dictionary with test results
        """
        print(f"\n{'='*60}")
        print("Testing Cartesia /tts/bytes endpoint")
        print(f"{'='*60}")
        print(f"Text: {text}")
        print(f"Language: {target_lang_iso}")
        print(f"Sample Rate: {sample_rate} Hz")
        
        payload = self.prepare_payload(text, target_lang_iso, sample_rate, use_sse=False)
        
        print(f"\nPayload:")
        print(json.dumps(payload, indent=2))
        
        url = f"{self.api_base_url}/tts/bytes"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Cartesia-Version": self.api_version,
            "Content-Type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                print(f"\nSending request to: {url}")
                response = await client.post(url, headers=headers, json=payload)
                
                print(f"Status Code: {response.status_code}")
                print(f"Response Headers: {dict(response.headers)}")
                
                if response.status_code == 200:
                    audio_bytes = response.content
                    audio_size = len(audio_bytes)
                    
                    print(f"\n✅ Success!")
                    print(f"Audio Size: {audio_size:,} bytes ({audio_size / 1024:.2f} KB)")
                    
                    # Save audio to file
                    output_file = self.output_dir / f"cartesia_bytes_{target_lang_iso}_{sample_rate}hz.pcm"
                    with open(output_file, "wb") as f:
                        f.write(audio_bytes)
                    print(f"Audio saved to: {output_file}")
                    
                    return {
                        "success": True,
                        "status_code": response.status_code,
                        "audio_size_bytes": audio_size,
                        "output_file": str(output_file),
                        "error": None
                    }
                else:
                    error_text = response.text
                    print(f"\n❌ Error!")
                    print(f"Error Response: {error_text}")
                    
                    return {
                        "success": False,
                        "status_code": response.status_code,
                        "error": error_text,
                        "audio_size_bytes": 0,
                        "output_file": None
                    }
        
        except httpx.TimeoutException:
            error_msg = "Request timed out"
            print(f"\n❌ {error_msg}")
            return {
                "success": False,
                "status_code": None,
                "error": error_msg,
                "audio_size_bytes": 0,
                "output_file": None
            }
        except Exception as e:
            error_msg = str(e)
            print(f"\n❌ Exception: {error_msg}")
            return {
                "success": False,
                "status_code": None,
                "error": error_msg,
                "audio_size_bytes": 0,
                "output_file": None
            }
    
    async def test_sse_endpoint(self, text: str, target_lang_iso: str = "en",
                                sample_rate: int = 24000) -> Dict:
        """
        Test Cartesia /tts/sse endpoint.
        
        Args:
            text: Text to convert to speech
            target_lang_iso: Target language ISO code
            sample_rate: Audio sample rate
        
        Returns:
            Dictionary with test results
        """
        print(f"\n{'='*60}")
        print("Testing Cartesia /tts/sse endpoint")
        print(f"{'='*60}")
        print(f"Text: {text}")
        print(f"Language: {target_lang_iso}")
        print(f"Sample Rate: {sample_rate} Hz")
        
        payload = self.prepare_payload(text, target_lang_iso, sample_rate, use_sse=True)
        
        print(f"\nPayload:")
        print(json.dumps(payload, indent=2))
        
        url = f"{self.api_base_url}/tts/sse"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Cartesia-Version": self.api_version,
            "Content-Type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                print(f"\nSending request to: {url}")
                
                audio_chunks = []
                chunk_count = 0
                
                async with client.stream("POST", url, headers=headers, json=payload) as response:
                    print(f"Status Code: {response.status_code}")
                    print(f"Response Headers: {dict(response.headers)}")
                    
                    if response.status_code != 200:
                        error_text = await response.aread()
                        error_msg = error_text.decode() if error_text else "Unknown error"
                        print(f"\n❌ Error!")
                        print(f"Error Response: {error_msg}")
                        
                        return {
                            "success": False,
                            "status_code": response.status_code,
                            "error": error_msg,
                            "audio_size_bytes": 0,
                            "chunk_count": 0,
                            "output_file": None
                        }
                    
                    print(f"\nStreaming audio chunks...")
                    
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            try:
                                data = json.loads(line[6:])
                                if "audio" in data:
                                    audio_chunk = base64.b64decode(data["audio"])
                                    audio_chunks.append(audio_chunk)
                                    chunk_count += 1
                                    print(f"  Received chunk {chunk_count}: {len(audio_chunk)} bytes", end="\r")
                            except json.JSONDecodeError as e:
                                print(f"\n  Warning: Failed to parse SSE data: {e}")
                                continue
                            except Exception as e:
                                print(f"\n  Warning: Error processing chunk: {e}")
                                continue
                    
                    print()  # New line after progress
                    
                    if audio_chunks:
                        audio_bytes = b''.join(audio_chunks)
                        audio_size = len(audio_bytes)
                        
                        print(f"\n✅ Success!")
                        print(f"Total Chunks: {chunk_count}")
                        print(f"Audio Size: {audio_size:,} bytes ({audio_size / 1024:.2f} KB)")
                        
                        # Save audio to file
                        output_file = self.output_dir / f"cartesia_sse_{target_lang_iso}_{sample_rate}hz.pcm"
                        with open(output_file, "wb") as f:
                            f.write(audio_bytes)
                        print(f"Audio saved to: {output_file}")
                        
                        return {
                            "success": True,
                            "status_code": response.status_code,
                            "audio_size_bytes": audio_size,
                            "chunk_count": chunk_count,
                            "output_file": str(output_file),
                            "error": None
                        }
                    else:
                        error_msg = "No audio chunks received"
                        print(f"\n❌ {error_msg}")
                        return {
                            "success": False,
                            "status_code": response.status_code,
                            "error": error_msg,
                            "audio_size_bytes": 0,
                            "chunk_count": 0,
                            "output_file": None
                        }
        
        except httpx.TimeoutException:
            error_msg = "Request timed out"
            print(f"\n❌ {error_msg}")
            return {
                "success": False,
                "status_code": None,
                "error": error_msg,
                "audio_size_bytes": 0,
                "chunk_count": 0,
                "output_file": None
            }
        except Exception as e:
            error_msg = str(e)
            print(f"\n❌ Exception: {error_msg}")
            return {
                "success": False,
                "status_code": None,
                "error": error_msg,
                "audio_size_bytes": 0,
                "chunk_count": 0,
                "output_file": None
            }
    
    async def run_all_tests(self, test_cases: list):
        """
        Run all test cases.
        
        Args:
            test_cases: List of test case dictionaries with keys:
                - text: Text to convert
                - language: Language ISO code
                - sample_rate: Sample rate (optional, default 24000)
        """
        print(f"\n{'#'*60}")
        print("# Cartesia TTS API Test Suite")
        print(f"{'#'*60}")
        print(f"API Base URL: {self.api_base_url}")
        print(f"API Version: {self.api_version}")
        print(f"Output Directory: {self.output_dir}")
        
        results = {
            "bytes_endpoint": [],
            "sse_endpoint": []
        }
        
        for i, test_case in enumerate(test_cases, 1):
            text = test_case.get("text", "Hello, this is a test.")
            language = test_case.get("language", "en")
            sample_rate = test_case.get("sample_rate", 24000)
            
            print(f"\n\n{'#'*60}")
            print(f"# Test Case {i}/{len(test_cases)}")
            print(f"{'#'*60}")
            
            # Test bytes endpoint
            bytes_result = await self.test_bytes_endpoint(text, language, sample_rate)
            bytes_result["test_case"] = test_case
            results["bytes_endpoint"].append(bytes_result)
            
            # Small delay between requests
            await asyncio.sleep(1)
            
            # Test SSE endpoint
            sse_result = await self.test_sse_endpoint(text, language, sample_rate)
            sse_result["test_case"] = test_case
            results["sse_endpoint"].append(sse_result)
            
            # Delay between test cases
            if i < len(test_cases):
                await asyncio.sleep(2)
        
        # Print summary
        self.print_summary(results)
        
        # Save results to JSON
        results_file = self.output_dir / "test_results.json"
        with open(results_file, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults saved to: {results_file}")
        
        return results
    
    def print_summary(self, results: Dict):
        """Print test summary."""
        print(f"\n\n{'='*60}")
        print("TEST SUMMARY")
        print(f"{'='*60}")
        
        bytes_results = results["bytes_endpoint"]
        sse_results = results["sse_endpoint"]
        
        bytes_success = sum(1 for r in bytes_results if r["success"])
        sse_success = sum(1 for r in sse_results if r["success"])
        
        print(f"\nBytes Endpoint (/tts/bytes):")
        print(f"  Success: {bytes_success}/{len(bytes_results)}")
        print(f"  Failed: {len(bytes_results) - bytes_success}/{len(bytes_results)}")
        
        print(f"\nSSE Endpoint (/tts/sse):")
        print(f"  Success: {sse_success}/{len(sse_results)}")
        print(f"  Failed: {len(sse_results) - sse_success}/{len(sse_results)}")
        
        if bytes_results:
            total_bytes = sum(r.get("audio_size_bytes", 0) for r in bytes_results if r["success"])
            print(f"\nBytes Endpoint Total Audio Size: {total_bytes:,} bytes ({total_bytes / 1024:.2f} KB)")
        
        if sse_results:
            total_bytes = sum(r.get("audio_size_bytes", 0) for r in sse_results if r["success"])
            total_chunks = sum(r.get("chunk_count", 0) for r in sse_results if r["success"])
            print(f"\nSSE Endpoint Total Audio Size: {total_bytes:,} bytes ({total_bytes / 1024:.2f} KB)")
            print(f"SSE Endpoint Total Chunks: {total_chunks}")


async def main():
    """Main test function."""
    # Default test cases
    test_cases = [
        {
            "text": "Hello, this is a test of the Cartesia TTS API.",
            "language": "en",
            "sample_rate": 24000
        },
        {
            "text": "I'll have some egg tofu in the morning and salad in the morning.",
            "language": "en",
            "sample_rate": 24000
        },
        {
            "text": "僕は朝は卵豆腐とあとサラダ",
            "language": "ja",
            "sample_rate": 24000
        },
        {
            "text": "This is a longer test to see how the streaming works with multiple chunks.",
            "language": "en",
            "sample_rate": 8000
        }
    ]
    
    # Allow custom test cases via command line
    if len(sys.argv) > 1:
        try:
            with open(sys.argv[1], "r") as f:
                custom_tests = json.load(f)
                if isinstance(custom_tests, list):
                    test_cases = custom_tests
                else:
                    print("Warning: Custom test file should contain a JSON array. Using defaults.")
        except Exception as e:
            print(f"Error loading custom test file: {e}. Using defaults.")
    
    tester = CartesiaTTSTester()
    await tester.run_all_tests(test_cases)


if __name__ == "__main__":
    asyncio.run(main())

