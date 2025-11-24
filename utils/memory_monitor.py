#!/usr/bin/env python3
"""
Memory monitoring utilities for the Audio Translation Pipeline.
"""

import gc
import psutil
import os
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


def get_memory_usage() -> float:
    """
    Get current memory usage in MB.
    
    Returns:
        Memory usage in megabytes
    """
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024


def get_memory_info() -> Dict[str, float]:
    """
    Get detailed memory information.
    
    Returns:
        Dictionary with memory metrics in MB
    """
    process = psutil.Process(os.getpid())
    memory_info = process.memory_info()
    
    return {
        "rss_mb": memory_info.rss / 1024 / 1024,  # Resident Set Size
        "vms_mb": memory_info.vms / 1024 / 1024,  # Virtual Memory Size
        "percent": process.memory_percent(),
        "available_mb": psutil.virtual_memory().available / 1024 / 1024
    }


def log_memory_usage(step: str, request_id: Optional[str] = None):
    """
    Log memory usage at a specific pipeline step.
    
    Args:
        step: Pipeline step name
        request_id: Optional request ID for correlation
    """
    memory_info = get_memory_info()
    gc_stats = gc.get_stats()
    
    logger.info("memory_usage", extra={
        "request_id": request_id,
        "step": step,
        "memory_mb": memory_info["rss_mb"],
        "memory_percent": memory_info["percent"],
        "available_mb": memory_info["available_mb"],
        "gc_collections": gc.get_count(),
        "gc_collected": gc_stats[0].get("collected", 0) if gc_stats else 0
    })


def force_garbage_collection(log: bool = True, request_id: Optional[str] = None):
    """
    Force garbage collection and optionally log results.
    
    Args:
        log: Whether to log the collection results
        request_id: Optional request ID for correlation
    
    Returns:
        Number of objects collected
    """
    before_mb = get_memory_usage()
    collected = gc.collect()
    after_mb = get_memory_usage()
    freed_mb = before_mb - after_mb
    
    if log:
        logger.info("garbage_collection", extra={
            "request_id": request_id,
            "objects_collected": collected,
            "memory_before_mb": before_mb,
            "memory_after_mb": after_mb,
            "memory_freed_mb": freed_mb
        })
    
    return collected


def check_memory_threshold(threshold_mb: float = 1024) -> bool:
    """
    Check if memory usage exceeds threshold.
    
    Args:
        threshold_mb: Memory threshold in MB (default: 1GB)
    
    Returns:
        True if memory usage exceeds threshold
    """
    current_mb = get_memory_usage()
    exceeded = current_mb > threshold_mb
    
    if exceeded:
        logger.warning("memory_threshold_exceeded", extra={
            "current_mb": current_mb,
            "threshold_mb": threshold_mb,
            "exceeded_by_mb": current_mb - threshold_mb
        })
    
    return exceeded


class MemoryContextManager:
    """
    Context manager for monitoring memory usage of a code block.
    
    Usage:
        with MemoryContextManager("my_operation", request_id):
            # Your code here
            pass
    """
    
    def __init__(self, operation_name: str, request_id: Optional[str] = None,
                 gc_after: bool = True, log: bool = True):
        """
        Initialize memory context manager.
        
        Args:
            operation_name: Name of the operation being monitored
            request_id: Optional request ID for correlation
            gc_after: Whether to run garbage collection after the operation
            log: Whether to log memory usage
        """
        self.operation_name = operation_name
        self.request_id = request_id
        self.gc_after = gc_after
        self.log = log
        self.start_memory_mb = 0
        self.end_memory_mb = 0
    
    def __enter__(self):
        """Enter the context and record initial memory."""
        self.start_memory_mb = get_memory_usage()
        if self.log:
            logger.debug("memory_context_enter", extra={
                "request_id": self.request_id,
                "operation": self.operation_name,
                "memory_mb": self.start_memory_mb
            })
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit the context, record final memory, and optionally run GC."""
        self.end_memory_mb = get_memory_usage()
        memory_used_mb = self.end_memory_mb - self.start_memory_mb
        
        if self.gc_after:
            collected = gc.collect()
            memory_after_gc = get_memory_usage()
            memory_freed_mb = self.end_memory_mb - memory_after_gc
        else:
            collected = 0
            memory_after_gc = self.end_memory_mb
            memory_freed_mb = 0
        
        if self.log:
            logger.info("memory_context_exit", extra={
                "request_id": self.request_id,
                "operation": self.operation_name,
                "memory_start_mb": self.start_memory_mb,
                "memory_end_mb": self.end_memory_mb,
                "memory_used_mb": memory_used_mb,
                "memory_after_gc_mb": memory_after_gc,
                "memory_freed_mb": memory_freed_mb,
                "gc_objects_collected": collected,
                "exception": exc_type.__name__ if exc_type else None
            })


# Memory thresholds for different operations (in MB)
MEMORY_THRESHOLDS = {
    "audio_load": 100,      # 100MB for audio loading
    "asr": 500,            # 500MB for ASR
    "translation": 300,     # 300MB for translation
    "tts": 200,            # 200MB for TTS
    "total_request": 1500   # 1.5GB for entire request
}


def monitor_pipeline_memory(step: str, request_id: str, threshold_override: Optional[float] = None):
    """
    Monitor memory usage for a specific pipeline step.
    
    Args:
        step: Pipeline step name
        request_id: Request ID
        threshold_override: Optional threshold override in MB
    """
    memory_mb = get_memory_usage()
    threshold = threshold_override or MEMORY_THRESHOLDS.get(step, 1024)
    
    if memory_mb > threshold:
        logger.warning("pipeline_memory_high", extra={
            "request_id": request_id,
            "step": step,
            "memory_mb": memory_mb,
            "threshold_mb": threshold,
            "exceeded_by_mb": memory_mb - threshold
        })
        
        # Force GC if memory is high
        force_garbage_collection(log=True, request_id=request_id)


def get_memory_summary() -> Dict[str, any]:
    """
    Get comprehensive memory summary.
    
    Returns:
        Dictionary with detailed memory statistics
    """
    vm = psutil.virtual_memory()
    process = psutil.Process(os.getpid())
    
    return {
        "process": {
            "rss_mb": process.memory_info().rss / 1024 / 1024,
            "vms_mb": process.memory_info().vms / 1024 / 1024,
            "percent": process.memory_percent(),
            "num_threads": process.num_threads()
        },
        "system": {
            "total_mb": vm.total / 1024 / 1024,
            "available_mb": vm.available / 1024 / 1024,
            "percent": vm.percent,
            "used_mb": vm.used / 1024 / 1024,
            "free_mb": vm.free / 1024 / 1024
        },
        "gc": {
            "collections": gc.get_count(),
            "stats": gc.get_stats() if hasattr(gc, 'get_stats') else None
        }
    }
