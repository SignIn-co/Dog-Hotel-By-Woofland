import { wix, track, phone, validation } from './wix.js?v=9223b114d638';
const FORM = '61663ef0-6029-41b6-85e8-4b44650febc2';
const form = document.getElementById('contactForm');
const button = form.querySelector('button[type=submit]'), status = form.querySelector('.fstatus');
const valid = validation(form);
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  status.textContent = '';
  if (!valid()) return;
  const submissions = {};
  for (const [name, value] of new FormData(form)) if (value.trim()) submissions[name] = name === 'phone' ? phone(value) : value.trim();
  button.disabled = true;
  status.textContent = 'Sending…';
  try {
    await wix('/form-submission-service/v4/submissions', { submission: { formId: FORM, submissions } });
    track('Lead', { origin: 'Contact form', name: 'Website contact form' });
    form.reset();
    status.textContent = 'Thank you. We’ve got your message and one of our team will get back to you shortly.';
  } catch (error) {
    console.error(error);
    status.textContent = 'Your message didn’t send. Please try again, email info@woofland.co.nz or call 0800 147 369.';
  }
  button.disabled = false;
});
