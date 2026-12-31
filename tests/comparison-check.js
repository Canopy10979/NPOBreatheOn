function assert(x,m){if(!x)throw Error(m);}
function profile(snore,tired,observed,pressure,age,bmi,neck,sex){return {snore,tired,observed,pressure,age,bmi,neck,sex};}
const a=comparePublishedFactors(profile('none','no','no','no','18-50','lt25','lt40','female'));assert(a.stop===0&&a.nosas===0,'minimum');
const b=comparePublishedFactors(profile('loud','yes','yes','no','51-55','25-30','eq40','male'));assert(b.stop===6&&b.nosas===7,'edge profile');
const c=comparePublishedFactors(profile('loud','yes','yes','yes','56+','gt35','gt40','male'));assert(c.stop===8&&c.nosas===17,'maximum');
const d=comparePublishedFactors(profile('some','no','no','no','56+','30-35','gt40','female'));assert(d.stop===2&&d.nosas===15,'distinct cutoffs');
assert(Math.abs(scoreVector(sampleVectors(ecgModel,'center')[0],ecgModel).score+0.2738052956456683)<1e-12,'actual model');
for(const mode of ['center','wave','perturb'])assert(sampleVectors(ecgModel,mode).every(v=>Number.isFinite(scoreVector(v,ecgModel).score)),'finite');
(typeof print==='function'?print:console.log)('PASS: STOP-Bang 0/8, 6/8, 8/8; NoSAS 0/17, 7/17, 17/17; exact boundary differences and original estimator verified.');
