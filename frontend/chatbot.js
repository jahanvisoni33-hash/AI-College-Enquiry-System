(() => {
  const messages = document.getElementById('messages');
  const form = document.getElementById('chatForm');
  const input = document.getElementById('chatInput');
  const sendButton = document.getElementById('sendButton');
  const resetButton = document.getElementById('resetChat');

  if (!messages || !form || !input || !sendButton) return;

  // Frontend-only answers. Replace this function with a backend request later.
  const localReply = (question) => {
    const text = question
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[’']/g, '')
      .trim();

    const answers = [
      {
        match: /\b(fee|fees|tuition|cost|scholarship|financial aid|grant)\b|shulk|scholarship|fees kitni|kitna fee/,
        reply: 'Tuition depends on the programme and academic year. For the latest fee schedule or scholarship options, contact the ACNJ admissions office from the Contact section.'
      },
      {
        match: /\b(admission|admissions|apply|application|enrol|enroll|eligibility|eligible|deadline|requirement|documents?)\b|pravesh|dakhila|kaise apply|admission kaise/,
        reply: 'To begin, choose a programme on the Courses page and contact admissions about eligibility, required documents and application dates. The enquiry guide does not submit applications.'
      },
      {
        match: /\b(course|courses|program|programs|programme|programmes|degree|major|study|subject|bca|bba|bsc|ba|bcom)\b|padhai|kya padh|konsa course/,
        reply: 'ACNJ offers undergraduate pathways in Business, Computer Applications, Arts and Sciences. Open Courses in the navigation to explore the programme cards and subjects.'
      },
      {
        match: /\b(tour|building|route|where|location|directions?)\b|campus tour|ghum|dikha.*campus/,
        reply: 'You can explore the Welcome Hall, Learning Commons and Campus Green on the Campus Tour page. Use “Campus tour” in the navigation to take a look around.'
      },
      {
        match: /\b(campus|facility|facilities|library|lab|laboratory|hostel|accommodation|sports|club|life|canteen|transport)\b|suvidha|hostel hai/,
        reply: 'Campus life centres on the Learning Commons, library, science and technology labs, student clubs and green outdoor spaces. Visit the Campus Tour page for a visual overview.'
      },
      {
        match: /\b(faculty|faculties|teacher|teachers|professor|professors|staff|mentor)\b|faculty kaun/,
        reply: 'Meet the ACNJ faculty on the Faculty page. You can open it from the main navigation to browse the faculty profiles.'
      },
      {
        match: /\b(contact|phone|telephone|email|e-mail|address|call|number)\b|sampark|baat kar/,
        reply: 'For admissions enquiries, visit the Contact section on the home page. The sample admissions desk is listed there at +1 (555) 014-0126 and hello@acnj.example.'
      },
      {
        match: /\b(hi|hello|hey|namaste|thanks|thank you|good morning|good evening)\b|namaskar|shukriya/,
        reply: 'Hello! I’m your ACNJ University guide. Ask me about courses, admissions, fees, campus facilities, faculty or contact details.'
      }
    ];

    const match = answers.find((item) => item.match.test(text));
    return match
      ? match.reply
      : 'I can help with ACNJ courses, admissions, fees, campus facilities, faculty and contact details. Try asking about one of those topics, or choose a suggestion on the left.';
  };

  // Keep this response layer small so it can be swapped for fetch('/api/chat') later.
  const getReply = async (question) => {
    await new Promise((resolve) => window.setTimeout(resolve, 520));
    return localReply(question);
  };

  let replyQueue = Promise.resolve();
  let conversationVersion = 0;

  const currentTime = () => new Intl.DateTimeFormat(undefined, {
    hour: 'numeric',
    minute: '2-digit'
  }).format(new Date());

  const scrollToLatest = () => {
    window.requestAnimationFrame(() => {
      messages.scrollTop = messages.scrollHeight;
    });
  };

  const addMessage = (text, sender) => {
    const row = document.createElement('div');
    row.className = `message-row ${sender === 'user' ? 'user-row' : 'bot-row'}`;

    if (sender !== 'user') {
      const icon = document.createElement('div');
      icon.className = 'bot-mini';
      icon.setAttribute('aria-hidden', 'true');
      icon.textContent = '✳';
      row.append(icon);
    }

    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.append(document.createTextNode(text));

    const time = document.createElement('span');
    time.className = 'msg-time';
    time.textContent = currentTime();
    bubble.append(time);
    row.append(bubble);
    messages.append(row);
    scrollToLatest();
    return row;
  };

  const addTypingIndicator = () => {
    const row = document.createElement('div');
    row.className = 'message-row bot-row typing-row';
    row.setAttribute('aria-label', 'ACNJ Guide is preparing a reply');

    const icon = document.createElement('div');
    icon.className = 'bot-mini';
    icon.setAttribute('aria-hidden', 'true');
    icon.textContent = '✳';

    const bubble = document.createElement('div');
    bubble.className = 'bubble typing-bubble';
    bubble.setAttribute('aria-hidden', 'true');
    bubble.innerHTML = '<span></span><span></span><span></span>';

    row.append(icon, bubble);
    messages.append(row);
    scrollToLatest();
    return row;
  };

  const send = (rawText) => {
    const question = (rawText || '').trim();
    if (!question) return;

    addMessage(question, 'user');
    input.value = '';
    sendButton.disabled = true;
    const version = conversationVersion;

    replyQueue = replyQueue.then(async () => {
      if (version !== conversationVersion) return;
      const typing = addTypingIndicator();
      try {
        const reply = await getReply(question);
        if (version !== conversationVersion) return;
        typing.remove();
        addMessage(reply, 'bot');
      } catch (error) {
        if (version !== conversationVersion) return;
        typing.remove();
        addMessage('Sorry, I could not prepare a reply. Please try again.', 'bot');
      } finally {
        if (version === conversationVersion) {
          sendButton.disabled = !input.value.trim();
          input.focus();
        }
      }
    });
  };

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    send(input.value);
  });

  input.addEventListener('input', () => {
    sendButton.disabled = !input.value.trim();
  });

  document.addEventListener('click', (event) => {
    const promptButton = event.target.closest('[data-prompt]');
    if (!promptButton) return;
    send(promptButton.dataset.prompt);
  });

  resetButton?.addEventListener('click', () => {
    conversationVersion += 1;
    replyQueue = Promise.resolve();
    messages.querySelectorAll('.message-row:not(.welcome-row), .typing-row').forEach((row) => row.remove());
    input.value = '';
    sendButton.disabled = true;
    messages.scrollTop = 0;
    input.focus();
  });
})();
