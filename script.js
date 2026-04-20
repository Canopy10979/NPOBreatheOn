// Page transition logic
document.addEventListener('DOMContentLoaded', () => {
    // Create page transition overlay
    const overlay = document.createElement('div');
    overlay.className = 'page-transition-overlay';
    document.body.appendChild(overlay);

    // Remove overlay on page load (slide up and out)
    setTimeout(() => {
        overlay.classList.add('exit');
    }, 50);

    // Add fade-in class to body on load
    document.body.classList.add('fade-in');

    function attachNavTransitions() {
        const navLinks = document.querySelectorAll('nav ul li a');
        const ctaButtons = document.querySelectorAll('.cta-button');
        [...navLinks, ...ctaButtons].forEach(link => {
            if (link.dataset.transitionWired === '1') return;
            link.dataset.transitionWired = '1';
            link.addEventListener('click', (event) => {
                if (document.body.classList.contains('nav-editing')) return;
                const targetUrl = link.href;
                if (targetUrl && targetUrl !== '#' && !link.classList.contains('donate-button') && !targetUrl.startsWith('https://gofund') && targetUrl !== window.location.href.split('#')[0]) {
                    event.preventDefault();
                    overlay.classList.remove('exit');
                    overlay.classList.add('active');
                    setTimeout(() => { window.location.href = targetUrl; }, 200);
                }
            });
        });
    }
    window.attachNavTransitions = attachNavTransitions;
    attachNavTransitions();

    // Scroll-triggered animations for CTA cards
    const ctaCards = document.querySelectorAll('.cta-card');

    if (ctaCards.length > 0) {
        const observerOptions = {
            root: null,
            rootMargin: '0px',
            threshold: 0.2
        };

        const cardObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-in');
                    cardObserver.unobserve(entry.target);
                }
            });
        }, observerOptions);

        ctaCards.forEach(card => {
            cardObserver.observe(card);
        });
    }

    // Hero CTA button - scroll to cards section
    const heroCta = document.querySelector('.hero-cta');
    if (heroCta) {
        heroCta.addEventListener('click', () => {
            const ctaSection = document.getElementById('main-calls-to-action');
            if (ctaSection) {
                ctaSection.scrollIntoView({ behavior: 'smooth' });
            }
        });
    }

    // AI Chat Widget - show when user scrolls near bottom
    const chatBubble = document.getElementById('aiChatBubble');
    const chatPanel = document.getElementById('aiChatPanel');

    if (chatBubble && chatPanel) {
        const chatClose = document.getElementById('aiChatClose');
        const chatMessages = document.getElementById('aiChatMessages');
        const chatInput = document.getElementById('aiChatInput');
        const chatSend = document.getElementById('aiChatSend');
        const chatNavBtns = document.getElementById('aiChatNavBtns');

        // Page mapping for fuzzy matching
        const pages = [
            { keywords: ['home', 'main', 'index', 'start'], url: 'index.html', label: 'Home' },
            { keywords: ['about', 'story', 'mission', 'our story', 'hear our story', 'who'], url: 'about.html', label: 'Our Story' },
            { keywords: ['involved', 'volunteer', 'get involved', 'help', 'join', 'chapter'], url: 'get-involved.html', label: 'Get Involved' },
            { keywords: ['contact', 'reach', 'email', 'message', 'touch'], url: 'contact.html', label: 'Contact' },
            { keywords: ['donate', 'donation', 'support', 'give', 'fund', 'contribute'], url: 'https://gofund.me/f5e22c11f', label: 'Donate' }
        ];

        function addMessage(text, sender) {
            const msg = document.createElement('div');
            msg.className = 'ai-chat-msg ' + sender;
            msg.textContent = text;
            chatMessages.appendChild(msg);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        function matchPage(input) {
            const lower = input.toLowerCase().trim();
            for (const page of pages) {
                for (const kw of page.keywords) {
                    if (lower.includes(kw)) return page;
                }
            }
            return null;
        }

        function navigateTo(page) {
            addMessage('Taking you to ' + page.label + '...', 'bot');
            setTimeout(() => {
                if (page.url.startsWith('http')) {
                    window.open(page.url, '_blank');
                } else {
                    window.location.href = page.url;
                }
            }, 600);
        }

        function handleUserInput(text) {
            if (!text.trim()) return;
            addMessage(text, 'user');
            chatInput.value = '';

            const match = matchPage(text);
            if (match) {
                navigateTo(match);
            } else {
                addMessage("I didn't recognize that page. Try: Home, Our Story, Get Involved, Contact, or Donate.", 'bot');
            }
        }

        // Show bubble and auto-open panel when user scrolls to 50% of the page
        let hasAutoOpened = false;
        window.addEventListener('scroll', () => {
            const scrollPercent = window.scrollY / (document.documentElement.scrollHeight - window.innerHeight);
            if (scrollPercent >= 0.5) {
                chatBubble.classList.add('visible');
                if (!hasAutoOpened) {
                    hasAutoOpened = true;
                    chatPanel.classList.add('open');
                }
            }
        });

        chatBubble.addEventListener('click', () => {
            chatPanel.classList.toggle('open');
        });

        chatClose.addEventListener('click', () => {
            chatPanel.classList.remove('open');
        });

        chatSend.addEventListener('click', () => {
            handleUserInput(chatInput.value);
        });

        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                handleUserInput(chatInput.value);
            }
        });

        // Quick nav buttons
        chatNavBtns.addEventListener('click', (e) => {
            const btn = e.target.closest('.ai-chat-nav-btn');
            if (!btn) return;
            const pageUrl = btn.dataset.page;
            const page = pages.find(p => p.url === pageUrl);
            if (page) {
                addMessage(page.label, 'user');
                navigateTo(page);
            }
        });
    }
});
