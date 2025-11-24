# Audio Translation Frontend

A beautiful React frontend for the Audio Translation Service with **progressive SSE streaming**, dark/light mode support, and real-time updates.

## Features

- 🎨 **Dark/Light Mode** - Toggle between pitch black and light themes
- 🌍 **Language Selection** - Choose source and target languages from 40+ options
- 🎤 **Audio Recording** - Record audio directly in the browser
- ⚡ **Progressive Updates** - See transcription and translation as soon as they're ready
- 📝 **Real-time Display** - Transcription appears in ~1s, translation in ~1.2s
- 🔊 **Audio Streaming** - Play audio as it's generated or buffer for later
- 👤 **Gender Selection** - Choose male or female TTS voice
- ✨ **Modern UI** - Rounded, friendly interface with smooth animations
- 🎯 **Stage Indicators** - Know exactly what's happening (transcribing, translating, generating audio)

## Progressive SSE Support

The frontend now supports the API's progressive SSE streaming:

1. **Processing Start** - Shows "Uploading audio..."
2. **Transcription Event** - Displays transcription immediately (~1s)
3. **Translation Event** - Displays translation immediately (~1.2s)
4. **Audio Chunks** - Streams or buffers audio as generated
5. **Done Event** - Completes processing

This provides a much better user experience with **5x faster** perceived response time!

## Installation

```bash
cd frontend-demo
npm install
```

## Development

```bash
npm run dev
```

The app will be available at `http://localhost:5173` (Vite default)

## Build for Production

```bash
npm run build
```

## Usage

1. Select your **source language** (the language you'll be speaking)
2. Select your **target language** (the language you want to translate to)
3. Select **speaker gender** for the translated voice
4. Toggle **"Stream Audio"** if you want to hear audio as it's generated
5. Click **Start Recording** and speak into your microphone
6. Click **Stop Recording** when finished
7. Watch as results appear progressively:
   - Transcription appears in ~1 second
   - Translation appears in ~1.2 seconds
   - Audio plays or buffers as it's generated

## Real-time Feedback

The UI now shows the current processing stage:
- 🎤 **Uploading audio...**
- 📝 **Transcribing audio...**
- 🌍 **Translating text...**
- 🔊 **Generating audio...**

## Audio Streaming Modes

### Streaming Mode (Default)
- Audio plays as chunks arrive
- Lower perceived latency
- Requires Web Audio API support

### Buffered Mode
- All audio is buffered before playing
- Better for slower connections
- More reliable playback

Toggle between modes with the **"Stream Audio"** checkbox.

## API Configuration

The frontend connects to the API at `http://localhost:8000`. To change this, update the URL in `src/App.jsx`:

```javascript
const response = await fetch('http://localhost:8000/api/v1/translate-audio', {
  // ...
})
```

## Progressive SSE Events Handled

The frontend listens for these SSE events from the API:

- `processing_start` - Pipeline started
- `transcription` - ASR complete, transcription available
- `translation` - Translation complete, text available
- `(audio chunks)` - TTS audio streaming
- `done` - Processing complete
- `error` - Error occurred

## Browser Compatibility

- Modern browsers with MediaRecorder API and Web Audio API support
- Chrome, Firefox, Edge, Safari (latest versions)
- Requires microphone permissions
- Best experience on desktop/laptop

## Technologies

- React 18
- Vite (fast build tool)
- Modern CSS with gradients and animations
- Web Audio API for streaming playback
- EventSource/Fetch API for SSE streaming

## Troubleshooting

### No audio playback in streaming mode
- Some browsers require user interaction before playing audio
- Try clicking somewhere on the page first
- Or disable streaming mode and use buffered mode

### Transcription/Translation not appearing
- Check browser console for errors
- Ensure API is running on `http://localhost:8000`
- Verify the API supports progressive SSE (latest version)

### Microphone not working
- Check browser permissions (usually a prompt appears)
- Ensure no other application is using the microphone
- Try reloading the page

## Development Notes

The frontend uses the progressive SSE format from the API. Key implementation details:

- SSE events are parsed from the response stream
- Transcription/translation state updates immediately upon event receipt
- Audio chunks are either streamed via Web Audio API or buffered
- Processing stage is tracked and displayed to the user

## Future Enhancements

- [ ] Edit translation before TTS
- [ ] Save/download translated audio
- [ ] History of previous translations
- [ ] Batch file upload
- [ ] Multiple language pair presets
- [ ] Real-time waveform visualization


