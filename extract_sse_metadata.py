#!/usr/bin/env python3
"""
Extract metadata from SSE file.
Reads the metadata event from an SSE stream and displays it in a readable format.
"""

import sys
import json
import argparse


def extract_metadata_from_sse(sse_file_path: str):
    """
    Extract metadata event from SSE file.
    
    Args:
        sse_file_path: Path to SSE file
    
    Returns:
        dict: Metadata or None if not found
    """
    with open(sse_file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Look for metadata event
    for i, line in enumerate(lines):
        if line.strip() == "event: metadata":
            # Next line should be data
            if i + 1 < len(lines):
                data_line = lines[i + 1].strip()
                if data_line.startswith("data: "):
                    try:
                        metadata_json = data_line[6:]  # Remove "data: " prefix
                        metadata = json.loads(metadata_json)
                        return metadata
                    except json.JSONDecodeError as e:
                        print(f"Error parsing metadata JSON: {e}", file=sys.stderr)
                        return None
    
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Extract metadata from SSE audio stream"
    )
    parser.add_argument(
        "sse_file",
        help="Path to SSE file"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON"
    )
    
    args = parser.parse_args()
    
    metadata = extract_metadata_from_sse(args.sse_file)
    
    if metadata:
        if args.json:
            print(json.dumps(metadata, indent=2, ensure_ascii=False))
        else:
            print("=" * 60)
            print("Metadata from SSE Stream")
            print("=" * 60)
            print()
            print(f"Transcription: {metadata.get('transcription', 'N/A')}")
            print()
            print(f"Translation: {metadata.get('translation', 'N/A')}")
            print()
            print(f"Source Language: {metadata.get('source_language', 'N/A')}")
            print(f"Target Language: {metadata.get('target_language', 'N/A')}")
            print()
            
            if 'processing_time' in metadata:
                pt = metadata['processing_time']
                print("Processing Times:")
                print(f"  ASR: {pt.get('asr_ms', 0):.2f}ms")
                print(f"  Translation: {pt.get('translation_ms', 0):.2f}ms")
        
        return 0
    else:
        print("No metadata found in SSE file", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

