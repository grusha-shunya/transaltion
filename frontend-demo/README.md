# Audio Translation Frontend

A beautiful React frontend for the Audio Translation Service with dark/light mode support.

## Features

- 🎨 **Dark/Light Mode** - Toggle between pitch black and light themes
- 🌍 **Language Selection** - Choose source and target languages
- 🎤 **Audio Recording** - Record audio directly in the browser
- 📝 **Transcription & Translation** - View transcription and translation text
- 🔊 **Audio Playback** - Play the translated audio output
- ✨ **Modern UI** - Rounded, friendly interface with smooth animations

## Installation

```bash
cd frontend-demo
npm install
```

## Development

```bash
npm run dev
```

The app will be available at `http://localhost:3000`

## Build for Production

```bash
npm run build
```

## Usage

1. Select your **source language** (the language you'll be speaking)
2. Select your **target language** (the language you want to translate to)
3. Click **Start Recording** and speak into your microphone
4. Click **Stop Recording** when finished
5. Wait for processing - the transcription, translation, and audio will appear automatically

## API Configuration

The frontend is configured to connect to the API at `http://localhost:8000`. If your API is running on a different host/port, update the API URL in `src/App.jsx`:

```javascript
const response = await fetch('http://localhost:8000/api/v1/translate-audio', {
  // ...
})
```

## Browser Compatibility

- Modern browsers with MediaRecorder API support
- Chrome, Firefox, Edge, Safari (latest versions)
- Requires microphone permissions

## Technologies

- React 18
- Vite
- Modern CSS with gradients and animations


