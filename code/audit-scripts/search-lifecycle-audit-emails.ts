import { invokeTool } from '@tasklet/tools/v2';
import { writeFile } from 'node:fs/promises';
const accounts=[
 {connectionId:'conn_REDACTED' as const,account:'me@boytwigg.com'},
 {connectionId:'conn_REDACTED' as const,account:'firm-inbox@example.com'}
];
const queries=[
 'to:test-inbox@example.com after:2026/08/09',
 '"Alex Lifecycle Audit" after:2026/08/09',
 '(LaunchBay OR portal OR Assembly OR consultation OR welcome) after:2026/08/09'
];
const out:any={capturedAt:new Date().toISOString(),accounts:{}};
for(const a of accounts){
 const seen=new Map<string,any>();
 for(const query of queries){
  const r=await invokeTool({toolName:'gmail_search_threads',connectionId:a.connectionId,args:{query,readMask:['date','participants','subject','bodySnippet','labelIds'],maxResults:40}});
  if(!r.ok){(out.accounts[a.account]??={errors:[],messages:[]}).errors.push({query,error:r.error});continue;}
  const x:any=await r.json();
  for(const th of x.threads??[]) for(const m of th.messages??[]) seen.set(m.messageId,{messageId:m.messageId,threadId:m.threadId,date:m.date,from:m.from,to:m.to,cc:m.cc,subject:m.subject,bodySnippet:m.bodySnippet,labelIds:m.labelIds,matchedQuery:query});
 }
 out.accounts[a.account]={...(out.accounts[a.account]??{}),messages:[...seen.values()].sort((x,y)=>String(x.date).localeCompare(String(y.date)))};
}
await writeFile('/workspace/lifecycle-audit-emails-2026-08-09.json',JSON.stringify(out,null,2));
console.log(JSON.stringify(out,null,2));
