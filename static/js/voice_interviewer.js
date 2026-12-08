/**
 * DeviX Conversational AI Voice Interviewer Engine (Version 4.0)
 * 
 * Major Upgrades:
 * 1. Young Female Voice Persona System (Ananya, Priya, Heera, Kavya, Aria).
 * 2. Dedicated End-Call Modal with reliable AJAX & redirect handling.
 * 3. In-call quick voice switching with live audio previews for each girl persona.
 * 4. 100% Pure English conversations (Zero Hindi).
 * 5. Hands-free auto-listening with silence progress detection.
 * 6. Cross-device responsive layout for mobile, tablet, and desktop.
 */

class DeviXInterviewer {
  constructor(config) {
    this.sessionId = config.sessionId;
    this.candidateName = config.candidateName || "Candidate";
    this.csrfToken = config.csrfToken;

    // Young Female Persona Definitions (Indian English Accents)
    this.personas = {
      ananya: {
        name: "Ananya",
        label: "Ananya (Soft Girl)",
        subheading: "Voice: Ananya &middot; Indian Girl (Soft & Sweet)",
        pitch: 1.22,
        rate: 0.92,
        previewText: "Hi! I am Ananya. I will be your interviewer today with a soft, gentle Indian voice. Let's do great together!",
        tags: ['heera', 'neerja', 'swara', 'india', 'en-in', 'hi-in']
      },
      priya: {
        name: "Priya",
        label: "Priya (Energetic Girl)",
        subheading: "Voice: Priya &middot; Modern & Energetic Techie",
        pitch: 1.28,
        rate: 0.98,
        previewText: "Hey there! I am Priya. Ready for an energetic, fast-paced technical interview? Let's get started!",
        tags: ['neerja', 'priya', 'swara', 'india', 'en-in', 'hi-in']
      },
      heera: {
        name: "Heera",
        label: "Heera (Professional)",
        subheading: "Voice: Heera &middot; Confident Young Corporate Lead",
        pitch: 1.15,
        rate: 0.94,
        previewText: "Hello! I am Heera. I bring a polished, articulate Indian female voice to help you ace your interview.",
        tags: ['heera', 'india', 'en-in', 'hi-in']
      },
      kavya: {
        name: "Kavya",
        label: "Kavya (Calm Mentor)",
        subheading: "Voice: Kavya &middot; Soothing & Patient Mentor",
        pitch: 1.10,
        rate: 0.88,
        previewText: "Welcome! I am Kavya. Take a deep breath, stay relaxed, and we will practice together at a comfortable pace.",
        tags: ['heera', 'swara', 'kavya', 'raveena', 'en-in', 'hi-in']
      },
      aria: {
        name: "Aria / Jenny",
        label: "Aria (Global Girl)",
        subheading: "Voice: Aria &middot; International Studio Girl Voice",
        pitch: 1.20,
        rate: 0.95,
        previewText: "Hi! I am Aria. I provide a crystal-clear studio voice for your global career practice.",
        tags: ['heera', 'neerja', 'india', 'en-in', 'jenny', 'aria']
      }
    };

    // Load active persona: check config.preferredVoice, then localStorage, then default to Ananya
    const confVoice = (config.preferredVoice || '').toLowerCase();
    if (this.personas[confVoice]) {
      this.activePersonaKey = confVoice;
      localStorage.setItem('devix_persona', confVoice);
    } else {
      this.activePersonaKey = localStorage.getItem('devix_persona') || 'ananya';
    }
    const personaConfig = this.personas[this.activePersonaKey] || this.personas.ananya;

    this.pitch = personaConfig.pitch;
    this.rate = personaConfig.rate;
    this.preferredVoiceName = config.preferredVoice || localStorage.getItem('devix_active_voice') || "";

    this.currentQuestion = null;
    this.isRecording = false;
    this.isSpeaking = false;
    this.transcriptText = "";
    this.speechSynthesis = window.speechSynthesis;
    this.activeVoice = null;
    this.currentAudio = null;
    this.recognition = null;
    this.silenceTimer = null;
    this.silenceDurationMs = 2800; // 2.8s of silence triggers auto-submit
    this.isSubmitting = false;
    this.interviewStarted = false;
    this.webcamStream = null;
    this.cameraEnabled = true;
    this.timerInterval = null;
    this.secondsElapsed = 0;
    this.visualizerAnimationId = null;

    this.initElements();
    this.initVoiceEngine();
    this.initSpeechRecognition();
    this.bindEvents();
    this.startWebcam();
    this.initVisualizer();
    this.applyPersonaUI(this.activePersonaKey);
  }

