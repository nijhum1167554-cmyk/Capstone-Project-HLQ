
// PAMUDI: Sprint 4 — connected to the real Flask backend
// (Capstone-Project-HLQ-backend-Nijhum). Paths, payload shapes and the
// approve/reject/status contract below now match backend/routes/*.py
// exactly. request() still falls back to {live:false} on any network/API
// failure so every page keeps working as a local-only prototype when no
// backend is running.
const HLQ_API={
  baseUrl: localStorage.getItem('hlqApiBase') || 'http://localhost:5000/api',
  TOKEN_KEY: 'hlqAccessToken',

  getToken(){return localStorage.getItem(this.TOKEN_KEY)},
  setToken(token){if(token)localStorage.setItem(this.TOKEN_KEY,token);},
  clearToken(){localStorage.removeItem(this.TOKEN_KEY);},
  isLoggedIn(){return !!this.getToken()},

  async request(path,options={}){
    const token=this.getToken();
    const headers={
      'Content-Type':'application/json',
      ...(token?{'Authorization':`Bearer ${token}`}:{}),
      ...(options.headers||{})
    };
    try{
      const response=await fetch(this.baseUrl+path,{...options,headers});
      const data=await response.json().catch(()=>({}));
      if(!response.ok) throw new Error(data.message||data.error||`Request failed (${response.status})`);
      return {ok:true,data,live:true};
    }catch(error){
      console.warn('HLQ API unavailable; using demo fallback:',error.message);
      return {ok:false,error:error.message,live:false};
    }
  },

  // ---- Auth ----
  register(payload){return this.request('/register',{method:'POST',body:JSON.stringify(payload)})},
  async login(payload){
    const result=await this.request('/login',{method:'POST',body:JSON.stringify(payload)});
    if(result.live && result.data && result.data.access_token){
      this.setToken(result.data.access_token);
      localStorage.setItem('hlqUser',JSON.stringify(result.data.user||{}));
    }
    return result;
  },
  logout(){this.clearToken();localStorage.removeItem('hlqUser');},
  getProfile(){return this.request('/profile')},

  // ---- Reference data ----
  getLanguages(){return this.request('/languages')},

  // ---- Applications ----
  submitApplication(payload){return this.request('/application',{method:'POST',body:JSON.stringify(payload)})},
  saveDraft(payload){return this.request('/application',{method:'POST',body:JSON.stringify({...payload,is_draft:true})})},
  getMyDrafts(){return this.request('/applications/drafts')},
  getMyApplications(){return this.request('/applications/mine')},
  getDraftApplication(id){return this.request(`/application/${id}/draft`)},
  updateDraftApplication(id,payload){return this.request(`/application/${id}/draft`,{method:'PUT',body:JSON.stringify(payload)})},
  getApplication(id){return this.request(`/application/${id}`)},

  // ---- Agreement / licence ----
  acceptAgreement(applicationId,payload){
    return this.request(`/application/${applicationId}/signature`,{method:'POST',body:JSON.stringify(payload)});
  },
  issueLicence(applicationId){return this.request(`/licence/${applicationId}`,{method:'POST'})},

  // ---- Admin ----
  getAdminApplications(){return this.request('/admin/applications')},
  // status must be 'Approved' or 'Rejected' — matches PUT /api/application/<id>/status
  approveApplication(id){return this.request(`/application/${id}/status`,{method:'PUT',body:JSON.stringify({status:'Approved'})})},
  rejectApplication(id,reason){return this.request(`/application/${id}/status`,{method:'PUT',body:JSON.stringify({status:'Rejected',rejection_reason:reason})})},
  adminUpdateApplication(id,payload){return this.request(`/admin/application/${id}`,{method:'PUT',body:JSON.stringify(payload)})},

  // Backwards-compatible alias used by earlier prototype pages.
  getDashboard(){return this.getMyApplications()}
};
