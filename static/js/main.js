document.addEventListener('DOMContentLoaded', function () {
    const button = document.getElementById('mobile-menu-button');
    const menu = document.getElementById('mobile-menu');

    if (button && menu) {
        button.addEventListener('click', function () {
            const expanded = button.getAttribute('aria-expanded') === 'true';
            button.setAttribute('aria-expanded', String(!expanded));
            menu.classList.toggle('hidden');
            menu.classList.toggle('flex');
        });
    }

    const revealElements = document.querySelectorAll('.scroll-reveal');
    if (revealElements.length > 0 && 'IntersectionObserver' in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    observer.unobserve(entry.target);
                }
            });
        }, {
            threshold: 0.2,
        });

        revealElements.forEach((element) => observer.observe(element));
    }

    // Parallax on scroll for hero
    const hero = document.querySelector('.hero-shell');
    const parallaxLayer = document.createElement('div');
    if (hero) {
        parallaxLayer.className = 'hero-parallax';
        const overlay = document.createElement('div');
        overlay.className = 'hero-overlay';
        hero.prepend(parallaxLayer);
        hero.prepend(overlay);

        window.addEventListener('scroll', function () {
            const rect = hero.getBoundingClientRect();
            const speed = 0.25; // adjust for strength
            const offset = Math.max(0, -rect.top * speed);
            parallaxLayer.style.transform = `translateY(${offset}px)`;
        }, { passive: true });
    }
});
