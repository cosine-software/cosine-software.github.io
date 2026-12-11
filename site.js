const year = document.getElementById('year');
if (year) year.textContent = new Date().getFullYear();

const contactForm = document.querySelector('.contact-form');
if (contactForm) {
    contactForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const status = contactForm.querySelector('.form-status');
        const button = contactForm.querySelector('button[type="submit"]');
        const body = new URLSearchParams(new FormData(contactForm));
        button.disabled = true;
        status.textContent = 'Sending your message...';
        try {
            const response = await fetch(contactForm.action, {
                method: 'POST',
                headers: { Accept: 'application/json' },
                body,
            });
            const result = await response.json();
            status.textContent = result.message;
            if (response.ok && result.ok) contactForm.reset();
        } catch {
            status.textContent = "We couldn't confirm delivery. Please try again later.";
        } finally {
            button.disabled = false;
        }
    });
}
