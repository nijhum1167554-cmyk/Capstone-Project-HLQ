function showToast(message){
  const t=document.querySelector('#toast'); if(!t)return;
  t.textContent=message;t.classList.add('show');clearTimeout(window.__toast);
  window.__toast=setTimeout(()=>t.classList.remove('show'),3600);
}
function getSession(){try{return JSON.parse(localStorage.getItem('hlqSession')||'null')}catch{return null}}
function saveDraft(form){
  const data={};
  new FormData(form).forEach((v,k)=>{if(data[k])data[k]=[].concat(data[k],v);else data[k]=v});
  localStorage.setItem('hlqApplicationDraft',JSON.stringify(data));
  localStorage.setItem('hlqDraftSavedAt',new Date().toISOString());
}
function loadDraft(form){
  let d={};try{d=JSON.parse(localStorage.getItem('hlqApplicationDraft')||'{}')}catch{}
  for(const [k,v] of Object.entries(d)){
    const els=form.querySelectorAll(`[name="${CSS.escape(k)}"]`);
    els.forEach(el=>{
      if(el.type==='checkbox'||el.type==='radio'){
        const vals=Array.isArray(v)?v:[v];el.checked=vals.includes(el.value);
      }else if(els.length===1) el.value=Array.isArray(v)?v[0]:v;
    });
  }
}
document.addEventListener('DOMContentLoaded',()=>{
  const requestedQuestionnaire=new URLSearchParams(location.search).get('questionnaire');

  if(requestedQuestionnaire){
    localStorage.setItem(
      'hlqRequestedQuestionnaire',
      requestedQuestionnaire
    );
  }

  const body=document.body;
  const currentSession=getSession();

  if(
    body.classList.contains('page-admin') &&
    (!currentSession || currentSession.role !== 'admin')
  ){
    location.href='login.html';
    return;
  }

  if(
    body.classList.contains('page-dashboard') &&
    (!currentSession || currentSession.role !== 'applicant')
  ){
    location.href='login.html';
    return;
  }

  if(
    body.classList.contains('page-officer-dashboard') &&
    (!currentSession || currentSession.role !== 'authorised_officer')
  ){
    location.href='login.html';
    return;
  }


  // Send authorised officers to their own dashboard
if(
  currentSession &&
  currentSession.role === 'authorised_officer'
){
  const accountLink = document.querySelector('.account-chip');

  if(accountLink){
    accountLink.href = location.pathname.includes('/pages/')
      ? 'officer-dashboard.html'
      : 'pages/officer-dashboard.html';
  }
}

  const toggle=document.querySelector('.menu-toggle'),
        nav=document.querySelector('.nav-list');

  toggle?.addEventListener(
    'click',
    ()=>{
      const open=nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded',String(open));
    }
  );
  document.querySelectorAll('[data-logout]').forEach(btn =>
  btn.addEventListener('click',()=>{
    localStorage.removeItem('hlqSession');
    localStorage.removeItem('hlqProfile');
    localStorage.removeItem('hlqAccessToken');

    showToast('Signed out.');

    setTimeout(()=>{
      location.href='../';
    },400);
  })
);

  const register = document.querySelector('#register-form');

register?.addEventListener('submit', async e => {
  e.preventDefault();

  if (!register.checkValidity()) {
    register.reportValidity();
    return;
  }

  const fd = new FormData(register);

  const email = String(fd.get('email') || '').trim();
  const password = String(fd.get('password') || '');

  try {
    const response = await fetch('/api/register', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        email: email,
        password: password
      })
    });

    const result = await response.json();

    if (!response.ok) {
      showToast(result.message || 'Registration failed.');
      return;
    }

    const profile = {
      role: 'applicant',
      firstName: fd.get('firstName'),
      lastName: fd.get('lastName'),
      email: email,
      organisation: fd.get('organisation'),
      country: fd.get('country')
    };

    localStorage.setItem('hlqProfile', JSON.stringify(profile));
    localStorage.setItem('hlqSession', JSON.stringify(profile));

    showToast('Account created. Continue to your licence application.');

    setTimeout(() => {
      location.href = 'application.html';
    }, 500);

  } catch (error) {
    console.error('Registration error:', error);
    showToast('Unable to connect to the server.');
  }
});

  const login = document.querySelector('#login-form');

login?.addEventListener('submit', async e => {
  e.preventDefault();

  if (!login.checkValidity()) {
    login.reportValidity();
    return;
  }

  const fd = new FormData(login);

const selectedRole = String(fd.get('role') || 'applicant');
const email = String(fd.get('email') || '').trim();
const password = String(fd.get('password') || '');
  try {
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        email: email,
        password: password
      })
    });

    const result = await response.json();

    if (!response.ok) {
      showToast(result.message || 'Login failed.');
      return;
    }

    /*
     * The backend decides the user's real role.
     * Do NOT use the role selected in the HTML form
     * to decide whether somebody is an admin.
     */
    const user = result.user;

    const frontendRole =
  user.Role === 'Admin'
  ? 'admin'
  : user.Role === 'AuthorisedOfficer'
    ? 'authorised_officer'
    : 'applicant';

    if (
  (selectedRole === 'applicant' && user.Role !== 'User') ||
  (
    selectedRole === 'admin' &&
    user.Role !== 'Admin' &&
    user.Role !== 'AuthorisedOfficer'
  )
) {
  showToast(
    selectedRole === 'applicant'
      ? 'Incorrect role selected. Please select Administrator.'
      : 'Incorrect role selected. Please select Applicant / User.'
  );
  return;
}
    const previous = JSON.parse(
      localStorage.getItem('hlqProfile') || 'null'
    );

    const profile = {
      role: frontendRole,
      userID: user.UserID,
      email: user.Email,
      firstName: previous?.firstName || '',
      lastName: previous?.lastName || '',
      organisation: previous?.organisation || '',
      country: previous?.country || ''
    };

    /*
 * JWT is stored securely by Flask in an HttpOnly cookie.
 */

    localStorage.setItem(
      'hlqSession',
      JSON.stringify(profile)
    );

    localStorage.setItem(
      'hlqProfile',
      JSON.stringify(profile)
    );

    showToast(
      frontendRole === 'admin'
        ? 'Login successful. Opening admin dashboard.'
        : 'Login successful. Opening your application.'
    );

     setTimeout(() => {

    const returnTo =
      sessionStorage.getItem('hlqReturnTo');

    if (returnTo) {

      sessionStorage.removeItem('hlqReturnTo');

      if (returnTo.startsWith('/pages/')) {
        location.href = returnTo;
        return;
      }

      if (
        returnTo.startsWith('licence-agreement.html')
      ) {
        location.href = returnTo;
        return;
      }
    }

    if (frontendRole === 'admin') {

      location.href = 'admin-dashboard.html';

    } else if (frontendRole === 'authorised_officer') {

      location.href = 'officer-dashboard.html';

    } else {

      location.href = 'dashboard.html';
    }

  });

} catch (error) {
  console.error('Login error:', error);
  showToast('Unable to connect to the server.');
}
});

  const app=document.querySelector('#licence-application-form');
  if(app){
    const session=getSession();
    if(!session||session.role!=='applicant'){location.href='apply.html';return}
    loadDraft(app);
    const prefill={applicantEmail:session.email,applicantName:[session.firstName,session.lastName].filter(Boolean).join(' '),organisation:session.organisation,countryOfOrganisation:session.country};
    Object.entries(prefill).forEach(([name,val])=>{const el=app.elements[name];if(el&&val&&!el.value)el.value=val});
    const questionnaire=new URLSearchParams(location.search).get('questionnaire')||localStorage.getItem('hlqRequestedQuestionnaire');
    if(questionnaire){const q=app.querySelector(`[name="questionnaires"][value="${questionnaire}"]`);if(q)q.checked=true}
    initApplicationSectionNavigation(app);
    const saved=document.querySelector('#save-state');
    const updateSaved=()=>{saveDraft(app);if(saved)saved.textContent='Draft saved locally • '+new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})};
    app.addEventListener('input',()=>{clearTimeout(window.__saveTimer);window.__saveTimer=setTimeout(updateSaved,400);updateApplicationSectionProgress(app)});
    app.addEventListener('change',()=>{
      clearTimeout(window.__saveTimer);window.__saveTimer=setTimeout(updateSaved,200);
      updateLanguageWarning();
      updateApplicationSectionProgress(app);
    });
    updateLanguageWarning();
    app.addEventListener('submit',e=>{
      e.preventDefault();
      if(!app.checkValidity()){app.reportValidity();showToast('Please complete the required fields before review.');return}
      const questionnaires=[...app.querySelectorAll('[name="questionnaires"]:checked')];
      if(!questionnaires.length){showToast('Please select at least one questionnaire.');app.querySelector('[name="questionnaires"]')?.focus();return}
      const declaration=app.querySelector('#accuracyDeclaration');
      if(!declaration.checked){showToast('Please confirm that the information entered is accurate.');declaration.focus();return}
      saveDraft(app);location.href='review.html';
    });
  }

  const review=document.querySelector('#review-content');
  if(review)renderReview(review);

  const finalSubmit = document.querySelector('#final-submit');

