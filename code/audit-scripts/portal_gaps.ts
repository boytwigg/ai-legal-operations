import { invokeTool } from '@tasklet/tools/v2';
const base='app_REDACTED_01', t='tbl_REDACTED_01';
const formula=encodeURIComponent("AND({Portal Project ID}='', IS_AFTER(LAST_MODIFIED_TIME(), DATEADD(TODAY(),-45,'days')))");
const fields=['Case Name','Case Stage','Portal Project ID','Contact Name (from Primary Client)','Email (from Primary Client)','Grow Pipeline Record ID','Last Modified'].map(f=>'fields%5B%5D='+encodeURIComponent(f)).join('&');
const r=await invokeTool({toolName:'remote_http_call',connectionId:'conn_REDACTED',args:{url:`https://api.airtable.com/v0/${base}/${t}?filterByFormula=${formula}&${fields}&pageSize=50`,method:'GET'}});
if(!r.ok) throw new Error(r.error);
const j:any=await r.json();
const body=j.body? (typeof j.body==='string'?JSON.parse(j.body):j.body):j;
if(!body.records){console.log(JSON.stringify(j).slice(0,500));process.exit();}
for(const rec of body.records){const f=rec.fields; console.log(rec.id,'|',f['Case Name'],'|',f['Case Stage'],'| name:',JSON.stringify(f['Contact Name (from Primary Client)']),'| email:',f['Email (from Primary Client)']?'yes':'NO','| grow:',f['Grow Pipeline Record ID']||'','|',f['Last Modified']);}
console.log('count',body.records.length);