  initElements() {
    this.elInterviewerTile = document.getElementById('interviewerTile');
    this.elCandidateTile = document.getElementById('candidateTile');
    this.elInterviewerOrb = document.getElementById('interviewerOrb');
    this.elDevixInterviewerHeading = document.getElementById('devixInterviewerHeading');
    this.elDevixPersonaSubheading = document.getElementById('devixPersonaSubheading');
    this.elActivePersonaBadge = document.getElementById('activePersonaBadge');
    this.elActivePersonaName = document.getElementById('activePersonaName');
    this.elAiVoiceEqualizer = document.getElementById('aiVoiceEqualizer');

    this.elCaptionsSpeaker = document.getElementById('captionsSpeaker');
    this.elCaptionsText = document.getElementById('captionsText');
    this.elSilenceCountdown = document.getElementById('silenceCountdown');
    this.elSilenceFill = document.getElementById('silenceFill');
    this.elInstantSubmitBtn = document.getElementById('instantSubmitBtn');
    this.elKeepSpeakingBtn = document.getElementById('keepSpeakingBtn');
    this.elRepeatQuestionBtn = document.getElementById('repeatQuestionBtn');
    this.elHearQuestionBtn = document.getElementById('hearQuestionBtn');
    this.elJoinModal = document.getElementById('joinRoomModal');
    this.elJoinStartBtn = document.getElementById('joinRoomStartBtn');

    this.elMicDockBtn = document.getElementById('dockMicBtn');
    this.elCamDockBtn = document.getElementById('dockCamBtn');
    this.elCodeDockBtn = document.getElementById('dockCodeBtn');
    this.elVoiceDockBtn = document.getElementById('dockVoiceBtn');
    this.elOpenVoiceModalBtn = document.getElementById('openVoiceModalBtn');
    this.elEndDockBtn = document.getElementById('dockEndBtn');
    this.elTopEndCallBtn = document.getElementById('topEndCallBtn');

    this.elCandidateVideo = document.getElementById('candidateVideo');
    this.elCandidateAvatarFallback = document.getElementById('candidateAvatarFallback');
    this.elCandidateMicIndicator = document.getElementById('candidateMicIndicator');

    this.elCodeDrawer = document.getElementById('codeSandboxDrawer');
    this.elCloseCodeDrawer = document.getElementById('closeCodeDrawerBtn');
    this.elCodeEditor = document.getElementById('drawerCodeEditor');
    this.elNotesEditor = document.getElementById('drawerNotesEditor');
    this.elTabCodeBtn = document.getElementById('tabCodeBtn');
    this.elTabNotesBtn = document.getElementById('tabNotesBtn');
    this.elTabCodeContent = document.getElementById('tabCodeContent');
    this.elTabNotesContent = document.getElementById('tabNotesContent');

    this.elTimerDisplay = document.getElementById('meetingTimer');
    this.elQuestionCounter = document.getElementById('meetingQuestionCounter');
    this.elSectionPill = document.getElementById('meetingSectionPill');
    this.elDevixStatusText = document.getElementById('devixStatusText');

    // Modals
    this.elVoiceModal = document.getElementById('voiceSettingsModal');
    this.elCloseVoiceModalBtn = document.getElementById('closeVoiceModalBtn');
    this.elModalVoiceSelect = document.getElementById('modalVoiceSelect');
    this.elModalPitchSlider = document.getElementById('modalPitchSlider');
    this.elModalRateSlider = document.getElementById('modalRateSlider');
    this.elPitchValDisplay = document.getElementById('pitchValDisplay');
    this.elRateValDisplay = document.getElementById('rateValDisplay');
    this.elModalTestVoiceBtn = document.getElementById('modalTestVoiceBtn');
    this.elModalSaveVoiceBtn = document.getElementById('modalSaveVoiceBtn');

    this.elEndCallModal = document.getElementById('endCallModal');
    this.elCancelEndCallBtn = document.getElementById('cancelEndCallBtn');
    this.elConfirmEndCallBtn = document.getElementById('confirmEndCallBtn');

    this.elToast = document.getElementById('roomToast');
    this.elVisualizerCanvas = document.getElementById('voiceVisualizerCanvas');
  }

  showToast(message, duration = 3000) {
    if (!this.elToast) return;
    this.elToast.innerHTML = message;
    this.elToast.classList.add('show');
    setTimeout(() => {
      this.elToast.classList.remove('show');
    }, duration);
  }

  /* --------------------------------------------------------------------------
     Voice Engine & Multi-Tier Young Female Detection
     -------------------------------------------------------------------------- */
  initVoiceEngine() {
    const scanAndSelectVoice = () => {
      if (!this.speechSynthesis) return;
      const voices = this.speechSynthesis.getVoices();
      if (!voices || voices.length === 0) return;

      const persona = this.personas[this.activePersonaKey] || this.personas.ananya;

      // 1. If explicit voice name matches
      if (this.preferredVoiceName) {
        const found = voices.find(v => v.name === this.preferredVoiceName);
        if (found) {
          this.activeVoice = found;
          this.populateVoiceModal(voices);
          return;
        }
      }

      // 2. Match based on active persona tags
      let match = null;
      for (const tag of persona.tags) {
        match = voices.find(v => {
          const n = v.name.toLowerCase();
          const l = (v.lang || '').toLowerCase();
          return n.includes(tag) || l.includes(tag);
        });
        if (match) break;
      }

      // 3. Fallback to any Indian English or Hindi voice on the system
      if (!match) {
        match = voices.find(v => {
          const n = v.name.toLowerCase();
          const l = (v.lang || '').toLowerCase();
          return (l.includes('en-in') || l.includes('en_in') || l.includes('hi-in') || l.includes('hi_in') ||
                  n.includes('india') || n.includes('indian') || n.includes('heera') || n.includes('neerja') ||
                  n.includes('swara') || n.includes('kalpana') || n.includes('ravi'));
        });
      }

      // 4. Last resort fallback to any English voice
      if (!match) {
        match = voices.find(v => {
          const n = v.name.toLowerCase();
          return (v.lang || '').startsWith('en') && (n.includes('zira') || n.includes('samantha') || n.includes('female'));
        });
      }

      this.activeVoice = match || voices[0];
      this.populateVoiceModal(voices);
    };

    if (this.speechSynthesis) {
      if (this.speechSynthesis.onvoiceschanged !== undefined) {
        this.speechSynthesis.onvoiceschanged = scanAndSelectVoice;
      }
      scanAndSelectVoice();
      setTimeout(scanAndSelectVoice, 250);
      setTimeout(scanAndSelectVoice, 800);
    }
  }

