const HLQ_API = {
  baseUrl:
    localStorage.getItem('hlqApiBase') ||
    '/api',

  TOKEN_KEY: 'hlqAccessToken',
CSRF_STORAGE_KEY: 'hlqCsrfToken',
CSRF_TOKEN: sessionStorage.getItem('hlqCsrfToken'),

  getToken() {
    return localStorage.getItem(this.TOKEN_KEY);
  },

  setToken(token) {
    if (token) {
      localStorage.setItem(this.TOKEN_KEY, token);
    }
  },

  clearToken() {
  localStorage.removeItem(this.TOKEN_KEY);
  sessionStorage.removeItem(this.CSRF_STORAGE_KEY);
  this.CSRF_TOKEN = null;
},

  isLoggedIn() {
    return !!localStorage.getItem('hlqUser');
},

  async request(path, options = {}) {

  const method = (options.method || 'GET').toUpperCase();

  const token = this.getToken();

  const headers = {
    'Content-Type': 'application/json',
    ...(token
      ? { 'Authorization': `Bearer ${token}` }
      : {}),
    ...(options.headers || {})
  };

  // Get the current CSRF token before every state-changing request
  if (
    ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method) &&
    path !== '/auth/csrf'
  ) {
    try {
      const csrfResponse = await fetch(
        this.baseUrl + '/auth/csrf',
        {
          method: 'GET',
          credentials: 'include'
        }
      );

      const csrfData = await csrfResponse.json();

      if (csrfResponse.ok && csrfData.csrf_token) {

        this.CSRF_TOKEN = csrfData.csrf_token;

        sessionStorage.setItem(
          this.CSRF_STORAGE_KEY,
          csrfData.csrf_token
        );

        headers['X-CSRF-Token'] = csrfData.csrf_token;
      }
    } catch (error) {
      console.error(
        'Unable to obtain CSRF token:',
        error
      );
    }
  }

  try {

    const response = await fetch(
      this.baseUrl + path,
      {
        ...options,
        headers,
        credentials: 'include'
      }
    );

    const data =
      await response.json().catch(() => ({}));

    if (!response.ok) {

      if (response.status === 401) {

        this.clearToken();

        sessionStorage.setItem(
          'hlqReturnTo',
          `${window.location.pathname}${window.location.search}`
        );

        window.location.href = 'login.html';

        return {
          ok: false,
          error: 'Your session has expired. Please log in again.',
          live: false
        };
      }

      throw new Error(
        data.message ||
        data.error ||
        `Request failed (${response.status})`
      );
    }

    return {
      ok: true,
      data,
      live: true
    };

  } catch (error) {

    console.warn(
      'HLQ API unavailable:',
      error.message
    );

    return {
      ok: false,
      error: error.message,
      live: false
    };
  }
},

  // =========================
  // Authentication
  // =========================

  register(payload) {
    return this.request(
      '/register',
      {
        method: 'POST',
        body: JSON.stringify(payload)
      }
    );
  },


    async login(payload) {
  const result = await this.request(
    '/login',
    {
      method: 'POST',
      body: JSON.stringify(payload)
    }
  );

  if (result.live && result.data) {

  if (result.data.access_token) {
    this.setToken(result.data.access_token);
  }

  localStorage.setItem(
    'hlqUser',
    JSON.stringify(result.data.user || {})
  );

  const csrfResponse = await fetch(
      this.baseUrl + '/auth/csrf',
      {
        method: 'GET',
        credentials: 'include'
      }
    );

    const csrfData = await csrfResponse.json();

    if (csrfResponse.ok && csrfData.csrf_token) {
      this.CSRF_TOKEN = csrfData.csrf_token;

      sessionStorage.setItem(
        this.CSRF_STORAGE_KEY,
        csrfData.csrf_token
      );
    }
  }

  return result;
},



  logout() {
    this.clearToken();
    localStorage.removeItem('hlqUser');
  },

  getProfile() {
    return this.request('/profile');
  },

  // =========================
  // Reference data
  // =========================

  getLanguages() {
    return this.request('/languages');
  },

  // =========================
  // Applications
  // =========================

  submitApplication(payload) {
    return this.request(
      '/application',
      {
        method: 'POST',
        body: JSON.stringify(payload)
      }
    );
  },

  saveDraft(payload) {
    return this.request(
      '/application',
      {
        method: 'POST',
        body: JSON.stringify({
          ...payload,
          is_draft: true
        })
      }
    );
  },

  getMyDrafts() {
    return this.request('/applications/drafts');
  },

  getMyApplications() {
  return this.request('/applications');
},

  getDraftApplication(id) {
    return this.request(
      `/application/${id}/draft`
    );
  },

  updateDraftApplication(id, payload) {
    return this.request(
      `/application/${id}/draft`,
      {
        method: 'PUT',
        body: JSON.stringify(payload)
      }
    );
  },

  getApplication(id) {
    return this.request(
      `/application/${id}`
    );
  },

  // =========================
  // Agreement / Licence
  // =========================

    acceptAgreement(applicationId, payload) {
    return this.request(
      `/application/${applicationId}/signature`,
      {
        method: 'POST',
        body: JSON.stringify(payload)
      }
    );
  },

  signAgreement(applicationId, payload) {
  return this.request(
    `/application/${applicationId}/signature`,
    {
      method: 'POST',
      body: JSON.stringify(payload)
    }
  );
},

    downloadLicence(applicationId, licenceNumber) {
    const token = this.getToken();

    return fetch(
      `${this.baseUrl}/application/${applicationId}/licence.pdf`,
      {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      }
    )
    .then(async response => {

      if (!response.ok) {
        const data =
          await response.json().catch(() => ({}));

        throw new Error(
          data.message ||
          data.error ||
          `Download failed (${response.status})`
        );
      }

      return response.blob();
    })
    .then(blob => {

      const url =
        window.URL.createObjectURL(blob);

      const link =
        document.createElement('a');

      link.href = url;

      link.download =
        `HLQ-Licence-${licenceNumber}.pdf`;

      document.body.appendChild(link);

      link.click();

      link.remove();

      window.URL.revokeObjectURL(url);

      return {
        ok: true
      };
    })
    .catch(error => {

      console.error(
        'Licence download error:',
        error
      );

      return {
        ok: false,
        error: error.message
      };
    });
  },

  resendLicence(applicationId) {
    return this.request(
      `/application/${applicationId}/resend-licence`,
      {
        method: 'POST'
      }
    );
  },



  // =========================
  // Admin
  // =========================

  getAdminApplications() {
    return this.request(
      '/admin/applications'
    );
  },

  getAdminApplication(id) {
  return this.request(
    `/admin/application/${id}`
  );
},
getOfficerApplications(){
  return this.request('/officer/applications');
},

