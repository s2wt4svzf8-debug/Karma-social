const report=require(process.argv[2]);
if(report.runtimeError)throw Error(report.runtimeError.message);
console.log('AUDIT',report.requestedUrl,JSON.stringify(Object.fromEntries(Object.entries(report.categories).map(([k,v])=>[k,v.score]))));
for(const [id,a] of Object.entries(report.audits)){
 if(['largest-contentful-paint','first-contentful-paint','total-blocking-time','cumulative-layout-shift','total-byte-weight','speed-index'].includes(id))console.log('METRIC',id,a.displayValue);
 if(a.score!==null && a.score<0.92 && !['manual','informative','notApplicable'].includes(a.scoreDisplayMode))console.log('FIX',id,a.displayValue||'',(a.details?.items||[]).slice(0,6).map(i=>i.node?.selector||i.url||i.label||'').join(',').slice(0,390));
}
