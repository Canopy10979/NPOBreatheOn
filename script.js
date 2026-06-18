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

    // Hero CTA button - reveal impact section and scroll to it
    const heroCta = document.querySelector('.hero-cta');
    if (heroCta) {
        heroCta.addEventListener('click', () => {
            const impactSection = document.getElementById('impact-section');
            if (impactSection) {
                impactSection.hidden = false;
                // Wait a frame so the now-visible section can be scrolled into view
                requestAnimationFrame(() => {
                    impactSection.scrollIntoView({ behavior: 'smooth' });
                });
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
        const chatSuggestions = document.getElementById('aiChatSuggestions');

        const intents = [
            {
                id: 'nav-home', label: 'Home', kind: 'nav', url: 'index.html',
                keywords: ['home', 'main page', 'homepage', 'index', 'start page', 'landing'],
                response: 'Heading to the homepage where you can see our mission overview and quick links.'
            },
            {
                id: 'nav-story', label: 'Our Story', kind: 'nav', url: 'about.html',
                keywords: ['about', 'story', 'mission', 'our story', 'hear our story', 'who are you', 'who you are', 'rishi', 'founder'],
                response: "Opening Our Story — that's where Rishi shares his personal journey through six childhood sleep studies and what inspired Breathe-On."
            },
            {
                id: 'nav-involved', label: 'Get Involved', kind: 'nav', url: 'get-involved.html',
                keywords: ['involved', 'get involved', 'join', 'help out', 'participate', 'sign up', 'volunteer page'],
                response: 'Taking you to Get Involved — volunteer roles, chapter info, and ways to advocate are all there.'
            },
            {
                id: 'nav-contact', label: 'Contact', kind: 'nav', url: 'contact.html',
                keywords: ['contact', 'reach', 'email', 'message', 'touch', 'get in touch', 'contact page'],
                response: "Opening Contact — you'll find the form and our email there."
            },
            {
                id: 'nav-donate', label: 'Donate', kind: 'nav', url: 'https://gofund.me/f5e22c11f', external: true,
                keywords: ['donate', 'donation', 'give money', 'contribute', 'fund', 'gofundme'],
                response: 'Opening our GoFundMe in a new tab. Every contribution helps us reach more rural patients.'
            },

            {
                id: 'osa-basics', label: 'About OSA', kind: 'info',
                keywords: ['what is sleep apnea', 'sleep apnea', 'osa', 'obstructive', 'apnea', 'what is osa', 'explain apnea', 'breathing stops'],
                response: "Obstructive sleep apnea (OSA) is a disorder where the airway repeatedly collapses during sleep, briefly cutting off breathing — sometimes dozens of times an hour. The brain reacts by jolting the body awake just enough to resume airflow, which fragments sleep and starves tissues of oxygen. Left untreated, it raises the risk of high blood pressure, heart disease, stroke, type 2 diabetes, and daytime accidents from drowsiness. It affects an estimated 25 million adults in the U.S. alone, and many never get diagnosed.",
                followUps: ['osa-symptoms', 'sleep-study', 'cpap-basics']
            },
            {
                id: 'osa-symptoms', label: 'Symptoms', kind: 'info',
                keywords: ['symptoms', 'signs', 'how do i know', 'snoring', 'tired', 'fatigue', 'gasping', 'choking'],
                response: "Common signs of OSA include loud chronic snoring, witnessed pauses in breathing, gasping or choking awakenings, morning headaches, dry mouth, and excessive daytime sleepiness even after a full night in bed. Mood changes, brain fog, and difficulty focusing are frequent in adults; in children, OSA can show up as bedwetting, hyperactivity, or behavioral issues mistaken for ADHD. If several of these sound familiar, talk to a primary care doctor about a sleep evaluation.",
                followUps: ['sleep-study', 'rural-focus']
            },
            {
                id: 'sleep-study', label: 'Sleep studies', kind: 'info',
                keywords: ['sleep study', 'polysomnography', 'study', 'wired up', 'sensors', 'overnight', 'lab'],
                response: "A polysomnography (sleep study) is the standard diagnostic test for OSA. You spend the night in a clinic with sensors taped to your scalp, chest, legs, and face, plus a nasal cannula and pulse oximeter. The setup measures brain waves, breathing effort, oxygen levels, heart rate, and limb movement. It works — but it's also uncomfortable, especially for kids, and clinic capacity is scarce in rural areas. Home sleep tests now exist as a lighter-weight alternative for many adults. Reform is one of our core advocacy areas.",
                followUps: ['cpap-basics', 'rural-focus', 'nav-story']
            },
            {
                id: 'cpap-basics', label: 'CPAP', kind: 'info',
                keywords: ['cpap', 'machine', 'mask', 'pressure', 'how cpap', 'apap', 'bipap', 'treatment'],
                response: "CPAP (Continuous Positive Airway Pressure) is the most common OSA treatment. A small bedside machine pushes a steady stream of air through tubing into a mask worn over the nose (or nose and mouth), splinting the airway open so it can't collapse during sleep. When tolerated, it dramatically reduces apnea events, restores deep sleep, and lowers cardiovascular risk. The biggest hurdle is comfort — mask fit, dryness, and noise — which is why ongoing redesign and patient support matter so much.",
                followUps: ['osa-basics', 'rural-focus', 'nav-involved']
            },
            {
                id: 'rural-focus', label: 'Rural patients', kind: 'info',
                keywords: ['rural', 'why rural', 'access', 'remote', 'underserved', 'distance', 'small town'],
                response: "Rural patients face a triple barrier: fewer sleep specialists, longer drives to accredited sleep labs, and weaker insurance coverage for at-home alternatives. Many people in small communities suspect they have OSA but never pursue diagnosis because the closest study is hours away. Breathe-On focuses on bridging that gap through awareness campaigns, education for local primary care providers, and advocacy for telehealth and home-test reimbursement.",
                followUps: ['nav-involved', 'why-donate']
            },
            {
                id: 'stigma', label: 'Stigma', kind: 'info',
                keywords: ['stigma', 'embarrassed', 'shame', 'snoring jokes', 'judgment'],
                response: "Sleep apnea still gets dismissed as 'just snoring' or treated as a punchline, which keeps people from seeking help. CPAP masks carry their own stigma — many users feel self-conscious wearing them around partners or roommates. We work to normalize OSA as the serious medical condition it is, and to celebrate the patients who advocate openly for themselves and their families.",
                followUps: ['osa-basics', 'nav-story']
            },

            {
                id: 'how-volunteer', label: 'Volunteer', kind: 'info',
                keywords: ['volunteer', 'help out', 'how can i help', 'how to help', 'do something'],
                response: "There are several ways to plug in: join a chapter, share patient resources in your community, help us translate materials, or contribute to social-media awareness campaigns. Students can earn service hours, and healthcare professionals can mentor on outreach materials. The Get Involved page has the current openings.",
                followUps: ['nav-involved', 'start-chapter', 'why-donate']
            },
            {
                id: 'why-donate', label: 'Donations', kind: 'info',
                keywords: ['why donate', 'where money goes', 'donation use', 'how donations', 'use funds', 'support'],
                response: "Donations fund three things: (1) educational materials for rural clinics and patients, (2) sponsoring home sleep tests for families who can't afford them, and (3) covering operating costs so 100% of volunteer time can go toward outreach. We're a young nonprofit, so even small recurring contributions move the needle.",
                followUps: ['nav-donate', 'how-volunteer']
            },
            {
                id: 'start-chapter', label: 'Start a chapter', kind: 'info',
                keywords: ['start chapter', 'new chapter', 'open chapter', 'launch chapter', 'my school', 'my town'],
                response: "Chapters are how Breathe-On reaches new regions. To start one, you'll need a small founding team (3–5 people works well), a sponsor or advisor if you're a student, and a willingness to host one local event per quarter. Reach out via the Contact page and we'll send a starter kit with branding, talking points, and outreach templates.",
                followUps: ['nav-contact', 'nav-involved']
            },

            {
                id: 'thanks', label: 'Thanks', kind: 'meta',
                keywords: ['thanks', 'thank you', 'ty', 'thx', 'appreciate'],
                response: "You're welcome! Anything else I can help with — sleep apnea, CPAP, getting involved?"
            },
            {
                id: 'hello', label: 'Hello', kind: 'meta',
                keywords: ['hi', 'hello', 'hey', 'yo', 'greetings'],
                response: "Hi! Ask me about sleep apnea, CPAP therapy, sleep studies, our mission, or pick a topic chip below."
            }
        ];

        function intentById(id) { return intents.find(i => i.id === id); }

        function addMessage(text, sender) {
            const msg = document.createElement('div');
            msg.className = 'ai-chat-msg ' + sender;
            msg.textContent = text;
            chatMessages.appendChild(msg);
            chatMessages.scrollTop = chatMessages.scrollHeight;
            return msg;
        }

        function addFollowUps(ids) {
            if (!ids || !ids.length) return;
            const wrap = document.createElement('div');
            wrap.className = 'ai-chat-followups';
            ids.forEach(id => {
                const intent = intentById(id);
                if (!intent) return;
                const btn = document.createElement('button');
                btn.className = 'ai-chat-chip' + (intent.kind === 'nav' ? ' nav-chip' : '');
                btn.textContent = intent.label;
                btn.dataset.intent = id;
                btn.addEventListener('click', () => triggerIntent(intent));
                wrap.appendChild(btn);
            });
            chatMessages.appendChild(wrap);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        function showTyping() {
            const t = document.createElement('div');
            t.className = 'ai-chat-msg bot ai-chat-typing';
            t.innerHTML = '<span></span><span></span><span></span>';
            chatMessages.appendChild(t);
            chatMessages.scrollTop = chatMessages.scrollHeight;
            return t;
        }

        function matchIntent(input) {
            const lower = input.toLowerCase().trim();
            if (!lower) return null;
            let best = null;
            let bestScore = 0;
            intents.forEach(intent => {
                intent.keywords.forEach(kw => {
                    if (lower.includes(kw)) {
                        const score = kw.length;
                        if (score > bestScore) { bestScore = score; best = intent; }
                    }
                });
            });
            return best;
        }

        function triggerIntent(intent) {
            addMessage(intent.label, 'user');
            const typing = showTyping();
            setTimeout(() => {
                typing.remove();
                addMessage(intent.response, 'bot');
                if (intent.followUps) addFollowUps(intent.followUps);
                if (intent.kind === 'nav') {
                    setTimeout(() => {
                        if (intent.external) window.open(intent.url, '_blank', 'noopener');
                        else window.location.href = intent.url;
                    }, 700);
                }
            }, 350);
        }

        function handleUserInput(text) {
            const trimmed = text.trim();
            if (!trimmed) return;
            addMessage(trimmed, 'user');
            chatInput.value = '';
            const typing = showTyping();
            setTimeout(() => {
                typing.remove();
                const match = matchIntent(trimmed);
                if (match) {
                    addMessage(match.response, 'bot');
                    if (match.followUps) addFollowUps(match.followUps);
                    if (match.kind === 'nav') {
                        setTimeout(() => {
                            if (match.external) window.open(match.url, '_blank', 'noopener');
                            else window.location.href = match.url;
                        }, 700);
                    }
                } else {
                    addMessage("I didn't quite catch that. I can explain sleep apnea, CPAP, sleep studies, or our mission — try one of these:", 'bot');
                    addFollowUps(['osa-basics', 'cpap-basics', 'sleep-study', 'how-volunteer', 'nav-story']);
                }
            }, 400);
        }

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

        chatBubble.addEventListener('click', () => chatPanel.classList.toggle('open'));
        chatClose.addEventListener('click', () => chatPanel.classList.remove('open'));
        chatSend.addEventListener('click', () => handleUserInput(chatInput.value));
        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') handleUserInput(chatInput.value);
        });

        if (chatSuggestions) {
            chatSuggestions.addEventListener('click', (e) => {
                const btn = e.target.closest('.ai-chat-chip');
                if (!btn) return;
                const intent = intentById(btn.dataset.intent);
                if (intent) triggerIntent(intent);
            });
        }
    }
});