finalSubmit?.addEventListener('click', async () => {

    const session = getSession();

    if (!session) {
      showToast('Your session has expired. Please log in again.');

      setTimeout(() => {
        location.href = 'login.html';
      }, 800);

      return;
    }

    // Get the application data saved from the application form
    let draft = {};

  try {
    draft = JSON.parse(
      localStorage.getItem('hlqApplicationDraft') || '{}'
    );
  } catch (error) {
    console.error('Unable to read application draft:', error);
    showToast('Unable to read your application.');
    return;
  }

  // Convert single checkbox values into arrays
  // because the backend expects lists for these fields.
  const toList = value => {
    if (value === undefined || value === null || value === '') {
      return [];
    }

    return Array.isArray(value) ? value : [value];
  };

  const applicationData = {
    ...draft,

    // Tell the backend this is a final submission
    is_draft: false,

    // Backend supports these frontend field names
    organisation: draft.organisation || '',
    projectName: draft.projectName || '',
    countryOfOrganisation: draft.countryOfOrganisation || '',
    organisationType: draft.organisationType || '',
    isNonProfit: draft.isNonProfit,
    typeOfStudy: draft.typeOfStudy || '',
    setting: draft.setting || '',
    demographic: draft.demographic || '',
    geographicalLocation: draft.geographicalLocation || '',
    countryOfStudy: draft.countryOfStudy || '',
    lmicStatus: draft.lmicStatus || '',
    whoRegion: draft.whoRegion || '',
    startDate: draft.startDate || '',
    endDate: draft.endDate || '',
    timePoint1: draft.timePoint1 || '',
    timePoint2: draft.timePoint2 || '',
    timePoint3: draft.timePoint3 || '',
    total_participants: Number(draft.totalAdmin),
    scaleMode: draft.scaleMode || '',
    authorisedOfficerName: draft.authorisedOfficerName || '',
    authorisedOfficerEmail: draft.authorisedOfficerEmail || '',
    authorisedOfficerRole: draft.authorisedOfficerRole || '',

    questionnaire_ids: toList(draft.questionnaires).map(q => {
  const questionnaireMap = {
    'HLQ': 1,
    'eHLQ': 2,
    'READHY': 3,
    'HeLMS': 4
  };

  return questionnaireMap[q];
}).filter(Number.isInteger),

language_ids: [1]
};
  try {

    finalSubmit.disabled = true;
    finalSubmit.textContent = 'Submitting...';

    const response = await HLQ_API.submitApplication(applicationData);

    const result = response.data;

console.log('Application API response:', result);

if (!response.ok) {
      showToast(
        result.message ||
        result.error ||
        'Application submission failed.'
      );

      finalSubmit.disabled = false;
      finalSubmit.textContent = 'Submit application';

      return;
    }

    // Backend successfully saved the application
    const application = result.application;

    const statusRecord = {
      id: application.ApplicationID,
      status: application.ApplicationStatus,
      submittedAt: application.CreatedAt,
      licenceNumber: ''
    };

    localStorage.setItem(
      'hlqApplicationStatus',
      JSON.stringify(statusRecord)
    );

    showToast(
      'Application submitted successfully.'
    );

    setTimeout(() => {
      location.href = 'dashboard.html';
    }, 800);

  } catch (error) {

    console.error('Application submission error:', error);

    showToast(
      'Unable to connect to the server.'
    );

    finalSubmit.disabled = false;
    finalSubmit.textContent = 'Submit application';
  }

});
  const sig=document.querySelector('#signatureName'),preview=document.querySelector('#signaturePreview');
  if(sig&&preview){
    const paint=()=>{const v=sig.value.trim();preview.textContent=v||'Your typed legal name will appear here';preview.classList.toggle('empty',!v)};
    sig.addEventListener('input',paint);paint();
  }

  const decision=document.querySelector('#officer-decision');
  decision?.addEventListener('click',e=>{
    const btn=e.target.closest('[data-decision]');if(!btn)return;
    const name=document.querySelector('#signatureName'),confirm=document.querySelector('#officerConfirm');
    if(btn.dataset.decision==='Approved'&&(!name?.value.trim()||!confirm?.checked)){showToast('Enter the authorised officer legal name and confirm authority before approval.');return}
    const current=JSON.parse(localStorage.getItem('hlqApplicationStatus')||'{}');
    current.status=btn.dataset.decision; current.decidedAt=new Date().toISOString(); current.licenceNumber=btn.dataset.decision==='Approved'?'DEMO-HLQ-'+String(Math.floor(Math.random()*90000)+10000):'';
    localStorage.setItem('hlqApplicationStatus',JSON.stringify(current));
    document.querySelector('#decision-result').innerHTML=`<div class="notice ${btn.dataset.decision==='Approved'?'success':'warn'}"><strong>${btn.dataset.decision}.</strong> Prototype status has been updated. Live email notifications will be connected through the backend automation.</div>`;
  });

  renderDashboard();

  const existingApplicationButton =
  document.querySelector('#existing-application');

existingApplicationButton?.addEventListener('click', async (e) => {
  e.preventDefault();

  await renderDashboard();

  const list = document.querySelector('#applications-list');

  if (list) {
    list.scrollIntoView({
      behavior: 'smooth',
      block: 'start'
    });
  }
});
  async function renderAdminDashboard(){
  const tableEl=document.querySelector('#adminTable');
  if(!tableEl)return;

  const result=await HLQ_API.getAdminApplications();

  if(!result.ok){
    tableEl.innerHTML=
      `<tbody><tr><td>${escapeHtml(result.error)}</td></tr></tbody>`;
    return;
  }

  const all=result.data.applications;

  const count=(fn)=>all.filter(fn).length;

  document.querySelector('#metric-pending').textContent =
    count(a=>a.ApplicationStatus==='Pending');

  document.querySelector('#metric-draft').textContent =
    count(a=>a.ApplicationStatus==='Draft');

  document.querySelector('#metric-issued').textContent =
    count(a=>a.LicenceNumber);

  document.querySelector('#metric-rejected').textContent =
    count(a=>a.ApplicationStatus==='Rejected');

  if(!window.DataTable){
    tableEl.innerHTML =
      '<tbody><tr><td>The table library could not be loaded. Check the internet connection and reload the page.</td></tr></tbody>';
    return;
  }

  initAdminTable(tableEl,all);
}


