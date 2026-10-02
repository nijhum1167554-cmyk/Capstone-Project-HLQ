
document.addEventListener('DOMContentLoaded',()=>{
  const toggle=document.querySelector('.menu-toggle'); const nav=document.querySelector('.nav-list');
  toggle?.addEventListener('click',()=>{const open=nav.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open));});
  document.querySelectorAll('.dropdown > .nav-link,.lang-button').forEach(el=>el.addEventListener('click',e=>{if(innerWidth<=1050){e.preventDefault();el.closest('.dropdown')?.classList.toggle('open');}}));
  document.querySelectorAll('[data-lang]').forEach(btn=>btn.addEventListener('click',()=>{
    const names={en:'English',ar:'العربية',zh:'中文',es:'Español'}; localStorage.setItem('hlqLanguage',btn.dataset.lang); const c=document.querySelector('#current-language'); if(c)c.textContent=names[btn.dataset.lang]; showToast('Language selector prepared for integration. English content remains active in this Sprint 2 prototype.');
  }));
  const saved=localStorage.getItem('hlqLanguage'); if(saved){const names={en:'English',ar:'العربية',zh:'中文',es:'Español'};const c=document.querySelector('#current-language');if(c)c.textContent=names[saved]||'English';}
  document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>{}));
});
function showToast(message){const t=document.querySelector('#toast');if(!t)return;t.textContent=message;t.classList.add('show');clearTimeout(window.__toast);window.__toast=setTimeout(()=>t.classList.remove('show'),4200)}
