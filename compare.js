'use strict';
// Educational implementation of published scoring factors for fictional adult records.
// Not the official STOP-Bang questionnaire, and not a clinical screening implementation.
function comparePublishedFactors(d) {
  const stop=Number(d.snore==='loud')+Number(d.tired==='yes')+Number(d.observed==='yes')+Number(d.pressure==='yes')+Number(d.bmi==='gt35')+Number(d.age!=='18-50')+Number(d.neck!=='lt40')+Number(d.sex==='male');
  const nosas=Number(d.neck==='gt40')*4+(d.bmi==='25-30'?3:['30-35','gt35'].includes(d.bmi)?5:0)+Number(d.snore!=='none')*2+Number(d.age==='56+')*4+Number(d.sex==='male')*2;
  return {stop,nosas};
}
(function(){
  if(typeof document==='undefined')return;
  const $=id=>document.getElementById(id), form=$('comparison-form');if(!form)return;
  const ids=['snore','tired','observed','pressure','age','bmi','neck','sex'];
  const profiles={a:['none','no','no','no','18-50','lt25','lt40','female'],b:['loud','yes','yes','no','51-55','25-30','eq40','male'],c:['loud','yes','yes','yes','56+','gt35','gt40','male']};
  const clear=()=>{$('compare-empty').hidden=false;$('compare-results').hidden=true;$('stop-fill').style.width='0';$('nosas-fill').style.width='0';};
  $('case').addEventListener('change',()=>{clear();const p=profiles[$('case').value];if(p)ids.forEach((id,i)=>$(id).value=p[i]);});
  ids.forEach(id=>$(id).addEventListener('change',()=>{$('case').value='custom';clear();}));
  $('compare-ecg').addEventListener('change',clear);
  $('reset-compare').addEventListener('click',()=>{form.reset();clear();});
  form.addEventListener('submit',e=>{
    e.preventDefault();if(!form.reportValidity())return;
    const data=Object.fromEntries(ids.map(id=>[id,$(id).value]));
    const {stop,nosas}=comparePublishedFactors(data);
    const scenario=$('compare-ecg').value, vectors=sampleVectors(ecgModel,scenario);
    const score=scoreVector(vectors[scenario==='center'?0:scenario==='wave'?8:29],ecgModel).score;
    $('stop-value').textContent=String(stop);$('nosas-value').textContent=String(nosas);$('ai-value').textContent=score.toFixed(3);
    $('ai-scenario').textContent='Independent input: '+$('compare-ecg').selectedOptions[0].textContent+'.';
    $('compare-empty').hidden=true;$('compare-results').hidden=false;
    requestAnimationFrame(()=>{$('stop-fill').style.width=(stop/8*100)+'%';$('nosas-fill').style.width=(nosas/17*100)+'%';});
    if(matchMedia('(max-width:780px)').matches)$('compare-results').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});
  });
})();