function initAdminTable(tableEl,all){

  const statusFilter=document.querySelector('#statusFilter');
  const dateFrom=document.querySelector('#dateFrom');
  const dateTo=document.querySelector('#dateTo');

  const isoDay=(v)=>v?String(v).slice(0,10):'';

  const text=(key)=>
    (d,type,row)=>
      type==='display'
        ? escapeHtml(row[key]||'—')
        : (row[key]||'');

  const date=(key)=>
    (d,type,row)=>
      type==='display'
        ? formatDate(row[key])
        : isoDay(row[key]);

  const ACTION=36;

const columns=[
  {
    title:'Application ID',
    data:'ApplicationID',
    render:(id,type)=>type==='sort'?id:`APP-${id}`
  },

  {
    title:'Applicant email',
    data:'ApplicantEmail',
    render:text('ApplicantEmail')
  },

  {
    title:'Organisation name',
    data:'OrganisationName',
    render:text('OrganisationName')
  },

  {
    title:'Organisation address',
    data:'OrganisationAddress',
    render:text('OrganisationAddress'),
    visible:false
  },

  {
    title:'Postcode',
    data:'Postcode',
    render:text('Postcode'),
    visible:false
  },

  {
    title:'Country',
    data:'Country',
    render:text('Country'),
    visible:false
  },

  {
    title:'Organisation type',
    data:'OrganisationType',
    render:text('OrganisationType'),
    visible:false
  },

  {
    title:'Non-profit',
    data:'IsNonProfit',
    render:text('IsNonProfit'),
    visible:false
  },

  {
    title:'Project',
    data:'ProjectName',
    render:text('ProjectName')
  },

  {
    title:'Type of study',
    data:'TypeOfStudy',
    render:text('TypeOfStudy'),
    visible:false
  },

  {
    title:'Setting',
    data:'Setting',
    render:text('Setting'),
    visible:false
  },

  {
    title:'Demographic',
    data:'Demographic',
    render:text('Demographic'),
    visible:false
  },

  {
    title:'Geographical location',
    data:'GeographicalLocation',
    render:text('GeographicalLocation'),
    visible:false
  },

  {
    title:'Country of study',
    data:'CountryOfStudy',
    render:text('CountryOfStudy'),
    visible:false
  },

  {
    title:'LMIC status',
    data:'LMICStatus',
    render:text('LMICStatus'),
    visible:false
  },

  {
    title:'WHO region',
    data:'WHORegion',
    render:text('WHORegion'),
    visible:false
  },

  {
    title:'Start date',
    data:'StartDate',
    render:date('StartDate'),
    visible:false
  },

  {
    title:'End date',
    data:'EndDate',
    render:date('EndDate'),
    visible:false
  },

  {
    title:'Time point 1',
    data:'TimePoint1',
    render:text('TimePoint1'),
    visible:false
  },

  {
    title:'Time point 2',
    data:'TimePoint2',
    render:text('TimePoint2'),
    visible:false
  },

  {
    title:'Time point 3',
    data:'TimePoint3',
    render:text('TimePoint3'),
    visible:false
  },

  {
    title:'Total participants',
    data:'TotalParticipants',
    render:text('TotalParticipants'),
    visible:false
  },

  {
    title:'Scales',
    data:'WhichScales',
    render:text('WhichScales'),
    visible:false
  },

  {
    title:'Languages',
    data:'Languages',
    render:text('Languages'),
    visible:false
  },

  {
    title:'Authorised officer',
    data:'AuthorisedOfficerName',
    render:text('AuthorisedOfficerName'),
    visible:false
  },

  {
    title:'Authorised officer email',
    data:'AuthorisedOfficerEmail',
    render:text('AuthorisedOfficerEmail'),
    visible:false
  },

  {
    title:'Authorised officer title',
    data:'AuthorisedOfficerTitle',
    render:text('AuthorisedOfficerTitle'),
    visible:false
  },

  {
    title:'Status',
    data:'ApplicationStatus',
    render:(d,type,row)=>
      type==='display'
        ? statusPill(row)
        : statusLabel(row)
  },

  {
    title:'Draft',
    data:'IsDraft',
    render:text('IsDraft'),
    visible:false
  },

  {
    title:'Approval date',
    data:'ApprovalDate',
    render:date('ApprovalDate'),
    visible:false
  },

  {
    title:'Rejection reason',
    data:'RejectionReason',
    render:text('RejectionReason'),
    visible:false
  },

  {
    title:'Created',
    data:'CreatedAt',
    render:date('CreatedAt')
  },

  {
    title:'Licence number',
    data:'LicenceNumber',
    render:text('LicenceNumber')
  },

  {
    title:'Licence status',
    data:'LicenceStatus',
    render:text('LicenceStatus'),
    visible:false
  },

  {
    title:'Licence issued',
    data:'LicenceIssueDate',
    render:date('LicenceIssueDate'),
    visible:false
  },

  {
    title:'Action',
    data:null,
    orderable:false,
    searchable:false,

    render:(d,type,row)=>
      row.ApplicationStatus==='Draft'
        ? '—'
        : `<a href="admin-review.html?id=${row.ApplicationID}">
            ${row.ApplicationStatus==='Pending'?'Review':'Open'}
           </a>`
  }
];

  DataTable.ext.search.push(
    (settings,_data,_index,row)=>{

      if(settings.nTable!==tableEl)
        return true;

      const day=isoDay(row.CreatedAt);

      if(
        statusFilter.value &&
        row.ApplicationStatus!==statusFilter.value
      )
        return false;

      if(
        dateFrom.value &&
        (!day || day<dateFrom.value)
      )
        return false;

      if(
        dateTo.value &&
        (!day || day>dateTo.value)
      )
        return false;

      return true;
    }
  );

  tableEl.innerHTML='';

  const table=new DataTable(tableEl,{
    data:all,
    columns,
    order:[[4,'desc']],
    pageLength:25,
    autoWidth:false,

    language:{
      search:'Search:',
      searchPlaceholder:'Applicant, organisation, licence…',
      emptyTable:'No applications yet.',
      zeroRecords:'No applications match these filters.'
    }
  });

  const rangeText=()=>dateFrom.value||dateTo.value
    ? `${dateFrom.value?formatDate(dateFrom.value):'the start'} to ${dateTo.value?formatDate(dateTo.value):'today'}`
    : 'any date';

new DataTable.Buttons(table,{
  buttons:[{
    text:'Export Excel',

    action:function(){

      const rows =
        table.rows({
          search:'applied',
          order:'applied'
        }).data().toArray();

      if(!rows.length){
        showToast(
          'No applications match these filters, so there is nothing to export.'
        );
        return;
      }

      // --------------------------------------------
      // APPLICATIONS SHEET
      // --------------------------------------------

      const headers = [
        'Application ID',
        'Applicant email',
        'Organisation name',
        'Organisation address',
        'Postcode',
        'Country',
        'Organisation type',
        'Non-profit',
        'Project',
        'Type of study',
        'Setting',
        'Demographic',
        'Geographical location',
        'Country of study',
        'LMIC status',
        'WHO region',
        'Start date',
        'End date',
        'Time point 1',
        'Time point 2',
        'Time point 3',
        'Total participants',
        'Scales',
        'Languages',
        'Authorised officer',
        'Authorised officer email',
        'Authorised officer title',
        'Status',
        'Draft',
        'Approval date',
        'Rejection reason',
        'Created',
        'Licence number',
        'Licence status',
        'Licence issued'
      ];

      const applicationRows = rows.map(row => [

        row.ApplicationID
          ? `APP-${row.ApplicationID}`
          : '',

        row.ApplicantEmail || '',

        row.OrganisationName || '',
        row.OrganisationAddress || '',
        row.Postcode || '',
        row.Country || '',
        row.OrganisationType || '',

        row.IsNonProfit == null
          ? ''
          : (row.IsNonProfit ? 'Yes' : 'No'),

        row.ProjectName || '',
        row.TypeOfStudy || '',
        row.Setting || '',
        row.Demographic || '',
        row.GeographicalLocation || '',
        row.CountryOfStudy || '',
        row.LMICStatus || '',
        row.WHORegion || '',

        row.StartDate
          ? isoDay(row.StartDate)
          : '',

        row.EndDate
          ? isoDay(row.EndDate)
          : '',

        row.TimePoint1 || '',
        row.TimePoint2 || '',
        row.TimePoint3 || '',

        row.TotalParticipants ?? '',

        row.WhichScales || '',
        row.Languages || '',

        row.AuthorisedOfficerName || '',
        row.AuthorisedOfficerEmail || '',
        row.AuthorisedOfficerTitle || '',

        statusLabel(row),

        row.IsDraft == null
          ? ''
          : (row.IsDraft ? 'Yes' : 'No'),

        row.ApprovalDate
          ? isoDay(row.ApprovalDate)
          : '',

        row.RejectionReason || '',

        row.CreatedAt
          ? isoDay(row.CreatedAt)
          : '',

        row.LicenceNumber || '',
        row.LicenceStatus || '',

        row.LicenceIssueDate
          ? isoDay(row.LicenceIssueDate)
          : ''
      ]);

      const applicationsSheet =
        XLSX.utils.aoa_to_sheet([
          headers,
          ...applicationRows
        ]);

      // --------------------------------------------
      // SUMMARY SHEET
      // --------------------------------------------

      const total = rows.length;

      const draft = rows.filter(
        r => r.ApplicationStatus === 'Draft'
      ).length;

      const pending = rows.filter(
        r => r.ApplicationStatus === 'Pending'
      ).length;

      const changesRequested = rows.filter(
        r => r.ApplicationStatus === 'ChangesRequested'
      ).length;

      const approved = rows.filter(
        r => r.ApplicationStatus === 'Approved'
      ).length;

      const rejected = rows.filter(
        r => r.ApplicationStatus === 'Rejected'
      ).length;

      const licenceIssued = rows.filter(
        r => !!r.LicenceNumber
      ).length;

      const summaryRows = [
        ['HLQ Licence Application Summary', ''],

        [
          'Submitted date range',
          rangeText()
        ],

        [
          'Total applications',
          total
        ],

        ['', ''],

        ['Application status', 'Count'],

        ['Incomplete', draft],

        ['Sent to authorised officer', pending],

        ['Changes requested', changesRequested],

        ['Approved', approved],

        ['Rejected', rejected],

        ['Licence issued', licenceIssued]
      ];

      const summarySheet =
        XLSX.utils.aoa_to_sheet(summaryRows);

      // --------------------------------------------
      // COLUMN WIDTHS
      // --------------------------------------------

      summarySheet['!cols'] = [
        { wch: 32 },
        { wch: 25 }
      ];

      applicationsSheet['!cols'] =
        headers.map(header => ({
          wch: Math.max(
            15,
            Math.min(header.length + 4, 35)
          )
        }));

      // --------------------------------------------
      // CREATE WORKBOOK
      // --------------------------------------------

      const workbook =
        XLSX.utils.book_new();

      XLSX.utils.book_append_sheet(
        workbook,
        summarySheet,
        'Summary'
      );

      XLSX.utils.book_append_sheet(
        workbook,
        applicationsSheet,
        'Applications'
      );

      // --------------------------------------------
      // DOWNLOAD
      // --------------------------------------------

      const filename =
        `HLQ-applications_${dateFrom.value || 'all'}_to_${dateTo.value || new Date().toISOString().slice(0,10)}.xlsx`;

      XLSX.writeFile(
        workbook,
        filename
      );
    }
  }]
});
  const summary=document.querySelector('#filterSummary');

  table.on('draw',()=>{

    const shown=
      table.rows({search:'applied'}).count();

    summary.textContent=
      `${shown} of ${all.length} application${all.length===1?'':'s'} match, submitted ${rangeText()}. Export to Excel includes every matching row (all pages).`;
  });

  const redraw=()=>{

    if(
      dateFrom.value &&
      dateTo.value &&
      dateFrom.value>dateTo.value
    ){
      showToast(
        'The “to” date is before the “from” date.'
      );
      return;
    }

    table.draw();
  };

  [statusFilter,dateFrom,dateTo]
    .forEach(el=>el.addEventListener('change',redraw));

  document.querySelector('#clearFilters')
    .addEventListener('click',()=>{

      statusFilter.value=
      dateFrom.value=
      dateTo.value='';

      table.search('').draw();
    });

  document.querySelector('#exportExcel')
    .addEventListener('click',()=>{

      if(
        dateFrom.value &&
        dateTo.value &&
        dateFrom.value>dateTo.value
      ){
        showToast(
          'The “to” date is before the “from” date.'
        );
        return;
      }

      if(
        !table.rows({search:'applied'}).count()
      ){
        showToast(
          'No applications match these filters, so there is nothing to export.'
        );
        return;
      }

      table.button(0).trigger();
    });

  table.draw();
}
  renderAdminDashboard().catch(error => {
  console.error('ADMIN DASHBOARD ERROR:', error);
});

