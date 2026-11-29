import { invokeTool } from '@tasklet/tools/v2';
const connectionId='conn_REDACTED';
const grow='app_REDACTED_02', manage='app_REDACTED_01';
const t={lead:'tbl_REDACTED_21',pipeline:'tbl_REDACTED_22',consult:'tbl_REDACTED_23',contact:'tbl_REDACTED_02',case:'tbl_REDACTED_01'};
const email='test-inbox@example.com';
async function get(base:string,table:string,formula:string){
 const url=`https://api.airtable.com/v0/${base}/${table}?pageSize=100&filterByFormula=${encodeURIComponent(formula)}`;
 const r=await invokeTool({toolName:'remote_http_call',connectionId,args:{method:'GET',url}}); if(!r.ok) throw new Error(r.error); const x:any=await r.json(); return (x.body??x).records??[];
}
const [leads,pipes,contacts,cases]=await Promise.all([
 get(grow,t.lead,`{Email}='${email}'`),
 get(grow,t.pipeline,`{Zapier Lead Email}='${email}'`),
 get(manage,t.contact,`{Email}='${email}'`),
 get(manage,t.case,`ARRAYJOIN({Email (from Primary Client)})='${email}'`)
]);
const pick=(r:any,fs:string[])=>({id:r.id,createdTime:r.createdTime,...Object.fromEntries(fs.filter(f=>r.fields[f]!==undefined).map(f=>[f,r.fields[f]]))});
console.log(JSON.stringify({capturedAt:new Date().toISOString(),email,
 leads:leads.map((r:any)=>pick(r,['Lead Name','First Name','Last Name','Email','Lead Status','Conflict Check Name','Conflict Flagged','Conflict Match Details','Client Pipeline','Consultations'])),
 pipelines:pipes.map((r:any)=>pick(r,['Pipeline Record Name','Stage','Lead','Consultations','Zapier Record ID','Zapier Lead Email','BHuman Consultation Welcome Video URL'])),
 contacts:contacts.map((r:any)=>pick(r,['First Name','Last Name','Email','Related Cases','Cases'])),
 cases:cases.map((r:any)=>pick(r,['Case ID','Client Name','Primary Client','Grow Pipeline Record ID','Portal Project ID','BHuman Family Welcome Video URL','BHuman Farewell Video URL']))
},null,2));
