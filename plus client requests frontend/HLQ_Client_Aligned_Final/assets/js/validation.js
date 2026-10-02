
const PERSONAL_EMAIL_DOMAINS=['gmail.com','yahoo.com','hotmail.com','outlook.com','icloud.com','live.com'];
function emailDomain(value=''){return value.trim().toLowerCase().split('@')[1]||''}
function isInstitutionalEmail(value){const d=emailDomain(value);return d && !PERSONAL_EMAIL_DOMAINS.includes(d)}
function validateInstitutionalEmail(input){if(!input.value)return true;const ok=isInstitutionalEmail(input.value);input.setCustomValidity(ok?'':'Please use an official institutional email address (not Gmail, Yahoo, Hotmail or another personal email).');return ok}
document.addEventListener('input',e=>{if(e.target.matches('[data-institutional-email]'))validateInstitutionalEmail(e.target)});
document.addEventListener('submit',e=>{if(e.target.matches('.needs-validation')){e.target.querySelectorAll('[data-institutional-email]').forEach(validateInstitutionalEmail);if(!e.target.checkValidity()){e.preventDefault();e.stopPropagation();const first=e.target.querySelector(':invalid');first?.focus();showToast('Please review the highlighted required fields.');}e.target.classList.add('was-validated');}});
