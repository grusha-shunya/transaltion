import React, { useState, useRef, useEffect } from 'react'
import './App.css'

// Common languages with their display names
const LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'ja', name: 'Japanese' },
  { code: 'zh', name: 'Chinese' },
  { code: 'es', name: 'Spanish' },
  { code: 'fr', name: 'French' },
  { code: 'de', name: 'German' },
  { code: 'pt', name: 'Portuguese' },
  { code: 'hi', name: 'Hindi' },
  { code: 'ar', name: 'Arabic' },
  { code: 'ru', name: 'Russian' },
  { code: 'ko', name: 'Korean' },
  { code: 'it', name: 'Italian' },
  { code: 'nl', name: 'Dutch' },
  { code: 'pl', name: 'Polish' },
  { code: 'tr', name: 'Turkish' },
  { code: 'vi', name: 'Vietnamese' },
  { code: 'th', name: 'Thai' },
  { code: 'id', name: 'Indonesian' },
  { code: 'he', name: 'Hebrew' },
  { code: 'sv', name: 'Swedish' },
  { code: 'da', name: 'Danish' },
  { code: 'no', name: 'Norwegian' },
  { code: 'fi', name: 'Finnish' },
  { code: 'el', name: 'Greek' },
  { code: 'cs', name: 'Czech' },
  { code: 'hu', name: 'Hungarian' },
  { code: 'ro', name: 'Romanian' },
  { code: 'uk', name: 'Ukrainian' },
  { code: 'bg', name: 'Bulgarian' },
  { code: 'ta', name: 'Tamil' },
  { code: 'te', name: 'Telugu' },
  { code: 'gu', name: 'Gujarati' },
  { code: 'kn', name: 'Kannada' },
  { code: 'ml', name: 'Malayalam' },
  { code: 'mr', name: 'Marathi' },
  { code: 'bn', name: 'Bengali' },
  { code: 'pa', name: 'Punjabi' },
]

