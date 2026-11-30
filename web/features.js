let signedInDoctor=null, speechSession=null;
const relativeDate=value=>{const day=new Date(value),today=new Date();day.setHours(0,0,0,0);today.setHours(0,0,0,0);const days=Math.round((today-day)/86400000);return days===0?'Today':days===1?'1 day ago':days>1?`${days} days ago`:day.toLocaleDateString()};
async function route(){
    document.querySelector('#toast').textContent='';
    speechSession?.stop();
    try {
        const state=await api('auth/status');
        signedInDoctor=state.doctor_id;
        document.body.classList.toggle('signed-out',!signedInDoctor);
        if(!signedInDoctor){showLogin(state.configured);return}
        document.querySelector('#doctor-name').textContent=signedInDoctor;
        const path=location.hash.slice(2);
        document.querySelectorAll('nav a').forEach(a=>{const active=a.hash===location.hash||(a.hash==='#/'&&(!path||path==='new'||path.startsWith('case/')||path.startsWith('edit/')));a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
        document.querySelector('#connection').textContent='Synthetic records only';
        if(location.hash==='#/activity'){await showActivity();return}
        if(location.hash==='#/connections'){showConnections();return}
        await renderRoute();
        enhanceScreen();
    } catch(error){notify(error.message)}
}
function showLogin(configured){
    main.innerHTML=`<section class="login-card"><a class="brand" href="#/">ATRIA</a><h1>${configured?'Welcome back':'Set up your workspace'}</h1><form id="login"><div class="field"><label for="doctor-id">Doctor ID</label><input id="doctor-id" name="doctor_id" autocomplete="username" pattern="[A-Za-z0-9_.\\-]+" aria-describedby="id-hint" minlength="2" maxlength="80" required><small id="id-hint">Use 2 to 80 letters, numbers, periods, underscores or hyphens.</small></div><div class="field"><label for="password">Password</label><input id="password" name="password" type="password" autocomplete="${configured?'current-password':'new-password'}" minlength="8" maxlength="128" required aria-describedby="password-hint"><small id="password-hint">Use 8 to 128 characters.</small></div><p id="login-error" role="alert"></p><button class="primary">${configured?'Sign in':'Create doctor ID'}</button></form><small>Synthetic records only</small></section>`;
    document.querySelector('#login').onsubmit=async event=>{event.preventDefault();event.submitter.disabled=true;try{await api('auth/'+(configured?'login':'setup'),Object.fromEntries(new FormData(event.target)));await route()}catch(error){document.querySelector('#login-error').textContent=error.message;event.submitter.disabled=false}};
}
function suggestionMarkup(result){return result.available?'<p>Unverified suggestions · Practitioner review required</p>'+result.suggestions.map(x=>`<p>${esc(x.text)}</p>${x.references.map(r=>`<p>${esc(r.work)} · ${esc(r.locator)}</p>`).join('')}`).join('')+(result.suggestions.length?'':'<p>No supported suggestions.</p>'):esc(result.message)}
function enhanceScreen(){
    const form=document.querySelector('#intake');
    if(form){
        for(const button of form.querySelectorAll('[data-exam]')){
            button.onclick=()=>form.querySelectorAll('[data-exam]').forEach(tab=>{
                const active=button===tab;
                tab.setAttribute('aria-pressed',String(active));
                document.getElementById(tab.dataset.exam+'-pane').hidden=!active;
            });
        }
        document.querySelector('#language').closest('.field').insertAdjacentHTML('beforebegin',`<div class="grid">${field('patient_id','Patient record number',draft.patient_id||'')}${field('height_cm','Height (cm)',draft.height_cm??'','number')}${field('weight_kg','Weight (kg)',draft.weight_kg??'','number')}<div class="field"><label for="blood_group">Blood group</label><select name="blood_group" id="blood_group"><option value="">Not known</option>${['A+','A-','B+','B-','AB+','AB-','O+','O-'].map(x=>`<option>${x}</option>`).join('')}</select></div></div>`);
        form.blood_group.value=draft.blood_group||'';
        for(const [name,max] of [['height_cm',300],['weight_kg',700]]){form[name].min='0.1';form[name].max=max;form[name].step='0.1'}
        document.querySelector('#note').insertAdjacentHTML('beforebegin','<div class="voice-actions"><button type="button" id="voice-start">Speak consultation</button><span id="voice-status" role="status">Type in English or Devanagari. Dictation depends on browser language support.</span></div>');
        document.querySelector('#voice-start').onclick=()=>startVoice(form);
    }
    document.querySelectorAll('.case small').forEach(el=>{const text=el.textContent;el.textContent=text.replace(' · Synthetic consultation','')});
    document.querySelectorAll('.case').forEach(async row=>{const id=row.querySelector('a').hash.split('/').pop();const date=window.caseDates?.[id];if(date)row.querySelector('small').textContent+=' · '+relativeDate(date)});
    const exportButton=document.querySelector('#export');
    if(exportButton){
        exportButton.textContent='Audit record (JSON)';
        exportButton.insertAdjacentHTML('beforebegin','<button id="document-download" class="small">Document</button>');
        document.querySelector('#document-download').onclick=async()=>{try{const c=await api('cases/'+location.hash.split('/').pop());downloadDocument(c)}catch(error){notify(error.message)}};
        exportButton.insertAdjacentHTML('afterend','<button id="followup" class="small">Follow-up</button>');
        document.querySelector('#followup').onclick=async()=>{try{const c=await api('cases/'+location.hash.split('/').pop());if(Object.keys(draft).length&&!confirm('Replace the current draft?'))return;const {alias,patient_id,language,blood_group}=c.intake;draft={alias,patient_id,language,blood_group};editing=null;persistDraft();location.hash='/new'}catch(error){notify(error.message)}};
        const references=[...document.querySelectorAll('details')].find(x=>x.querySelector('summary')?.textContent==='Classical references');
        if(references){references.insertAdjacentHTML('beforeend','<p><button id="reference-suggestions">AyurParam suggestions</button></p><div id="reference-output" role="status"></div>');document.querySelector('#reference-suggestions').onclick=async event=>{event.target.disabled=true;const output=document.querySelector('#reference-output');output.textContent='Checking references…';try{const result=await api('cases/'+location.hash.split('/').pop()+'/recommendations',{});output.innerHTML=suggestionMarkup(result);if(result.available){await route();notify('Suggestions added. Review again before saving.')}}catch(error){output.textContent=error.message}finally{event.target.disabled=false}}}
        const stored=window.activeCase?.analysis?.recommendations;if(stored&&references)document.querySelector('#reference-output').innerHTML=suggestionMarkup(stored);
    }
}
function downloadDocument(c){
    const d=c.intake;
    const text=['ATRIA | Consultation',`Doctor: ${signedInDoctor}`,`Date: ${new Date(c.created).toLocaleString()}`,`Patient: ${d.alias}`,`Patient record number: ${d.patient_id||'Not recorded'}`,`Age: ${d.age}`,`Height: ${d.height_cm??'Not recorded'} cm`,`Weight: ${d.weight_kg??'Not recorded'} kg`,`Blood group: ${d.blood_group||'Not recorded'}`,'','PATIENT NOTES',d.note,'','MEDICAL HISTORY',`Medicines: ${d.medicines||'Not confirmed'}`,`Allergies: ${d.allergies||'Not confirmed'}`,`Pregnancy: ${d.pregnancy}`,`Last menstrual period: ${d.last_period||'Not recorded'}`,`Previous surgeries: ${d.surgical_history||'Not recorded'}`,`General examination: ${d.general_exam||'Not recorded'}`,`Systemic / specific examination: ${d.systemic_exam||'Not recorded'}`,`Referral needed: ${d.referral?'Yes':'No'}`,'','AYURVEDIC ASSESSMENT',d.assessment_note||'Not recorded',...Object.entries(d.assessment||{}).filter(([,v])=>v).map(([k,v])=>`${k}: ${v}`),'',...(c.analysis?['SAFETY REVIEW',c.analysis.safety.status,...c.analysis.safety.alerts.map(safetyMessage), ...(c.analysis.summary?['','UNVERIFIED SUMMARY',c.analysis.summary]:[])]:[]),...(c.analysis?.recommendations?['','UNVERIFIED REFERENCE SUGGESTIONS',...c.analysis.recommendations.suggestions.flatMap(x=>[x.text,...x.references.map(r=>r.work+' | '+r.locator+' | '+r.provenance)])]:[]),...(c.review?['','PRACTITIONER DECISION',decisionLabel(c.review.decision),c.review.rationale]:[]),'','Synthetic consultation | Prototype'].join('\n');
    const url=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download=`consultation-${c.id}.txt`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function startVoice(form){
    const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!Recognition){notify('Voice entry is unavailable in this browser. You can type the notes.');return}
    const dialog=document.createElement('dialog');dialog.className='voice-dialog';
    dialog.innerHTML='<form method="dialog"><button class="small close-dialog" aria-label="Close voice consultation">Close</button></form><h2>Speak your consultation</h2><p class="muted">Your browser may process speech online. Use synthetic details.</p><p id="voice-question"></p><p id="transcript" class="prose" aria-live="polite"></p><p id="mic-state" role="status"></p><div class="actions"><button id="mic-toggle" class="primary">Start speaking</button><button id="voice-next">Next</button></div>';
    document.body.append(dialog);dialog.showModal();
    const questions=[['note','Describe the symptoms, duration and patient history.'],['medicines','What medicines is the patient taking?'],['allergies','What allergies are known?'],['assessment_note','Describe your Ayurvedic assessment and observations.']];
    let index=0,listening=false,base='',accepted='',recognition=null;
    const state=dialog.querySelector('#mic-state'),mic=dialog.querySelector('#mic-toggle');
    function stop(){recognition?.stop();window.speechSynthesis?.cancel()}
    speechSession={stop:()=>{stop();dialog.close()}};
    function ask(){dialog.querySelector('#voice-question').textContent=questions[index][1];dialog.querySelector('#transcript').textContent='';dialog.querySelector('#voice-next').textContent=index===questions.length-1?'Done':'Next';if(window.speechSynthesis){const utterance=new SpeechSynthesisUtterance(questions[index][1]);utterance.lang='en-IN';speechSynthesis.speak(utterance)}}
    mic.onclick=()=>{if(listening){recognition.stop();return}window.speechSynthesis?.cancel();recognition=new Recognition();recognition.lang=({en:'en-IN',hi:'hi-IN',sa:'sa-IN'})[form.language.value];recognition.continuous=true;recognition.interimResults=true;
        const [target]=questions[index];const input=target==='assessment'?form.note:form[target];base=input.value;accepted='';
        recognition.onstart=()=>{listening=true;mic.textContent='Stop speaking';state.textContent='Listening…'};
        recognition.onresult=event=>{let interim='';for(let i=event.resultIndex;i<event.results.length;i++){const text=event.results[i][0].transcript;if(event.results[i].isFinal)accepted+=(accepted?' ':'')+text;else interim+=text}dialog.querySelector('#transcript').textContent=accepted+(interim?' '+interim:'');if(accepted){input.value=base+(base?'\n':'')+(target==='assessment'?'Assessment: ':'')+accepted;input.dispatchEvent(new Event('input',{bubbles:true}))}};
        recognition.onerror=event=>{state.textContent=event.error==='not-allowed'?'Microphone access was denied. Allow it in browser settings.':'Dictation is unavailable or paused for this language. Try again or type your notes.'};
        recognition.onend=()=>{listening=false;mic.textContent='Start speaking';if(state.textContent==='Listening…')state.textContent='Recorded. Check the words before continuing.'};
        try{recognition.start()}catch{state.textContent='Could not start the microphone. Please try again.'}
    };
    dialog.querySelector('#voice-next').onclick=()=>{if(listening){state.textContent='Stop speaking before continuing.';return}if(index===questions.length-1){dialog.close();return}index++;ask()};
    dialog.onclose=()=>{stop();speechSession=null;dialog.remove();document.querySelector('#voice-start')?.focus()};ask();
}
function chart(rows,label,unit=''){
    if(!rows.length)return '<p class="muted">No recorded data yet.</p>';
    const width=720,height=200,pad=35,max=Math.max(...rows.map(x=>x.value),1),spacing=(width-pad*2)/Math.max(rows.length-1,1);
    const points=rows.map((x,i)=>`${pad+i*spacing},${height-pad-x.value/max*(height-pad*2)}`).join(' ');
    return `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(label)}"><text x="4" y="${pad}" font-size="12">${max}</text><text x="4" y="${height-pad}" font-size="12">0</text><line x1="${pad}" y1="${height-pad}" x2="${width-pad}" y2="${height-pad}" stroke="#ded6e2"/><polyline points="${points}" fill="none" stroke="#6c437d" stroke-width="3"/>${rows.map((x,i)=>`<circle cx="${pad+i*spacing}" cy="${height-pad-x.value/max*(height-pad*2)}" r="5" fill="#6c437d"><title>${esc(x.date)}: ${x.value} ${unit}</title></circle>`).join('')}<text x="${pad}" y="${height-8}" font-size="12">${esc(rows[0].date)}</text><text x="${width-pad}" y="${height-8}" text-anchor="end" font-size="12">${rows.length>1?esc(rows[rows.length-1].date):''}</text></svg><details><summary>View values</summary><table><thead><tr><th>Date</th><th>${esc(label)}</th></tr></thead><tbody>${rows.map(x=>`<tr><td>${esc(x.date)}</td><td>${x.value} ${unit}</td></tr>`).join('')}</tbody></table></details>`;
}
async function showActivity(){
    const cases=await api('cases'),daily={};
    const today=new Date();today.setHours(12,0,0,0);for(let i=13;i>=0;i--){const date=new Date(today);date.setDate(date.getDate()-i);daily[date.toLocaleDateString('en-CA')]=0}
    cases.forEach(c=>{const key=new Date(c.created).toLocaleDateString('en-CA');if(key in daily)daily[key]++});
    const patientIds=[...new Set(cases.map(c=>c.intake.patient_id).filter(Boolean))].sort();
    main.innerHTML=`<h1>Daily activity</h1><section class="panel"><h2>Consultations · Last 14 days</h2>${chart(Object.entries(daily).map(([date,value])=>({date,value})),'Consultations')}</section><section class="panel"><h2>Patient progress</h2><div class="field"><label for="patient-select">Patient record number</label><select id="patient-select"><option value="">Choose patient</option>${patientIds.map(id=>`<option>${esc(id)}</option>`).join('')}</select></div><div id="patient-progress"><p class="muted">Use the same patient record number for each follow-up.</p></div></section>`;
    document.querySelector('#patient-select').onchange=event=>{const visits=cases.filter(c=>c.intake.patient_id===event.target.value).sort((a,b)=>a.created.localeCompare(b.created));const weights=visits.filter(c=>c.intake.weight_kg!=null).map(c=>({date:new Date(c.created).toLocaleDateString(),value:c.intake.weight_kg}));document.querySelector('#patient-progress').innerHTML=event.target.value?`<h3>Weight (kg)</h3>${chart(weights,'Weight','kg')}<h3>Visits</h3>${visits.reverse().map(c=>`<p><a href="#/case/${c.id}">${esc(new Date(c.created).toLocaleDateString())} · ${relativeDate(c.created)}</a></p>`).join('')}`:'<p class="muted">Choose a patient.</p>'};
}
function showConnections(){main.innerHTML='<h1>Connections</h1><section class="panel"><h2>Excel workbook</h2><p class="muted">Waiting for your workbook link.</p><span class="pill">Not connected</span></section><section class="panel"><h2>SMS</h2><button disabled>Coming later</button></section>'}
document.querySelector('#signout').onclick=async()=>{try{await api('auth/logout',{});draft={};editing=null;persistDraft();window.activeCase=null;window.caseDates={};location.hash='/';await route()}catch(error){notify(error.message)}};

document.querySelector('.skip').addEventListener('click', event => {
    event.preventDefault();
    main.focus();
    main.scrollIntoView();
});