initAdminReview().catch(error => {
  console.error('ADMIN REVIEW ERROR:', error);
});

initOfficerDashboard().catch(error => {
  console.error('OFFICER DASHBOARD ERROR:', error);
});

initEmailTestingPanel();

initOfficerReview().catch(error => {
  console.error('OFFICER REVIEW ERROR:', error);
});

initAgreementSigning().catch(error => {
  console.error('AGREEMENT SIGNING ERROR:', error);
});


});
function initApplicationSectionNavigation(form){
  const links=[...document.querySelectorAll('[data-nav-section]')];
  const sections=[...form.querySelectorAll('[data-section]')];
  if(!links.length||!sections.length)return;
  links.forEach(link=>link.addEventListener('click',e=>{
    const id=link.getAttribute('href');
    const target=document.querySelector(id);
    if(!target)return;
    e.preventDefault();
    target.scrollIntoView({behavior:'smooth',block:'start'});
  }));
  const setActive=(key)=>links.forEach(link=>link.classList.toggle('active',link.dataset.navSection===key));
  const observer=new IntersectionObserver(entries=>{
    const visible=entries.filter(x=>x.isIntersecting).sort((a,b)=>a.boundingClientRect.top-b.boundingClientRect.top);
    if(visible[0])setActive(visible[0].target.dataset.section);
  },{rootMargin:'-28% 0px -58% 0px',threshold:0});
  sections.forEach(section=>observer.observe(section));
  updateApplicationSectionProgress(form);
}
function sectionHasMeaningfulInput(section){
  const controls=[...section.querySelectorAll('input,select,textarea')].filter(el=>!el.disabled&&el.type!=='hidden');
  return controls.some(el=>{
    if(el.type==='checkbox'||el.type==='radio')return el.checked && !(el.name==='scaleMode'&&el.value==='All nine scales');
    return String(el.value||'').trim()!=='';
  });
}
function sectionIsComplete(section){
  const key=section.dataset.section;
  const valueFilled=(selector)=>{
    const el=section.querySelector(selector);
    return !!el && String(el.value||'').trim()!=='' && el.checkValidity();
  };
  const anyChecked=(name)=>!!section.querySelector(`[name="${name}"]:checked`);

  // A green tick means the whole section has been answered, not merely started.
  // Optional/conditional prompts are handled explicitly so a partial section never looks complete.
  if(key==='applicant'){
    const base=['#applicantName','#applicantEmail','#orgName','#orgDepartment','#orgAddress','#orgCountry','#postcode','#website'];
    const baseDone=base.every(valueFilled);
    const country=(section.querySelector('#orgCountry')?.value||'').trim().toLowerCase();
    const abnNeeded=country.includes('australia');
    return baseDone && (!abnNeeded || valueFilled('#abn'));
  }
  if(key==='research'){
    return ['#ciName','#ciPosition','#ciDept','#ciInstitution','#ciEmail','#ciCountry'].every(valueFilled);
  }
  if(key==='questionnaire')return anyChecked('questionnaires');
  if(key==='project')return ['#projectName','#projectOutline'].every(valueFilled);
  if(key==='study')return anyChecked('typeOfStudy') && anyChecked('setting');
  if(key==='target'){
    return ['#healthCondition','#demographic','#geographic','#studyCountries','#startDate','#endDate'].every(valueFilled);
  }
  if(key==='participants'){
    return ['#tp1','#tp2','#tp3','#totalAdmin'].every(valueFilled) && anyChecked('scaleMode');
  }
  if(key==='language'){
    const selected=[...section.querySelectorAll('[name="language"]:checked')].map(x=>x.value);
    if(!selected.length)return false;
    return !selected.includes('Other language') || valueFilled('#additionalLanguage');
  }
  if(key==='officer'){
    return ['#officerName','#officerRole','#officerDept','#officerInstitution','#officerCountry','#officerEmail','#officerPhone'].every(valueFilled);
  }
  if(key==='additional'){
    return ['#otherInvestigatorName','#otherInvestigatorEmail','#studentName','#studentEmail'].every(valueFilled);
  }
  return false;
}
function updateApplicationSectionProgress(form){
  const sections=[...form.querySelectorAll('[data-section]')];
  let complete=0;
  sections.forEach(section=>{
    const done=sectionIsComplete(section);
    if(done)complete++;
    const link=document.querySelector(`[data-nav-section="${section.dataset.section}"]`);
    link?.classList.toggle('complete',done);
    if(link){
      const state=link.querySelector('.section-state');
      if(state)state.setAttribute('aria-label',done?'Completed':`Section ${state.dataset.original||state.textContent}`);
    }
  });
  const counter=document.querySelector('#section-progress');
  if(counter)counter.textContent=`${complete} of ${sections.length} complete`;
}
function updateLanguageWarning(){
  const form=document.querySelector('#licence-application-form');if(!form)return;
  const selected=[...form.querySelectorAll('[name="language"]:checked')].map(x=>x.value);
  const alert=document.querySelector('#language-alert');
  const nonEnglish=selected.some(x=>x!=='English');
  alert?.classList.toggle('show',nonEnglish);
  localStorage.setItem('hlqManualLanguagePath',nonEnglish?'true':'false');
}
function renderReview(container){
  let d={};try{d=JSON.parse(localStorage.getItem('hlqApplicationDraft')||'{}')}catch{}
  const show=(v)=>Array.isArray(v)?v.join(', '):(v||'—');
  const groups=[
    ['Applicant & organisation',[['Applicant',d.applicantName],['Applicant email',d.applicantEmail],['Organisation',d.organisation],['Country',d.countryOfOrganisation]]],
    ['Research contact',[['Chief investigator / supervisor',d.chiefInvestigator],['Institution',d.chiefInvestigatorInstitution],['Email',d.chiefInvestigatorEmail]]],
    ['Questionnaire selection',[['Questionnaire(s)',d.questionnaires]]],
    ['Project',[['Project name',d.projectName],['How it will be used',d.projectOutline],['Study type',d.typeOfStudy],['Country(s) of study',d.countryOfStudy]]],
    ['Authorised officer',[['Name',d.authorisedOfficerName],['Role',d.authorisedOfficerRole],['Official email',d.authorisedOfficerEmail]]],
    ['Language',[['Language(s)',d.language],['Additional language',d.additionalLanguage]]]
  ];
  container.innerHTML=groups.map(([title,rows])=>`<section class="review-group"><h2>${title}</h2><dl class="review-pairs">${rows.map(([k,v])=>`<dt>${k}</dt><dd>${escapeHtml(show(v))}</dd>`).join('')}</dl></section>`).join('');
  if(localStorage.getItem('hlqManualLanguagePath')==='true')container.insertAdjacentHTML('afterbegin','<div class="notice warn"><strong>Language pathway flag:</strong> A non-English language is selected. The client advised that this may require a separate manual licensing process and should not be automatically issued until that workflow is confirmed.</div>');
}

