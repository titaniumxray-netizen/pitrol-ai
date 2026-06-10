document.addEventListener('DOMContentLoaded', function() {
    const chatContainer = document.getElementById('chatMessages');
    const chatInput = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendChatMessageBtn');
    const clearBtn = document.getElementById('clearChatBtn');
    const providerSelect = document.getElementById('providerSelect');

    function addMessage(text, sender = 'user') {
        const messageDiv = document.createElement('div');
        messageDiv.className = `flex gap-3 ${sender === 'user' ? 'justify-end' : 'ai-message'}`;
        if (sender === 'user') {
            messageDiv.innerHTML = `
                <div class="bg-gradient-to-r from-[#00c3ff]/20 to-[#8b5cf6]/20 rounded-2xl rounded-tr-sm px-4 py-3 max-w-[80%] border border-white/10">
                    <p class="text-sm text-gray-100">${escapeHtml(text)}</p>
                    <span class="text-[10px] text-gray-400 mt-1 block">${getTime()}</span>
                </div>
                <div class="w-8 h-8 rounded-full bg-gray-700 flex-shrink-0 flex items-center justify-center">
                    <i class="fas fa-user text-white text-sm"></i>
                </div>
            `;
        } else {
            messageDiv.innerHTML = `
                <div class="w-8 h-8 rounded-full bg-gradient-to-br from-[#00c3ff] to-[#8b5cf6] flex-shrink-0 flex items-center justify-center">
                    <i class="fas fa-robot text-white text-sm"></i>
                </div>
                <div class="glass-card rounded-2xl rounded-tl-sm px-4 py-3 max-w-[80%]">
                    <p class="text-sm text-gray-200">${escapeHtml(text)}</p>
                    <span class="text-[10px] text-gray-500 mt-1 block">${getTime()}</span>
                </div>
            `;
        }
        chatContainer.appendChild(messageDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    function escapeHtml(str) {
        return str.replace(/[&<>]/g, function(m) {
            if (m === '&') return '&amp;';
            if (m === '<') return '&lt;';
            if (m === '>') return '&gt;';
            return m;
        });
    }

    function getTime() {
        return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    let typingIndicator = null;
    function showTyping() {
        if (typingIndicator) return;
        typingIndicator = document.createElement('div');
        typingIndicator.className = 'flex gap-3 ai-message opacity-70';
        typingIndicator.innerHTML = `
            <div class="w-8 h-8 rounded-full bg-gradient-to-br from-[#00c3ff] to-[#8b5cf6] flex-shrink-0 flex items-center justify-center">
                <i class="fas fa-robot text-white text-sm"></i>
            </div>
            <div class="glass-card rounded-2xl rounded-tl-sm px-4 py-3">
                <div class="flex gap-1 items-center">
                    <span class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay:0ms"></span>
                    <span class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay:150ms"></span>
                    <span class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay:300ms"></span>
                </div>
            </div>
        `;
        chatContainer.appendChild(typingIndicator);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    function hideTyping() {
        if (typingIndicator) {
            typingIndicator.remove();
            typingIndicator = null;
        }
    }

    async function sendMessage() {
        const text = chatInput.value.trim();
        if (!text) return;

        sendBtn.disabled = true;
        addMessage(text, 'user');
        chatInput.value = '';
        chatInput.style.height = 'auto';

        showTyping();

        const provider = providerSelect ? providerSelect.value : 'openrouter';

        try {
            const response = await fetch('/chat/send', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text, provider: provider })
            });
            const data = await response.json();
            hideTyping();
            if (data.error) {
                addMessage(`⚠️ ${data.error}`, 'ai');
            } else {
                addMessage(data.reply, 'ai');
            }
        } catch (err) {
            hideTyping();
            addMessage(`❌ Network error: ${err.message}`, 'ai');
        } finally {
            sendBtn.disabled = false;
            chatInput.focus();
        }
    }

    sendBtn.addEventListener('click', sendMessage);
    chatInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    chatInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 128) + 'px';
    });
    clearBtn.addEventListener('click', async () => {
    const response = await fetch('/chat/clear', { method: 'POST' });
    if (response.ok) {
        chatContainer.innerHTML = ''; // Clear all messages
        // Optionally add a fresh welcome message
        addMessage("Hello! I'm Pitrol AI. Ask me anything – coding, marketing, content, or business plans. How can I help you today?", 'ai');
    } else {
        alert('Failed to clear chat history');
        }
    });
    async function loadChatHistory() {
    try {
        const response = await fetch('/chat/history');
        const history = await response.json();
        if (history.length === 0) {
            // Show default welcome message if no history
            addMessage("Hello! I'm Pitrol AI. Ask me anything – coding, marketing, content, or business plans. How can I help you today?", 'ai');
            return;
        }
        for (const msg of history) {
            addMessage(msg.content, msg.role === 'user' ? 'user' : 'ai');
        }
    } catch (err) {
        console.error('Failed to load history:', err);
        // Fallback to welcome message
        addMessage("Hello! I'm Pitrol AI. Ask me anything – coding, marketing, content, or business plans. How can I help you today?", 'ai');
        }
    }
    loadChatHistory();
});