"""
Audio Capture Service - Microphone Audio and Speech Recognition
Captures audio from microphone and converts speech to text using Google Speech Recognition
Optimized for fast, low-latency speech recognition with lightweight noise filtering
"""

import logging
import threading
import time
import queue
import tempfile
import wave
import os
from concurrent.futures import ThreadPoolExecutor
from Foundation import NSObject
import objc

logger = logging.getLogger(__name__)


class AudioCaptureService(NSObject):
    """
    Service for capturing microphone audio and performing speech recognition.
    
    OPTIMIZED FOR SPEED:
    - 2-second chunks for faster response
    - Parallel processing while recording
    - Lightweight noise filtering (bandpass only)
    - Thread pool for concurrent API calls
    
    For interview scenarios, use speakers (not headphones) so the mic can
    pick up the interviewer's voice from the meeting.
    """
    
    def init(self):
        self = objc.super(AudioCaptureService, self).init()
        if self is None:
            return None
        
        self.is_listening = False
        self.recognizer = None
        self.transcript_callback = None
        self.question_buffer = ""
        self.question_callback = None
        self.listen_thread = None
        self.last_speech_time = None
        self.sample_rate = 16000
        self.channels = 1
        
        # Audio device selection (None = default)
        self.input_device = None  # Will be set from settings
        
        # Queue for thread-safe communication
        self.audio_queue = queue.Queue()
        
        # Processing thread pool for parallel API calls
        self.executor = ThreadPoolExecutor(max_workers=3)
        
        # Lightweight noise filtering settings
        self.voice_freq_low = 100   # Filter out low rumble
        self.voice_freq_high = 3500  # Focus on speech
        
        # Processing mode: 'fast' or 'quality'
        self.processing_mode = 'fast'
        
        # Conversation accumulator for smart question detection
        self.conversation_buffer = []
        self.last_text_time = None
        self.silence_timeout = 3.0  # seconds of silence before sending accumulated text
        self.last_audio_had_speech = False
        self.consecutive_silence_chunks = 0
        
        return self
    
    def set_input_device(self, device_index):
        """Set the audio input device by index. None for default."""
        self.input_device = device_index
        logger.info(f"Audio input device set to: {device_index}")
    
    @staticmethod
    def get_available_devices():
        """Get list of available audio input devices."""
        try:
            import sounddevice as sd
            devices = sd.query_devices()
            input_devices = []
            for i, d in enumerate(devices):
                if d['max_input_channels'] > 0:
                    input_devices.append((i, d['name']))
            return input_devices
        except Exception as e:
            logger.error(f"Error getting audio devices: {e}")
            return []
    
    def setup_speech_recognition(self):
        """Initialize the speech recognition components"""
        try:
            import speech_recognition as sr
            
            self.recognizer = sr.Recognizer()
            
            # Optimized for fast recognition
            self.recognizer.energy_threshold = 250  # Lower for faster detection
            self.recognizer.dynamic_energy_threshold = False  # Disable for consistency
            self.recognizer.pause_threshold = 0.8  # Shorter pause detection
            
            # Test if sounddevice is available
            try:
                import sounddevice as sd
                devices = sd.query_devices()
                logger.info(f"Found {len(devices)} audio devices")
                
                # Get default input device
                default_input = sd.query_devices(kind='input')
                logger.info(f"Default input device: {default_input['name']}")
                
                return True
            except Exception as e:
                logger.error(f"sounddevice not available: {e}")
                return False
                
        except ImportError as e:
            logger.error(f"SpeechRecognition library not installed: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to setup speech recognition: {e}")
            return False
    
    def _fast_bandpass_filter(self, audio_data):
        """Ultra-fast bandpass filter using simple FFT"""
        import numpy as np
        
        try:
            audio_float = audio_data.astype(np.float32).flatten()
            
            # Fast FFT-based filtering
            fft = np.fft.rfft(audio_float)
            freqs = np.fft.rfftfreq(len(audio_float), 1/self.sample_rate)
            
            # Zero out frequencies outside speech range
            fft[(freqs < self.voice_freq_low) | (freqs > self.voice_freq_high)] = 0
            
            # Inverse FFT
            filtered = np.fft.irfft(fft, len(audio_float))
            
            return filtered.astype(np.int16).reshape(audio_data.shape)
        except:
            return audio_data
    
    def _process_audio_fast(self, audio_data):
        """Fast audio processing - send raw audio to Google for best recognition"""
        import numpy as np
        
        try:
            # Don't filter - send raw audio for best recognition accuracy
            # Just ensure it's in the right format
            if audio_data.ndim > 1:
                audio_data = audio_data.flatten()
            return audio_data.astype(np.int16)
        except:
            return audio_data
    
    def _recognize_async(self, audio_data, chunk_id):
        """Async speech recognition - runs in thread pool"""
        import speech_recognition as sr
        
        try:
            start_time = time.time()
            
            # Convert to AudioData
            audio_bytes = audio_data.tobytes()
            audio = sr.AudioData(audio_bytes, self.sample_rate, 2)
            
            # Call Google Speech API
            transcript = self.recognizer.recognize_google(audio)
            
            elapsed = time.time() - start_time
            logger.info(f"✅ #{chunk_id} recognized in {elapsed:.2f}s: {transcript}")
            
            if self.transcript_callback:
                self.transcript_callback(transcript, True)
            
            self._check_for_question(transcript)
            
        except sr.UnknownValueError:
            logger.info(f"🔇 #{chunk_id} - No speech detected by Google")
        except sr.RequestError as e:
            logger.error(f"❌ API error: {e}")
        except Exception as e:
            logger.error(f"❌ Recognition error: {e}")
    
    def start_listening(self, question_callback):
        """Start listening for speech and detecting questions."""
        if self.is_listening:
            logger.warning("Already listening")
            return False
        
        self.question_callback = question_callback
        self.question_buffer = ""
        
        try:
            if not self.recognizer:
                if not self.setup_speech_recognition():
                    return False
            
            self.is_listening = True
            
            # Start background listening thread
            self.listen_thread = threading.Thread(target=self._listen_loop_fast, daemon=True)
            self.listen_thread.start()
            
            logger.info("Started listening for questions (FAST MODE)")
            return True
                
        except Exception as e:
            logger.error(f"Error starting listening: {e}")
            return False
    
    def _listen_loop_fast(self):
        """OPTIMIZED: Fast listening loop with parallel processing"""
        import sounddevice as sd
        import numpy as np
        
        logger.info("🚀 Listening mode - 3s chunks, processing ALL audio")
        
        # Log the device being used
        if self.input_device is not None:
            try:
                device_info = sd.query_devices(self.input_device)
                logger.info(f"📢 Using audio device: {device_info['name']} (index {self.input_device})")
            except Exception as e:
                logger.info(f"📢 Using audio device index: {self.input_device} (error: {e})")
        else:
            logger.info("📢 Using DEFAULT audio input device (set in Settings for Teams audio)")
        
        # List available devices for debugging
        try:
            devices = sd.query_devices()
            logger.info(f"Available input devices:")
            for i, d in enumerate(devices):
                if d['max_input_channels'] > 0:
                    logger.info(f"  [{i}] {d['name']}")
        except:
            pass
        
        # Shorter chunks for faster response, accumulate in buffer
        duration = 3  # seconds per chunk
        
        chunk_count = 0
        self.consecutive_silence_chunks = 0
        
        while self.is_listening:
            try:
                chunk_count += 1
                
                # Record audio chunk - use selected device
                audio_data = sd.rec(
                    int(duration * self.sample_rate),
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    dtype='int16',
                    device=self.input_device  # Use selected device
                )
                sd.wait()  # Wait for recording to complete
                
                if not self.is_listening:
                    break
                
                # Quick audio level check
                audio_level = np.abs(audio_data).mean() / 32768.0
                
                # Log every chunk for debugging
                logger.info(f"🎤 #{chunk_count} level={audio_level:.6f} - Processing...")
                
                # Process ALL audio regardless of level (let Google decide if there's speech)
                processed = self._process_audio_fast(audio_data)
                
                # Submit to thread pool for async recognition (don't wait)
                self.executor.submit(self._recognize_async, processed, chunk_count)
                
                # Track silence for buffer flushing
                # Consider it "silent" if level is below speech threshold
                if audio_level < 0.005:
                    self.consecutive_silence_chunks += 1
                    logger.info(f"   Silence chunk #{self.consecutive_silence_chunks} (buffer has {len(self.conversation_buffer)} items)")
                    # After 2 silent chunks (6 seconds), flush the buffer if we have content
                    if self.consecutive_silence_chunks >= 2 and self.conversation_buffer:
                        self._flush_conversation_buffer()
                else:
                    self.consecutive_silence_chunks = 0
                    
            except Exception as e:
                if self.is_listening:
                    logger.error(f"❌ Error: {e}")
                time.sleep(0.1)
        
        logger.info("Listening stopped")
    
    def _check_for_question(self, text):
        """Accumulate recognized speech in buffer.
        
        Collects fragments and waits for silence to send complete question.
        """
        if not text or not self.question_callback:
            return
        
        text = text.strip()
        
        # Skip very short texts (likely noise)
        if len(text) < 3:
            return
        
        # Skip common filler words alone
        skip_phrases = ['uh', 'um', 'hmm', 'okay', 'ok', 'yeah', 'yes', 'no', 'right', 'mhm', 'ah', 'oh', 'hai', 'hi', 'hello']
        if text.lower() in skip_phrases:
            return
        
        # Add to conversation buffer
        self.conversation_buffer.append(text)
        self.last_text_time = time.time()
        
        # Log accumulated text
        full_text = ' '.join(self.conversation_buffer)
        logger.info(f"📝 Buffer accumulated: {full_text[:100]}...")
        
        # Reset silence counter since we got speech
        self.consecutive_silence_chunks = 0
        
        # Check if we should send immediately
        full_text_lower = full_text.lower()
        
        # Question indicators (Google often doesn't add '?')
        question_starters = ['what', 'how', 'why', 'when', 'where', 'who', 'which',
                            'can you', 'could you', 'would you', 'will you',
                            'do you', 'does', 'did you', 'is there', 'are there',
                            'tell me', 'explain', 'describe', 'define']
        
        has_question_word = any(full_text_lower.startswith(q) or f' {q}' in full_text_lower 
                                for q in question_starters)
        
        # Send immediately if: has '?' OR has question word and buffer is reasonable size OR buffer is long
        if '?' in full_text:
            logger.info("Question mark detected - sending immediately")
            self._flush_conversation_buffer()
        elif has_question_word and len(full_text) > 30:
            logger.info(f"Question word detected in buffer ({len(full_text)} chars) - sending")
            self._flush_conversation_buffer()
        elif len(full_text) > 150:
            logger.info("Long buffer detected - sending")
            self._flush_conversation_buffer()
    
    def _flush_conversation_buffer(self):
        """Flush the conversation buffer and send to LLM."""
        if not self.conversation_buffer or not self.question_callback:
            return
        
        full_text = ' '.join(self.conversation_buffer)
        
        # Only send if we have meaningful content
        if len(full_text) < 10:
            self.conversation_buffer = []
            return
        
        logger.info(f"🚀 Sending complete question: {full_text[:100]}...")
        self.question_callback(full_text)
        self.conversation_buffer = []
        self.last_text_time = None
    
    def _extract_question(self, text):
        """Extract a complete question from the text.
        
        Returns the question if found, None otherwise.
        """
        import re
        
        # Question indicators
        question_words = [
            'what', 'how', 'why', 'when', 'where', 'who', 'which', 'whose',
            'can you', 'could you', 'would you', 'will you',
            'do you', 'does', 'did', 'is', 'are', 'was', 'were',
            'have you', 'has', 'had',
            'tell me', 'explain', 'describe', 'define',
            'what\'s', 'how\'s', 'who\'s', 'where\'s', 'why\'s'
        ]
        
        text_lower = text.lower()
        
        # Check for explicit question mark
        if '?' in text:
            # Find the question - look backwards from ? to find start
            q_index = text.rfind('?')
            # Find the start of the question (look for question word or sentence start)
            start = 0
            for i in range(q_index - 1, -1, -1):
                if text[i] in '.!\n' or i == 0:
                    start = i + 1 if text[i] in '.!\n' else i
                    break
            question = text[start:q_index + 1].strip()
            if len(question) > 10:  # Minimum meaningful question
                return question
        
        # Check for question word patterns (even without ?)
        for qword in question_words:
            pattern = rf'\b{qword}\b'
            match = re.search(pattern, text_lower)
            if match:
                # Extract from question word to end or next sentence
                start_pos = match.start()
                # Find end of sentence
                remaining = text[start_pos:]
                end_match = re.search(r'[.!?]', remaining)
                if end_match:
                    question = remaining[:end_match.end()].strip()
                else:
                    question = remaining.strip()
                
                # Only return if it's substantial enough
                if len(question) > 15:  # Minimum length for a real question
                    # Make sure it sounds like a question
                    return question
        
        # If buffer is getting long and has substantial content, send it
        if len(text) > 100 and len(self.conversation_buffer) >= 3:
            return text
        
        return None
    
    def _flush_buffer_if_stale(self):
        """Check if buffer should be flushed due to silence."""
        if self.last_text_time and self.conversation_buffer:
            if time.time() - self.last_text_time > self.silence_timeout:
                full_text = ' '.join(self.conversation_buffer)
                if len(full_text) > 20:
                    logger.info(f"📝 Flushing buffer after silence: {full_text[:60]}...")
                    if self.question_callback:
                        self.question_callback(full_text)
                self.conversation_buffer = []
                self.last_text_time = None
    
    def stop_listening(self):
        """Stop listening for speech"""
        if not self.is_listening:
            return
        
        logger.info("Stopping listening...")
        self.is_listening = False
        
        if self.listen_thread and self.listen_thread.is_alive():
            self.listen_thread.join(timeout=2)
        
        # Shutdown thread pool gracefully
        if self.executor:
            self.executor.shutdown(wait=False)
            self.executor = ThreadPoolExecutor(max_workers=3)  # Create new one for next use
        
        logger.info("Stopped listening")
    
    def set_transcript_callback(self, callback):
        """Set callback for real-time transcript updates"""
        self.transcript_callback = callback


class MockAudioCaptureService(NSObject):
    """
    Mock audio capture service for testing without microphone access.
    Allows manual text input to simulate detected questions.
    """
    
    def init(self):
        self = objc.super(MockAudioCaptureService, self).init()
        if self is None:
            return None
        
        self.is_listening = False
        self.question_callback = None
        self.transcript_callback = None
        
        return self
    
    def setup_speech_recognition(self):
        """No setup needed for mock"""
        return True
    
    def start_listening(self, question_callback):
        """Start mock listening"""
        self.question_callback = question_callback
        self.is_listening = True
        logger.info("Mock listening started - use inject_question() or type in the text field")
        return True
    
    def stop_listening(self):
        """Stop mock listening"""
        self.is_listening = False
        logger.info("Mock listening stopped")
    
    def inject_question(self, question_text):
        """Manually inject a question for testing"""
        if self.question_callback and self.is_listening:
            self.question_callback(question_text)
    
    def set_transcript_callback(self, callback):
        """Set callback for real-time transcript updates"""
        self.transcript_callback = callback