function escapeHtml(s){
  return String(s).replace(
    /[&<>"']/g,
    m => ({
      '&':'&amp;',
      '<':'&lt;',
      '>':'&gt;',
      '"':'&quot;',
      "'":'&#39;'
    }[m])
  );
}

function formatDate(value){
  if(!value) return '—';

  const d = new Date(String(value).replace(' ','T'));

  return isNaN(d)
    ? String(value)
    : d.toLocaleDateString(undefined,{
        day:'numeric',
        month:'short',
        year:'numeric'
      });
}

const STATUS_LABELS = {
  Draft:'Incomplete',
  Pending:'Sent to authorised officer',
  ChangesRequested:'Changes requested',
  Approved:'Approved',
  Rejected:'Rejected'
};

function statusLabel(a){
  const status = a.ApplicationStatus;

  return status === 'Approved'
    ? (a.LicenceNumber
        ? 'Licence issued'
        : 'Awaiting agreement signature')
    : (STATUS_LABELS[status] || status);
}

function statusPill(a){
  const status = a.ApplicationStatus;

  const cls =
    status === 'Approved' && a.LicenceNumber
      ? 'status-approved'
      : status === 'Rejected' || status === 'ChangesRequested'
        ? 'status-rejected'
        : 'status-waiting';

  return `<span class="status-pill ${cls}">
    ${escapeHtml(statusLabel(a))}
  </span>`;
}


async function renderDashboard(){

  const statusEl = document.querySelector('#current-status');

  if(!statusEl) return;

  const result = await HLQ_API.getMyApplications();

  if(!result.ok){
    showToast(result.error);
    return;
  }

  const applications =
    result.data?.applications ||
    result.data ||
    [];

  const list =
    document.querySelector('#applications-list');

  if(list){

    list.innerHTML = '';

    if(!applications.length){

      list.innerHTML =
        '<div class="notice">No submitted applications yet.</div>';

    }else{

      applications.forEach(application => {

        const item =
          document.createElement('div');

        item.className = 'notice';

        let action = '';

        if(
          application.ApplicationStatus === 'Approved' &&
          !application.LicenceNumber
        ){

          action = `
            <br><br>
            <a
              class="btn btn-primary"
              href="licence-agreement.html?id=${application.ApplicationID}"
            >
              Sign agreement →
            </a>
          `;

        }else if(application.LicenceNumber){

          action = `
            <br><br>
            <button
              class="btn btn-primary"
              type="button"
              data-download="${application.ApplicationID}"
              data-licence="${escapeHtml(application.LicenceNumber)}"
            >
              Download licence
            </button>
          `;
        }

        item.innerHTML = `
          <strong>
            Application #${application.ApplicationID}
          </strong>
          <br>
          Project:
          ${escapeHtml(application.ProjectName || '—')}
          <br>
          Organisation:
          ${escapeHtml(application.OrganisationName || '—')}
          <br>
          Status:
          ${escapeHtml(application.ApplicationStatus || 'Pending')}
          <br>
          Created:
          ${escapeHtml(application.CreatedAt || '—')}
          <br>
          Licence number:
          ${escapeHtml(application.LicenceNumber || '—')}
          ${action}
        `;

        list.appendChild(item);
      });

      list.addEventListener('click', async e => {

        const button =
          e.target.closest('[data-download]');

        if(!button) return;

        const result =
          await HLQ_API.downloadLicence(
            button.dataset.download,
            button.dataset.licence
          );

        if(!result.ok){
          showToast(result.error);
        }
      });
    }
  }

  // Use the REAL database status for the top section
  const latest = applications[0];

  if(!latest) {

    statusEl.textContent =
      'No submitted application';

    return;
  }

  statusEl.innerHTML =
    statusPill(latest);

  document.querySelector('#application-id').textContent =
    'APP-' + latest.ApplicationID;

  document.querySelector('#licence-number').textContent =
    latest.LicenceNumber || 'Not issued yet';

  const msg =
    document.querySelector('#status-message');

  if(latest.ApplicationStatus === 'Approved'){

    if(latest.LicenceNumber){

      msg.textContent =
        'Your licence has been issued. You can download the licence PDF below.';

    }else{

      msg.textContent =
        'Your application has been approved. Please sign the licence agreement to receive your licence.';
    }

  }else if(latest.ApplicationStatus === 'Pending'){

    msg.textContent =
      'Your application has been sent to the authorised officer.';

  }else if(latest.ApplicationStatus === 'Rejected'){

    msg.textContent =
      'Your application was not approved.';

  }else{

    msg.textContent =
      latest.ApplicationStatus || 'Pending';
  }
}





// ------------------------------------------------------------
// Shared: application summary shown on admin review pages
// ------------------------------------------------------------
async function loadApplicationSummary() {

  const summary = document.querySelector('#application-summary');

  const id = Number(
    new URLSearchParams(location.search).get('id')
  );

  if (!id) {
    summary.innerHTML =
      '<div class="notice warn">No application selected.</div>';
    return null;
  }

  const loaded = document.body.classList.contains('page-admin-review')
  ? await HLQ_API.getAdminApplication(id)
  : document.body.classList.contains('page-officer-review')
    ? await HLQ_API.getOfficerApplication(id)
    : await HLQ_API.getApplication(id);


  if (!loaded.ok) {
    summary.innerHTML =
      `<div class="notice warn">${escapeHtml(loaded.error)}</div>`;
    return null;
  }

  const a = loaded.data.application;

  const list = (items, key) =>
    items?.map(x => x[key]).join(', ') || '—';

  const rows = [
    ['Organisation', a.OrganisationName],
    ['Project', a.ProjectName],
    ['Study type', a.TypeOfStudy],
    ['Country of study', a.CountryOfStudy],
    ['Questionnaire(s)', list(a.Questionnaires, 'Title')],
    ['Language(s)', list(a.Languages, 'LanguageName')],
    [
      'Authorised officer',
      [a.AuthorisedOfficerName, a.AuthorisedOfficerEmail]
        .filter(Boolean)
        .join(' — ')
    ],
    ...(a.RejectionReason
      ? [['Rejection reason', a.RejectionReason]]
      : []),
    ['Licence number', a.Licence?.LicenceNumber]
  ];

  summary.innerHTML = `
    <section class="form-section">
      <h2>
        Application APP-${a.ApplicationID}
        ${statusPill({
          ...a,
          LicenceNumber: a.Licence?.LicenceNumber
        })}
      </h2>

      <dl class="review-pairs">
        ${rows.map(([key, value]) => `
          <dt>${key}</dt>
          <dd>${escapeHtml(value || '—')}</dd>
        `).join('')}
      </dl>
    </section>
  `;

  return a;
}

// ------------------------------------------------------------
// Applicant: sign the licence agreement
// ------------------------------------------------------------
async function initAgreementSigning(){

  const button = document.querySelector('#sign-agreement');

  if(!button) return;

  // The agreement page uses protected API endpoints.
  // If the applicant is not logged in, send them to login
  // and return them to this exact agreement afterwards.
    if (!getSession()) {
    const returnTo =
      `${location.pathname}${location.search}`;

    sessionStorage.setItem(
      'hlqReturnTo',
      returnTo
    );

    location.href = 'login.html';

    return;
  }

    const sig =
    document.querySelector('#signatureName');

  const preview =
    document.querySelector('#signaturePreview');

  const canvas =
  document.querySelector('#signatureCanvas');

const clearSignature =
  document.querySelector('#clearSignature');

if (!canvas) return;

const ctx =
  canvas.getContext('2d');

let drawing = false;
let hasSignature = false;

ctx.lineWidth = 2;
ctx.lineCap = 'round';
ctx.strokeStyle = '#000';

const getPosition = (event) => {
  const rect = canvas.getBoundingClientRect();

  return {
    x:
      (event.clientX - rect.left) *
      (canvas.width / rect.width),

    y:
      (event.clientY - rect.top) *
      (canvas.height / rect.height)
  };
};

canvas.addEventListener('pointerdown', event => {

  drawing = true;
  hasSignature = true;

  const position =
    getPosition(event);

  ctx.beginPath();

  ctx.moveTo(
    position.x,
    position.y
  );
});

canvas.addEventListener('pointermove', event => {

  if (!drawing) return;

  const position =
    getPosition(event);

  ctx.lineTo(
    position.x,
    position.y
  );

  ctx.stroke();
});

canvas.addEventListener('pointerup', () => {
  drawing = false;
});

canvas.addEventListener('pointerleave', () => {
  drawing = false;
});

clearSignature?.addEventListener('click', () => {

  ctx.clearRect(
    0,
    0,
    canvas.width,
    canvas.height
  );

  hasSignature = false;
});

  if(!sig || !preview) return;

  const paint = () => {
    const value = sig.value.trim();

    preview.textContent =
      value || 'Your typed legal name will appear here';

    preview.classList.toggle(
      'empty',
      !value
    );
  };

  sig.addEventListener('input', paint);
  paint();

  const resultBox =
    document.querySelector('#decision-result');

  const signing =
    document.querySelector('#signing-section');

  const done = (html) => {

    if(resultBox){
      resultBox.innerHTML = html;
    }

    if(signing){
      signing.style.display = 'none';
    }
  };

  const application =
    await loadApplicationSummary();

  if(!application){
    return;
  }

  // Licence already exists
  if(application.Licence){

    done(`
      <div class="notice success">
        <strong>Signed.</strong>
        Licence
        ${escapeHtml(application.Licence.LicenceNumber)}
        has already been issued.
        <a href="dashboard.html">
          Back to my applications
        </a>
      </div>
    `);

    return;
  }

  // Application must be approved first
  if(application.ApplicationStatus !== 'Approved'){

    done(`
      <div class="notice warn">
        This application is not ready to sign yet.
        You will receive an email once it is approved.
      </div>
    `);

    return;
  }

  const email =
  document.querySelector('#officerReviewEmail');

const session = getSession();

if(email && session?.email && !email.value){
  email.value = session.email;
}
if(session?.firstName && session?.lastName && !sig.value){
  sig.value = `${session.firstName} ${session.lastName}`;
  paint();
}
  // THIS IS THE RED BUTTON ACTION
  button.addEventListener('click', async () => {

    if(
  !sig.value.trim() ||
  !email.value.trim() ||
  !hasSignature ||
  !document.querySelector('#officerConfirm')?.checked
){

      showToast(
          'Enter your legal name, draw your signature, and confirm the agreement.'
      );

      return;
    }

    button.disabled = true;
    button.textContent = 'Signing...';

    const signed =
      await HLQ_API.signAgreement(
        application.ApplicationID,
        {
  signer_name: sig.value.trim(),
  signer_email: email.value.trim(),
  signature_data: canvas.toDataURL('image/png'),
  agree: true
         }
      );

    if(!signed.ok){

      showToast(signed.error);

      button.disabled = false;
      button.textContent =
        'Sign agreement & receive licence →';

      return;
    }

    done(`
      <div class="notice success">

        <strong>
          Thank you — the agreement is signed.
        </strong>

        Licence
        ${escapeHtml(
          signed.data.licence.LicenceNumber
        )}
        has been issued and emailed to you
        with the PDF licence.

        <br><br>

        <a href="dashboard.html">
          Back to my applications
        </a>

      </div>
    `);
  });
}
// ------------------------------------------------------------
// Admin: email history
// ------------------------------------------------------------
async function renderEmailHistory(id) {

  const box = document.querySelector('#email-history');

  if (!box) return;

  const result = await HLQ_API.getEmailHistory(id);

  if (!result.ok) {
    box.innerHTML =
      `<div class="notice warn">${escapeHtml(result.error)}</div>`;
    return;
  }

  const emails = result.data.emails;

  const pill = (status) => `
    <span class="status-pill ${
      status === 'Sent'
        ? 'status-approved'
        : status === 'Failed'
          ? 'status-rejected'
          : 'status-waiting'
    }">
      ${escapeHtml(status)}
    </span>
  `;

  if (!emails.length) {
    box.innerHTML = '<p>No emails yet.</p>';
    return;
  }

  box.innerHTML = `
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Sent</th>
            <th>To</th>
            <th>Subject</th>
            <th>Type</th>
            <th>Status</th>
          </tr>
        </thead>

        <tbody>
          ${emails.map(e => `
            <tr>
              <td>${formatDate(e.SentAt)}</td>

              <td>
                ${escapeHtml(e.Recipient)}
              </td>

              <td>
                <details>
                  <summary>
                    ${escapeHtml(e.Subject)}
                  </summary>

                  <pre style="
                    white-space:pre-wrap;
                    font:inherit;
                    margin:10px 0 0
                  ">${escapeHtml(e.Body || '')}</pre>

                  ${
                    e.Error
                      ? `<p class="help">
                           Error: ${escapeHtml(e.Error)}
                         </p>`
                      : ''
                  }
                </details>
              </td>

              <td>
                ${escapeHtml(e.EmailType || '')}
              </td>

              <td>
                ${pill(e.Status)}
              </td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `;
}

// ------------------------------------------------------------
// Admin: review page
// ------------------------------------------------------------

const EMAIL_STARTERS = {
  changes: {
    subject: 'Changes needed to your HLQ licence application',
    message:
`Hello,

Thank you for your application. Before we can continue, please update the following:

-

To make the changes, log in, open "My applications" and click "Edit application". Review your changes and resubmit, and we will continue the review.

Kind regards,
HLQ Licensing Team`
  },

  info: {
    subject: 'More information needed for your HLQ licence application',
    message:
`Hello,

To complete the review of your application we need a little more information:

-

Please reply to this email with the details.

Kind regards,
HLQ Licensing Team`
  },

  agreement: {
    subject: 'Reminder: please sign your HLQ licence agreement',
    message:
`Hello,

Your application has been approved, but the licence agreement has not been signed yet. Please log in and open "My applications" to review and sign it so we can issue your licence.

Kind regards,
HLQ Licensing Team`
  }
};

const EMAIL_TYPE_LABELS = {
  ApplicationReceived: 'Confirmation',
  NewApplicationAdmin: 'Admin alert',
  ApplicationResubmitted: 'Resubmission confirmation',
  ApplicationResubmittedAdmin: 'Resubmission alert',
  AgreementRequest: 'Agreement request',
  ApplicationRejected: 'Rejection',
  LicenceIssued: 'Licence',
  AdminMessage: 'Admin message'
};

async function initAdminReview() {

  if (!document.body.classList.contains('page-admin-review')) {
    return;
  }

  const application = await loadApplicationSummary();

  if (!application) {
    return;
  }

  const id = application.ApplicationID;

    // -----------------------------
  // Licence actions
  // -----------------------------

  const licenceSection =
    document.querySelector('#licence-section');

  const downloadLicenceButton =
    document.querySelector('#download-licence');

  const resendLicenceButton =
    document.querySelector('#resend-licence');

  if (
    licenceSection &&
    application.Licence &&
    application.Licence.LicenceNumber
  ) {

    licenceSection.hidden = false;

    const licenceNumber =
      application.Licence.LicenceNumber;

    const licenceState =
      document.querySelector('#licence-state');

    if (licenceState) {
      licenceState.innerHTML =
        `<p>Licence number: <strong>${escapeHtml(licenceNumber)}</strong></p>`;
    }

    if (downloadLicenceButton) {

      downloadLicenceButton.addEventListener(
        'click',
        async () => {

          const result =
            await HLQ_API.downloadLicence(
              id,
              licenceNumber
            );

          if (!result.ok) {
            showToast(result.error);
          }

        }
      );
    }

    if (resendLicenceButton) {

      resendLicenceButton.addEventListener(
        'click',
        async () => {

          resendLicenceButton.disabled = true;
          resendLicenceButton.textContent =
            'Sending...';

          const result =
            await HLQ_API.resendLicence(id);

          resendLicenceButton.disabled = false;
          resendLicenceButton.textContent =
            'Email licence again';

          if (result.ok) {

            showToast(
              'Licence email sent successfully.'
            );

          } else {

            showToast(result.error);

          }

        }
      );
    }
  }

  // -----------------------------
  // Email history
  // -----------------------------

  await renderEmailHistory(id);


  // -----------------------------
  // Email form
  // -----------------------------

  const form = document.querySelector('#email-form');

  if (!form) {
    console.error('Email form #email-form not found.');
    return;
  }

  const to = form.elements.to;

if (to && to.options.length > 0) {
  to.options[0].value = application.ApplicantEmail;
  to.options[0].textContent =
    `Applicant (${application.ApplicantEmail})`;
}

if (
  to &&
  to.options.length > 1 &&
  application.AuthorisedOfficerEmail
) {
  to.options[1].value = application.AuthorisedOfficerEmail;
  to.options[1].textContent =
    `Authorised officer (${application.AuthorisedOfficerEmail})`;
}

  // -----------------------------
  // Email template dropdown
  // -----------------------------

  const emailTemplate =
    document.querySelector('#emailTemplate');

  if (emailTemplate) {

    emailTemplate.addEventListener('change', e => {

      const starter =
        EMAIL_STARTERS[e.target.value];

      if (!starter) {
        return;
      }

      form.elements.subject.value =
        starter.subject;

      form.elements.message.value =
        starter.message;

      form.elements.message.focus();
    });
  }


  // -----------------------------
  // Preview email
  // -----------------------------

  const previewButton =
    document.querySelector('#preview-email');

  const previewBox =
    document.querySelector('#email-preview');

  if (previewButton) {

    previewButton.addEventListener(
      'click',
      async () => {

        if (!form.checkValidity()) {
          form.reportValidity();
          return;
        }

        const payload = {
          to: to.value,
          subject: form.elements.subject.value.trim(),
          message: form.elements.message.value.trim()
        };

        const result =
          await HLQ_API.previewEmail(id, payload);

        if (!result.ok) {
          showToast(result.error);
          return;
        }

        const previewTo =
          document.querySelector('#email-preview-to');

        if (previewTo) {
          previewTo.textContent =
            `Preview of the email to ${result.data.to}:`;
        }

        if (previewBox) {

          const iframe =
            previewBox.querySelector('iframe');

          if (iframe) {
            iframe.srcdoc =
              result.data.html;
          }

          previewBox.hidden = false;

          previewBox.scrollIntoView({
            behavior: 'smooth',
            block: 'start'
          });
        }
      }
    );
  }


  // -----------------------------
  // Send email
  // -----------------------------

  form.addEventListener(
    'submit',
    async e => {

      // THIS IS VERY IMPORTANT
      // Prevents the browser changing the URL
      e.preventDefault();

      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }

      const button =
        document.querySelector('#send-email');

      if (button) {
        button.disabled = true;
        button.textContent = 'Sending...';
      }

      const payload = {
        to: to.value,
        subject: form.elements.subject.value.trim(),
        message: form.elements.message.value.trim()
      };

      try {

        const result =
          await HLQ_API.sendEmail(id, payload);

        if (result.ok) {

          showToast(
            result.data.message ||
            'Email sent successfully.'
          );

          form.reset();

          if (previewBox) {
            previewBox.hidden = true;
          }

          // Reload email history
          await renderEmailHistory(id);

        } else {

          showToast(
            result.error ||
            'Unable to send email.'
          );
        }

      } catch (error) {

        console.error(
          'Send email error:',
          error
        );

        showToast(
          'Unable to send email.'
        );

      } finally {

        if (button) {
          button.disabled = false;
          button.textContent = 'Send email';
        }
      }
    }
  );
}

// ============================================================
// AUTHORISED OFFICER DASHBOARD
// ============================================================

async function initOfficerDashboard() {

  if (
    !document.body.classList.contains(
      'page-officer-dashboard'
    )
  ) {
    return;
  }

  const tableBody =
    document.querySelector('#officer-applications');

  const message =
    document.querySelector('#officer-message');

  if (!tableBody) return;

  const result =
    await HLQ_API.getOfficerApplications();

  if (!result.ok) {

    tableBody.innerHTML = `
      <tr>
        <td colspan="7">
          <div class="notice warn">
            ${escapeHtml(result.error)}
          </div>
        </td>
      </tr>
    `;

    return;
  }

  const applications =
    result.data.applications || [];

    if (!applications.length) {

  tableBody.innerHTML = `
    <tr>
      <td colspan="7">
        No applications are currently assigned to you.
      </td>
    </tr>
  `;

  return;
}

tableBody.innerHTML =
  applications.map(application => {

    const status =
      application.ApplicationStatus || 'Pending';

    return `
      <tr>

        <td>
          APP-${application.ApplicationID}
        </td>

        <td>
          ${escapeHtml(application.ApplicantEmail || '—')}
        </td>

        <td>
          ${escapeHtml(application.OrganisationName || '—')}
        </td>

        <td>
          ${escapeHtml(application.ProjectName || '—')}
        </td>

        <td>
          <span class="status-pill ${
            status === 'Approved'
              ? 'status-approved'
              : status === 'Rejected'
                ? 'status-rejected'
                : 'status-waiting'
          }">
            ${escapeHtml(status)}
          </span>
        </td>

        <td>
          ${formatDate(application.CreatedAt)}
        </td>

        <td>

          ${
            status === 'Approved' ||
            status === 'Rejected'

            ? `
              <span class="help">
                Decision recorded
              </span>
            `

            : `
              <a
                href="officer-review.html?id=${application.ApplicationID}"
                class="hlq-btn hlq-btn-primary">
                Review
              </a>
            `
          }

        </td>

      </tr>
    `;

  }).join('');

    const exportButton =
  document.querySelector('#officerExportExcel');

exportButton?.addEventListener('click', () => {

  if (!applications.length) {
    showToast(
      'There are no applications assigned to you to export.'
    );
    return;
  }

  const headers = [
    'Application ID',
    'Applicant email',
    'Organisation name',
    'Organisation address',
    'Postcode',
    'Country',
    'Organisation type',
    'Non-profit',
    'Project',
    'Type of study',
    'Setting',
    'Demographic',
    'Geographical location',
    'Country of study',
    'LMIC status',
    'WHO region',
    'Start date',
    'End date',
    'Time point 1',
    'Time point 2',
    'Time point 3',
    'Total participants',
    'Scales',
    'Languages',
    'Authorised officer',
    'Authorised officer email',
    'Authorised officer title',
    'Status',
    'Draft',
    'Approval date',
    'Rejection reason',
    'Created',
    'Licence number',
    'Licence status',
    'Licence issued'
  ];

  const applicationRows =
    applications.map(row => [

      row.ApplicationID
        ? `APP-${row.ApplicationID}`
        : '',

      row.ApplicantEmail || '',
      row.OrganisationName || '',
      row.OrganisationAddress || '',
      row.Postcode || '',
      row.Country || '',
      row.OrganisationType || '',

      row.IsNonProfit == null
        ? ''
        : (row.IsNonProfit ? 'Yes' : 'No'),

      row.ProjectName || '',
      row.TypeOfStudy || '',
      row.Setting || '',
      row.Demographic || '',
      row.GeographicalLocation || '',
      row.CountryOfStudy || '',
      row.LMICStatus || '',
      row.WHORegion || '',

      row.StartDate
        ? String(row.StartDate).slice(0, 10)
        : '',

      row.EndDate
        ? String(row.EndDate).slice(0, 10)
        : '',

      row.TimePoint1 || '',
      row.TimePoint2 || '',
      row.TimePoint3 || '',
      row.TotalParticipants ?? '',
      row.WhichScales || '',
      row.Languages || '',
      row.AuthorisedOfficerName || '',
      row.AuthorisedOfficerEmail || '',
      row.AuthorisedOfficerTitle || '',

      row.ApplicationStatus === 'Approved'
        ? (row.LicenceNumber
            ? 'Licence issued'
            : 'Awaiting agreement signature')
        : (
            row.ApplicationStatus === 'Draft'
              ? 'Incomplete'
              : row.ApplicationStatus === 'Pending'
                ? 'Sent to authorised officer'
                : row.ApplicationStatus === 'ChangesRequested'
                  ? 'Changes requested'
                  : row.ApplicationStatus === 'Rejected'
                    ? 'Rejected'
                    : row.ApplicationStatus || ''
          ),

      row.IsDraft == null
        ? ''
        : (row.IsDraft ? 'Yes' : 'No'),

      row.ApprovalDate
        ? String(row.ApprovalDate).slice(0, 10)
        : '',

      row.RejectionReason || '',

      row.CreatedAt
        ? String(row.CreatedAt).slice(0, 10)
        : '',

      row.LicenceNumber || '',
      row.LicenceStatus || '',

      row.LicenceIssueDate
        ? String(row.LicenceIssueDate).slice(0, 10)
        : ''
    ]);

  const applicationsSheet =
    XLSX.utils.aoa_to_sheet([
      headers,
      ...applicationRows
    ]);

  // -----------------------------
  // SUMMARY
  // -----------------------------

  const total =
    applications.length;

  const draft =
    applications.filter(
      r => r.ApplicationStatus === 'Draft'
    ).length;

  const pending =
    applications.filter(
      r => r.ApplicationStatus === 'Pending'
    ).length;

  const changesRequested =
    applications.filter(
      r => r.ApplicationStatus === 'ChangesRequested'
    ).length;

  const approved =
    applications.filter(
      r => r.ApplicationStatus === 'Approved'
    ).length;

  const rejected =
    applications.filter(
      r => r.ApplicationStatus === 'Rejected'
    ).length;

  const licenceIssued =
    applications.filter(
      r => !!r.LicenceNumber
    ).length;

  const summaryRows = [
    ['HLQ Licence Application Summary', ''],

    ['Submitted date range', 'any date'],

    ['Total applications', total],

    ['', ''],

    ['Application status', 'Count'],

    ['Incomplete', draft],

    ['Sent to authorised officer', pending],

    ['Changes requested', changesRequested],

    ['Approved', approved],

    ['Rejected', rejected],

    ['Licence issued', licenceIssued]
  ];

  const summarySheet =
    XLSX.utils.aoa_to_sheet(summaryRows);

  summarySheet['!cols'] = [
    { wch: 32 },
    { wch: 25 }
  ];

  applicationsSheet['!cols'] =
    headers.map(header => ({
      wch: Math.max(
        15,
        Math.min(header.length + 4, 35)
      )
    }));

  // -----------------------------
  // CREATE WORKBOOK
  // -----------------------------

  const workbook =
    XLSX.utils.book_new();

  XLSX.utils.book_append_sheet(
    workbook,
    summarySheet,
    'Summary'
  );

  XLSX.utils.book_append_sheet(
    workbook,
    applicationsSheet,
    'Applications'
  );

  // -----------------------------
  // DOWNLOAD
  // -----------------------------

   XLSX.writeFile(
    workbook,
    `HLQ-officer-applications_${new Date()
      .toISOString()
      .slice(0, 10)}.xlsx`
  );
});
}

// ============================================================
// AUTHORISED OFFICER APPLICATION REVIEW
// ============================================================

async function initOfficerReview() {

  if (
    !document.body.classList.contains(
      'page-officer-review'
    )
  ) {
    return;
  }

  const panel =
    document.querySelector('#officer-review-panel');

  if (!panel) return;

  const id =
    Number(
      new URLSearchParams(location.search).get('id')
    );

  if (!id) {

    panel.innerHTML = `
      <div class="officer-review-error">
        No application was selected.
      </div>
    `;

    return;
  }

  const result =
    await HLQ_API.getOfficerApplication(id);

  if (!result.ok) {

    panel.innerHTML = `
      <div class="officer-review-error">
        ${escapeHtml(result.error)}
      </div>
    `;

    return;
  }

  const application =
    result.data.application;

  const status =
    application.ApplicationStatus || 'Pending';

  const statusClass =
    status === 'Approved'
      ? 'approved'
      : status === 'Rejected'
        ? 'rejected'
        : '';

  panel.innerHTML = `

    <div class="officer-review-card">

      <h2>
        APP-${application.ApplicationID}:
        ${escapeHtml(application.ProjectName || 'Untitled')}
        <span class="officer-review-status ${statusClass}">
          ${escapeHtml(status)}
        </span>
      </h2>

      <p class="officer-review-details">
        ${escapeHtml(application.OrganisationName || '—')}
        · applicant
        ${escapeHtml(application.ApplicantEmail || '—')}
      </p>

      ${
        status === 'Pending'
          ? `

            <label
              class="officer-review-label"
              for="officer-rejection-reason">
              Reason (needed to reject)
            </label>

            <textarea
              id="officer-rejection-reason"
              class="officer-review-reason"
              rows="4"
              placeholder="e.g. The study outline does not explain how the HLQ will be used."
            ></textarea>

            <div class="officer-review-actions">

              <button
                type="button"
                class="btn btn-primary"
                id="officer-approve-button">
                Approve &amp; email agreement
              </button>

              <button
                type="button"
                class="btn btn-quiet"
                id="officer-reject-button">
                Reject &amp; email reason
              </button>

            </div>

          `
          : `

            <p>
              This application has already been
              <strong>${escapeHtml(status)}</strong>.
            </p>

          `
      }

    </div>
  `;

  const approveButton =
    document.querySelector(
      '#officer-approve-button'
    );

  const rejectButton =
    document.querySelector(
      '#officer-reject-button'
    );

  const reasonBox =
    document.querySelector(
      '#officer-rejection-reason'
    );

  approveButton?.addEventListener(
    'click',
    async () => {

      const confirmed =
        confirm(
          `Approve application APP-${id}?`
        );

      if (!confirmed) return;

      approveButton.disabled = true;
      rejectButton.disabled = true;

      const result =
        await HLQ_API.officerUpdateApplicationStatus(
          id,
          {
            status: 'Approved'
          }
        );

      if (!result.ok) {

        alert(result.error);

        approveButton.disabled = false;
        rejectButton.disabled = false;

        return;
      }

      alert(
        'Application approved. The applicant has been emailed.'
      );

      location.href =
        'officer-dashboard.html';
    }
  );

  rejectButton?.addEventListener(
    'click',
    async () => {

      const reason =
        reasonBox.value.trim();

      if (!reason) {

        alert(
          'Please enter a reason for rejecting the application.'
        );

        reasonBox.focus();

        return;
      }

      const confirmed =
        confirm(
          `Reject application APP-${id}?`
        );

      if (!confirmed) return;

      approveButton.disabled = true;
      rejectButton.disabled = true;

      const result =
        await HLQ_API.officerUpdateApplicationStatus(
          id,
          {
            status: 'Rejected',
            rejection_reason: reason
          }
        );

      if (!result.ok) {

        alert(result.error);

        approveButton.disabled = false;
        rejectButton.disabled = false;

        return;
      }

      alert(
        'Application rejected. The applicant has been emailed.'
      );

      location.href =
        'officer-dashboard.html';
    }
  );
}

function initEmailTestingPanel() {

  const sendButton =
    document.querySelector('#sendTestEmail');

  const emailInput =
    document.querySelector('#testEmailTo');

  const typeSelect =
    document.querySelector('#testEmailType');

  const status =
    document.querySelector('#emailTestStatus');

  if (!sendButton || !emailInput || !typeSelect) {
    return;
  }

  HLQ_API.getEmailStatus()
    .then(result => {

      if (!result.ok) {
        return;
      }

      if (
        result.data.suggested_to &&
        !emailInput.value
      ) {
        emailInput.value =
          result.data.suggested_to;
      }
    });

  sendButton.addEventListener(
    'click',
    async () => {

      const to =
        emailInput.value.trim();

      const type =
        typeSelect.value;

      if (!to) {
        status.style.display = 'block';
        status.textContent =
          'Enter an email address.';
        return;
      }

      sendButton.disabled = true;
      sendButton.textContent =
        'Sending...';

      status.style.display = 'block';
      status.textContent =
        'Sending test email...';

      const result =
        await HLQ_API.sendTestEmail({
          to,
          type
        });

      sendButton.disabled = false;
      sendButton.textContent =
        'Send test email';

      if (!result.ok) {

        status.textContent =
          result.error ||
          'Test email failed.';

        return;
      }

      status.textContent =
        result.data.message ||
        'Test email sent successfully.';
    }
  );
}