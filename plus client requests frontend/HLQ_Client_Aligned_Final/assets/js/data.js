
// PAMUDI: new file — client-side "fake database" for the Sprint 2/3 prototype. Backed by
// localStorage so admin-dashboard.html and dashboard.html share the same in-browser
// application records until a real backend/database is connected.
// Covers items: (1) authorised officer data structure, (5) approval/rejection workflow,
// (6) temporary unique licence-number generation.
const HLQ_DATA = {
  STORAGE_KEY: 'hlqApplications',

  seedRecords() {
    return [
      {
        id: 'L24039',
        licenceNumber: 'L24039',
        organisation: 'The University of Adelaide',
        projectName: 'The impact of health interventions',
        typeOfStudy: 'Longitudinal survey',
        countryOfStudy: 'Australia',
        language: 'English',
        applicantAuthorisedOfficer: { name: 'Joe Bloggs', role: 'Research Manager', institution: 'The University of Adelaide', email: 'joe.bloggs@adelaide.edu.au' },
        chiefInvestigator: 'Sam Smith',
        reviewingAuthorisedOfficer: { name: 'Dr. Priya Nair', email: 'hlq-licensing@latrobe.edu.au', decision: 'approved', decisionDate: '2026-08-12', comments: '' },
        agreementStatus: 'Returned',
        status: 'Issued',
        submittedAt: '2026-07-30'
      },
      {
        id: 'HLQ-S2-0002',
        licenceNumber: '',
        organisation: 'Example Health Institute',
        projectName: 'Community health access',
        typeOfStudy: 'Population-based survey',
        countryOfStudy: 'India',
        language: 'English',
        applicantAuthorisedOfficer: { name: 'Maya Singh', role: 'Programme Lead', institution: 'Example Health Institute', email: 'maya.singh@examplehealth.org' },
        chiefInvestigator: 'Dr A. Brown',
        reviewingAuthorisedOfficer: { name: '', email: '', decision: 'pending', decisionDate: '', comments: '' },
        agreementStatus: 'Sent',
        status: 'Agreement sent',
        submittedAt: '2026-08-20'
      }
    ];
  },

  seed() {
    if (!localStorage.getItem(this.STORAGE_KEY)) {
      localStorage.setItem(this.STORAGE_KEY, JSON.stringify(this.seedRecords()));
    }
  },

  list() {
    this.seed();
    return JSON.parse(localStorage.getItem(this.STORAGE_KEY) || '[]');
  },

  get(id) {
    return this.list().find(r => r.id === id) || null;
  },

  save(record) {
    const records = this.list();
    const i = records.findIndex(r => r.id === record.id);
    if (i >= 0) records[i] = record; else records.push(record);
    localStorage.setItem(this.STORAGE_KEY, JSON.stringify(records));
    return record;
  },

  // PAMUDI: item 6 — temporary, client-generated licence number. Unique only within this
  // browser's localStorage — a real, authoritative number must be issued by the backend
  // once it exists (see docs/EMAIL-WORKFLOW.md).
  generateLicenceNumber() {
    const existing = new Set(this.list().map(r => r.licenceNumber).filter(Boolean));
    const today = new Date();
    const datePart = today.toISOString().slice(0, 10).replace(/-/g, '');
    let candidate;
    do {
      const rand = Math.random().toString(36).slice(2, 6).toUpperCase();
      candidate = `HLQ-TEMP-${datePart}-${rand}`;
    } while (existing.has(candidate));
    return candidate;
  },

  // PAMUDI: item 5 — authorised officer approval/rejection workflow (frontend prototype).
  approve(id, reviewingOfficer = {}) {
    const record = this.get(id);
    if (!record) return null;
    record.licenceNumber = record.licenceNumber || this.generateLicenceNumber();
    record.status = 'Issued';
    record.reviewingAuthorisedOfficer = {
      ...record.reviewingAuthorisedOfficer,
      ...reviewingOfficer,
      decision: 'approved',
      decisionDate: new Date().toISOString().slice(0, 10)
    };
    return this.save(record);
  },

  reject(id, reason, reviewingOfficer = {}) {
    const record = this.get(id);
    if (!record) return null;
    record.status = 'Rejected';
    record.reviewingAuthorisedOfficer = {
      ...record.reviewingAuthorisedOfficer,
      ...reviewingOfficer,
      decision: 'rejected',
      decisionDate: new Date().toISOString().slice(0, 10),
      comments: reason || ''
    };
    return this.save(record);
  }
};
