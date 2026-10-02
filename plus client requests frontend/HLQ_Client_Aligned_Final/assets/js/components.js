
(function(){
  const here=location.pathname.replace(/\\/g,'/');
  const inPages=here.includes('/pages/');
  const prefix=inPages?'../':'';
  const current=(here.split('/').pop()||'index.html').toLowerCase();
  const active=(names)=>names.includes(current)?' active':'';
  const session=JSON.parse(localStorage.getItem('hlqSession')||'null');
  let accountHtml='';
  if(session){
    const target=session.role==='admin'?'admin-dashboard.html':'dashboard.html';
    accountHtml=`<li class="nav-spacer"></li><li><a class="account-chip" href="${prefix}pages/${target}"><span class="account-dot">${(session.firstName||session.name||'U')[0].toUpperCase()}</span>${session.role==='admin'?'Admin':'My account'}</a></li>`;
  } else {
    accountHtml='<li class="nav-spacer"></li>';
  }
  const header=`<a class="skip-link" href="#main">Skip to main content</a>
  <header class="site-header">
    <div class="utility"><div class="container"><div><a href="https://www.latrobe.edu.au/" target="_blank" rel="noopener">La Trobe University</a> &nbsp; <span>Health Literacy Questionnaire Licensing</span></div><a href="${prefix}pages/contact.html">Help & contact</a></div></div>
    <nav class="container main-nav" aria-label="Primary navigation">
      <a class="brand" href="${inPages ? '../' : '/'}"><img src="${prefix}assets/images/latrobe-logo-full.png" alt="La Trobe University"><span class="brand-copy"><strong>Health Literacy</strong><span>Questionnaire Licensing</span></span></a>
      <button class="menu-toggle" type="button" aria-expanded="false">Menu</button>
      <ul class="nav-list">
        <li><a class="nav-link${active(['index.html'])}" href="${inPages ? '../' : '/'}">Home</a></li>
        <li><a class="nav-link${active(['about.html'])}" href="${prefix}pages/about.html">About</a></li>
        <li><a class="nav-link${active(['questionnaires.html'])}" href="${prefix}pages/questionnaires.html">Questionnaires</a></li>
        <li><a class="nav-link nav-apply${active(['apply.html','login.html','register.html','application.html','review.html'])}" href="${prefix}pages/apply.html">Apply for licence</a></li>
        ${accountHtml}
      </ul>
    </nav>
  </header>`;
  const footer=`<footer class="site-footer"><div class="container footer-grid">
    <section><img class="footer-logo" src="${prefix}assets/images/latrobe-logo-footer.png" alt="La Trobe University"><p>Health Literacy Questionnaire Licensing System — student capstone prototype.</p><p><strong>Created by: 404 Team Not Found</strong></p></section>
    <section><h2>Applicants</h2><a href="${prefix}pages/apply.html">Apply for a licence</a><a href="${prefix}pages/questionnaires.html">Questionnaires</a><a href="${prefix}pages/contact.html">Help & contact</a></section>
    <section><h2>Information</h2><a href="${prefix}pages/about.html">About the system</a><a href="${prefix}pages/questionnaires.html">Questionnaire information</a></section>
    <section><h2>Prototype status</h2><p>Frontend demonstration. Final legal content, questionnaire catalogue, live email delivery, licence generation and production hosting require integration and stakeholder approval.</p></section>
  </div><div class="container footer-bottom"><span>© 2026 404 Team Not Found</span><span>La Trobe University capstone student prototype</span></div></footer><div id="toast" class="toast" role="status" aria-live="polite"></div>`;
  document.getElementById('site-header').innerHTML=header;
  document.getElementById('site-footer').innerHTML=footer;
})();