  populateVoiceModal(voices) {
    if (!this.elModalVoiceSelect) return;
    this.elModalVoiceSelect.innerHTML = "";

    const indianGroup = document.createElement('optgroup');
    indianGroup.label = "🌟 Indian Female Voices (DeviX Recommended)";
    const otherGroup = document.createElement('optgroup');
    otherGroup.label = "All Other System & Female Voices";

    voices.forEach(v => {
      const opt = document.createElement('option');
      opt.value = v.name;
      const isIndian = (v.lang.toLowerCase().includes('in') || v.name.toLowerCase().includes('india') || v.name.toLowerCase().includes('heera') || v.name.toLowerCase().includes('neerja') || v.name.toLowerCase().includes('swara') || v.name.toLowerCase().includes('raveena'));
      const isFemale = (v.name.toLowerCase().includes('female') || v.name.toLowerCase().includes('woman') || v.name.toLowerCase().includes('zira') || v.name.toLowerCase().includes('samantha') || v.name.toLowerCase().includes('natural'));

      let label = v.name;
      if (isIndian) {
        label = `✨ ${v.name} (${v.lang})`;
        opt.textContent = label;
        indianGroup.appendChild(opt);
      } else {
        label = `${v.name} (${v.lang})${isFemale ? ' [Female]' : ''}`;
        opt.textContent = label;
        otherGroup.appendChild(opt);
      }

      if (this.activeVoice && v.name === this.activeVoice.name) {
        opt.selected = true;
      }
    });

    if (indianGroup.children.length > 0) this.elModalVoiceSelect.appendChild(indianGroup);
    this.elModalVoiceSelect.appendChild(otherGroup);

    if (this.elModalPitchSlider) this.elModalPitchSlider.value = this.pitch;
    if (this.elModalRateSlider) this.elModalRateSlider.value = this.rate;
    if (this.elPitchValDisplay) this.elPitchValDisplay.textContent = this.pitch.toFixed(2);
    if (this.elRateValDisplay) this.elRateValDisplay.textContent = this.rate.toFixed(2);
  }

  applyPersonaUI(personaKey) {
    const persona = this.personas[personaKey] || this.personas.ananya;
    this.activePersonaKey = personaKey;
    this.pitch = persona.pitch;
    this.rate = persona.rate;

    if (this.elActivePersonaName) {
      this.elActivePersonaName.textContent = persona.label;
    }
    if (this.elDevixPersonaSubheading) {
      this.elDevixPersonaSubheading.innerHTML = persona.subheading;
    }

    // Highlight card in modal
    document.querySelectorAll('.persona-card').forEach(card => {
      if (card.getAttribute('data-persona') === personaKey) {
        card.classList.add('active');
      } else {
        card.classList.remove('active');
      }
    });

    if (this.elModalPitchSlider) this.elModalPitchSlider.value = this.pitch;
    if (this.elModalRateSlider) this.elModalRateSlider.value = this.rate;
    if (this.elPitchValDisplay) this.elPitchValDisplay.textContent = this.pitch.toFixed(2);
    if (this.elRateValDisplay) this.elRateValDisplay.textContent = this.rate.toFixed(2);

    localStorage.setItem('devix_persona', personaKey);
    localStorage.setItem('devix_pitch', this.pitch.toString());
    localStorage.setItem('devix_rate', this.rate.toString());

    // Re-resolve best matching voice for this persona
    this.initVoiceEngine();
  }

  /* --------------------------------------------------------------------------
     Speech Engine: Authentic Indian English Voice Synthesizer
     -------------------------------------------------------------------------- */
  speak(text, onComplete = null) {
    this.stopMicrophone(); // Never listen to own speech

    // Cancel any ongoing audio stream or speech synthesis
    if (this.currentAudio) {
      try {
        this.currentAudio.pause();
      } catch (e) {}
      this.currentAudio = null;
    }
    if (this.speechSynthesis) {
      try {
        this.speechSynthesis.cancel();
      } catch (e) {}
    }

    this.isSpeaking = true;
    this.setSpeakerState('DEVIX', text);

    // Primary: High-Definition Natural Indian Girl Voice Stream (/interview/api/tts/)
    const audioUrl = `/interview/api/tts/?text=${encodeURIComponent(text)}&voice=${encodeURIComponent(this.activePersonaKey || 'ananya')}`;
    const audio = new Audio(audioUrl);
    this.currentAudio = audio;
    audio.playbackRate = this.rate || 1.0;

    let completed = false;
    const finishSpeaking = () => {
      if (completed) return;
      completed = true;
      this.isSpeaking = false;
      this.currentAudio = null;
      this.setSpeakerState('IDLE');
      if (onComplete) onComplete();
    };

    audio.onended = finishSpeaking;

    audio.onerror = (e) => {
      console.warn("Server Indian TTS audio stream unavailable, falling back to browser Indian speech:", e);
      this.speakWithBrowserFallback(text, onComplete);
    };

    const playPromise = audio.play();
    if (playPromise !== undefined) {
      playPromise.catch(err => {
        console.warn("Autoplay audio blocked or error, falling back to browser speech:", err);
        this.speakWithBrowserFallback(text, onComplete);
      });
    }
  }

  speakWithBrowserFallback(text, onComplete = null) {
    if (!this.speechSynthesis) {
      this.isSpeaking = false;
      this.setSpeakerState('IDLE');
      if (onComplete) onComplete();
      return;
    }

    try {
      this.speechSynthesis.cancel();
    } catch (e) {}

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = 'en-IN'; // Explicitly enforce Indian English pronunciation

    if (this.activeVoice) {
      utterance.voice = this.activeVoice;
    }
    utterance.pitch = this.pitch;
    utterance.rate = this.rate;
    utterance.volume = 1.0;

    utterance.onend = () => {
      this.isSpeaking = false;
      this.setSpeakerState('IDLE');
      if (onComplete) onComplete();
    };

    utterance.onerror = (e) => {
      console.warn("Speech synthesis fallback error or interrupt:", e);
      this.isSpeaking = false;
      this.setSpeakerState('IDLE');
      if (onComplete) onComplete();
    };

    this.speechSynthesis.speak(utterance);
  }

