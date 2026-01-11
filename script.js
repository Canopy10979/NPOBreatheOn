// Page transition logic
document.addEventListener('DOMContentLoaded', () => {
    // Add fade-in class to body on load
    document.body.classList.add('fade-in');

    const navLinks = document.querySelectorAll('nav ul li a');
    const ctaButtons = document.querySelectorAll('.cta-button');

    const allTransitionLinks = [...navLinks, ...ctaButtons];

    allTransitionLinks.forEach(link => {
        link.addEventListener('click', (event) => {
            const targetUrl = link.href;

            // Only apply transition for internal links to different pages
            // and exclude links that are just anchors on the same page or the donate button if it doesn't navigate
            if (targetUrl && targetUrl !== '#' && !link.classList.contains('donate-button') && targetUrl !== window.location.href.split('#')[0]) {
                event.preventDefault();
                document.body.classList.remove('fade-in');
                document.body.classList.add('fade-out');

                setTimeout(() => {
                    window.location.href = targetUrl;
                }, 1000);
            }
        });
    });
});
