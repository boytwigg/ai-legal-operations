import { invokeTool } from '@tasklet/tools/v2';
import { writeFile } from 'node:fs/promises';

const connectionId = 'conn_REDACTED';
const growBase = 'app_REDACTED_02';
const manageBase = 'app_REDACTED_01';

async function list(base:string, table:string, filter?:string) {
  const records:any[]=[];
  let offset:string|undefined;
  do {
    const u=new URL(`https://api.airtable.com/v0/${base}/${table}`);
    u.searchParams.set('pageSize','100');
    if (filter) u.searchParams.set('filterByFormula',filter);
    if (offset) u.searchParams.set('offset',offset);
    let r:any;
    for (let attempt=0; attempt<5; attempt++) {
      r=await invokeTool({toolName:'remote_http_call',connectionId,args:{url:u.toString(),method:'GET'}});
      if (r.ok) break;
      if (!String(r.error ?? '').includes('429')) throw new Error(String(r.error ?? 'Airtable request failed'));
      await Bun.sleep(1200*(attempt+1));
    }
    if(!r?.ok) throw new Error(String(r?.error ?? 'Airtable request failed after retries'));
    const raw:any=await r.json();
    const body=raw.body ?? raw;
    records.push(...(body.records ?? []));
    offset=body.offset;
  } while(offset);
  return records;
}
const scalar=(v:any):string=>Array.isArray(v)?v.filter(Boolean).join(', '):(v==null?'':String(v));
const norm=(s:any)=>scalar(s).trim().toLowerCase();

const retainedPipeline = await list(growBase,'tbl_REDACTED_22',"{Stage}='Retained'");
await Bun.sleep(500);
const retainedConsultations = await list(growBase,'tbl_REDACTED_23',"{Outcome}='Retained'");
await Bun.sleep(500);
const leads = await list(growBase,'tbl_REDACTED_21');
await Bun.sleep(500);
const cases = await list(manageBase,'tbl_REDACTED_01');
await Bun.sleep(500);
const contacts = await list(manageBase,'tbl_REDACTED_02');

const contactsById=new Map(contacts.map((r:any)=>[r.id,r]));
const leadsById=new Map(leads.map((r:any)=>[r.id,r]));

const caseRows=cases.map((r:any)=>{
  const f=r.fields??{};
  const primaryIds=f['Primary Client']??[];
  const linked=primaryIds.map((id:string)=>contactsById.get(id)?.fields??{});
  const emails=[scalar(f['Email (from Primary Client)']),...linked.map((x:any)=>scalar(x['Email']))].filter(Boolean);
  const names=[scalar(f['Contact Name (from Primary Client)']),scalar(f['Client Name']),...linked.map((x:any)=>scalar(x['Contact Name']||x['Name']))].filter(Boolean);
  return {id:r.id,createdTime:r.createdTime,caseId:scalar(f['Case ID']),emails,names,portalProjectId:scalar(f['Portal Project ID'])};
});

function findCases(email:string,name:string){
 const e=norm(email), n=norm(name);
 return caseRows.filter(c=> (e && c.emails.some(x=>norm(x)===e)) || (n && c.names.some(x=>norm(x)===n)) );
}

const pipelineRows=retainedPipeline.map((r:any)=>{
 const f=r.fields??{};
 const name=scalar(f['Pipeline Record Name']);
 const email=scalar(f['Lead Email']);
 const matches=findCases(email,name);
 return {source:'Client Pipeline',growRecordId:r.id,createdTime:r.createdTime,dateEnteredStage:scalar(f['Date Entered Stage']),name,email,matchingManageCases:matches.map(m=>({id:m.id,caseId:m.caseId,createdTime:m.createdTime,portalProjectId:m.portalProjectId})),status:matches.length===0?'NO_MANAGE_CASE':matches.some(m=>m.portalProjectId)?'PORTAL_ID_PRESENT':'MANAGE_CASE_NO_PORTAL_ID'};
});

const consultationRows=retainedConsultations.map((r:any)=>{
 const f=r.fields??{};
 const leadIds=f['Lead']??[];
 const lead=leadIds.length?leadsById.get(leadIds[0])?.fields??{}:{};
 const name=scalar(lead['Lead Name']);
 const email=scalar(lead['Email']);
 const matches=findCases(email,name);
 return {source:'Consultations',growRecordId:r.id,createdTime:r.createdTime,consultationDate:scalar(f['Date/Time']),name,email,matchingManageCases:matches.map(m=>({id:m.id,caseId:m.caseId,createdTime:m.createdTime,portalProjectId:m.portalProjectId})),status:matches.length===0?'NO_MANAGE_CASE':matches.some(m=>m.portalProjectId)?'PORTAL_ID_PRESENT':'MANAGE_CASE_NO_PORTAL_ID'};
});

const summarize=(rows:any[])=>({total:rows.length,portalIdPresent:rows.filter(x=>x.status==='PORTAL_ID_PRESENT').length,manageCaseNoPortalId:rows.filter(x=>x.status==='MANAGE_CASE_NO_PORTAL_ID').length,noManageCase:rows.filter(x=>x.status==='NO_MANAGE_CASE').length});
const activationTime='2026-07-15T21:55:00.000Z';
const recentManageCases=caseRows.filter(c=>c.createdTime>=activationTime).sort((a,b)=>b.createdTime.localeCompare(a.createdTime));
const result={generatedAt:new Date().toISOString(),summary:{retainedPipeline:summarize(pipelineRows),retainedConsultations:summarize(consultationRows),manageCasesTotal:caseRows.length,manageCasesWithPortalId:caseRows.filter(c=>c.portalProjectId).length,manageCasesCreatedSinceActivation:recentManageCases.length},recentManageCases,retainedPipeline:pipelineRows,retainedConsultations:consultationRows};
await writeFile('/workspace/airtable-launchbay-audit-2026-07-23.json',JSON.stringify(result,null,2));
console.log(JSON.stringify(result.summary,null,2));