  /* --------------------------------------------------------------------------
     Speech Recognition (Candidate Voice Input)
     -------------------------------------------------------------------------- */
  initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      console.warn("Web Speech API recognition not supported in this browser.");
      if (this.elCaptionsText) {
        this.elCaptionsText.innerHTML = "Speech recognition is not natively supported in this browser. Please use Chrome or Edge for full hands-free voice practice.";
      }
      return;
    }

    this.recognition = new SpeechRecognition();
    this.recognition.continuous = true;
    this.recognition.interimResults = true;
    this.recognition.lang = 'en-IN'; // Indian English acoustic model

    this.recognition.onstart = () => {
      this.isRecording = true;
      this.updateMicDockUI(true);
      if (this.elCandidateMicIndicator) {
        this.elCandidateMicIndicator.innerHTML = '<i class="fa-solid fa-microphone" style="color: #10b981;"></i>';
      }
    };

    this.recognition.onresult = (event) => {
      if (this.isSpeaking || this.isSubmitting) return;

      let interim = "";
      let final = "";

      for (let i = event.resultIndex; i < event.results.length; ++i) {
        const transcriptPart = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          final += transcriptPart + " ";
        } else {
          interim += transcriptPart;
        }
      }

      if (final) {
        this.transcriptText += final;
      }

      const currentSpokenWords = (this.transcriptText + " " + interim).trim();

      if (this.elCaptionsText && currentSpokenWords) {
        this.elCaptionsText.innerText = currentSpokenWords;
        this.setSpeakerState('CANDIDATE', currentSpokenWords);
      }

      // Check if candidate verbally asked DeviX to repeat the question
      if (this.isRepeatRequest(currentSpokenWords)) {
        clearTimeout(this.silenceTimer);
        this.hideSilenceCountdown();
        this.stopMicrophone();
        this.transcriptText = "";
        this.repeatCurrentQuestion(true);
        return;
      }

      // Check for silence after candidate has spoken substantive answer (>= 3 words)
      const wordCount = currentSpokenWords.split(/\s+/).filter(Boolean).length;
      if (wordCount >= 3) {
        this.resetSilenceTimer();
      }
    };

    this.recognition.onerror = (event) => {
      if (event.error !== 'no-speech') {
        console.warn("Recognition error:", event.error);
      }
    };

    this.recognition.onend = () => {
      this.isRecording = false;
      this.updateMicDockUI(false);
      // Auto-restart if we are still waiting for candidate response and DeviX is not speaking
      if (!this.isSpeaking && !this.isSubmitting && this.interviewStarted) {
        try {
          this.recognition.start();
        } catch (e) {}
      }
    };
  }

  resetSilenceTimer() {
    clearTimeout(this.silenceTimer);
    this.showSilenceCountdown();

    this.silenceTimer = setTimeout(() => {
      if (!this.isSubmitting && !this.isSpeaking) {
        this.autoSubmitCandidateAnswer();
      }
    }, this.silenceDurationMs);
  }

  showSilenceCountdown() {
    if (!this.elSilenceCountdown || !this.elSilenceFill) return;
    this.elSilenceCountdown.style.display = 'flex';
    this.elSilenceFill.style.transition = 'none';
    this.elSilenceFill.style.width = '0%';
    setTimeout(() => {
      this.elSilenceFill.style.transition = `width ${this.silenceDurationMs}ms linear`;
      this.elSilenceFill.style.width = '100%';
    }, 50);
  }

  hideSilenceCountdown() {
    clearTimeout(this.silenceTimer);
    if (!this.elSilenceCountdown || !this.elSilenceFill) return;
    this.elSilenceCountdown.style.display = 'none';
    this.elSilenceFill.style.width = '0%';
  }

  startMicrophone() {
    if (this.recognition && !this.isRecording) {
      try {
        this.recognition.start();
      } catch (e) {}
    }
  }

  stopMicrophone() {
    clearTimeout(this.silenceTimer);
    this.hideSilenceCountdown();
    if (this.recognition && this.isRecording) {
      try {
        this.recognition.stop();
      } catch (e) {}
    }
  }

  /* --------------------------------------------------------------------------
     Webcam Feed Integration
     -------------------------------------------------------------------------- */
  async startWebcam() {
    try {
      this.webcamStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      if (this.elCandidateVideo) {
        this.elCandidateVideo.srcObject = this.webcamStream;
        this.elCandidateVideo.style.display = 'block';
        if (this.elCandidateAvatarFallback) this.elCandidateAvatarFallback.style.display = 'none';
      }
    } catch (err) {
      console.log("Webcam not accessible, using avatar fallback:", err);
      if (this.elCandidateVideo) this.elCandidateVideo.style.display = 'none';
      if (this.elCandidateAvatarFallback) this.elCandidateAvatarFallback.style.display = 'flex';
    }
  }

  toggleWebcam() {
    if (this.webcamStream) {
      this.cameraEnabled = !this.cameraEnabled;
      this.webcamStream.getVideoTracks().forEach(track => track.enabled = this.cameraEnabled);
      if (this.elCamDockBtn) {
        this.elCamDockBtn.innerHTML = this.cameraEnabled ? '<i class="fa-solid fa-video"></i>' : '<i class="fa-solid fa-video-slash" style="color: #ef4444;"></i>';
      }
      if (this.elCandidateVideo) {
        this.elCandidateVideo.style.opacity = this.cameraEnabled ? '1' : '0';
      }
      if (this.elCandidateAvatarFallback) {
        this.elCandidateAvatarFallback.style.display = this.cameraEnabled ? 'none' : 'flex';
      }
    }
  }

  /* --------------------------------------------------------------------------
     Visualizer Canvas Animation
     -------------------------------------------------------------------------- */
  initVisualizer() {
    if (!this.elVisualizerCanvas) return;
    const ctx = this.elVisualizerCanvas.getContext('2d');
    const width = this.elVisualizerCanvas.width;
    const height = this.elVisualizerCanvas.height;
    const centerX = width / 2;
    const centerY = height / 2;
    const radius = 68;

    let angle = 0;
    const render = () => {
      ctx.clearRect(0, 0, width, height);

      if (this.isSpeaking) {
        // Dynamic pulsating neon frequency wave
        const bars = 36;
        for (let i = 0; i < bars; i++) {
          const rad = (i * 2 * Math.PI) / bars + angle;
          const amplitude = Math.sin(angle * 4 + i) * 12 + 10;
          const x1 = centerX + Math.cos(rad) * radius;
          const y1 = centerY + Math.sin(rad) * radius;
          const x2 = centerX + Math.cos(rad) * (radius + amplitude);
          const y2 = centerY + Math.sin(rad) * (radius + amplitude);

          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.strokeStyle = i % 2 === 0 ? 'rgba(6, 182, 212, 0.8)' : 'rgba(167, 139, 250, 0.8)';
          ctx.lineWidth = 2.5;
          ctx.stroke();
        }
        angle += 0.05;
      }

      this.visualizerAnimationId = requestAnimationFrame(render);
    };

    render();
  }

  /* --------------------------------------------------------------------------
     UI Event Bindings
     -------------------------------------------------------------------------- */
  bindEvents() {
    if (this.elMicDockBtn) {
      this.elMicDockBtn.addEventListener('click', () => {
        if (this.isRecording) {
          this.stopMicrophone();
        } else {
          this.startMicrophone();
        }
      });
    }

    if (this.elCamDockBtn) {
      this.elCamDockBtn.addEventListener('click', () => this.toggleWebcam());
    }

    // Code & Notes Drawer
    const toggleDrawer = () => {
      if (this.elCodeDrawer) this.elCodeDrawer.classList.toggle('open');
    };
    if (this.elCodeDockBtn) this.elCodeDockBtn.addEventListener('click', toggleDrawer);
    if (this.elCloseCodeDrawer) this.elCloseCodeDrawer.addEventListener('click', () => this.elCodeDrawer.classList.remove('open'));

    // Drawer Tabs & Manual Submit Fallback
    if (this.elTabCodeBtn && this.elTabNotesBtn) {
      this.elTabCodeBtn.addEventListener('click', () => {
        this.elTabCodeBtn.classList.add('active');
        this.elTabNotesBtn.classList.remove('active');
        this.elTabCodeContent.classList.add('active');
        this.elTabNotesContent.classList.remove('active');
      });
      this.elTabNotesBtn.addEventListener('click', () => {
        this.elTabNotesBtn.classList.add('active');
        this.elTabCodeBtn.classList.remove('active');
        this.elTabNotesContent.classList.add('active');
        this.elTabCodeContent.classList.remove('active');
      });
    }

    const submitTypedFromDrawer = () => {
      const codeVal = this.elCodeEditor ? this.elCodeEditor.value.trim() : "";
      const noteVal = this.elNotesEditor ? this.elNotesEditor.value.trim() : "";
      if (!codeVal && !noteVal && !this.transcriptText.trim()) {
        this.showToast("Please type your answer or speak into the microphone first.");
        return;
      }
      if (noteVal && !this.transcriptText.includes(noteVal)) {
        this.transcriptText = (this.transcriptText + " " + noteVal).trim();
      }
      if (this.elNotesEditor) this.elNotesEditor.value = "";
      if (this.elCodeDrawer) this.elCodeDrawer.classList.remove('open');
      this.autoSubmitCandidateAnswer();
    };
    const btnSubCode = document.getElementById('submitDrawerCodeBtn');
    const btnSubNotes = document.getElementById('submitDrawerNotesBtn');
    if (btnSubCode) btnSubCode.addEventListener('click', submitTypedFromDrawer);
    if (btnSubNotes) btnSubNotes.addEventListener('click', submitTypedFromDrawer);

    // Silence mini actions
    if (this.elInstantSubmitBtn) {
      this.elInstantSubmitBtn.addEventListener('click', () => {
        this.autoSubmitCandidateAnswer();
      });
    }
    if (this.elKeepSpeakingBtn) {
      this.elKeepSpeakingBtn.addEventListener('click', () => {
        this.hideSilenceCountdown();
        this.startMicrophone();
      });
    }

    // Repeat & Hear Question Controls
    if (this.elRepeatQuestionBtn) {
      this.elRepeatQuestionBtn.addEventListener('click', () => {
        this.repeatCurrentQuestion();
      });
    }

    if (this.elHearQuestionBtn) {
      this.elHearQuestionBtn.addEventListener('click', () => {
        this.hearQuestionAudio();
      });
    }

    // Keyboard shortcut: Press R to repeat question
    window.addEventListener('keydown', (e) => {
      if (e.key === 'r' || e.key === 'R') {
        const activeTag = document.activeElement ? document.activeElement.tagName.toLowerCase() : '';
        if (activeTag !== 'textarea' && activeTag !== 'input' && !this.isSpeaking) {
          this.repeatCurrentQuestion();
        }
      }
    });

    // Voice switching is disabled once the live interview starts (chosen beforehand in Setup/Profile).

    // ------------------------------------------------------------------------
    // End Call / Finish Interview Modal & Button Handlers
    // ------------------------------------------------------------------------
    const openEndCallModal = () => {
      if (this.elEndCallModal) this.elEndCallModal.classList.add('open');
    };
    const closeEndCallModal = () => {
      if (this.elEndCallModal) this.elEndCallModal.classList.remove('open');
    };

    if (this.elEndDockBtn) this.elEndDockBtn.addEventListener('click', openEndCallModal);
    if (this.elTopEndCallBtn) this.elTopEndCallBtn.addEventListener('click', openEndCallModal);
    if (this.elCancelEndCallBtn) this.elCancelEndCallBtn.addEventListener('click', closeEndCallModal);
    if (this.elConfirmEndCallBtn) {
      this.elConfirmEndCallBtn.addEventListener('click', () => {
        closeEndCallModal();
        this.executeEndInterview();
      });
    }

    // Join Live Interview Modal Handlers
    if (this.elJoinStartBtn) {
      this.elJoinStartBtn.addEventListener('click', () => {
        this.unlockAudioAndBegin();
      });
    }

    // Allow user to press Enter to join immediately if modal is active
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !this.interviewStarted && this.elJoinModal && this.elJoinModal.classList.contains('open')) {
        this.unlockAudioAndBegin();
      }
    });

    // Fallback: If join modal is not present, auto-start after 1.5s
    if (!this.elJoinModal) {
      setTimeout(() => {
        this.beginNaturalInterview();
      }, 1500);
    }
  }

  unlockAudioAndBegin() {
    const modal = document.getElementById('joinRoomModal') || this.elJoinModal;
    if (modal) {
      modal.classList.remove('open');
      modal.style.display = 'none';
      try { modal.remove(); } catch (e) {}
    }
    // Pre-warm / unlock HTML5 Audio to bypass Chrome/Edge autoplay restrictions
    try {
      const unlock = new Audio("data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA");
      unlock.play().catch(() => {});
    } catch (e) {}

    if (!this.interviewStarted) {
      this.beginNaturalInterview();
    }
  }

  hearQuestionAudio() {
    if (!this.currentQuestion || !this.currentQuestion.text) {
      this.showToast("No active question to play.");
      return;
    }
    this.stopMicrophone();
    this.speak(this.currentQuestion.text, () => {
      this.transcriptText = "";
      this.startMicrophone();
      this.setSpeakerState('CANDIDATE');
    });
  }

  speakPersonaPreview(personaKey) {
    if (this.currentAudio) {
      try { this.currentAudio.pause(); } catch (e) {}
      this.currentAudio = null;
    }
    if (this.speechSynthesis) {
      try { this.speechSynthesis.cancel(); } catch (e) {}
    }

    const persona = this.personas[personaKey];
    if (!persona) return;

    // Play authentic Indian girl preview audio
    const audioUrl = `/interview/api/tts/?text=${encodeURIComponent(persona.previewText)}`;
    const audio = new Audio(audioUrl);
    this.currentAudio = audio;
    audio.playbackRate = persona.rate || 1.0;

    audio.onerror = () => {
      if (this.speechSynthesis) {
        const utterance = new SpeechSynthesisUtterance(persona.previewText);
        utterance.lang = 'en-IN';
        if (this.activeVoice) utterance.voice = this.activeVoice;
        utterance.pitch = persona.pitch;
        utterance.rate = persona.rate;
        utterance.volume = 1.0;
        this.speechSynthesis.speak(utterance);
      }
    };

    const p = audio.play();
    if (p !== undefined) {
      p.catch(() => audio.onerror());
    }
  }

  speakSampleTest(voice) {
    if (this.currentAudio) {
      try { this.currentAudio.pause(); } catch (e) {}
      this.currentAudio = null;
    }
    if (this.speechSynthesis) {
      try { this.speechSynthesis.cancel(); } catch (e) {}
    }

    const testText = "Hello! I am DeviX, your AI interviewer. How does my Indian accent sound to you?";
    const audioUrl = `/interview/api/tts/?text=${encodeURIComponent(testText)}`;
    const audio = new Audio(audioUrl);
    this.currentAudio = audio;
    audio.playbackRate = this.rate || 1.0;

    audio.onerror = () => {
      if (this.speechSynthesis) {
        const utterance = new SpeechSynthesisUtterance(testText);
        utterance.lang = 'en-IN';
        if (voice) utterance.voice = voice;
        utterance.pitch = this.pitch;
        utterance.rate = this.rate;
        utterance.volume = 1.0;
        this.speechSynthesis.speak(utterance);
      }
    };

    const p = audio.play();
    if (p !== undefined) {
      p.catch(() => audio.onerror());
    }
  }

  /* --------------------------------------------------------------------------
     Execute End Interview & Redirect
     -------------------------------------------------------------------------- */
  async executeEndInterview() {
    this.stopMicrophone();
    if (this.currentAudio) {
      try { this.currentAudio.pause(); } catch (e) {}
      this.currentAudio = null;
    }
    if (this.speechSynthesis) this.speechSynthesis.cancel();

    if (this.elCaptionsText) {
      this.elCaptionsText.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Finalizing your interview and compiling report...';
    }
    this.showToast("Compiling performance analytics and feedback report...", 5000);

    try {
      const res = await fetch(`/interview/api/${this.sessionId}/finish/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.csrfToken
        }
      });
      const data = await res.json();
      if (data && data.report_url) {
        window.location.href = data.report_url;
        return;
      }
    } catch (e) {
      console.warn("AJAX finish error, redirecting directly:", e);
    }

    // Direct URL fallback
    window.location.href = `/interview/${this.sessionId}/finish/`;
  }

  /* --------------------------------------------------------------------------
     Natural Interview Flow (Role, Skill & Resume Tailored Q1-QN)
     -------------------------------------------------------------------------- */
  async beginNaturalInterview() {
    this.interviewStarted = true;
    this.startTimer();

    await this.fetchQuestionMetadata();
    const firstQuestionText = (this.currentQuestion && this.currentQuestion.text)
      ? this.currentQuestion.text
      : "Could you please introduce yourself, including your educational background, key skills, and career goals?";

    const greetingText = `Hello ${this.candidateName}! Welcome to your live interview session. Let's begin with your first question: ${firstQuestionText}`;

    this.speak(greetingText, () => {
      // Auto-listen immediately hands-free
      this.transcriptText = "";
      this.startMicrophone();
      this.setSpeakerState('CANDIDATE');
      if (this.elCaptionsText) {
        this.elCaptionsText.innerText = "Listening to you... Answer when ready.";
      }
    });
  }

  isRepeatRequest(text) {
    if (!text) return false;
    const lower = text.toLowerCase().trim();
    const words = lower.split(/\s+/).filter(Boolean);
    if (words.length > 15) return false; // Monologue answers are not simple repeat requests

    const repeatPatterns = [
      /\b(?:can|could|would)\s+(?:you\s+)?(?:please\s+)?repeat\b/,
      /\bplease\s+repeat\b/,
      /\brepeat\s+(?:the\s+)?(?:question|it|again|please)\b/,
      /\b(?:can|could)\s+you\s+(?:say|speak)\s+(?:that|again)\b/,
      /\bpardon(?:\s+me)?\b/,
      /\bsay\s+(?:that\s+)?again\b/,
      /\bspeak\s+again\b/,
      /\bonce\s+more(?:\s+please)?\b/,
      /\bone\s+more\s+time\b/,
      /\bdid\s*n'?t\s+(?:hear|catch)\b/,
      /\bwhat\s+was\s+the\s+question\b/
    ];
    return repeatPatterns.some(pat => pat.test(lower));
  }

  isDontKnowAnswer(text) {
    if (!text) return false;
    const lower = text.toLowerCase().trim();
    const words = lower.split(/\s+/).filter(Boolean);
    if (words.length > 25) return false; // If candidate answered in depth, not a simple pass

    const dontKnowPatterns = [
      /\b(?:have\s+)?(?:no|zero)\s*idea(?:\s+about\s+this)?\b/,
      /\b(?:don'?t|do\s*not)\s*know(?:\s+about\s+this)?\b/,
      /\bno\s*idea\s*about\s*this\b/,
      /\bsorry\s*(?:i\s*)?(?:don'?t|do\s*not)\s*know(?:\s+about\s+this)?\b/,
      /\bsorry\s*(?:i\s*)?have\s*no\s*idea(?:\s+about\s+this)?\b/,
      /\bsorry\s+don'?t\s+know\b/,
      /\bnot\s*(?:really\s*|quite\s*)?sure\b/,
      /\bnot\s*(?:too\s*)?familiar\b/,
      /\bskip\s*(?:this|question)?\b/,
      /\bpass\s*(?:on\s*)?(?:this|question)?\b/,
      /\bno\s*clue\b/,
      /\bcan(?:'t|\s*not)\s*answer\b/,
      /\bcan(?:'t|\s*not)\s*recall\b/,
      /\bnot\s*aware\b/,
      /\bsorry\b/
    ];
    return dontKnowPatterns.some(pat => pat.test(lower));
  }

  repeatCurrentQuestion(spokenIntent = false) {
    if (!this.currentQuestion || !this.currentQuestion.text) {
      this.showToast("No active question to repeat.");
      return;
    }
    this.stopMicrophone();
    const repeatPhrase = spokenIntent
      ? `Certainly! Not an issue at all. Let me repeat the question for you: ${this.currentQuestion.text}`
      : `Certainly! Let me repeat the question for you: ${this.currentQuestion.text}`;

    this.speak(repeatPhrase, () => {
      this.transcriptText = "";
      this.startMicrophone();
      this.setSpeakerState('CANDIDATE');
      if (this.elCaptionsText) {
        this.elCaptionsText.innerText = "Listening to you... Answer when ready.";
      }
    });
  }

  async autoSubmitCandidateAnswer() {
    if (this.isSubmitting) return;
    this.isSubmitting = true;
    this.stopMicrophone();

    const candidateWords = (this.transcriptText || "").trim();
    const codeWords = this.elCodeEditor ? this.elCodeEditor.value.trim() : "";
    const prevQuestionText = this.currentQuestion ? this.currentQuestion.text : "";
    const isCandidateDontKnow = this.isDontKnowAnswer(candidateWords);

    this.setSpeakerState('DEVIX', "Analyzing your response...");
    if (this.elCaptionsText) {
      this.elCaptionsText.innerText = "Processing your response and evaluating insights...";
    }

    try {
      const response = await fetch(`/interview/api/${this.sessionId}/submit/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.csrfToken
        },
        body: JSON.stringify({
          question_id: this.currentQuestion ? this.currentQuestion.id : 1,
          answer_text: candidateWords,
          code_submission: codeWords,
          duration_seconds: 40
        })
      });

      const resData = await response.json();

      if (resData.success) {
        this.transcriptText = "";
        if (this.elCodeEditor) this.elCodeEditor.value = "";

        if (resData.is_completed) {
          const finalWords = "Outstanding effort today! You have successfully completed all questions in this session. I am now compiling your detailed performance analytics and report. Let's review your results!";
          this.speak(finalWords, () => {
            window.location.href = resData.report_url || `/interview/${this.sessionId}/report/`;
          });
        } else {
          // Use Gemini's contextual acknowledgment if available, otherwise varied natural transitions
          const isDontKnow = isCandidateDontKnow || (resData.evaluation && resData.evaluation.is_dont_know);
          const aiAck = resData.evaluation && resData.evaluation.conversational_ack;
          const ack = aiAck || this.getNaturalAcknowledgment(resData.evaluation.score, prevQuestionText, isDontKnow);

          this.speak(ack, () => {
            this.fetchAndAskNextQuestion();
          });
        }
      }
    } catch (err) {
      console.error("Auto-submission error:", err);
      this.isSubmitting = false;
      this.fetchAndAskNextQuestion();
    }
  }

  async fetchAndAskNextQuestion() {
    try {
      const res = await fetch(`/interview/api/${this.sessionId}/question/`);
      const data = await res.json();

      if (data.completed) {
        window.location.href = data.report_url || `/interview/${this.sessionId}/report/`;
        return;
      }

      this.currentQuestion = data.question;
      this.updateUIMetadata(data.question);
      this.isSubmitting = false;

      // DeviX speaks the next question out loud automatically
      this.speak(data.question.text, () => {
        // Immediately start listening hands-free
        this.transcriptText = "";
        this.startMicrophone();
        this.setSpeakerState('CANDIDATE');
        if (this.elCaptionsText) {
          this.elCaptionsText.innerText = "Listening to you... Answer when ready.";
        }
      });
    } catch (e) {
      console.error("Next question error:", e);
      this.isSubmitting = false;
    }
  }

  /* --------------------------------------------------------------------------
     Natural Transitions (100% Pure English & Zero Hindi)
     -------------------------------------------------------------------------- */
  getNaturalAcknowledgment(score, questionText = "", isDontKnow = false) {
    // If candidate indicates they don't know or have no idea, acknowledge empathetically
    if (isDontKnow) {
      const dontKnowAcks = [
        "Not an issue at all! It is completely fine not to know everything. Let's move on to the next question.",
        "Not an issue at all! That is completely okay. You can review the ideal explanation in your final report. Let's explore our next question.",
        "Not an issue at all! Honesty and self-awareness are highly valued. Let's proceed to the next question."
      ];
      return dontKnowAcks[Math.floor(Math.random() * dontKnowAcks.length)];
    }

    const qLower = (questionText || "").toLowerCase();

    // Check if the previous question was a casual icebreaker / work culture question
    if (qLower.includes("breather") || qLower.includes("butterflies") || qLower.includes("commute") || qLower.includes("superpower") || qLower.includes("ritual")) {
      const casualAcks = [
        "Haha, that is really interesting! It is great to hear your authentic perspective. Now, let's transition smoothly back into our next question.",
        "Haha, I can totally relate to that! That sounds like a very practical and thoughtful approach. Let's move on to the next topic.",
        "Haha, wonderful! Thank you for sharing that so openly with me. Let's explore our next area.",
        "Love that perspective! Keeping a positive mindset makes a huge difference. Let's proceed to the next question."
      ];
      return casualAcks[Math.floor(Math.random() * casualAcks.length)];
    }

    // Varied, natural human acknowledgments without repetitive "thank you"
    const naturalTransitions = [
      "Alright, noted. Let's move on to the next question.",
      "Hmm, that makes a lot of sense. Good explanation.",
      "Understood, good point. Here is our next question.",
      "Clear response. Let's explore this next area.",
      "Fair point. Moving forward to our next question.",
      "Got it. Let's look at this next concept.",
      "Solid reasoning. Here is the next question for you.",
      "That is a well-rounded response. Let's proceed."
    ];

    return naturalTransitions[Math.floor(Math.random() * naturalTransitions.length)];
  }

  updateMicDockUI(recording) {
    if (!this.elMicDockBtn) return;
    if (recording) {
      this.elMicDockBtn.classList.add('active-mic');
      this.elMicDockBtn.innerHTML = '<i class="fa-solid fa-microphone-lines"></i>';
    } else {
      this.elMicDockBtn.classList.remove('active-mic');
      this.elMicDockBtn.innerHTML = '<i class="fa-solid fa-microphone-slash" style="color: #ef4444;"></i>';
    }
  }

  setSpeakerState(speaker, text = "") {
    if (speaker === 'DEVIX') {
      if (this.elInterviewerTile) {
        this.elInterviewerTile.classList.add('active-speaker');
        this.elInterviewerTile.classList.remove('listening-speaker');
      }
      if (this.elCandidateTile) {
        this.elCandidateTile.classList.remove('active-speaker', 'listening-speaker');
      }
      if (this.elInterviewerOrb) {
        this.elInterviewerOrb.classList.add('speaking');
      }
      if (this.elAiVoiceEqualizer) {
        this.elAiVoiceEqualizer.classList.add('speaking');
      }
      if (this.elCaptionsSpeaker) {
        this.elCaptionsSpeaker.innerText = "DeviX (AI Interviewer)";
        this.elCaptionsSpeaker.style.color = "#06b6d4";
      }
      if (this.elDevixStatusText) {
        this.elDevixStatusText.innerHTML = '<i class="fa-solid fa-volume-high" style="color: #a78bfa;"></i> Speaking...';
      }
      if (text && this.elCaptionsText) {
        this.elCaptionsText.innerText = text;
      }
    } else if (speaker === 'CANDIDATE') {
      if (this.elCandidateTile) {
        this.elCandidateTile.classList.add('active-speaker');
      }
      if (this.elInterviewerTile) {
        this.elInterviewerTile.classList.remove('active-speaker');
        this.elInterviewerTile.classList.add('listening-speaker');
      }
      if (this.elInterviewerOrb) {
        this.elInterviewerOrb.classList.remove('speaking');
      }
      if (this.elAiVoiceEqualizer) {
        this.elAiVoiceEqualizer.classList.remove('speaking');
      }
      if (this.elCaptionsSpeaker) {
        this.elCaptionsSpeaker.innerText = `${this.candidateName} (Candidate)`;
        this.elCaptionsSpeaker.style.color = "#10b981";
      }
      if (this.elDevixStatusText) {
        this.elDevixStatusText.innerHTML = '<i class="fa-solid fa-ear-listen" style="color: #10b981;"></i> Listening to you...';
      }
    } else {
      if (this.elInterviewerOrb) {
        this.elInterviewerOrb.classList.remove('speaking');
      }
      if (this.elAiVoiceEqualizer) {
        this.elAiVoiceEqualizer.classList.remove('speaking');
      }
      if (this.elDevixStatusText) {
        this.elDevixStatusText.innerHTML = '<i class="fa-solid fa-circle-check" style="color: #94a3b8;"></i> Ready';
      }
    }
  }

  async fetchQuestionMetadata() {
    try {
      const res = await fetch(`/interview/api/${this.sessionId}/question/`);
      const data = await res.json();
      if (data.question) {
        this.currentQuestion = data.question;
        this.updateUIMetadata(data.question);
      }
    } catch (e) {}
  }

  updateUIMetadata(question) {
    if (this.elQuestionCounter) {
      this.elQuestionCounter.innerText = `Q${question.order} of ${question.total_questions || '8'}`;
    }
    if (this.elSectionPill) {
      this.elSectionPill.innerText = question.section_name || "Technical Evaluation";
    }
    const qType = question.type || question.question_type || '';
    if (qType === 'coding' || qType === 'sql') {
      if (this.elCodeDrawer) this.elCodeDrawer.classList.add('open');
      if (this.elCodeEditor && question.starter_code) {
        this.elCodeEditor.value = question.starter_code;
      }
    }
  }

  startTimer() {
    this.secondsElapsed = 0;
    clearInterval(this.timerInterval);
    this.timerInterval = setInterval(() => {
      this.secondsElapsed++;
      const mins = Math.floor(this.secondsElapsed / 60);
      const secs = this.secondsElapsed % 60;
      if (this.elTimerDisplay) {
        this.elTimerDisplay.innerText = `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
      }
    }, 1000);
  }
}