function App() {
  const [isDark, setIsDark] = useState(true)
  const [sourceLang, setSourceLang] = useState('ja')
  const [targetLang, setTargetLang] = useState('en')
  const [speakerGender, setSpeakerGender] = useState('female')
  const [isRecording, setIsRecording] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [processingStage, setProcessingStage] = useState('') // NEW: Track current stage
  const [transcription, setTranscription] = useState('')
  const [translation, setTranslation] = useState('')
  const [audioUrl, setAudioUrl] = useState(null)
  const [error, setError] = useState('')
  const [recordingTime, setRecordingTime] = useState(0)
  const [streamAudio, setStreamAudio] = useState(true)
  const [isStreaming, setIsStreaming] = useState(false)

  const mediaRecorderRef = useRef(null)
  const audioChunksRef = useRef([])
  const timerRef = useRef(null)
  const audioRef = useRef(null)
  const audioContextRef = useRef(null)
  const nextPlayTimeRef = useRef(0)

  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current)
      }
      if (audioUrl) {
        URL.revokeObjectURL(audioUrl)
      }
      if (audioContextRef.current) {
        audioContextRef.current.close().catch(console.error)
      }
    }
  }, [audioUrl])

  const startRecording = async () => {
    try {
      setError('')
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mediaRecorder = new MediaRecorder(stream)
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach(track => track.stop())
        await processAudio()
      }

      mediaRecorder.start()
      setIsRecording(true)
      setRecordingTime(0)

      timerRef.current = setInterval(() => {
        setRecordingTime(prev => prev + 1)
      }, 1000)
    } catch (err) {
      setError('Failed to access microphone. Please check permissions.')
      console.error('Error accessing microphone:', err)
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop()
      setIsRecording(false)
      if (timerRef.current) {
        clearInterval(timerRef.current)
      }
    }
  }

  const processAudio = async () => {
    setIsProcessing(true)
    setProcessingStage('uploading')
    setError('')
    setTranscription('')
    setTranslation('')
    setAudioUrl(null)
    setIsStreaming(false)
    
    // Clean up previous audio context
    if (audioContextRef.current) {
      try {
        await audioContextRef.current.close()
      } catch (e) {
        // Ignore errors
      }
      audioContextRef.current = null
    }

    try {
      const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
      const formData = new FormData()
      formData.append('audio', audioBlob, 'recording.webm')
      formData.append('source_lang', sourceLang)
      formData.append('target_lang', targetLang)
      formData.append('speaker_gender', speakerGender)
      formData.append('stream', 'true')

      const response = await fetch('http://localhost:8000/api/v1/translate-audio', {
        method: 'POST',
        headers: {
          'accept': 'text/event-stream',
        },
        body: formData,
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      // Get headers (fallback if metadata event is not present)
      const transcriptionB64 = response.headers.get('X-Transcription')
      const translationB64 = response.headers.get('X-Translation')

      if (transcriptionB64) {
        try {
          const transcriptionText = atob(transcriptionB64)
          setTranscription(transcriptionText)
        } catch (e) {
          console.error('Error decoding transcription:', e)
        }
      }

      if (translationB64) {
        try {
          const translationText = atob(translationB64)
          setTranslation(translationText)
        } catch (e) {
          console.error('Error decoding translation:', e)
        }
      }

      // Initialize audio context for streaming if enabled
      if (streamAudio) {
        try {
          const AudioContext = window.AudioContext || window.webkitAudioContext
          audioContextRef.current = new AudioContext({ sampleRate: 24000 })
          nextPlayTimeRef.current = audioContextRef.current.currentTime
          setIsStreaming(true)
        } catch (e) {
          console.error('Error initializing audio context:', e)
          setStreamAudio(false) // Fallback to buffered mode
        }
      }

      // Process SSE stream for audio and metadata
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      const audioChunks = []
      let currentEvent = null
      let buffer = ''
      let streamDone = false

      while (true) {
        const { done, value } = await reader.read()
        if (done || streamDone) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || '' // Keep incomplete line in buffer

        for (let i = 0; i < lines.length; i++) {
          const line = lines[i]

          // Handle event type
          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim()
            if (currentEvent === 'done') {
              streamDone = true
              break
            }
            continue
          }

          // Handle data
          if (line.startsWith('data: ')) {
            const dataContent = line.slice(6).trim()

            // Handle processing_start event
            if (currentEvent === 'processing_start' && dataContent.startsWith('{')) {
              try {
                const data = JSON.parse(dataContent)
                console.log('Processing started:', data.request_id)
                setProcessingStage('asr')
              } catch (e) {
                console.error('Error parsing processing_start:', e)
              }
              currentEvent = null
              continue
            }

            // Handle transcription event (NEW: immediate display)
            if (currentEvent === 'transcription' && dataContent.startsWith('{')) {
              try {
                const data = JSON.parse(dataContent)
                console.log('Transcription received:', data.transcription)
                setTranscription(data.transcription)
                setProcessingStage('translation')
              } catch (e) {
                console.error('Error parsing transcription:', e)
              }
              currentEvent = null
              continue
            }

            // Handle translation event (NEW: immediate display)
            if (currentEvent === 'translation' && dataContent.startsWith('{')) {
              try {
                const data = JSON.parse(dataContent)
                console.log('Translation received:', data.translation)
                setTranslation(data.translation)
                setProcessingStage('tts')
              } catch (e) {
                console.error('Error parsing translation:', e)
              }
              currentEvent = null
              continue
            }

            // Handle done event
            if (currentEvent === 'done' && dataContent.startsWith('{')) {
              try {
                const data = JSON.parse(dataContent)
                console.log('Processing complete:', data)
              } catch (e) {
                console.error('Error parsing done:', e)
              }
              streamDone = true
              break
            }

            // Handle error event
            if (currentEvent === 'error' && dataContent.startsWith('{')) {
              try {
                const data = JSON.parse(dataContent)
                setError(data.error || 'An error occurred')
                console.error('Server error:', data)
              } catch (e) {
                console.error('Error parsing error event:', e)
              }
              streamDone = true
              break
            }

            // Handle metadata event (backward compatibility)
            if (currentEvent === 'metadata' && dataContent.startsWith('{')) {
              try {
                const metadata = JSON.parse(dataContent)
                if (metadata.transcription && !transcription) {
                  setTranscription(metadata.transcription)
                }
                if (metadata.translation && !translation) {
                  setTranslation(metadata.translation)
                }
              } catch (e) {
                console.error('Error parsing metadata:', e)
              }
              currentEvent = null
              continue
            }

            // Skip empty data
            if (!dataContent) {
              continue
            }

            // Skip JSON that's not handled above
            if (dataContent.startsWith('{')) {
              continue
            }

            // Decode base64 audio chunks
            try {
              const audioBytes = Uint8Array.from(atob(dataContent), c => c.charCodeAt(0))
              
              if (streamAudio && audioContextRef.current) {
                // Stream audio chunk immediately
                playAudioChunk(audioBytes, audioContextRef.current)
              } else {
                // Buffer chunks for later
                audioChunks.push(audioBytes)
              }
            } catch (e) {
              // Skip invalid base64
              continue
            }
          }

          // Reset event after processing data (empty line)
          if (line === '') {
            currentEvent = null
          }
        }
      }

      // If streaming, wait a bit then stop streaming indicator
      if (streamAudio && audioContextRef.current) {
        setIsStreaming(false)
      }

      // If not streaming or streaming failed, create buffered audio
      if (!streamAudio && audioChunks.length > 0) {
        // Combine all audio chunks
        const totalLength = audioChunks.reduce((sum, chunk) => sum + chunk.length, 0)
        const combinedAudio = new Uint8Array(totalLength)
        let offset = 0
        for (const chunk of audioChunks) {
          combinedAudio.set(chunk, offset)
          offset += chunk.length
        }

        // Convert PCM float32 to WAV for browser playback
        const wavBlob = pcmToWav(combinedAudio, 24000, 1)
        const url = URL.createObjectURL(wavBlob)
        setAudioUrl(url)
      }
    } catch (err) {
      setError(err.message || 'Failed to process audio. Please try again.')
      console.error('Error processing audio:', err)
    } finally {
      setIsProcessing(false)
    }
  }

  // Play audio chunk immediately using Web Audio API
  const playAudioChunk = (audioBytes, audioContext) => {
    try {
      // Convert Uint8Array to Float32Array (PCM float32, little-endian)
      // Each float32 is 4 bytes
      const sampleCount = audioBytes.length / 4
      const float32Data = new Float32Array(sampleCount)
      const dataView = new DataView(audioBytes.buffer, audioBytes.byteOffset, audioBytes.length)
      
      for (let i = 0; i < sampleCount; i++) {
        float32Data[i] = dataView.getFloat32(i * 4, true) // true = little-endian
      }
      
      // Create AudioBuffer
      const buffer = audioContext.createBuffer(1, float32Data.length, 24000)
      buffer.copyToChannel(float32Data, 0)
      
      // Create source and connect to destination
      const source = audioContext.createBufferSource()
      source.buffer = buffer
      source.connect(audioContext.destination)
      
      // Schedule playback
      const currentTime = audioContext.currentTime
      if (nextPlayTimeRef.current < currentTime) {
        nextPlayTimeRef.current = currentTime
      }
      
      source.start(nextPlayTimeRef.current)
      nextPlayTimeRef.current += buffer.duration
    } catch (e) {
      console.error('Error playing audio chunk:', e)
    }
  }

  // Convert PCM float32 to WAV (16-bit PCM for better browser compatibility)
  const pcmToWav = (pcmData, sampleRate, channels) => {
    // Convert float32 to int16
    const float32View = new Float32Array(pcmData.buffer, pcmData.byteOffset, pcmData.length / 4)
    const int16Data = new Int16Array(float32View.length)
    
    for (let i = 0; i < float32View.length; i++) {
      // Clamp to [-1, 1] and convert to int16
      const sample = Math.max(-1, Math.min(1, float32View[i]))
      int16Data[i] = sample < 0 ? sample * 0x8000 : sample * 0x7FFF
    }

    const pcm16Length = int16Data.length * 2 // 2 bytes per int16
    const buffer = new ArrayBuffer(44 + pcm16Length)
    const view = new DataView(buffer)

    // WAV header
    const writeString = (offset, string) => {
      for (let i = 0; i < string.length; i++) {
        view.setUint8(offset + i, string.charCodeAt(i))
      }
    }

    writeString(0, 'RIFF')
    view.setUint32(4, 36 + pcm16Length, true)
    writeString(8, 'WAVE')
    writeString(12, 'fmt ')
    view.setUint32(16, 16, true) // fmt chunk size
    view.setUint16(20, 1, true) // audio format (1 = PCM)
    view.setUint16(22, channels, true)
    view.setUint32(24, sampleRate, true)
    view.setUint32(28, sampleRate * channels * 2, true) // byte rate
    view.setUint16(32, channels * 2, true) // block align
    view.setUint16(34, 16, true) // bits per sample
    writeString(36, 'data')
    view.setUint32(40, pcm16Length, true)

    // Copy PCM data (little-endian int16)
    const pcmView = new Int16Array(buffer, 44)
    pcmView.set(int16Data)

    return new Blob([buffer], { type: 'audio/wav' })
  }

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  return (
    <div className={`app ${isDark ? 'dark' : 'light'}`}>
      <div className="container">
        <header className="header">
          <h1 className="title">Audio Translation Service</h1>
          <button
            className="theme-toggle"
            onClick={() => setIsDark(!isDark)}
            aria-label="Toggle theme"
          >
            {isDark ? '☀️' : '🌙'}
          </button>
        </header>

        <div className="content">
          <div className="language-selectors">
            <div className="language-selector">
              <label className="label">Source Language</label>
              <select
                className="select"
                value={sourceLang}
                onChange={(e) => setSourceLang(e.target.value)}
                disabled={isRecording || isProcessing}
              >
                {LANGUAGES.map(lang => (
                  <option key={lang.code} value={lang.code}>
                    {lang.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="swap-button-container">
              <button
                className="swap-button"
                onClick={() => {
                  setSourceLang(targetLang)
                  setTargetLang(sourceLang)
                }}
                disabled={isRecording || isProcessing}
                aria-label="Swap languages"
              >
                ⇄
              </button>
            </div>

            <div className="language-selector">
              <label className="label">Target Language</label>
              <select
                className="select"
                value={targetLang}
                onChange={(e) => setTargetLang(e.target.value)}
                disabled={isRecording || isProcessing}
              >
                {LANGUAGES.map(lang => (
                  <option key={lang.code} value={lang.code}>
                    {lang.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="gender-selector-container">
            <div className="gender-selector">
              <label className="label">Speaker Gender</label>
              <div className="gender-buttons">
                <button
                  className={`gender-button ${speakerGender === 'male' ? 'active' : ''}`}
                  onClick={() => setSpeakerGender('male')}
                  disabled={isRecording || isProcessing}
                >
                  <span className="gender-icon">👨</span>
                  <span>Male</span>
                </button>
                <button
                  className={`gender-button ${speakerGender === 'female' ? 'active' : ''}`}
                  onClick={() => setSpeakerGender('female')}
                  disabled={isRecording || isProcessing}
                >
                  <span className="gender-icon">👩</span>
                  <span>Female</span>
                </button>
              </div>
            </div>
          </div>

          <div className="stream-toggle-container">
            <label className="stream-toggle-label">
              <input
                type="checkbox"
                className="stream-toggle"
                checked={streamAudio}
                onChange={(e) => setStreamAudio(e.target.checked)}
                disabled={isRecording || isProcessing}
              />
              <span className="stream-toggle-text">
                <span className="stream-icon">🔊</span>
                Stream Audio (play as generated)
              </span>
            </label>
          </div>

          <div className="recording-section">
            <div className="record-button-container">
              {!isRecording ? (
                <button
                  className="record-button start"
                  onClick={startRecording}
                  disabled={isProcessing}
                >
                  <span className="record-icon">🎤</span>
                  <span>Start Recording</span>
                </button>
              ) : (
                <button
                  className="record-button stop"
                  onClick={stopRecording}
                >
                  <span className="record-icon">⏹️</span>
                  <span>Stop Recording</span>
                </button>
              )}
            </div>

            {isRecording && (
              <div className="recording-indicator">
                <span className="pulse-dot"></span>
                <span className="recording-text">
                  Recording... {formatTime(recordingTime)}
                </span>
              </div>
            )}

            {isProcessing && (
              <div className="processing-indicator">
                <div className="spinner"></div>
                <span>
                  {processingStage === 'uploading' && 'Uploading audio...'}
                  {processingStage === 'asr' && 'Transcribing audio...'}
                  {processingStage === 'translation' && 'Translating text...'}
                  {processingStage === 'tts' && 'Generating audio...'}
                  {!processingStage && 'Processing...'}
                </span>
              </div>
            )}

            {isStreaming && (
              <div className="streaming-indicator">
                <span className="streaming-wave">🔊</span>
                <span className="streaming-text">Streaming audio...</span>
              </div>
            )}
          </div>

          {error && (
            <div className="error-message">
              <span>⚠️</span>
              <span>{error}</span>
            </div>
          )}

          {(transcription || translation || audioUrl) && (
            <div className="results">
              {transcription && (
                <div className="result-card">
                  <h3 className="result-title">Transcription</h3>
                  <p className="result-text">{transcription}</p>
                </div>
              )}

              {translation && (
                <div className="result-card">
                  <h3 className="result-title">Translation</h3>
                  <p className="result-text">{translation}</p>
                </div>
              )}

              {audioUrl && (
                <div className="result-card">
                  <h3 className="result-title">Translated Audio</h3>
                  <audio
                    ref={audioRef}
                    src={audioUrl}
                    controls
                    className="audio-player"
                  />
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default App

