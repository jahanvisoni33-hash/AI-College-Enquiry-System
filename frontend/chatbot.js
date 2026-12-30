(() => {
  const messages = document.getElementById('messages');
  const form = document.getElementById('chatForm');
  const input = document.getElementById('chatInput');
  const sendButton = document.getElementById('sendButton');
  const voiceButton = document.getElementById('voiceButton');
  const quickToggle = document.getElementById('quickToggle');
  const composeMenu = document.getElementById('composeMenu');
  const resetButton = document.getElementById('resetChat');
  if (!messages || !form || !input || !sendButton) return;

  const sessionId = (() => {
    try {
      const key = 'acnj-chat-session';
      let id = sessionStorage.getItem(key);
      if (!id) {
        id = window.crypto?.randomUUID?.() || `session-${Date.now()}-${Math.random().toString(36).slice(2)}`;
        sessionStorage.setItem(key, id);
      }
      return id;
    } catch {
      return `session-${Date.now()}`;
    }
  })();
  let conversationVersion = 0;

  const scrollToLatest = () => requestAnimationFrame(() => { messages.scrollTop = messages.scrollHeight; });
  const addMessage = (text, sender, { typing = false } = {}) => {
    document.body.classList.add('chat-started');
    const row = document.createElement('div');
    row.className = `message-row ${sender === 'user' ? 'user-row' : 'bot-row'}${typing ? ' typing-row' : ''}`;
    if (sender !== 'user') {
      const icon = document.createElement('div');
      icon.className = 'bot-mini';
      icon.setAttribute('aria-hidden', 'true');
      icon.textContent = '✳';
      row.append(icon);
    }
    const bubble = document.createElement('div');
    bubble.className = `bubble${typing ? ' typing-bubble' : ''}`;
    bubble.style.whiteSpace = 'pre-line';
    if (typing) {
      row.setAttribute('aria-label', 'ACNJ Guide is preparing a reply');
      bubble.setAttribute('aria-hidden', 'true');
      bubble.innerHTML = '<span></span><span></span><span></span>';
    } else {
      bubble.append(document.createTextNode(text));
      const time = document.createElement('span');
      time.className = 'msg-time';
      time.textContent = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' }).format(new Date());
      bubble.append(time);
    }
    row.append(bubble);
    messages.append(row);
    scrollToLatest();
    return row;
  };

  const setComposer = () => { sendButton.disabled = !input.value.trim(); };
  const send = async (rawText) => {
    const question = String(rawText || '').trim();
    if (!question || sendButton.dataset.busy === 'true') return;
    const version = conversationVersion;
    composeMenu && (composeMenu.hidden = true);
    quickToggle?.setAttribute('aria-expanded', 'false');
    addMessage(question, 'user');
    input.value = '';
    sendButton.dataset.busy = 'true';
    sendButton.disabled = true;
    const typing = addMessage('', 'bot', { typing: true });
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
  question,
  session_id: sessionId,
  language: document.getElementById('chatLanguage')?.value || 'eng_Latn'
})
      });
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.error || 'The server could not answer right now.');
      if (version !== conversationVersion) return;
      typing.remove();
      addMessage(result.data.answer, 'bot');
    } catch (error) {
      if (version !== conversationVersion) return;
      typing.remove();
      const message = error instanceof TypeError
        ? 'Could not reach the ACNJ server. Make sure Flask is running, then try again.'
        : (error.message || 'The answer could not be loaded. Please try again.');
      addMessage(message, 'bot');
    } finally {
      if (version === conversationVersion) {
        sendButton.dataset.busy = 'false';
        setComposer();
        input.focus();
      }
    }
  };

  form.addEventListener('submit', (event) => { event.preventDefault(); send(input.value); });
  input.addEventListener('input', setComposer);
  quickToggle?.addEventListener('click', () => {
    if (!composeMenu) return;
    composeMenu.hidden = !composeMenu.hidden;
    const expanded = !composeMenu.hidden;
    quickToggle.setAttribute('aria-expanded', String(expanded));
    quickToggle.setAttribute('aria-label', expanded ? 'Hide suggested questions' : 'Show suggested questions');
  });
  document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-prompt]');
    if (button) send(button.dataset.prompt);
  });
  resetButton?.addEventListener('click', () => {
    conversationVersion += 1;
    recognition?.abort();
    stopVoice();
    messages.querySelectorAll('.message-row:not(.welcome-row), .typing-row').forEach((row) => row.remove());
    input.value = '';
    sendButton.dataset.busy = 'false';
    setComposer();
    document.body.classList.remove('chat-started');
    if (composeMenu) composeMenu.hidden = true;
    quickToggle?.setAttribute('aria-expanded', 'false');
    messages.scrollTop = 0;
    input.focus();
  });

  let recognition = null;
  const stopVoice = () => {
    voiceButton?.classList.remove('is-listening');
    voiceButton?.setAttribute('aria-pressed', 'false');
    voiceButton?.setAttribute('aria-label', 'Start voice input');
    voiceButton?.setAttribute('title', 'Speak your question');
    recognition = null;
  };
  voiceButton?.addEventListener('click', () => {
    if (recognition) { recognition.stop(); return; }
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) { addMessage('Voice input is not available in this browser. You can type your question here.', 'bot'); return; }
    recognition = new SpeechRecognition();
    recognition.lang = navigator.language?.toLowerCase().startsWith('hi') ? 'hi-IN' : 'en-IN';
    recognition.interimResults = true;
    recognition.continuous = false;
    voiceButton.classList.add('is-listening');
    voiceButton.setAttribute('aria-pressed', 'true');
    voiceButton.setAttribute('aria-label', 'Stop voice input');
    voiceButton.setAttribute('title', 'Listening; click to stop');
    recognition.onresult = (event) => {
      input.value = Array.from(event.results).map((item) => item[0].transcript).join(' ').trim();
      setComposer();
    };
    recognition.onerror = (event) => {
      if (event.error !== 'no-speech' && event.error !== 'aborted') addMessage('Voice input could not start. Check microphone permission or type your question.', 'bot');
      stopVoice();
    };
    recognition.onend = stopVoice;
    try { recognition.start(); } catch { stopVoice(); addMessage('Voice input could not start. Please type your question instead.', 'bot'); }
  });
  setComposer();
})();
