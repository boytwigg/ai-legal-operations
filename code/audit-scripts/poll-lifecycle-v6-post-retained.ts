import { invokeTool } from '@tasklet/tools/v2';
import { readFile, writeFile } from 'node:fs/promises';
const connectionId='conn_REDACTED';
const statePath='/workspace/lifecycle-audit-v6-state.json';
const state=JSON.parse(await readFile(statePath,'utf8'));
const base='app_REDACTED_01', contacts='tbl_REDACTED_02', cases='tbl_REDACTED_01';
async function list(table:string,formula:string){const url=`https://api.airtable.com/v0/${base}/${table}?pageSize=100&filterByFormula=${encodeURIComponent(formula)}`;const r=await invokeTool({toolName:'remote_http_call',connectionId,args:{method:'GET',url}});if(!r.ok)throw new Error(r.error);const x:any=await r.json();return (x.body??x).records??[];}
const started=Date.now(); let cs:any[]=[],ks:any[]=[];
while(Date.now()-started<290000){
 [cs,ks]=await Promise.all([list(contacts,`{Email}='${state.email}'`),list(cases,`{Grow Pipeline Record ID}='${state.grow.pipelineId}'`)]);
 if(ks.length===1 && ks[0].fields['Portal Project ID']) break;
 await new Promise(r=>setTimeout(r,10000));
}
const pick=(r:any,fs:string[])=>({id:r.id,createdTime:r.createdTime,...Object.fromEntries(fs.filter(f=>r.fields[f]!==undefined).map(f=>[f,r.fields[f]]))});
const out={capturedAt:new Date().toISOString(),elapsedSeconds:Math.round((Date.now()-started)/1000),
 contactCount:cs.length,contacts:cs.map(r=>pick(r,['First Name','Last Name','Email','Contact Type','Related Cases','Cases'])),
 caseCount:ks.length,cases:ks.map(r=>pick(r,['Case ID','Case Type','Matter Description','Primary Client','Client Name','Matter Type','Status','Case Stage','Practice Area','Grow Pipeline Record ID','Portal Project ID','BHuman First Name','BHuman Family Welcome Video URL','BHuman Farewell Video URL']))};
state.postRetained=out; await writeFile(statePath,JSON.stringify(state,null,2));
console.log(JSON.stringify(out,null,2));
