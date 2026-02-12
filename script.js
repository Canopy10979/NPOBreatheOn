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

    const navLinks = document.querySelectorAll('nav ul li a');
    const ctaButtons = document.querySelectorAll('.cta-button');

    const allTransitionLinks = [...navLinks, ...ctaButtons];

    allTransitionLinks.forEach(link => {
        link.addEventListener('click', (event) => {
            const targetUrl = link.href;

            // Only apply transition for internal links to different pages
            if (targetUrl && targetUrl !== '#' && !link.classList.contains('donate-button') && !targetUrl.startsWith('https://gofund') && targetUrl !== window.location.href.split('#')[0]) {
                event.preventDefault();

                // Reset overlay and trigger slide-in animation
                overlay.classList.remove('exit');
                overlay.classList.add('active');

                setTimeout(() => {
                    window.location.href = targetUrl;
                }, 200);
            }
        });
    });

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
});
