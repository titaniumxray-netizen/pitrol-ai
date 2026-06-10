// Navigation & UI only – no chat simulation
document.addEventListener('DOMContentLoaded', function() {
    // --- DESKTOP SIDEBAR ACTIVE STATE ---
    const navLinks = document.querySelectorAll('.nav-link');
    const currentPath = window.location.pathname;

    function setActiveNav() {
        navLinks.forEach(link => {
            link.classList.remove('active');
            const href = link.getAttribute('href');
            if (href && href !== '#' && currentPath === href) {
                link.classList.add('active');
            }
            if ((currentPath === '/' || currentPath === '/homepage') && link.getAttribute('data-nav') === 'dashboard') {
                link.classList.add('active');
            }
        });
    }
    setActiveNav();

    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            if (this.getAttribute('href') === '#') e.preventDefault();
            navLinks.forEach(l => l.classList.remove('active'));
            this.classList.add('active');
        });
    });

    // --- MOBILE BOTTOM NAV ACTIVE STATE ---
    const bottomItems = document.querySelectorAll('.bottom-nav-item');
    bottomItems.forEach(item => {
        item.addEventListener('click', function(e) {
            if (this.getAttribute('href') === '#') e.preventDefault();
            bottomItems.forEach(i => i.classList.remove('active'));
            this.classList.add('active');
        });
    });
    if (currentPath === '/' || currentPath === '/homepage') {
        const homeBtn = document.querySelector('.bottom-nav-item[data-bottom-nav="home"]');
        if (homeBtn) homeBtn.classList.add('active');
    }

    // --- TOOL CARDS (redirect to tools) ---
    const toolCards = document.querySelectorAll('.tool-card');
    toolCards.forEach(card => {
        card.addEventListener('click', () => {
            const toolName = card.getAttribute('data-tool');
            if (toolName === 'Code Generator') {
                window.location.href = "/tools/code-generator";
            } else if (toolName === 'Image Generator') {
                window.location.href = "/tools/image-generator";
            } else {
                alert(`✨ "${toolName}" — coming soon in full version. Stay tuned!`);
            }
        });
    });

    // --- ASK PITROL AI BUTTON (redirects to chat) ---
    const askBtn = document.querySelector('.ask-pitrol-btn');
    if (askBtn) {
        askBtn.addEventListener('click', () => {
            window.location.href = "/chat";
        });
    }

    // --- SIMPLE CHAT ON HOMEPAGE (redirect to full chat) ---
    const pitrolChatInput = document.getElementById('pitrolChatInput');
    const sendChatBtn = document.getElementById('sendChatBtn');
    if (sendChatBtn && pitrolChatInput) {
        function handleQuickChat() {
            const msg = pitrolChatInput.value.trim();
            if (msg) {
                sessionStorage.setItem('quickMessage', msg);
                window.location.href = "/chat";
            } else {
                alert('Type a message first!');
            }
        }
        sendChatBtn.addEventListener('click', handleQuickChat);
        pitrolChatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') handleQuickChat();
        });
    }

    // --- SUGGESTION CHIPS (redirect to chat with prefill) ---
    const chips = document.querySelectorAll('.suggestion-chip');
    chips.forEach(chip => {
        chip.addEventListener('click', () => {
            const suggestionText = chip.innerText;
            sessionStorage.setItem('quickMessage', suggestionText);
            window.location.href = "/chat";
        });
    });
});