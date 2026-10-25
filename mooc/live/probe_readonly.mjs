import {request} from 'playwright-core';
import fs from 'node:fs/promises';
const state=JSON.parse(await fs.readFile('private/session.json','utf8'));
const csrf=state.cookies.find(c=>c.name==='NTESSTUDYSI'&&c.domain.endsWith('icourse163.org'))?.value;
if(!csrf)throw Error('No CSRF session cookie');
let api=await request.newContext({storageState:state,extraHTTPHeaders:{Origin:'https://www.icourse163.org',Referer:'https://www.icourse163.org/', 'edu-script-token':csrf}});
const observations=[];
const allowed=new Set(['learnerCourseRpcBean.getMyLearnedCoursePanelList','courseBean.getLastLearnedMocTermDto','courseBean.getMocTermDto']);
const pause=()=>new Promise(r=>setTimeout(r,1500));
async function rpc(method,params,json=false){
 if(!allowed.has(method))throw Error('Outside readonly allowlist');
 await pause();
 const started=Date.now();
 const response=await api.post(`https://www.icourse163.org/web/j/${method}.rpc?csrfKey=${encodeURIComponent(csrf)}`,json?{data:params,timeout:30000}:{form:params,timeout:30000});
 const text=await response.text();
 let data;try{data=JSON.parse(text);}catch{}
 const observation={method,http:response.status(),code:data?.code,elapsedMs:Date.now()-started,responseBytes:Buffer.byteLength(text),resultKeys:data?.result&&typeof data.result==='object'?Object.keys(data.result).slice(0,25):[],format:data?'json':'other',message:typeof data?.message==='string'?data.message:undefined,resultType:data?.result===null?'null':typeof data?.result};
 observations.push(observation);
 console.log(JSON.stringify(observation));
 return data;
}
try{
 const courses=[];
 for(const scope of [1,2]){
  const data=await rpc('learnerCourseRpcBean.getMyLearnedCoursePanelList',{type:30,p:1,psize:8,courseType:scope});
  if(data?.code!==0)continue;
  const result=data.result||data.data;
  const rows=Array.isArray(result)?result:result?.list||result?.result||[];
  observations.at(-1).courseType=scope;observations.at(-1).rowCount=rows.length;
  for(const row of rows)if(row.termPanel?.id)courses.push({termId:row.termPanel.id,scope,courseId:row.id,school:row.schoolPanel?.shortName||''});
 }
 const samples=[];
 for(const course of [courses.find(c=>c.scope===1),courses.find(c=>c.scope===2)].filter(Boolean)){
  const referer=`https://www.icourse163.org/${course.scope===2?'spoc/':''}learn/${course.school}-${course.courseId}?tid=${course.termId}`;
  await api.dispose();
  // A fresh request context preserves QR cookies and sets the course-specific Referer.
  api=await request.newContext({storageState:state,extraHTTPHeaders:{Origin:'https://www.icourse163.org',Referer:referer,'edu-script-token':csrf}});
  let data=await rpc('courseBean.getLastLearnedMocTermDto',{termId:course.termId});
  if(data?.code!==0||!data.result)data=await rpc('courseBean.getMocTermDto',{termId:course.termId});
  const dto=data?.result?.mocTermDto||data?.result;
  const counts={chapters:0,lessons:0,units:0,quizs:0,homeworks:0,exams:0,deadlineFields:0};
  const types={};const seen=new Set();
  function walk(v,depth=0){if(!v||typeof v!=='object'||depth>25||seen.has(v))return;seen.add(v);if(Array.isArray(v)){for(const x of v)walk(x,depth+1);return;}
   for(const key of ['chapters','lessons','units','quizs','homeworks','exams'])if(Array.isArray(v[key]))counts[key]+=v[key].length;
   for(const key of Object.keys(v)){if(/deadline|endTime|submitEndTime|evaluateEnd/i.test(key)&&v[key]!=null)counts.deadlineFields++;}
   if(v.contentType!=null)types[String(v.contentType)]=(types[String(v.contentType)]||0)+1;
   for(const child of Object.values(v))walk(child,depth+1);
  }
  walk(dto);
  samples.push({sample:samples.length+1,courseType:course.scope,code:data?.code,counts,contentTypes:types});
 }
 const report={testedAt:new Date().toISOString(),login:'official QR confirmed; session saved locally',scope:'first page of MOOC and SPOC; at most two term DTO samples; no open-paper or learning requests',observations,samples};
 await fs.writeFile('readonly-results.json',JSON.stringify(report,null,2)+'\n');
 console.log('SUMMARY',JSON.stringify({courseSamples:courses.length,samples}));
}finally{await api.dispose();}