getOfficerApplication(id){
  return this.request(`/officer/application/${id}`);
},

officerUpdateApplicationStatus(id, payload){
  return this.request(
    `/officer/application/${id}/status`,
    {
      method: 'PUT',
      body: JSON.stringify(payload)
    }
  );
},

  approveApplication(id) {
    return this.request(
      `/application/${id}/status`,
      {
        method: 'PUT',
        body: JSON.stringify({
          status: 'Approved'
        })
      }
    );
  },

  rejectApplication(id, reason) {
    return this.request(
      `/application/${id}/status`,
      {
        method: 'PUT',
        body: JSON.stringify({
          status: 'Rejected',
          rejection_reason: reason
        })
      }
    );
  },

  adminUpdateApplication(id, payload) {
    return this.request(
      `/admin/application/${id}`,
      {
        method: 'PUT',
        body: JSON.stringify(payload)
      }
    );
  },

  sendEmail(id, payload) {
  return this.request(
    `/admin/application/${id}/email`,
    {
      method: 'POST',
      body: JSON.stringify(payload)
    }
  );
},

previewEmail(id, payload) {
  return this.request(
    `/admin/application/${id}/email/preview`,
    {
      method: 'POST',
      body: JSON.stringify(payload)
    }
  );
},

getEmailHistory(id) {
  return this.request(
    `/admin/application/${id}/emails`
  );
},

  // Backwards-compatible dashboard function
  getEmailStatus() {
    return this.request(
      '/admin/email/status',
      {
        method: 'GET'
      }
    );
  },

  sendTestEmail(payload) {
    return this.request(
      '/admin/email/test',
      {
        method: 'POST',
        body: JSON.stringify(payload)
      }
    );
  },

  getDashboard() {
    return this.getMyApplications();
  }
};
